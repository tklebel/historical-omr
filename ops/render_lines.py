"""System-level training lines rendered from PDMX MusicXML (SOTA step 2a, ledger T50): one image per SYSTEM with ALL staves of the system
and the sung text, label = ekern + LMX in the row format of data/datasets/olimpic-synthetic-lmx/train.jsonl
({"id","score","image","ekern","lmx","lmx_tokens"}). Half of the scores go to MuseScore 3.6.2, half to Verovio (alternating along a seeded shuffle).

Per score
  musescore: MuseScore (own Xvfb, own HOME) writes page SVG + page PNG + re-exported MusicXML in one job. The system breaks of the
             re-export (<print new-system|new-page>) are the systems; each system image is cut from the page PNG by the StaffLines of the
             SVG (S staves per system, checked against the number of systems per page). Labels come from the re-export. OLiMPiC recipe
             (data/raw/git/olimpic-icdar24/app/datasets/synthetic) with the piano-only bracket test replaced by that staff count.
  verovio:   Verovio lays the score out on a page (width by hash of the score id); the measures per system of that layout are the systems;
             each system is rendered again alone from its own MusicXML (natural width, as train/build_pdmx_lines.py).
Labels: olimpic split_part_to_systems per part (clef, key, divisions, staves repeated at every system), the system MusicXML goes through
ops/convert_multipart.to_kern_mp (ekern, all spines) and its lmx worker (LMX; only for one part with at most 3 staves, the LMX vocabulary has no
staff:4 and no part marker). Rows without LMX go to train_ekern_only.jsonl and do not count toward the line target.
Drops, each counted under its first reason: kern conversion, fewer notes than data/datasets/<out>/note_threshold.json (the sparsest 5% of OLiMPiC
training lines, measured by --measure-threshold), LMX failure or token outside vocab_lmx, too long (ekern > 1400 tokens, LMX > 1510), ekern token
outside vocab_bekern_v2, render failure, image wider than 16x its height. Image damage is NOT applied here.

Output data/datasets/<out>/: images/, journal.jsonl (one line per finished score = the resume point), train.jsonl, train_ekern_only.jsonl,
build_report.json, note_threshold.json. Raw PDMX members are extracted to $RENDER_RAW (default /tmp/rendered-lines-raw, local disk, re-extractable).
The source data is never modified. The leak chain is ops/chain_render_lines.sh.

usage: python ops/render_lines.py --measure-threshold
       python ops/render_lines.py --timing 200 [--workers 4]        prints JSON timings for the sample, writes nothing under data/datasets
       python ops/render_lines.py --lines 32000 --workers 8
"""
import argparse
import collections
import copy
import csv
import hashlib
import io
import json
import multiprocessing
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLIMPIC = ROOT / "data/raw/git/olimpic-icdar24"
for p in (OLIMPIC, ROOT / "ops", ROOT / "train", ROOT):
    sys.path.insert(0, str(p))
os.environ.setdefault("OMR_VOCAB_BEKERN", "vocab_bekern_v2.json")
from app.symbolic.split_part_to_systems import split_part_to_systems  # noqa: E402
import build_pdmx_lines as pdmx  # noqa: E402  (tokens(), VOCAB)
import convert_multipart as cm  # noqa: E402  (to_kern_mp, LmxClient)
from firewall.keys import work_keys  # noqa: E402

PDMX = ROOT / "data/raw/zenodo.org/15571083@r4"
OUT = ROOT / "data/datasets/rendered-32k-lmx"
RAW = Path(os.environ.get("RENDER_RAW", "/tmp/rendered-lines-raw"))
TOOLS = ROOT / "data/tools"
MSCORE = TOOLS / "musescore-3.6.2/squashfs-root/AppRun"
XVFB_ROOT = TOOLS / "xvfb/root"
XKB_LINK = Path("/tmp/hom")   # same length as "/usr/bin": Xvfb.hom is Xvfb.xkbpath with its xkbcomp directory string patched to this (/tmp/xkb is another user's)
LMX_VOCAB = set(json.loads((ROOT / "train/vocab_lmx.json").read_text())["w2i"])
MAX_EKERN_TOKENS, MAX_LMX_TOKENS, MAX_ASPECT = 1400, 1510, 16
CAP, NESTED = 8, False   # systems taken per score; set by --cap / --nested (the 128k build: nested, cap from docs/reviews/render_builder_timing_1110.md)
FONTS = pdmx.FONTS
csv.field_size_limit(1 << 30)


def md5int(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


def write_atomic(path: Path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + f".{os.getpid()}.tmp")
    (tmp.write_bytes if isinstance(data, bytes) else tmp.write_text)(data)
    os.replace(tmp, path)


def note_count(ekern: str) -> int:
    return sum(re.fullmatch(r"[a-gA-G]+", t) is not None for t in pdmx.tokens(ekern))


# ---- note threshold ------------------------------------------------------------------------------------------------

def measure_threshold(out: Path = OUT) -> dict:
    """Sparsest 5% of the OLiMPiC training lines (data/datasets/olimpic-synthetic-lmx/train.jsonl): min_notes = notes in the line at index floor(0.05 n)
    of the ascending list; a line with fewer notes than that is dropped (Legato 2 App. F.2 rule as written in docs/sota_data_plan.md step 2)."""
    counts = sorted(note_count(json.loads(l)["ekern"]) for l in open(ROOT / "data/datasets/olimpic-synthetic-lmx/train.jsonl"))
    t = counts[int(0.05 * len(counts))]
    res = {"olimpic_lines": len(counts), "min_notes": t, "share_olimpic_below": sum(c < t for c in counts) / len(counts),
           "notes_p1_p5_p10_median": [counts[int(len(counts) * q)] for q in (0.01, 0.05, 0.10, 0.5)],
           "note_rule": "tokens matching [a-gA-G]+ in the bekern tokens of the ekern (chord notes count each; rests do not)"}
    write_atomic(out / "note_threshold.json", json.dumps(res, indent=1))
    return res


# ---- selection -----------------------------------------------------------------------------------------------------

def eval_keys() -> set:
    from eval.ingest_calibration_olimpic import eval_works, song_meta
    keys, _ = eval_works()
    meta = song_meta(ROOT / "data/raw/github.com/OpenScore__Lieder@38c5db510224")
    for s in {json.loads(l)["song"] for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")}:
        keys |= work_keys({"composer": meta[s]["composer"], "title": meta[s]["firewall_title"]})
    return keys


def select_scores(seed: int = 0, tracks=("1",)):
    """PDMX scores: licence_conflict False, valid, deduplicated, n_tracks in `tracks`, work not an eval work (the key set of train/pdmx_line_filter.py).
    Seeded shuffle; even positions go to MuseScore, odd to Verovio."""
    ev, counts, picked = eval_keys(), collections.Counter(), []
    for r in csv.DictReader(open(PDMX / "PDMX.csv", newline="")):
        counts["pdmx_rows"] += 1
        if r["n_tracks"] not in tracks:
            continue
        counts["tracks_ok"] += 1
        if r["license_conflict"] != "False" or r["subset:all_valid"] != "True":
            counts["dropped_license_or_invalid"] += 1
            continue
        if r["subset:deduplicated"] != "True":
            counts["dropped_duplicate_arrangement"] += 1
            continue
        wk = set()
        for title in {r["title"], r["song_name"]} - {"", "NA"}:
            wk |= work_keys({"composer": r["composer_name"] or r["artist_name"], "title": title})
        if wk & ev:
            counts["excluded_eval_work"] += 1
            continue
        picked.append({"mxl": r["mxl"].lstrip("./"), "license": r["license"]})
    picked.sort(key=lambda s: md5int(f"{seed}{s['mxl']}"))
    for i, s in enumerate(picked):
        s["renderer"] = "musescore" if i % 2 == 0 else "verovio"
    counts["selected"] = len(picked)
    return picked, counts


def extract(scores):
    """One streaming pass over mxl.tar.gz for the members not yet in RAW (atomic per file)."""
    todo = {s["mxl"] for s in scores if not (RAW / s["mxl"]).exists()}
    if not todo:
        return
    with tarfile.open(PDMX / "mxl.tar.gz", "r|gz") as tar:
        for m in tar:
            if m.name in todo:
                write_atomic(RAW / m.name, tar.extractfile(m).read())
                todo.discard(m.name)
                if not todo:
                    break
    if todo:
        sys.exit(f"{len(todo)} selected scores missing from mxl.tar.gz, e.g. {sorted(todo)[:3]}")


def read_mxl(path) -> bytes:
    with zipfile.ZipFile(path) as z:
        return z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith((".xml", ".musicxml"))))


# ---- Xvfb and MuseScore --------------------------------------------------------------------------------------------

def start_displays(n: int):
    if not XKB_LINK.exists():
        XKB_LINK.symlink_to(XVFB_ROOT / "usr/bin")
    if XKB_LINK.resolve() != (XVFB_ROOT / "usr/bin").resolve():
        sys.exit(f"{XKB_LINK} points to {XKB_LINK.resolve()}, not our xkbcomp; refusing")
    env = {**os.environ, "LD_LIBRARY_PATH": str(XVFB_ROOT / "usr/lib/x86_64-linux-gnu")}
    procs, names = [], []
    for d in range(120, 400):
        if len(procs) == n:
            break
        if Path(f"/tmp/.X{d}-lock").exists() or Path(f"/tmp/.X11-unix/X{d}").exists():
            continue
        p = subprocess.Popen([str(TOOLS / "xvfb/Xvfb.hom"), f":{d}", "-screen", "0", "1280x1024x24", "-nolisten", "tcp", "-xkbdir", "/usr/share/X11/xkb"],
                             env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            if Path(f"/tmp/.X11-unix/X{d}").exists():
                break
            time.sleep(0.1)
        else:
            p.terminate()
            continue
        procs.append(p)
        names.append(f":{d}")
    if len(procs) != n:
        sys.exit(f"started {len(procs)} of {n} Xvfb displays")
    return procs, names


def run_group(cmd, env, timeout):
    """Run in its own process group; on timeout kill that group (by pgid, never by name)."""
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return None
    return p.returncode


def musescore_convert(xml: bytes, work: Path, display: str):
    """-> (reason or None). Writes work/out-N.svg, out-N.png, out.mxl."""
    (work / "home").mkdir(exist_ok=True)
    (work / "in.musicxml").write_bytes(xml)
    (work / "job.json").write_text(json.dumps([{"in": str(work / "in.musicxml"), "out": [str(work / f"out.{e}") for e in ("svg", "png", "mxl")]}]))
    rc = run_group([str(MSCORE), "-j", str(work / "job.json")], {**os.environ, "DISPLAY": display, "HOME": str(work / "home")}, 240)
    if rc is None:
        return "musescore timeout"
    if rc != 0 or not (work / "out.mxl").exists() or not list(work.glob("out-*.png")):
        return f"musescore failed (exit {rc})"
    return None


def paged(work: Path, ext: str):
    return sorted(work.glob(f"out-*.{ext}"), key=lambda p: int(p.stem.split("-")[-1]))


# ---- layout: which measures form a system --------------------------------------------------------------------------

def measures_of(part):
    return [m for m in part if m.tag == "measure"]


def flags_of_first_part(root) -> list:
    """Per measure of the first part: 'page', 'system' or None, from <print new-page|new-system>."""
    out = []
    for m in measures_of(root.findall("part")[0]):
        p = m.find("print")
        out.append("page" if p is not None and p.get("new-page") == "yes" else "system" if p is not None and p.get("new-system") == "yes" else None)
    return out


def apply_breaks(root, flags: list):
    """Every part gets exactly these breaks (other print attributes of the measure are kept); a flag on measure 0 is dropped (the first system starts there)."""
    for part in root.findall("part"):
        for m, f in zip(measures_of(part), flags):
            for p in m.findall("print"):
                p.attrib.pop("new-page", None)
                p.attrib.pop("new-system", None)
            if f and m is not measures_of(part)[0]:
                p = m.find("print")
                if p is None:
                    p = ET.Element("print")
                    m.insert(0, p)
                p.set("new-page" if f == "page" else "new-system", "yes")


def verovio_flags(xml: bytes, cid: str, n_measures: int):
    """(flags, None) from Verovio's own auto layout, or (None, reason)."""
    import verovio
    verovio.enableLog(verovio.LOG_OFF)
    tk = verovio.toolkit()
    width = 1700 + md5int(cid + "w") % 700
    tk.setOptions({"pageWidth": width, "pageHeight": 60000, "adjustPageHeight": True, "breaks": "auto", "scale": 75 + md5int(cid + "s") % 25,
                   "header": "none", "footer": "none"})
    if not tk.loadData(xml.decode("utf-8")):
        return None, "verovio load failed"
    per_system = []
    for page in range(1, tk.getPageCount() + 1):
        per_system += [seg.count('class="measure"') for seg in re.split(r'<g [^>]*class="system"', tk.renderToSVG(page))[1:]]
    if sum(per_system) != n_measures:
        return None, "verovio measure count differs from the MusicXML"
    flags = []
    for k in per_system:
        flags += ["system"] + [None] * (k - 1)
    return flags, None


def split_systems(root):
    """-> (systems, reason). systems = list of (page index, [<part> per part]) in order; every part must split identically."""
    parts = root.findall("part")
    split = [split_part_to_systems(copy.deepcopy(p)) for p in parts]
    shape = [[[len(s.part) for s in pg.systems] for pg in pages] for pages in split]
    if any(s != shape[0] for s in shape):
        return None, "parts split differently"
    systems = []
    for pi, pg in enumerate(split[0]):
        for si in range(len(pg.systems)):
            systems.append((pi, [pages[pi].systems[si].part for pages in split]))
    return systems, None


def system_xml(root, part_elems) -> bytes:
    new = ET.Element("score-partwise", {"version": "3.1"})
    new.append(copy.deepcopy(root.find("part-list")))
    for src, p in zip(root.findall("part"), part_elems):
        p.attrib["id"] = src.get("id")
        new.append(p)
    return ET.tostring(new, encoding="utf-8", xml_declaration=True)


def staves_in(part) -> int:
    return max([int(s.text) for s in part.iter("staves")] or [1])


# ---- images --------------------------------------------------------------------------------------------------------

STAFF_LINE = re.compile(r'<polyline class="StaffLines"[^>]*points="([-\d.]+),([-\d.]+) ([-\d.]+),([-\d.]+)"')


def page_staves(svg_text: str):
    """[(top, bottom, left, right)] per staff (5 consecutive staff lines by y), top to bottom; None when the lines do not make whole staves."""
    lines = sorted((float(y1), float(x1), float(x2)) for x1, y1, x2, y2 in STAFF_LINE.findall(svg_text))
    if not lines or len(lines) % 5:
        return None
    return [(g[0][0], g[-1][0], min(l[1] for l in g), max(l[2] for l in g)) for g in (lines[i:i + 5] for i in range(0, len(lines), 5))]


def page_system_boxes(staves, n_systems: int, per_system: int):
    """-> ((boxes, staff space), reason): tight (left, top, right, bottom) per system from consecutive groups of per_system staves, and the staff
    space of the page. A page whose inner staff gaps are not all smaller than every gap between systems is refused."""
    if len(staves) != n_systems * per_system:
        return None, f"staff count {len(staves)} != {n_systems} systems x {per_system} staves"
    groups = [staves[i:i + per_system] for i in range(0, len(staves), per_system)]
    inner = max([b[0] - a[1] for g in groups for a, b in zip(g, g[1:])] or [0])
    outer = min([b[0][0] - a[-1][1] for a, b in zip(groups, groups[1:])] or [1e9])
    if inner >= outer:
        return None, "ambiguous system gaps"
    boxes = [(min(s[2] for s in g), g[0][0], max(s[3] for s in g), g[-1][1]) for g in groups]
    return (boxes, (staves[0][1] - staves[0][0]) / 4), None


def crop_page_system(page_png, geometry, k: int, out: Path) -> str:
    """Cut system k out of the page PNG (alpha to black on white as OLiMPiC does). Margins: 0.5 x system height, or 8 staff spaces if larger
    (a vocal line keeps its text), never past the middle of the gap to the neighbouring system, so no other system's staff enters."""
    from PIL import ImageOps
    boxes, sp = geometry
    left, top, right, bottom = boxes[k]
    margin = max(0.5 * (bottom - top), 8 * sp)
    up = (top - boxes[k - 1][3]) / 2 if k else margin
    down = (boxes[k + 1][1] - bottom) / 2 if k + 1 < len(boxes) else margin
    side = max(0.5 * (bottom - top), 4 * sp)
    img = ImageOps.invert(page_png.getchannel("A"))
    crop = img.crop((max(0, int(left - side)), max(0, int(top - min(margin, up))), min(img.width, int(right + side)), min(img.height, int(bottom + min(margin, down)))))
    if crop.width > MAX_ASPECT * crop.height:
        return "too wide"
    save_png(crop, out)
    return "ok"


def save_png(img, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("." + out.name + f".{os.getpid()}.tmp")
    img.save(tmp, format="PNG")
    os.replace(tmp, out)


def verovio_image(xml: bytes, out: Path, font: str) -> str:
    import cairosvg
    import verovio
    from PIL import Image
    verovio.enableLog(verovio.LOG_OFF)
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 100000, "pageHeight": 5000, "adjustPageWidth": True, "adjustPageHeight": True, "breaks": "none", "header": "none",
                   "footer": "none", "scale": 70, "font": font, "pageMarginLeft": 20, "pageMarginRight": 20, "pageMarginTop": 20, "pageMarginBottom": 20})
    if not tk.loadData(xml.decode("utf-8")) or tk.getPageCount() != 1:
        return "verovio load failed" if tk.getPageCount() == 0 else "verovio >1 page"
    png = cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), background_color="white", scale=1.0)
    img = Image.open(io.BytesIO(png)).convert("L")
    if img.width > MAX_ASPECT * img.height:
        return "too wide"
    save_png(img, out)
    return "ok"


# ---- one score -----------------------------------------------------------------------------------------------------

_client = None


def label_system(xml: bytes, want_lmx: bool, work: Path):
    """-> (ekern, lmx or None, reason or None). ekern conversion failure and an LMX failure on a score that should have LMX are reasons."""
    global _client
    path = work / "system.musicxml"
    path.write_bytes(xml)
    ok, ekern, *_ = cm.to_kern_mp(path, None)
    if not ok:
        return None, None, ekern
    if not want_lmx:
        return ekern, None, None
    _client = _client or cm.LmxClient()
    r = _client.run(path, work / "system.lmx")
    if not r["ok"]:
        return ekern, None, r["reason"]
    if r["mode"] == "all_parts" or r["n_oov"]:
        return ekern, None, "lmx: " + ("not one part" if r["mode"] == "all_parts" else f"{r['n_oov']} tokens outside the vocabulary")
    return ekern, " ".join((work / "system.lmx").read_text().split()), None


def pick_systems(cid: str, n: int, cap: int, nested: bool) -> list:
    """Indices of the systems of a score that are rendered. Default: `cap` evenly spaced. nested: the `cap` systems with the smallest md5(cid + index),
    so a larger cap only ADDS systems to the ones already rendered (raising the cap re-renders only scores with more systems than the old cap)."""
    if n <= cap:
        return list(range(n))
    if nested:
        return sorted(sorted(range(n), key=lambda i: md5int(f"{cid}{i}"))[:cap])
    return [i * n // cap for i in range(cap)]


def process_score(xml: bytes, cid: str, renderer: str, min_notes: int, out: Path, display=None, strict=False):
    """-> (rows, counts, times). A row is {"id","score","image","ekern","lmx","lmx_tokens"}; lmx is None for a system outside LMX (more than one part
    or more than 3 staves). Expected data failures are counted by reason; strict=True lets them raise instead (tests)."""
    c, tm, rows = collections.Counter(), collections.defaultdict(float), []
    t0 = time.time()
    try:
        _process(xml, cid, renderer, min_notes, out, display, c, tm, rows)
    except (ET.ParseError, AssertionError, KeyError, ValueError, IndexError, TypeError, subprocess.TimeoutExpired) as e:
        if strict:
            raise
        c[f"failed: {type(e).__name__}: {str(e)[:60]}".replace("\n", " ")] += 1
    tm["total"] = time.time() - t0
    return rows, c, dict(tm)


def _process(xml, cid, renderer, min_notes, out, display, c, tm, rows):
    root = ET.fromstring(xml)
    if root.tag != "score-partwise" or not root.findall("part"):
        c["dropped_not_partwise"] += 1
        return
    n_parts = len(root.findall("part"))
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        t = time.time()
        pngs, svgs = [], []
        if renderer == "musescore":
            why = musescore_convert(xml, work, display)
            if why:
                c[f"dropped_layout: {why}"] += 1
                return
            with zipfile.ZipFile(work / "out.mxl") as z:
                root = ET.fromstring(z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml"))))
            pngs, svgs = paged(work, "png"), paged(work, "svg")
        else:
            n_measures = len(measures_of(root.findall("part")[0]))
            flags, why = verovio_flags(xml, cid, n_measures)
            if why:
                c[f"dropped_layout: {why}"] += 1
                return
            if any(len(measures_of(p)) != n_measures for p in root.findall("part")):
                c["dropped_layout: parts differ in measure count"] += 1
                return
        parts = root.findall("part")
        if any(len(measures_of(p)) != len(measures_of(parts[0])) for p in parts):
            c["dropped_layout: parts differ in measure count"] += 1
            return
        if renderer == "musescore":
            flags = flags_of_first_part(root)
        apply_breaks(root, flags)
        systems, why = split_systems(root)
        tm["layout"] = time.time() - t
        if why:
            c[f"dropped_layout: {why}"] += 1
            return
        staves = sum(staves_in(p) for p in parts)
        c["systems_total"] += len(systems)
        want_lmx = n_parts == 1 and staves <= 3
        boxes_by_page = {}
        if renderer == "musescore":
            if len(pngs) != len(svgs) or len(pngs) != 1 + sum(f == "page" for f in flags):
                c["dropped_layout: page count differs"] += 1
                return
            n_on_page = collections.Counter(pi for pi, _ in systems)
            for pi, svg in enumerate(svgs):
                st = page_staves(svg.read_text())
                geometry, why = (None, "staff lines not whole staves") if st is None else page_system_boxes(st, n_on_page[pi], staves)
                if why:
                    c[f"dropped_layout: {why}"] += 1
                    return
                boxes_by_page[pi] = geometry
        first_in_page = {pi: min(i for i, (p, _) in enumerate(systems) if p == pi) for pi in {p for p, _ in systems}}
        pick = pick_systems(cid, len(systems), CAP, NESTED)
        from PIL import Image
        page_img = {}
        for idx in pick:
            pi, part_elems = systems[idx]
            c["systems_candidates"] += 1
            t = time.time()
            sxml = system_xml(root, part_elems)
            ekern, lmx, why = label_system(sxml, want_lmx, work)
            tm["labels"] += time.time() - t
            if ekern is None:
                c[f"dropped_kern: {why}"] += 1
                continue
            if note_count(ekern) < min_notes:
                c["dropped_below_note_threshold"] += 1
                continue
            if want_lmx and lmx is None:
                c[f"dropped_{why}"] += 1
                continue
            ek_tokens = pdmx.tokens(ekern)
            if len(ek_tokens) > MAX_EKERN_TOKENS or (lmx and len(lmx.split()) > MAX_LMX_TOKENS):
                c["dropped_too_long"] += 1
                continue
            if set(ek_tokens) - pdmx.VOCAB:
                c["dropped_ekern_token_outside_vocabulary"] += 1
                continue
            png = out / "images" / renderer / cid[2:4] / f"{cid}_s{idx}.png"
            t = time.time()
            if renderer == "musescore":
                if pi not in page_img:
                    page_img[pi] = Image.open(pngs[pi])
                why = crop_page_system(page_img[pi], boxes_by_page[pi], idx - first_in_page[pi], png)
            else:
                why = verovio_image(sxml, png, FONTS[md5int(f"{cid}{idx}") % len(FONTS)])
            tm["images"] += time.time() - t
            if why != "ok":
                c[f"dropped_render: {why}"] += 1
                continue
            c["kept" if lmx else "kept_ekern_only"] += 1
            rows.append({"id": f"{renderer}/{cid}/s{idx}", "score": cid, "image": str(png), "ekern": ekern, "lmx": lmx,
                         "lmx_tokens": len(lmx.split()) if lmx else None, "staves": staves})


_display = None
JOB_TIMEOUT = 900


def worker_main(conn, display):
    global _display
    _display = display
    for job in iter(conn.recv, None):
        conn.send(run_job(job))


def crashed(job, why):
    score, renderers = job[0], job[3]
    return {"score": score["mxl"], "renderer": renderers[0] if len(renderers) == 1 else "both", "license": score["license"],
            "by": {r: {"rows": [], "counts": {f"failed: {why}": 1}, "times": {}} for r in renderers}}


def run_pool(jobs, workers, displays):
    """Yield one result per job, in completion order. Own workers instead of multiprocessing.Pool: Verovio (C++) aborts the whole process on some
    inputs, and a Pool loses the task of a dead worker and waits for it forever; here the job of a dead or stuck worker becomes a counted failure
    and the worker is replaced."""
    from multiprocessing.connection import wait
    ctx = multiprocessing.get_context("fork")
    todo, slots = list(reversed(jobs)), {}

    def start(i):
        parent, child = ctx.Pipe()
        proc = ctx.Process(target=worker_main, args=(child, displays[i % len(displays)]))
        proc.start()
        child.close()
        return {"proc": proc, "conn": parent, "job": None, "t": 0}

    for i in range(workers):
        slots[i] = start(i)
    try:
        while todo or any(w["job"] for w in slots.values()):
            for i, w in slots.items():
                if w["job"] is None and todo:
                    w["job"], w["t"] = todo.pop(), time.time()
                    w["conn"].send(w["job"])
            ready = wait([w["conn"] for w in slots.values() if w["job"]], timeout=5)
            for i, w in list(slots.items()):
                if w["job"] is None:
                    continue
                if w["conn"] in ready:
                    try:
                        res = w["conn"].recv()
                    except EOFError:
                        w["proc"].join()
                        res = crashed(w["job"], f"worker crashed (exit code {w['proc'].exitcode})")
                        slots[i] = start(i)
                    else:
                        w["job"] = None
                    yield res
                elif time.time() - w["t"] > JOB_TIMEOUT:
                    job = w["job"]
                    os.kill(w["proc"].pid, signal.SIGKILL)   # the worker we forked, by pid
                    w["proc"].join()
                    slots[i] = start(i)
                    yield crashed(job, f"worker stuck over {JOB_TIMEOUT} s")
    finally:
        for w in slots.values():
            if w["proc"].is_alive():
                w["conn"].send(None)
                w["proc"].join(10)
                if w["proc"].is_alive():
                    os.kill(w["proc"].pid, signal.SIGKILL)


def run_job(job):
    score, min_notes, out, renderers = job
    xml = read_mxl(RAW / score["mxl"])
    cid = Path(score["mxl"]).stem
    res = {}
    for r in renderers:
        rows, counts, times = process_score(xml, cid, r, min_notes, out, _display)
        res[r] = {"rows": rows, "counts": counts, "times": times}
    return {"score": score["mxl"], "renderer": renderers[0] if len(renderers) == 1 else "both", "license": score["license"], "cap": CAP, "by": res}


# ---- driver --------------------------------------------------------------------------------------------------------

def load_journal(path: Path):
    done = {}
    if path.exists():
        for line in open(path):
            r = json.loads(line)
            done[r["score"]] = r
    return done


def is_done(entry, cap: int) -> bool:
    """A journaled score needs no work when it was rendered with a cap >= cap, or has no more systems than the cap it was rendered with."""
    used = entry.get("cap", 8)
    return used >= cap or all(v["counts"].get("systems_total", 0) <= used for v in entry["by"].values())


def reuse_from(src: Path, out: Path, cap: int) -> int:
    """Copy the journal entries of the set `src` that are final at `cap` (is_done) into out/journal.jsonl, with their images copied and the image paths rewritten.
    Content is identical because a system is rendered the same whatever the cap; src is only read. Returns the number of entries added."""
    old, new = (os.path.relpath(os.path.abspath(p), ROOT) for p in (src, out))
    have = load_journal(out / "journal.jsonl")
    added = 0
    with open(out / "journal.jsonl", "a") as journal:
        for line in open(src / "journal.jsonl"):
            e = json.loads(line)
            if e["score"] in have or not is_done(e, cap):
                continue
            for v in e["by"].values():
                for row in v["rows"]:
                    if row.get("image"):
                        assert row["image"].startswith(old + "/"), row["image"]
                        dst = ROOT / (new + row["image"][len(old):])
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        if not dst.exists():
                            shutil.copy2(ROOT / row["image"], dst)
                        row["image"] = new + row["image"][len(old):]
            journal.write(json.dumps(e, ensure_ascii=False) + "\n")
            added += 1
    return added


def journal_systems(out: Path) -> dict:
    """cid -> number of laid-out systems n, from the journal (the latest entry of a score wins)."""
    return {Path(e["score"]).stem: max(v["counts"].get("systems_total", 0) for v in e["by"].values()) for e in load_journal(out / "journal.jsonl").values()}


def _in_choice(row_id: str, n_of: dict, cap: int) -> bool:
    _, cid, s = row_id.split("/")
    return int(s[1:]) in set(pick_systems(cid, n_of[cid], cap, True))


def usable_table(out: Path, caps) -> dict:
    """cap -> number of lines of out/train.jsonl that a nested build at that cap would hold (index in pick_systems) and the leak check does not exclude."""
    n_of, bad = journal_systems(out), set(json.load(open(out / "leak_check.json"))["excluded"])
    ids = [json.loads(l)["id"] for l in open(out / "train.jsonl")]
    return {c: sum(1 for i in ids if i not in bad and _in_choice(i, n_of, c)) for c in caps}


def restrict_cap(out: Path, cap: int):
    """Keep in out/ only the lines of the nested choice at `cap`: train.jsonl, train_ekern_only.jsonl, leak_check.json ("excluded" cut to the kept ids), build_report.json.
    The wider files are kept as *.cap<old>_full.* once. Idempotent."""
    n_of = journal_systems(out)
    rep = json.load(open(out / "build_report.json"))
    if rep.get("cap_final") == cap:
        return
    old = rep.get("cap_final") or "wide"
    for name in ("train.jsonl", "train_ekern_only.jsonl", "leak_check.json", "build_report.json"):
        stem, ext = name.rsplit(".", 1)
        bak = out / f"{stem}.cap{old}_full.{ext}"
        if not bak.exists():
            shutil.copy2(out / name, bak)
    keep = lambda rows: [r for r in rows if _in_choice(r["id"], n_of, cap)]
    rows = keep([json.loads(l) for l in open(out / "train.jsonl")])
    only = keep([json.loads(l) for l in open(out / "train_ekern_only.jsonl")])
    kept_ids = {r["id"] for r in rows}
    lc = json.load(open(out / "leak_check.json"))
    lc["excluded"] = {k: v for k, v in lc["excluded"].items() if k in kept_ids}
    lc["n_lines"], lc["n_excluded"] = len(rows), len(lc["excluded"])
    write_atomic(out / "train.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    write_atomic(out / "train_ekern_only.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in only))
    write_atomic(out / "leak_check.json", json.dumps(lc))
    rep.update({"cap_final": cap, "lines_in_train_jsonl": len(rows), "ekern_only_rows": len(only)})
    write_atomic(out / "build_report.json", json.dumps(rep, indent=1))


def assemble(out: Path, scores, done, lines: int, report: dict):
    half = lines // 2 if lines else None
    taken, rows, only, totals = collections.Counter(), [], [], collections.Counter()
    per_renderer = collections.defaultdict(collections.Counter)
    for s in scores:
        r = done.get(s["mxl"])
        if not r:
            continue
        for ren, v in r["by"].items():
            per_renderer[ren].update(v["counts"])
            totals.update(v["counts"])
            for row in v["rows"]:
                if row["lmx"] is None:
                    only.append({k: row[k] for k in ("id", "score", "image", "ekern", "staves")})
                elif half is None or taken[ren] < half:
                    taken[ren] += 1
                    rows.append({k: row[k] for k in ("id", "score", "image", "ekern", "lmx", "lmx_tokens")})
    write_atomic(out / "train.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    write_atomic(out / "train_ekern_only.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in only))
    fails = {k: v for k, v in totals.most_common() if k.startswith(("dropped", "failed"))}
    rep = {**report, "scores_processed": sum(1 for s in scores if s["mxl"] in done), "lines_target": lines, "lines_in_train_jsonl": len(rows),
           "lines_by_renderer": dict(taken), "ekern_only_rows": len(only),
           "counts": {k: v for k, v in sorted(totals.items()) if not k.startswith(("dropped", "failed"))}, "drops_and_failures": fails,
           "counts_by_renderer": {k: dict(v) for k, v in per_renderer.items()}}
    write_atomic(out / "build_report.json", json.dumps(rep, indent=1))
    return rep


def timing(n: int, workers: int, seed: int):
    scores, _ = select_scores(seed)
    sample = random.Random(seed).sample(scores, n)
    extract(sample)
    min_notes = json.loads((OUT / "note_threshold.json").read_text())["min_notes"]
    procs, names = start_displays(workers)
    tmp_out = Path(tempfile.mkdtemp(prefix="render_timing_", dir="/tmp"))
    try:
        res = list(run_pool([(s, min_notes, tmp_out, ("musescore", "verovio")) for s in sample], workers, names))
    finally:
        for p in procs:
            p.terminate()
        shutil.rmtree(tmp_out, ignore_errors=True)
    summary = {"scores": n, "seed": seed, "workers": workers, "loadavg_start_end_note": os.getloadavg(), "min_notes": min_notes}
    for ren in ("musescore", "verovio"):
        c, tm = collections.Counter(), collections.defaultdict(float)
        kept_per_score, sys_per_score = [], []
        for r in res:
            v = r["by"][ren]
            c.update(v["counts"])
            for k, x in v["times"].items():
                tm[k] += x
            kept_per_score.append(len(v["rows"]))
            sys_per_score.append(v["counts"].get("systems_total", 0))
        cand = c["systems_candidates"]
        summary[ren] = {"scores_with_no_system_layout": sum(s == 0 for s in sys_per_score), "systems_per_score_mean_of_laid_out": sum(sys_per_score) / max(1, sum(s > 0 for s in sys_per_score)),
                        "systems_total": c["systems_total"], "candidates_processed": cand, "kept_lines": sum(kept_per_score),
                        "kept_lines_per_score": sum(kept_per_score) / n,
                        "seconds_per_candidate_system": tm["total"] / max(1, cand), "seconds_per_kept_line": tm["total"] / max(1, sum(kept_per_score)),
                        "seconds_per_score": tm["total"] / n, "seconds_split": {k: round(v, 1) for k, v in tm.items()},
                        "counts": {k: v for k, v in c.most_common()}}
    print(json.dumps(summary, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--measure-threshold", action="store_true")
    ap.add_argument("--timing", type=int)
    ap.add_argument("--lines", type=int, default=32000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--cap", type=int, default=8)
    ap.add_argument("--nested", action="store_true")
    ap.add_argument("--reuse-from", type=Path, help="seed the journal of --out from this finished set (read only) before building")
    ap.add_argument("--usable-table", help="comma-separated caps: print the usable lines of --out restricted to each nested cap and exit")
    ap.add_argument("--restrict-cap", type=int, help="restrict --out to the nested choice at this cap (keeps the wider files) and exit")
    ap.add_argument("--subset", type=int, help="write subsets/<n>k_ids.txt from the usable lines of --out (seed --seed) and exit")
    a = ap.parse_args()
    global CAP, NESTED
    CAP, NESTED = a.cap, a.nested
    if a.measure_threshold:
        print(json.dumps(measure_threshold(a.out), indent=1))
        return
    if not (a.out / "note_threshold.json").exists():
        sys.exit("run --measure-threshold first")
    if a.usable_table:
        print(json.dumps(usable_table(a.out, [int(c) for c in a.usable_table.split(",")]), indent=1))
        return
    if a.restrict_cap:
        return restrict_cap(a.out, a.restrict_cap)
    if a.subset:
        print(json.dumps(write_subset(a.out, a.subset, a.seed)))
        return
    if a.timing:
        return timing(a.timing, min(a.workers, 8), a.seed)
    if a.workers > 8:
        sys.exit("at most 8 workers (artemis is shared)")
    min_notes = json.loads((a.out / "note_threshold.json").read_text())["min_notes"]
    if a.reuse_from:
        print("reused journal entries:", reuse_from(a.reuse_from, a.out, CAP), flush=True)
    scores, report = select_scores(a.seed)
    done = load_journal(a.out / "journal.jsonl")
    half = a.lines // 2 if a.lines else None   # --lines 0: every score, no quota
    kept = collections.Counter()
    for s in scores:
        if s["mxl"] in done:
            for ren, v in done[s["mxl"]]["by"].items():
                kept[ren] += sum(r["lmx"] is not None for r in v["rows"])
    print(f"{len(scores)} scores, {len(done)} journaled, kept {dict(kept)}", flush=True)
    procs, names = start_displays(a.workers)
    try:
        with open(a.out / "journal.jsonl", "a") as journal:
            i = 0
            while (half is None or kept["musescore"] < half or kept["verovio"] < half) and i < len(scores):
                batch = scores[i:i + 1500]
                i += 1500
                batch = [s for s in batch if s["mxl"] not in done or not is_done(done[s["mxl"]], CAP)]
                extract(batch)
                todo = [(s, min_notes, a.out, (s["renderer"],)) for s in batch]
                gen = run_pool(todo, a.workers, names)
                for n, res in enumerate(gen, 1):
                    journal.write(json.dumps(res, ensure_ascii=False) + "\n")
                    journal.flush()
                    done[res["score"]] = res
                    for ren, v in res["by"].items():
                        kept[ren] += sum(r["lmx"] is not None for r in v["rows"])
                    if n % 100 == 0:
                        print(f"{time.strftime('%T')} scores {len(done)} kept {dict(kept)}", flush=True)
                    if half is not None and kept["musescore"] >= half and kept["verovio"] >= half:
                        gen.close()
                        break
    finally:
        for p in procs:
            p.terminate()
    rep = assemble(a.out, scores, done, a.lines, report)
    print(json.dumps({k: rep[k] for k in ("scores_processed", "lines_in_train_jsonl", "lines_by_renderer", "ekern_only_rows")}))


def write_subset(out: Path, n: int, seed: int) -> dict:
    """subsets/<n/1000>k_ids.txt: exactly n ids drawn with random.Random(seed) from the usable lines of out/train.jsonl (not in leak_check.json "excluded"),
    stratified by renderer x staves (1 or 2+) in proportion to the usable lines (largest remainder), so the splits of the full set are kept."""
    rows = [json.loads(l) for l in open(out / "train.jsonl")]
    bad = set(json.load(open(out / "leak_check.json"))["excluded"])
    strata = collections.defaultdict(list)
    for r in rows:
        if r["id"] not in bad:
            strata[(r["id"].split("/")[0], min(2, r["ekern"].split("\n")[0].count("\t") + 1))].append(r["id"])
    usable = sum(len(v) for v in strata.values())
    if usable < n:
        sys.exit(f"{usable} usable lines, {n} asked")
    quota = {k: n * len(v) / usable for k, v in strata.items()}
    take = {k: int(q) for k, q in quota.items()}
    for k in sorted(quota, key=lambda k: (quota[k] - take[k], k), reverse=True)[:n - sum(take.values())]:
        take[k] += 1
    ids = []
    for k in sorted(strata):
        ids += random.Random(f"{seed}{k}").sample(sorted(strata[k]), take[k])
    path = out / "subsets" / f"{n // 1000}k_ids.txt"
    write_atomic(path, "".join(i + "\n" for i in sorted(ids)))
    return {"path": str(path), "ids": len(ids), "usable": usable, "seed": seed, "by_stratum": {f"{a}/{b}-staff": [take[(a, b)], len(strata[(a, b)])] for a, b in sorted(strata)}}


if __name__ == "__main__":
    main()
