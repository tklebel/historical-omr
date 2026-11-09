"""Floor of the page pipeline (docs/reviews/page_pipeline_20261109.md): what an ORACLE model scores through split -> stitch -> convert
-> frozen scorer, using ground truth only (never a model output), and the loss of the detector's layout.

Per page and format (kern, lmx):
  whole   GT page -> text -> convert -> score                        (conversion floor, no split: not the stitcher's cost)
  oracle  GT page cut into systems by the annotated layout -> per-system text -> stitch -> convert -> score
  detected  `oracle` text, but only for pages whose DETECTED layout passes check_layout and has the annotated number of systems
            (loose) or also the annotated measure count in every system (strict); every other page is scored as no output (NED 1),
            as the harness scores a missing prediction. Collabscore also: exact = every annotated system box is matched 1:1 (vertical IoU >= 0.5).
Annotated layout: lieder, quartets = <print new-system|new-page> in the MusicXML; collabscore = per-measure image zones of the dataset's IIIF
annotation (systems are runs of zones that do not overlap vertically); polish-scores has none, so its cuts are ARBITRARY (about 4 measures per
piece, at barlines where the spine count is back to the base count) and only the stitcher is tested there.

Scoring calls the pinned musicdiff exactly as eval/harness.py::_score does (same command, same parsing, same pooled NED) but WITHOUT the
look ledger and without writing data/eval/results: these are ground-truth-only pages, no model. Output: data/runs/page_floor/<set>/...

usage: systemd-run --user --scope -p MemoryMax=32G .venv/bin/python eval/page_floor.py <set> <kern|lmx> [--limit N]
       .venv/bin/python eval/page_floor.py report <set> <kern|lmx> <classical|audiveris>   (re-detects, prints detector recall/precision and the floors with the detected layout)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval import harness, page_pipeline as pp  # noqa: E402
from eval.ingest_openscore_dev2 import slice_musicxml  # noqa: E402
from train.kern_target import merge_parts, strip_transpose_tremolo  # noqa: E402  (before eval.convert_kern puts transcoda's train.py first on sys.path)

OUT = harness.DATA / "runs" / "page_floor"
LMX_PY = str(ROOT / "data/tools/lmxenv/bin/python")
MUSICXML2HUM = ROOT / "data/raw/git/humlib/bin/musicxml2hum"
HUM2XML = ROOT / "data/raw/git/humextra/bin/hum2xml"
COLLAB = ROOT / "data/raw/github.com/collabscore__dataset@e87e6f4ec571"
WORKERS = 6


# ---------------------------------------------------------------------------------------------------- annotated layout

def layout_tags(path) -> list[int]:
    """Measures per system from <print new-system/new-page> on the first part."""
    counts = []
    for i, m in enumerate(ET.parse(path).getroot().find("part").findall("measure")):
        pr = m.find("print")
        if i == 0 or (pr is not None and "yes" in (pr.get("new-system"), pr.get("new-page"))):
            counts.append(0)
        counts[-1] += 1
    return counts


def layout_collab(row) -> tuple[list[int], list[tuple]]:
    """(measures per system, [(y0, y1) of each system]) from the IIIF measure zones of this page."""
    from eval import ingest_collabscore as ic
    ref, pg = row["source_filename"].split("/")
    page = int(pg[1:])
    ids = ic.mei_measure_ids(COLLAB / "ground_truth" / f"{ref}.mei")
    zones = []
    for a in json.loads((COLLAB / "iiif" / f"{ref}_annot.json").read_text()):
        m = re.search(r"/f(\d+)/(\d+),(\d+),(\d+),(\d+)/", a["body"]["resource"]["source"])
        if a["annotation_concept"] == "measure" and int(m.group(1)) == page:
            x, y, w, h = map(int, m.groups()[1:])
            zones += [(ids.index(mid), x, y, y + h) for mid in a["target"]["resource"]["selector"]["value"]]
    zones.sort()
    groups = [[zones[0]]]
    for z in zones[1:]:
        p = groups[-1][-1]
        overlap = min(p[3], z[3]) - max(p[2], z[2])
        if overlap < 0.5 * min(p[3] - p[2], z[3] - z[2]):
            groups.append([])
        groups[-1].append(z)
    first, last = zones[0][0], zones[-1][0]
    starts = [g[0][0] for g in groups] + [last + 1]
    return [b - a for a, b in zip(starts, starts[1:])], [(min(z[2] for z in g), max(z[3] for z in g)) for g in groups]


# ---------------------------------------------------------------------------------------------------- GT -> text

def kern_only(hum: str) -> str:
    """Keep the **kern spines of a Humdrum file (spine splits and merges tracked), drop `!` comments, global lines and numbers on barlines."""
    types, out = [], []
    m = re.search(r"^\*\*", hum, re.M)
    hum = hum[m.start():] if m else hum     # musicxml2hum prints notes about voices before the file on stdout
    for line in hum.split("\n"):
        if not line.strip() or line.startswith("!"):
            continue
        cells = line.split("\t")
        if line.startswith("**"):
            types = [c for c in cells]
            keep = [i for i, t in enumerate(types) if t == "**kern"]
            out.append("\t".join(cells[i] for i in keep))
            continue
        assert len(cells) == len(types), f"{len(cells)} cells, {len(types)} spines: {line[:60]}"
        keep = [i for i, t in enumerate(types) if t == "**kern"]
        if line.startswith("*"):
            new, i = [], 0
            while i < len(cells):
                if cells[i] == "*^":
                    new += [types[i]] * 2
                elif cells[i] == "*v":
                    new.append(types[i])
                    while i + 1 < len(cells) and cells[i + 1] == "*v":
                        i += 1
                else:
                    new.append(types[i])
                i += 1
            if cells[0] == "*-":
                out.append("\t".join(cells[i] for i in keep))
                continue
            out.append("\t".join(cells[i] for i in keep))
            types = new
        else:
            out.append("\t".join(cells[i] for i in keep))
    return "\n".join(out) + "\n"


def kern_of_musicxml(path) -> str:
    data = strip_transpose_tremolo(Path(path).read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "s.musicxml"
        src.write_bytes(data)
        r = subprocess.run([str(MUSICXML2HUM), str(src)], capture_output=True, text=True, timeout=300)
    if r.returncode == 0 and r.stdout.strip():
        return kern_only(r.stdout)
    import converter21, music21     # musicxml2hum segfaults on music21-written MusicXML (all 172 collabscore pages): converter21's writer instead
    converter21.register()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "s.musicxml"
        src.write_bytes(data)
        out = music21.converter.parse(str(src)).write("humdrum", fp=str(Path(tmp) / "s.krn"))
        return kern_only(Path(out).read_text())


def lmx_of_musicxml(paths: list[str]) -> list[str]:
    """One LMX text per file (parts joined with PART_SEP)."""
    r = subprocess.run([LMX_PY, str(ROOT / "eval/lmx_parts_worker.py"), "linearize", *map(str, paths)], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("linearize failed: " + r.stderr[-200:])
    return [pp.PART_SEP.join(parts) for parts in json.loads(r.stdout)]


def _split_lines(parents: list[int], base: int) -> list[str]:
    """`*^` lines that turn base spines into the columns `parents` (parent index per column)."""
    cur, lines = list(range(base)), []
    while cur != parents:
        if len(lines) > 2 * len(parents) or sorted(set(parents)) != list(range(base)):
            raise ValueError(f"cannot rebuild spines {parents}")
        line, i, done = [], 0, False
        for c in list(cur):
            if not done and cur.count(c) < parents.count(c):
                line.append("*^")
                cur.insert(i + 1, c)
                done = True
                i += 1
            else:
                line.append("*")
            i += 1
        lines.append("\t".join(line))
    return lines


def _merge_lines(parents: list[int]) -> list[str]:
    """`*v` lines that join the columns `parents` back into one spine per parent: one group of adjacent columns per line
    (adjacent `*v` cells all join into a single spine)."""
    parents, lines = list(parents), []
    while any(parents[i] == parents[i + 1] for i in range(len(parents) - 1)):
        i = next(i for i in range(len(parents) - 1) if parents[i] == parents[i + 1])
        j = i
        while j + 1 < len(parents) and parents[j + 1] == parents[i]:
            j += 1
        lines.append("\t".join("*v" if i <= c <= j else "*" for c in range(len(parents))))
        parents[i:j + 1] = [parents[i]]
    return lines


def split_kern_text(text: str, counts: list[int] | None = None, per: int = 4) -> list[str]:
    """Cut a kern text into pieces after `counts[i]` measures (or about every `per` measures when counts is None: ARBITRARY cuts, polish).
    The pieces are substrings of the page text, so the floor measures the cut and the stitch, not a second conversion of the music.
    A cut inside split spines (musicxml2hum leaves them split across barlines) ends the piece with the barline, a `*v` line that merges
    them back, and `*-`; the next piece opens with the `*^` lines that split them again. Each piece gets the exclusive line and the
    interpretation state carried from before the cut."""
    lines = [l for l in text.split("\n") if l.strip() and not l.startswith("!")]
    ex, base = lines[0], lines[0].count("\t") + 1
    end = "\t".join(["*-"] * base)
    body = [l for l in lines[1:] if not l.startswith("*-")]
    pieces, cur, state, nm, data, want, parents = [], [], {}, 0, False, (counts[0] if counts else per), list(range(base))
    for k, l in enumerate(body):
        cur.append(l)
        cells = l.split("\t")
        if l.startswith("*"):
            if len(cells) == base:
                for c, cell in enumerate(cells):
                    m = pp.KIND.match(cell)
                    if m:
                        state[(c, m.group(1))] = cell
            new, i = [], 0
            while i < len(cells):
                if cells[i] == "*^":
                    new += [parents[i]] * 2
                elif cells[i] == "*v":
                    new.append(parents[i])
                    while i + 1 < len(cells) and cells[i + 1] == "*v":
                        i += 1
                else:
                    new.append(parents[i])
                i += 1
            parents = new
        elif l.startswith("="):
            nm, data = nm + data, False
            if nm >= want and (counts or parents == list(range(base))) and any(not x.startswith(("=", "*")) for x in body[k + 1:]):
                merge = _merge_lines(parents)
                pieces.append(ex + "\n" + "\n".join(cur + merge) + "\n" + end + "\n")
                head = ["\t".join(state.get((c, kd), "*") for c in range(base)) for kd in sorted({kd for _, kd in state})]
                cur, nm = head + _split_lines(parents, base), 0
                want = counts[len(pieces)] if counts else per
        else:
            data = True
    pieces.append(ex + "\n" + "\n".join(cur) + "\n" + end + "\n")
    if counts and len(pieces) != len(counts):
        raise ValueError(f"kern text has {len(pieces)} systems, the layout {len(counts)}")
    return pieces


# ---------------------------------------------------------------------------------------------------- text -> scoreable file

def kern_to_file(text: str, out: Path, gt_is_piano: bool) -> str:
    from eval.convert_kern import convert
    if out.suffix == ".krn":
        sys.path.insert(0, str(harness.DATA / "raw" / "git" / "transcoda"))
        from src.benchmark.conversion import ensure_humdrum_document
        out.write_text(ensure_humdrum_document(text))
        return "kern"
    how = convert(text, str(HUM2XML), out)
    if how == "hum2xml" and gt_is_piano and len(ET.parse(out).getroot().findall("part")) == 2:
        out.write_text(merge_parts(out.read_text()))
    return how


def lmx_to_file(text: str, out: Path) -> str:
    r = subprocess.run([LMX_PY, str(ROOT / "eval/lmx_parts_worker.py"), "delinearize", str(out)], input=json.dumps(text.split(pp.PART_SEP)),
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not out.exists():
        out.unlink(missing_ok=True)
        return "delinearize failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:120]
    return "ok"


# ---------------------------------------------------------------------------------------------------- one page

def gt_shape(path):
    parts = ET.parse(path).getroot().findall("part")
    st = sum(int(p.findtext(".//attributes/staves") or 1) for p in parts)
    return len(parts), st


def one_page(job):
    ev, fmt, row = job
    pid, gt = row["page_id"], Path(row["gt"])
    d = OUT / ev / fmt
    suffix = ".krn" if gt.suffix == ".krn" else ".musicxml"
    res = {"page": pid, "files": {}, "how": {}}
    try:
        gray = cv2.imread(row["image"], 0)
        try:      # detector output is only stored here for reference; `report` redoes it, and a detector crash must not stop the floor
            det = pp.detect(gray)
            res["det_bars"] = [len(s["bars"]) for s in det["systems"]]
            res["det_layout"] = pp.check_layout(det)
        except Exception as e:
            res["det_error"] = f"{type(e).__name__}: {str(e)[:100]}"
        if ev == "polish-scores":
            text = gt.read_text()
            whole_text = kern_only(text)
            pieces = split_kern_text(whole_text)
            res["gt_layout"] = [pp.count_measures(p, "kern") for p in pieces]
            texts = pieces
        else:
            if ev == "collabscore":
                res["gt_layout"], res["gt_y"] = layout_collab(row)
            else:
                res["gt_layout"] = layout_tags(gt)
            n_meas = len(ET.parse(gt).getroot().find("part").findall("measure"))
            res["gt_measures"] = n_meas
            if sum(res["gt_layout"]) != n_meas:
                res["layout_total_differs"] = [sum(res["gt_layout"]), n_meas]
            if fmt == "kern":
                whole_text = kern_of_musicxml(gt)
                texts = split_kern_text(whole_text, res["gt_layout"])
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    paths, a = [str(gt)], 0
                    for k, n in enumerate(res["gt_layout"]):
                        p = Path(tmp) / f"s{k}.musicxml"
                        slice_musicxml(gt, a, a + n, p)
                        paths.append(str(p))
                        a += n
                    texts_all = lmx_of_musicxml(paths)
                whole_text, texts = texts_all[0], texts_all[1:]
        piano = ev != "polish-scores" and gt_shape(gt) == (1, 2)
        for name, text in (("whole", whole_text), ("oracle", pp.stitch(texts, fmt))):
            out = d / name / f"{pid}{suffix}"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.unlink(missing_ok=True)
            res["how"][name] = kern_to_file(text, out, piano) if fmt == "kern" else lmx_to_file(text, out)
            res["files"][name] = str(out) if out.exists() else None
    except Exception as e:   # a page the pipeline cannot process is reported, not hidden; it scores as no output
        res["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    return res


# ---------------------------------------------------------------------------------------------------- scoring (no ledger)

def musicdiff_scores(pairs: list[tuple[Path, Path | None]], chunk=8) -> list[dict | None]:
    """[(gt, pred or None)] -> per-page {"ed","gt_numsyms","numsyms"} with the harness's command and parser; None = scorer dropped the page."""
    assert harness.SCORER_COMMIT == harness._installed_scorer_commit()
    results = [None] * len(pairs)
    for lo in range(0, len(pairs), chunk):
        with tempfile.TemporaryDirectory(dir=harness.DATA / "eval") as work:
            work = Path(work)
            for sub in ("gt", "pred", "out"):
                (work / sub).mkdir()
            for i, (gt, pred) in enumerate(pairs[lo:lo + chunk]):
                shutil.copy(gt, work / "gt" / f"{i}{gt.suffix}")
                if pred is not None and pred.exists() and pred.stat().st_size:
                    shutil.copy(pred, work / "pred" / f"{i}{gt.suffix}")
                else:
                    (work / "pred" / f"{i}{gt.suffix}").write_text(harness.PLACEHOLDER)
            try:
                p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                                    "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, capture_output=True, text=True, timeout=1800)
            except subprocess.TimeoutExpired:
                continue
            if p.returncode == 0:
                for i, v in harness._parse_csv(work / "out" / "output.csv").items():
                    results[lo + i] = v
    return results


def pooled(vals: list[dict | None], gt_syms: list[int]) -> tuple[float, int]:
    """Pooled NED; a page the scorer dropped or crashed on counts as NED 1 (ed = numsyms = gt symbols), like a placeholder."""
    ed = sum(v["ed"] if v else g for v, g in zip(vals, gt_syms))
    n = sum(v["numsyms"] if v else g for v, g in zip(vals, gt_syms))
    return ed / n, sum(v is None for v in vals)


def main():
    if sys.argv[1] == "report":
        return report(sys.argv[2], sys.argv[3], sys.argv[4])
    ev, fmt = sys.argv[1], sys.argv[2]
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    rows = [json.loads(l) for l in (harness.DATA / "eval" / ev / "manifest.jsonl").read_text().splitlines()][:limit]
    assert not (fmt == "lmx" and ev == "polish-scores"), "polish is kern only"
    with Pool(WORKERS) as p:
        pages = p.map(one_page, [(ev, fmt, r) for r in rows], chunksize=1)
    base = OUT / ev / fmt
    base.mkdir(parents=True, exist_ok=True)
    (base / "pages.json").write_text(json.dumps(pages))
    gts = [Path(r["gt"]) for r in rows]
    gsyms = []
    scored = {}
    for name in ("whole", "oracle"):
        vals = musicdiff_scores([(g, Path(pg["files"][name]) if pg.get("files", {}).get(name) else None) for g, pg in zip(gts, pages)])
        scored[name] = vals
        ok = [v for v in vals if v]
        if not gsyms:
            gsyms = [(v["gt_numsyms"] if v else 0) for v in vals]
    gsyms = [next((scored[n][i]["gt_numsyms"] for n in scored if scored[n][i]), 0) for i in range(len(rows))]
    (base / "scores.json").write_text(json.dumps({"scored": scored, "gt_syms": gsyms}))
    for name in scored:
        ned, drop = pooled(scored[name], gsyms)
        print(f"{ev} {fmt} {name}: pooled OMR-NED {ned:.4f} over {len(rows)} pages, {drop} pages dropped or crashed (counted as NED 1)")


# ---------------------------------------------------------------------------------------------------- report

def _iou1d(a, b):
    inter = min(a[1], b[1]) - max(a[0], b[0])
    return max(0.0, inter) / (max(a[1], b[1]) - min(a[0], b[0]))


def _detect_one(job):
    method, ev, row = job
    gray_shape = cv2.imread(row["image"], 0).shape
    try:
        det = pp.detect(cv2.imread(row["image"], 0)) if method == "classical" else \
            pp.detect_audiveris(row["image"], OUT / "omr2" / ev / f"{row['page_id']}.omr")
    except Exception as e:      # a detector crash is a rejected page
        return {"bars": [], "layout": [f"detector_crash {type(e).__name__}"], "y": []}
    return {"bars": [len(s["bars"]) for s in det["systems"]], "layout": pp.check_layout(det),
            "y": [(b[1], b[3]) for b in (pp.box_in_original(det, k, gray_shape) for k in range(len(det["systems"])))]}


def _cum(counts):
    out, a = set(), 0
    for n in counts:
        out.add((a, a + n))
        a += n
    return out


def report(ev, fmt, method):
    rows = [json.loads(l) for l in (harness.DATA / "eval" / ev / "manifest.jsonl").read_text().splitlines()]
    base = OUT / ev / fmt
    pages = json.loads((base / "pages.json").read_text())
    sc = json.loads((base / "scores.json").read_text())
    gt_syms = sc["gt_syms"]
    with Pool(WORKERS if method == "classical" else 4) as p:
        det = p.map(_detect_one, [(method, ev, r) for r in rows], chunksize=2)
    none = musicdiff_scores([(Path(r["gt"]), None) for r in rows])
    n = len(rows)
    errors = [pg["page"] for pg in pages if "error" in pg]
    print(f"== {ev} {fmt} detector={method}: {n} pages; pipeline errors {len(errors)} {errors[:5]}")
    rej = [d["layout"] != [] for d in det]
    print(f"detector layout check rejects {sum(rej)} of {n} pages")
    if ev != "polish-scores":
        tp_i = n_gt = n_det = 0
        eq_k = exact = ok_loose = ok_strict = ok_geo = 0
        tp_g = 0
        accept = {"loose": [], "strict": [], "geo": []}
        for pg, d in zip(pages, det):
            G, D = pg["gt_layout"], d["bars"]
            tp_i += len(_cum(G) & _cum(D))
            n_gt, n_det = n_gt + len(G), n_det + len(D)
            layout_ok = d["layout"] == []
            accept["loose"].append(layout_ok and len(D) == len(G))
            accept["strict"].append(layout_ok and D == G)
            eq_k += len(D) == len(G)
            exact += D == G
            if ev == "collabscore":
                used, m = set(), 0
                for gy in pg["gt_y"]:
                    best = max(((_iou1d(gy, dy), j) for j, dy in enumerate(d["y"]) if j not in used), default=(0, None))
                    if best[0] >= 0.5:
                        used.add(best[1]); m += 1
                tp_g += m
                accept["geo"].append(layout_ok and m == len(pg["gt_y"]) == len(d["y"]))
        print(f"system count equal on {eq_k} of {n} pages; bar counts per system identical on {exact}")
        print(f"strict system match (same measure interval): recall {tp_i}/{n_gt} = {tp_i / n_gt:.3f}, precision {tp_i}/{n_det} = {tp_i / n_det:.3f}")
        if ev == "collabscore":
            print(f"box match (vertical IoU >= 0.5): recall {tp_g}/{n_gt} = {tp_g / n_gt:.3f}, precision {tp_g}/{n_det} = {tp_g / n_det:.3f}")
        # false rejects of the layout check on pages whose detection is right
        right = [d["layout"] for pg, d in zip(pages, det) if pg["gt_layout"] == d["bars"]]
        print(f"layout check rejects {sum(bool(x) for x in right)} of the {len(right)} pages whose bar counts equal the annotation")
        for name, acc in accept.items():
            if not acc:
                continue
            vals = [sc["scored"]["oracle"][i] if acc[i] else none[i] for i in range(n)]
            ned, drop = pooled(vals, gt_syms)
            print(f"detected layout ({name}): {sum(acc)} of {n} pages accepted, pooled OMR-NED {ned:.4f}")
    for name in ("whole", "oracle"):
        ned, drop = pooled(sc["scored"][name], gt_syms)
        print(f"{name}: pooled OMR-NED {ned:.4f} ({drop} pages without a score)")
    ok = [i for i, pg in enumerate(pages) if pg.get("files", {}).get("whole") and pg["files"].get("oracle")]
    w, o = (pooled([sc["scored"][k][i] for i in ok], [gt_syms[i] for i in ok])[0] for k in ("whole", "oracle"))
    print(f"on the {len(ok)} of {n} pages where whole-page and stitched conversion both produced a file: whole {w:.4f}, oracle {o:.4f}, "
          f"stitching cost {o - w:+.4f}")
    ned, _ = pooled(none, gt_syms)
    print(f"no output at all: pooled OMR-NED {ned:.4f}")


if __name__ == "__main__":
    main()
