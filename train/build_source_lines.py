"""Training lines from one CONVERTED source (D-2026-11-07-e): rows {"id","image","ekern","score"} like build_pdmx_lines.py,
one Verovio-rendered system per row, 2..6 whole measures per chunk, same header / ekern / vocab / max-token rules (chunking,
rendering, tokens and eval_keys() are imported from build_pdmx_lines).

Input: data/converted/<src>/xml/*.musicxml|.mxl for selection and the work key; the ekern text is the existing conversion
data/converted/<src>/kern_mp/<file stem>.ekern (ops/convert_multipart.py: musicxml2hum with the crash shim and voice repair; a plain
musicxml2hum call segfaults on ABC-made files). A file without kern_mp output counts as no_kern_mp. Scores with 2 spines go through
the PDMX rules unchanged (chunks() of the PDMX builder is checked equal to the one here); scores with 1 spine (single staff, most of the
converted sources) use the same rules with one column, rendered as one staff; other spine counts are dropped (--spines, default 1,2). The source must have funnel stage in_dataset (last row of its id in
data/sweep/funnel_stage.tsv), else the build refuses. Files dropped before rendering, each counted in build_report.json
under its first reason:
  leak_excluded        keys of "excluded" in leak_check.json (rule run + docs/MANUAL_LEAK_EXCLUSIONS.tsv, which
                       ops/apply_manual_leak_exclusions.py writes into that same dict; the TSV is read here too, so a missed apply still excludes)
  leak_work_key        keys of "work_key_matches" in leak_check.json
  eval_work_key        composer + titles of the MusicXML header meet an eval work (eval_keys(), as in the PDMX builder)
  duplicate_content    same sha256 as an earlier kept file
EXCLUDED_kern.txt in the source dir = the kern round trip of the whole source fails: the build refuses (rows are ekern).
EXCLUDED_lmx.txt only means the LMX format is unusable; the source stays usable for ekern and the report says so.

Output data/datasets/src-<src>/: images/, journal.jsonl (one line per finished score; the resume point), train.jsonl, build_report.json.

usage: python train/build_source_lines.py --source <id> [--max-scores N] [--max-lines N] [--workers N]
"""
import argparse
import collections
import csv
import hashlib
import json
import multiprocessing
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))
import build_pdmx_lines as pdmx  # noqa: E402
from build_pdmx_lines import (FONTS, MAX_CHUNKS_PER_SCORE, MAX_ASPECT, MAX_MEASURES, MAX_TOKENS, MIN_MEASURES,  # noqa: E402
                              MIN_NOTES, VOCAB, eval_keys, tokens)
from firewall.keys import work_keys  # noqa: E402
from kern_target import musicxml_to_ekern_or_reason, write_atomic  # noqa: E402

CONVERTED = ROOT / "data/converted"
FUNNEL = ROOT / "data/sweep/funnel_stage.tsv"
MANUAL = ROOT / "docs/MANUAL_LEAK_EXCLUSIONS.tsv"
OUT_ROOT = ROOT / "data/datasets"


# ---- selection -----------------------------------------------------------------------------------------------------

def funnel_stage(source: str) -> str | None:
    stage = None
    for line in open(FUNNEL):
        row = line.rstrip("\n").split("\t")
        if row[0] == source:
            stage = row[1]
    return stage


def header_meta(path: Path) -> tuple[str, set]:
    """(composer, titles) from the MusicXML header, reading only up to the first <part>."""
    raw = path.read_bytes()
    if path.suffix == ".mxl":
        with zipfile.ZipFile(path) as z:
            raw = z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith((".xml", ".musicxml"))))
    composer, creators, titles = "", [], set()
    with tempfile.TemporaryFile() as f:
        f.write(raw); f.seek(0)
        for _, el in ET.iterparse(f, events=("end",)):
            tag = el.tag.split("}")[-1]
            if tag == "creator":
                creators.append((el.get("type"), (el.text or "").strip()))
            elif tag in ("work-title", "movement-title") and el.text:
                titles.add(el.text.strip())
            elif tag in ("identification", "part-list"):
                break
    composer = next((t for ty, t in creators if ty == "composer"), creators[0][1] if creators else "")
    return composer, titles - {""}


def select_scores(source: str) -> tuple[list[dict], dict]:
    """Kept files sorted by name, and the report numbers (counts per exclusion reason, source refusals)."""
    stage = funnel_stage(source)
    if stage not in ("in_dataset", "cleared"):   # cleared = leak-checked, the stage name of accounting step 1
        sys.exit(f"refused: funnel stage of {source} is {stage!r}, not in_dataset or cleared")
    d = CONVERTED / source
    if (d / "EXCLUDED_kern.txt").exists():
        sys.exit(f"refused: {d / 'EXCLUDED_kern.txt'} exists (kern round trip of the whole source fails)")
    leak = json.loads((d / "leak_check.json").read_text())
    manual = {r["file"] for r in csv.DictReader(open(MANUAL), delimiter="\t") if r["source"] == source}
    by_reason = {"leak_excluded": set(leak["excluded"]) | manual, "leak_work_key": set(leak.get("work_key_matches", {}))}
    files = sorted(p for p in (d / "xml").iterdir() if p.suffix in (".musicxml", ".mxl"))
    ev, seen, picked = eval_keys(), set(), []
    counts = collections.Counter({r: 0 for r in ("leak_excluded", "leak_work_key", "eval_work_key", "duplicate_content")})
    counts["xml_files"] = len(files)
    info = {"source": source, "funnel_stage": stage, "lmx_excluded": (d / "EXCLUDED_lmx.txt").exists()}
    for p in files:
        if p.name in by_reason["leak_excluded"]:
            counts["leak_excluded"] += 1
            continue
        if p.name in by_reason["leak_work_key"]:
            counts["leak_work_key"] += 1
            continue
        composer, titles = header_meta(p)
        if set().union(*[work_keys({"composer": composer, "title": t}) for t in titles]) & ev:
            counts["eval_work_key"] += 1
            continue
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if digest in seen:
            counts["duplicate_content"] += 1
            continue
        seen.add(digest)
        picked.append({"file": p.name, "path": str(p), "source": source})
    counts["selected"] = len(picked)
    return picked, {**info, **counts}


# ---- chunking and rendering for 1 or 2 columns (n=2 is identical to build_pdmx_lines) ---------------------------------

def column_states(lines: list[str], n: int):
    cols, open_ties, out = [(None, None, None, None)] * n, 0, []
    for line in lines:
        cells = line.split("\t")
        if line.startswith("*") and not line.startswith("**"):
            new, i = [], 0
            while i < len(cells):
                if cells[i] == "*^":
                    new += [cols[i], cols[i]]
                elif cells[i] == "*v":
                    new.append(cols[i])
                    while i + 1 < len(cells) and cells[i + 1] == "*v":
                        i += 1
                else:
                    c, k, m, met = cols[i]
                    t = cells[i]
                    c = t if t.startswith("*clef") else c
                    k = t if t.startswith("*k[") else k
                    m = t if re.match(r"\*M\d", t) else m
                    met = t if t.startswith("*met(") else met
                    new.append((c, k, m, met))
                i += 1
            cols = new
        elif not line.startswith(("=", "**")):
            for cell in cells:
                for note in cell.split(" "):
                    open_ties += sum(p.startswith("[") for p in note.split("·")) - sum(p.startswith("]") for p in note.split("·"))
        out.append((len(cells), tuple(cols), open_ties))
    return out


def header(state, n: int) -> list[str] | None:
    if len(state) != n or any(c[0] is None for c in state):
        return None
    lines = ["\t".join(c[0] for c in state), "\t".join(c[1] or "*k[]" for c in state)]
    for field in (2, 3):
        if all(c[field] for c in state):
            lines.append("\t".join(c[field] for c in state))
    return lines


def chunks(ekern: str, rng_seed: str, n: int) -> list[tuple[str, int]]:
    lines = ekern.rstrip("\n").split("\n")[1:]
    st = column_states(lines, n)
    cuts = []
    for i, line in enumerate(lines):
        if line.startswith("=") and st[i][0] == n and st[i][2] == 0:
            j = i + 1
            while j < len(lines) and lines[j].startswith("*") and not re.search(r"\*\^|\*v|\*-", lines[j]) and st[j][0] == n:
                j += 1
            h = header(st[j - 1][1], n)
            if h:
                cuts.append((i, j, h))
    out, a, rnd = [], 0, int(hashlib.md5(rng_seed.encode()).hexdigest(), 16)
    while a < len(cuts) - 1:
        want = MIN_MEASURES + rnd % (MAX_MEASURES - MIN_MEASURES + 1)
        rnd //= 7
        b = min(a + want, len(cuts) - 1)
        while b > a:
            body = lines[cuts[a][1]:cuts[b][0] + 1]
            text = "\n".join(["\t".join(["**ekern_1.0"] * n)] + cuts[a][2] + ["\t".join(["=-"] * n)] + body + ["\t".join(["*-"] * n)]) + "\n"
            if len(tokens(text)) <= MAX_TOKENS:
                out.append((text, sum(l.startswith("=") for l in lines[cuts[a][0] + 1:cuts[b][0] + 1])))
                break
            b -= 1
        a = max(b, a + 1)
    return out


def render(ekern: str, png: Path, font: str, n: int) -> str:
    """Verovio -> PNG of the chunk as one system (one piano part; the first column is the lowest staff). Returns "ok" or the reason."""
    if n == 2:
        return pdmx.render(ekern, png, font)
    import cairosvg
    import verovio
    from PIL import Image
    kern = ekern.replace("·", "").replace("**ekern_1.0", "**kern").split("\n")
    kern[1:1] = ["*part1", "*staff1"]
    tk = verovio.toolkit()
    verovio.enableLog(verovio.LOG_OFF)
    tk.setOptions({"pageWidth": 100000, "pageHeight": 5000, "adjustPageWidth": True, "adjustPageHeight": True,
                   "breaks": "none", "header": "none", "footer": "none", "scale": 70, "font": font,
                   "pageMarginLeft": 20, "pageMarginRight": 20, "pageMarginTop": 20, "pageMarginBottom": 20})
    if not tk.loadData("\n".join(kern)) or tk.getPageCount() != 1:
        return "verovio load failed" if tk.getPageCount() == 0 else "verovio >1 page"
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "r.png"
        cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=str(tmp), background_color="white", scale=1.0)
        img = Image.open(tmp).convert("L")
        if img.width > MAX_ASPECT * img.height:
            return "too wide"
        png.parent.mkdir(parents=True, exist_ok=True)
        out = png.with_name(png.name + ".tmp")
        img.save(out, format="PNG", optimize=True)
        os.replace(out, png)
    return "ok"


# ---- per score -----------------------------------------------------------------------------------------------------

ASSUME_CLEF = os.environ.get("OMR_ASSUME_CLEF", "")   # e.g. *clefG2 for a source whose files carry no clef line (D-2026-11-08-d)


def process(task: tuple[dict, str]) -> dict:
    score, out = task
    out = Path(out)
    cid = re.sub(r"[^A-Za-z0-9]+", "_", Path(score["file"]).stem)[:60] + "_" + hashlib.md5(score["file"].encode()).hexdigest()[:6]
    c = collections.Counter()
    res = {"score": score["file"], "counts": c, "rows": []}
    kern = CONVERTED / score["source"] / "kern_mp" / (Path(score["file"]).stem + ".ekern")
    if not kern.exists():
        c["no_kern_mp"] += 1
        return res
    ekern = kern.read_text()
    n = len(ekern.split("\n", 1)[0].split("\t"))
    if ASSUME_CLEF and not re.search(r"^\*clef", ekern, re.M):   # source files without any clef line (Essen): assumed, counted, written to build_report.json
        first, rest = ekern.split("\n", 1)
        ekern = first + "\n" + "\t".join([ASSUME_CLEF] * n) + "\n" + rest
        c["assumed_clef"] += 1
    if n not in score["spines"]:
        c[f"dropped_spines: {n}"] += 1
        return res
    c["converted"] += 1
    found = chunks(ekern, cid, n)
    c["chunks"] += len(found)
    if len(found) > MAX_CHUNKS_PER_SCORE:   # evenly spaced, so long scores do not dominate
        found = [found[i * len(found) // MAX_CHUNKS_PER_SCORE] for i in range(MAX_CHUNKS_PER_SCORE)]
    c["chunks_rendered_candidates"] += len(found)
    for k, (text, measures) in enumerate(found):
        toks = tokens(text)
        if set(toks) - VOCAB:
            c["dropped_unknown_token"] += 1
            c.update(f"unknown_token {t}" for t in set(toks) - VOCAB)
            continue
        if sum(re.match(r"[a-gA-G]+$", t) is not None for t in toks) < MIN_NOTES:
            c["dropped_too_few_notes"] += 1
            continue
        png = out / "images" / cid[-6:-4] / f"{cid}_{k:02d}.png"
        why = render(text, png, FONTS[int(hashlib.md5(f"{cid}{k}".encode()).hexdigest(), 16) % len(FONTS)], n)
        if why != "ok":
            c[f"dropped_render: {why}"] += 1
            continue
        c["kept"] += 1
        res["rows"].append({"id": f"{out.name}/{cid}_{k:02d}", "image": str(png), "ekern": text, "score": cid,
                            "measures": measures, "tokens": len(toks), "spines": n})
    return res


# ---- driver --------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--max-scores", type=int, default=10 ** 9)
    ap.add_argument("--max-lines", type=int, default=10 ** 9)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--spines", default="1,2", help="spine counts kept (2 = GrandStaff rules of the PDMX builder; 1 = single staff)")
    args = ap.parse_args(argv)
    out = OUT_ROOT / f"src-{args.source}"
    scores, report = select_scores(args.source)
    scores = [dict(s, spines=[int(x) for x in args.spines.split(",")]) for s in scores[:args.max_scores]]
    out.mkdir(parents=True, exist_ok=True)
    journal_path = out / "journal.jsonl"
    done = {}
    if journal_path.exists():
        for line in open(journal_path):
            r = json.loads(line)
            done[r["score"]] = r
    todo = [s for s in scores if s["file"] not in done]
    kept = sum(len(r["rows"]) for r in done.values())
    print(f"{len(scores)} scores, {len(done)} done, {len(todo)} to do, {kept} lines kept", flush=True)
    t0 = time.time()
    with open(journal_path, "a") as journal, multiprocessing.Pool(args.workers) as pool:
        for n, res in enumerate(pool.imap(process, [(s, str(out)) for s in todo], chunksize=2), 1):
            journal.write(json.dumps(res) + "\n")
            journal.flush()
            done[res["score"]] = res
            kept += len(res["rows"])
            if n % 200 == 0:
                print(f"{n}/{len(todo)} scores, {kept} lines", flush=True)
            if kept >= args.max_lines:
                pool.terminate()
                break
    report["seconds_this_run"] = round(time.time() - t0, 1)
    report["scores_run_this_time"] = len(todo)
    finish(out, scores, done, report)


def finish(out, scores, done, report):
    ordered = [done[s["file"]] for s in scores if s["file"] in done]
    rows, totals = [], collections.Counter()
    for r in ordered:
        totals.update(r["counts"])
        rows += r["rows"]
    write_atomic(out / "train.jsonl", "".join(json.dumps({k: v for k, v in row.items() if k not in ("measures", "tokens", "spines")}) + "\n" for row in rows))
    toks = sorted(r["tokens"] for r in rows)
    unknown = {k: v for k, v in totals.most_common() if k.startswith("unknown_token")}
    report = dict(report)
    report.update({"scores_processed": len(ordered), **dict(sorted((k, v) for k, v in totals.items() if k not in unknown)),
                   "unknown_tokens_top20": dict(list(unknown.items())[:20]), "lines_kept": len(rows),
                   "unique_scores_kept": len({r["score"] for r in rows}),
                   "median_tokens": toks[len(toks) // 2] if toks else None, "max_tokens": toks[-1] if toks else None,
                   "measures_histogram": dict(sorted(collections.Counter(r["measures"] for r in rows).items())),
                   "spines_histogram": dict(sorted(collections.Counter(r["spines"] for r in rows).items()))})
    write_atomic(out / "build_report.json", json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
