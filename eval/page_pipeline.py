"""Page pipeline: page image -> system crops, and per-system model text -> one page-level score text (kern / LMX / ABC).
Written 2026-11-09 (docs/reviews/page_pipeline_20261109.md). CPU only, no model. Classical detector = eval/system_cut.py.

Detector:  detect(gray) -> {"scale", "angle", "image" (deskewed, width 1024), "systems": [{"top","bottom","x0","x1","n_staves","spacing",
           "bars","crop": (y0, y1)}...]}  in the frame of the returned image. crop_images(det) -> one full-width crop per system.
Check:     check_layout(det) / check_stitch(det, texts, fmt) -> list of reasons; empty list = accepted. A page with reasons is REJECTED
           (scored as no output by the caller), never repaired.
Stitcher:  stitch(texts, fmt) fmt in {"kern", "lmx", "abc"}; texts = one string per system, top to bottom. For "lmx" a system is the
           per-part LMX strings joined by PART_SEP (one part per instrument; LMX is one part only).

Merge rule (all formats): systems are concatenated in the order given, part by part (kern: spine columns; LMX: part index; ABC: voice id).
  The header a later system repeats (clef, key, time; ABC K: M: L:) is dropped when equal to the state carried from the earlier systems and
  kept when it changed (a key or clef change). The part/spine/voice set must be identical in every system, otherwise stitch raises Mismatch.
  kern: exclusive-interpretation line, terminator `*-`, comment lines and barline numbers are removed; the opening barline of a later system
  and the final barline `==` of an earlier one become one plain `=`. LMX: only the head of the first measure of a later system is touched.
  ABC: bodies are appended per voice, one line per system.
"""
import math
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np

from eval import system_cut

AUDIVERIS = Path(__file__).resolve().parent.parent / "data/tools/audiveris-5.9.0/root/opt/audiveris/bin/Audiveris"

WIDTH = 1024
PART_SEP = "\n<part>\n"
PITCH_RATIO_MAX = 1.8   # distance between two consecutive systems this many times the smallest one on the page: a system is missing between them


class Mismatch(ValueError):
    pass


# ---------------------------------------------------------------------------------------------------------------- detector

def detect(gray: np.ndarray) -> dict:
    """Rescale to width 1024, deskew, find systems. Boxes are in the frame of det["image"] (map back with scale and angle)."""
    scale = WIDTH / gray.shape[1]
    g = cv2.resize(gray, (WIDTH, max(1, round(gray.shape[0] * scale))), interpolation=cv2.INTER_AREA)
    g, angle = system_cut.deskew(g)
    sy = system_cut.systems(g, deskewed=True, **system_cut.CONFIGS[0])
    h = g.shape[0]
    for k, s in enumerate(sy):
        sp = s["spacing"]
        y0 = (sy[k - 1]["bottom"] + s["top"]) / 2 if k else s["top"] - 6 * sp
        y1 = (s["bottom"] + sy[k + 1]["top"]) / 2 if k + 1 < len(sy) else s["bottom"] + 6 * sp
        s["crop"] = (int(max(0, y0)), int(min(h, y1)))
    return {"scale": scale, "angle": angle, "image": g, "systems": sy}


def detect_audiveris(image_path, cache: Path) -> dict:
    """Same result as detect(): systems and staves from Audiveris 5.9.0 (AGPL, external program, no weights) run to its GRID step only
    (about 5 s per page on CPU), barlines counted by the classical detector inside each Audiveris system. The page is rescaled to width 1024
    and deskewed exactly as in detect(), then upscaled to about 300 dpi (at most 20 Mpx, as eval/run_audiveris.py) for Audiveris.
    `cache` = path of the .omr kept on disk (idempotent: reused when present)."""
    from PIL import Image
    g0 = cv2.imread(str(image_path), 0)
    scale = WIDTH / g0.shape[1]
    g = cv2.resize(g0, (WIDTH, max(1, round(g0.shape[0] * scale))), interpolation=cv2.INTER_AREA)
    g, angle = system_cut.deskew(g)
    h, w = g.shape
    up = min(300 / 72, math.sqrt(20e6 / (w * h)))
    omr = Path(cache)
    if not omr.exists():
        with tempfile.TemporaryDirectory() as tmp:
            Image.fromarray(g).convert("RGB").resize((math.floor(w * up), math.floor(h * up)), Image.LANCZOS).save(Path(tmp) / "page.png", dpi=(round(72 * up),) * 2)
            env = {**os.environ, "JAVA_TOOL_OPTIONS": "-Djava.awt.headless=true -Xmx6g"}
            r = subprocess.run([str(AUDIVERIS), "-batch", "-step", "GRID", "-save", "-output", tmp, "--", str(Path(tmp) / "page.png")],
                               capture_output=True, text=True, timeout=900, env=env)
            found = list(Path(tmp).glob("*.omr"))
            if r.returncode != 0 or not found:
                raise RuntimeError("audiveris GRID failed: " + (r.stdout + r.stderr)[-200:])
            omr.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(found[0], omr)
    root = ET.fromstring(zipfile.ZipFile(omr).read("sheet#1/sheet#1.xml"))
    f = 1 / up                           # Audiveris pixel -> 1024-wide deskewed frame
    if root.find("scale/interline") is None:          # Audiveris found no staff scale: no systems (check_layout rejects the page)
        return {"scale": scale, "angle": angle, "image": g, "systems": []}
    sp = float(root.find("scale/interline").get("main")) * f
    b = system_cut._binary(g)
    sy = []
    for sysel in root.iter("system"):
        staves = []
        for st in sysel.findall(".//staff"):
            lines = st.find("lines").findall("line")
            top = min(float(pt.get("y")) for pt in lines[0].findall("point")) * f
            bot = max(float(pt.get("y")) for pt in lines[-1].findall("point")) * f
            staves.append((top, bot, sp, float(st.get("left")) * f, float(st.get("right")) * f))
        x0, x1 = int(min(s_[3] for s_ in staves)), int(max(s_[4] for s_ in staves))
        group = [(s_[0], s_[1], s_[2]) for s_ in staves]
        sy.append({"top": group[0][0], "bottom": group[-1][1], "x0": x0, "x1": x1, "n_staves": len(group), "spacing": sp,
                   "bars": system_cut._barlines(b, group, x0, x1, **system_cut.CONFIGS[0])})
    sy.sort(key=lambda s_: s_["top"])
    for k, s_ in enumerate(sy):
        y0 = (sy[k - 1]["bottom"] + s_["top"]) / 2 if k else s_["top"] - 6 * sp
        y1 = (s_["bottom"] + sy[k + 1]["top"]) / 2 if k + 1 < len(sy) else s_["bottom"] + 6 * sp
        s_["crop"] = (int(max(0, y0)), int(min(h, y1)))
    return {"scale": scale, "angle": angle, "image": g, "systems": sy}


def crop_images(det: dict) -> list[np.ndarray]:
    return [det["image"][y0:y1] for y0, y1 in (s["crop"] for s in det["systems"])]


def box_in_original(det: dict, k: int, shape: tuple) -> tuple:
    """(x0, y0, x1, y1) of the staff block of system k in the ORIGINAL image: undo the rotation about the image centre and the rescale."""
    s, (h, w) = det["systems"][k], det["image"].shape
    pts = np.array([[s["x0"], s["top"]], [s["x1"], s["top"]], [s["x0"], s["bottom"]], [s["x1"], s["bottom"]]], float)
    m = cv2.getRotationMatrix2D((w / 2, h / 2), det["angle"], 1)        # forward map used by deskew
    inv = cv2.invertAffineTransform(m)
    p = pts @ inv[:, :2].T + inv[:, 2]
    p = p / det["scale"]
    return (float(p[:, 0].min()), float(p[:, 1].min()), float(p[:, 0].max()), float(p[:, 1].max()))


def check_layout(det: dict) -> list[str]:
    sy, why = det["systems"], []
    if not sy:
        return ["no_systems"]
    if any(not s["bars"] for s in sy):
        why.append("system_without_barlines")
    if len({s["n_staves"] for s in sy}) > 1:
        why.append("staves_per_system_differ")
    tops = [s["top"] for s in sy]
    if any(b <= a for a, b in zip(tops, tops[1:])) or any(b["top"] < a["bottom"] for a, b in zip(sy, sy[1:])):
        why.append("systems_overlap_or_out_of_order")
    if len(sy) >= 3:
        pitch = [b - a for a, b in zip(tops, tops[1:])]
        if max(pitch) > PITCH_RATIO_MAX * min(pitch):
            why.append("gap_between_systems_too_large")
    return why


# ---------------------------------------------------------------------------------------------------------------- counting

def count_measures(text: str, fmt: str) -> int:
    """Measures of one system text (of its first part / voice for LMX and ABC)."""
    if fmt == "lmx":
        return text.split(PART_SEP)[0].split().count("measure")
    if fmt == "kern":
        n, data = 0, False
        for line in text.split("\n"):
            if line.startswith("="):
                n, data = n + data, False
            elif line and line[0] not in "*!":
                data = True
        return n + data
    voices = _abc_split(text)[1]
    body = voices[next(iter(voices))] if voices else []
    return sum(1 for seg in re.split(r"\|+[:\]]*|\[\|", "\n".join(body)) if re.search(r"[A-Ga-gzZxX]", re.sub(r"\"[^\"]*\"|![^!]*!|\[[A-Za-z]:[^\]]*\]", "", seg)))


def check_stitch(det: dict, texts: list[str], fmt: str) -> list[str]:
    """Reasons to reject a page: a text per detected system, each with the bar count the detector found (and, for kern, its staves)."""
    sy, why = det["systems"], check_layout(det)
    if len(texts) != len(sy):
        why.append(f"texts_{len(texts)}_systems_{len(sy)}")
        return why
    for k, (s, t) in enumerate(zip(sy, texts)):
        if count_measures(t, fmt) != len(s["bars"]):
            why.append(f"system_{k}_measures_{count_measures(t, fmt)}_bars_{len(s['bars'])}")
        if fmt == "kern" and _kern_header(t)[1] and len(_kern_header(t)[1]) != s["n_staves"]:
            why.append(f"system_{k}_spines_{len(_kern_header(t)[1])}_staves_{s['n_staves']}")
    try:
        stitch(texts, fmt)
    except Mismatch as e:
        why.append(f"mismatch: {e}")
    return why


# ---------------------------------------------------------------------------------------------------------------- stitchers

def stitch(texts: list[str], fmt: str) -> str:
    if not texts:
        raise Mismatch("no systems")
    return {"kern": stitch_kern, "lmx": stitch_lmx, "abc": stitch_abc}[fmt](texts)


def _kern_header(text: str):
    """(lines, kern spine columns of the exclusive-interpretation line or [])."""
    lines = [l for l in text.replace("\r", "").split("\n") if l.strip() and not l.startswith("!")]
    ex = next((l.split("\t") for l in lines if l.startswith("**")), [])
    return lines, ex


KIND = re.compile(r"^\*([A-Za-z]+)")


def _is_barline(line: str) -> bool:
    return line.startswith("=")


def stitch_kern(texts: list[str]) -> str:
    out, state, ncols = [], {}, None
    for k, text in enumerate(texts):
        lines, ex = _kern_header(text)
        if not ex or not all(c.startswith("**") for c in ex):
            raise Mismatch(f"system {k}: no exclusive interpretation line")
        if ncols is None:
            ncols = ex
        elif ex != ncols:
            raise Mismatch(f"system {k}: spines {ex} != {ncols}")
        body = [l for l in lines if not l.startswith("**") and not l.startswith("*-")]
        first = k == 0
        last = k == len(texts) - 1
        i = 0
        kept = [] if not first else [lines[[j for j, l in enumerate(lines) if l.startswith("**")][0]]]
        while i < len(body) and not _is_barline(body[i]) and body[i].startswith("*"):   # header interpretations
            cells = body[i].split("\t")
            if any(c in ("*^", "*v") for c in cells):     # spine structure starts: the rest is body
                break
            if len(cells) != len(ncols):
                raise Mismatch(f"system {k}: interpretation line with {len(cells)} cells, {len(ncols)} spines")
            new = []
            for c, cell in enumerate(cells):
                m = KIND.match(cell)
                if m and state.get((c, m.group(1))) == cell and not first:
                    cell = "*"
                elif m:
                    state[(c, m.group(1))] = cell
                new.append(cell)
            if first or any(c != "*" for c in new):
                kept.append("\t".join(new))
            i += 1
        rest = body[i:]
        if not first and rest and _is_barline(rest[0]):     # opening barline of a later system duplicates the previous closing one
            rest = rest[1:]
        for l in rest:
            kept.append("\t".join(re.sub(r"^(=+)\d+", r"\1", c) for c in l.split("\t")) if _is_barline(l) else l)
        if not last and kept and _is_barline(kept[-1]):
            kept[-1] = "\t".join(re.sub(r"^==+$", "=", c) for c in kept[-1].split("\t"))
        out += kept
    out.append("\t".join("*-" for _ in ncols))
    return "\n".join(out) + "\n"


LMX_HEAD = ("key:", "time", "beats:", "beat-type:", "clef:", "staff:")


def _lmx_head(tokens: list[str]):
    """(attributes, rest): attributes = [("key", (tok,)), ("time", (t1,t2,t3)), ("clef staff:1", (clef, staff))] in order."""
    items, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("key:"):
            items.append(("key", (t,)))
            i += 1
        elif t == "time" and i + 2 < len(tokens) and tokens[i + 1].startswith("beats:"):
            items.append(("time", tuple(tokens[i:i + 3])))
            i += 3
        elif t.startswith("clef:"):          # one-staff parts have no staff token after the clef
            has_staff = i + 1 < len(tokens) and tokens[i + 1].startswith("staff:")
            items.append(("clef " + (tokens[i + 1] if has_staff else ""), tuple(tokens[i:i + 1 + has_staff])))
            i += 1 + has_staff
        else:
            break
    return items, tokens[i:]


def _stitch_lmx_part(parts: list[str]) -> str:
    state, out = {}, []
    for k, text in enumerate(parts):
        toks = text.split()
        if not toks or toks[0] != "measure":
            raise Mismatch(f"system {k}: LMX does not start with 'measure'")
        idx = [i for i, t in enumerate(toks) if t == "measure"] + [len(toks)]
        for j, (a, b) in enumerate(zip(idx, idx[1:])):
            head, rest = _lmx_head(toks[a + 1:b])
            kept = []
            for name, tk in head:
                if not (k > 0 and j == 0 and state.get(name) == tk):
                    kept += list(tk)
                state[name] = tk
            out += ["measure"] + kept + rest
    return " ".join(out)


def stitch_lmx(texts: list[str]) -> str:
    per_system = [t.split(PART_SEP) for t in texts]
    if len({len(p) for p in per_system}) != 1:
        raise Mismatch(f"parts per system {[len(p) for p in per_system]}")
    return PART_SEP.join(_stitch_lmx_part([p[i] for p in per_system]) for i in range(len(per_system[0])))


ABC_FIELD = re.compile(r"^([A-Za-z]):\s*(.*)$")
ABC_VOICE = re.compile(r"^\[?V:\s*(\S+?)[\s\]]")


def _abc_split(text: str):
    """(header fields {letter: value} for X T M L K Q, {voice: [body lines]}, [V: definition lines])."""
    fields, voices, vdefs, cur = {}, {}, [], None
    in_body = False
    for line in text.replace("\r", "").split("\n"):
        line = line.rstrip()
        if not line or line.startswith("%"):
            continue
        m = ABC_FIELD.match(line)
        if m and m.group(1) == "V":
            vid = m.group(2).split()[0]
            if not in_body or len(m.group(2).split()) > 1 and not re.search(r"[|A-Ga-g]", m.group(2).split(None, 1)[1]):
                vdefs.append(line)
            cur = vid
            voices.setdefault(cur, [])
            continue
        if m and not in_body:
            fields[m.group(1)] = m.group(2)
            if m.group(1) == "K":
                in_body = True
            continue
        mv = ABC_VOICE.match(line + " ")
        if mv:
            cur = mv.group(1)
            line = line[line.index("]") + 1:].strip() if line.startswith("[") else line
        if cur is None:
            cur = "1"
        voices.setdefault(cur, []).append(line)
    return fields, voices, vdefs


def stitch_abc(texts: list[str]) -> str:
    parsed = [_abc_split(t) for t in texts]
    first_fields, first_voices, first_vdefs = parsed[0]
    ids = list(first_voices)
    state = dict(first_fields)
    body = {v: [] for v in ids}
    for k, (fields, voices, _) in enumerate(parsed):
        if list(voices) != ids:
            raise Mismatch(f"system {k}: voices {list(voices)} != {ids}")
        inline = "".join(f"[{f}:{fields[f]}]" for f in "MLK" if k > 0 and f in fields and fields[f] != state.get(f))
        state.update({f: fields[f] for f in "MLK" if f in fields})
        for v in ids:
            lines = voices[v][:]
            if inline and lines:
                lines[0] = inline + lines[0]
            body[v] += [" ".join(lines)]
    head = [f"{f}:{first_fields[f]}" for f in "XTMLQK" if f in first_fields and f != "K"] + first_vdefs + [f"K:{first_fields.get('K', 'C')}"]
    out = head + ([l for v in ids for l in [f"V:{v}"] + body[v]] if len(ids) > 1 else body[ids[0]])
    return "\n".join(out) + "\n"
