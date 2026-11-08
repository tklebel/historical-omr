"""Training lines from PDMX solo-piano scores (issue #28 follow-up, stage 1b): rows {"id","image","ekern","score"} like
data/datasets/grandstaff, one Verovio-rendered system per row.

Per score: MusicXML -> ekern (train/kern_target.py) -> chunks of 2..6 whole measures (cut only at 2-spine barlines with no
open tie; each chunk gets clef/key/meter header lines like GrandStaff) -> Verovio SVG -> PNG. A chunk is dropped when it
has a token outside train/vocab_bekern.json, more than MAX_TOKENS tokens, or cannot be rendered / is wider than 16x its
height (train_smt squeezes wider images).

Selection: PDMX.csv rows with 1 piano track (GM program 0/1) or 2 piano tracks, no licence conflict, work keys not in eval/eval_works.jsonl,
sorted by path. The whole score is excluded when its work keys meet an eval work. A score counts as 2-staff when
musicxml2hum yields exactly two **kern spines. Stop at any count with --max-scores / --max-lines.

Output data/datasets/pdmx-piano/: $PDMX_RAW or raw/ (extracted archive members, mxl/...), images/, journal.jsonl (one line per finished
score; the resume point), train.jsonl, build_report.json.

usage: python train/build_pdmx_lines.py [--max-scores N] [--max-lines N] [--workers N]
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
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))
from firewall.keys import work_keys  # noqa: E402
from kern_target import musicxml_to_ekern_or_reason, write_atomic  # noqa: E402

PDMX = ROOT / "data/raw/zenodo.org/15571083@r4"
OUT = ROOT / "data/datasets/pdmx-piano"
RAW = Path(os.environ.get("PDMX_RAW", OUT / "raw"))   # local disk: 180k small files crawl on NFS (18 files/s)
MAX_TOKENS, MIN_MEASURES, MAX_MEASURES, MAX_CHUNKS_PER_SCORE, MAX_ASPECT, MIN_NOTES = 1400, 2, 6, 12, 16, 4
# General MIDI programs 0/1 (acoustic pianos); two piano tracks are the two hands of one piano (kept only if musicxml2hum gives 2 spines)
PIANO_TRACKS = {("1", "0"), ("1", "1"), ("2", "0-0"), ("2", "0-1"), ("2", "1-0"), ("2", "1-1")}
FONTS = ["Leipzig", "Bravura", "Leland", "Gootville", "Petaluma"]
VOCAB = set(json.loads((ROOT / "train" / os.environ.get("OMR_VOCAB_BEKERN", "vocab_bekern.json")).read_text())["w2i"])   # OMR_VOCAB_BEKERN=vocab_bekern_v2.json: the 227-token vocabulary of the next stage (D-2026-11-08-c)
csv.field_size_limit(1 << 30)


def tokens(ekern: str) -> list[str]:
    """Copy of train_smt.tokens (train_smt needs torch/cv2, which .venv lacks); equality is checked against it in .venv-gpu."""
    lines = [l for l in ekern.strip("\n").split("\n") if not l.startswith("**")]
    out = []
    for i, line in enumerate(lines):
        if i:
            out.append("<b>")
        for j, field in enumerate(line.split("\t")):
            if j:
                out.append("<t>")
            for k, note in enumerate(field.split(" ")):
                if k:
                    out.append("<s>")
                parts = note.split("·")
                if parts[0].startswith("="):
                    parts[0] = "=" + parts[0][1:].lstrip("0123456789")
                out.extend(p for p in parts if p)
    return out


# ---- selection -----------------------------------------------------------------------------------------------------

def eval_keys() -> set:
    keys = set()
    for line in (ROOT / "eval/eval_works.jsonl").read_text().splitlines():
        w = json.loads(line)
        keys |= work_keys({"composer": w["composer"], "title": w["firewall_title"]})
    return keys


def select_scores() -> tuple[list[dict], collections.Counter]:
    ev, counts = eval_keys(), collections.Counter()
    picked = []
    for row in csv.DictReader(open(PDMX / "PDMX.csv", newline="")):
        counts["pdmx_rows"] += 1
        if (row["n_tracks"], row["tracks"]) not in PIANO_TRACKS:
            continue
        counts["piano_tracks"] += 1
        if row["license_conflict"] != "False" or row["subset:all_valid"] != "True":
            counts["dropped_license_or_invalid"] += 1
            continue
        keys = set()
        for title in {row["title"], row["song_name"]} - {""}:
            keys |= work_keys({"composer": row["composer_name"] or row["artist_name"], "title": title})
        if keys & ev:
            counts["excluded_eval_work"] += 1
            continue
        picked.append({"mxl": row["mxl"].lstrip("./"), "title": row["title"]})
    picked.sort(key=lambda r: r["mxl"])
    counts["selected"] = len(picked)
    return picked, counts


def extract(scores: list[dict]):
    """One pass over mxl.tar.gz, pulling the members not extracted yet (never touches data/raw)."""
    todo = {s["mxl"] for s in scores if not (RAW / s["mxl"]).exists()}
    if not todo:
        return
    with tarfile.open(PDMX / "mxl.tar.gz", "r|gz") as tar:
        for m in tar:
            if m.name in todo:
                dest = RAW / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".tmp")
                tmp.write_bytes(tar.extractfile(m).read())
                os.replace(tmp, dest)
                todo.discard(m.name)
                if not todo:
                    break
    if todo:
        sys.exit(f"{len(todo)} selected scores are not in mxl.tar.gz, e.g. {sorted(todo)[:3]}")


# ---- chunking ------------------------------------------------------------------------------------------------------

def column_states(lines: list[str]):
    """Per line: (number of columns, state after the line, tie notes open after the line). A state is one
    (clef, key, meter, met) tuple per column; spine splits copy a column, merges keep the first."""
    cols, open_ties, out = [(None, None, None, None)] * 2, 0, []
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


def header(state) -> list[str] | None:
    """GrandStaff header lines for the two columns of a state, or None when a clef is unknown."""
    if len(state) != 2 or any(c[0] is None for c in state):
        return None
    lines = ["\t".join(c[0] for c in state), "\t".join(c[1] or "*k[]" for c in state)]
    for field in (2, 3):
        if all(c[field] for c in state):
            lines.append("\t".join(c[field] for c in state))
    return lines


def chunks(ekern: str, rng_seed: str) -> list[tuple[str, int]]:
    """[(ekern chunk, measures)] covering the score from the start in units of 2..6 measures."""
    lines = ekern.rstrip("\n").split("\n")[1:]
    st = column_states(lines)
    cuts = []   # (index of barline, index where the following music starts, header lines)
    for i, line in enumerate(lines):
        if line.startswith("=") and st[i][0] == 2 and st[i][2] == 0:
            j = i + 1
            while j < len(lines) and lines[j].startswith("*") and not re.search(r"\*\^|\*v|\*-", lines[j]) and st[j][0] == 2:
                j += 1
            h = header(st[j - 1][1])
            if h:
                cuts.append((i, j, h))
    out, a, rnd = [], 0, int(hashlib.md5(rng_seed.encode()).hexdigest(), 16)
    while a < len(cuts) - 1:
        want = MIN_MEASURES + rnd % (MAX_MEASURES - MIN_MEASURES + 1)
        rnd //= 7
        b = min(a + want, len(cuts) - 1)
        while b > a:
            body = lines[cuts[a][1]:cuts[b][0] + 1]
            text = "\n".join(["**ekern_1.0\t**ekern_1.0"] + cuts[a][2] + ["=-\t=-"] + body + ["*-\t*-"]) + "\n"
            if len(tokens(text)) <= MAX_TOKENS:
                out.append((text, sum(l.startswith("=") for l in lines[cuts[a][0] + 1:cuts[b][0] + 1])))
                break
            b -= 1
        a = max(b, a + 1)
    return out


# ---- rendering -----------------------------------------------------------------------------------------------------

def render(ekern: str, png: Path, font: str) -> str:
    """Verovio -> PNG of the chunk as one system. Returns "ok" or the reason."""
    import cairosvg
    import verovio
    from PIL import Image
    kern = ekern.replace("·", "").replace("**ekern_1.0", "**kern").split("\n")
    kern[1:1] = ["*part1\t*part1", "*staff2\t*staff1"]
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

def process(score: dict) -> dict:
    cid = Path(score["mxl"]).stem
    c = collections.Counter()
    res = {"score": score["mxl"], "counts": c, "rows": []}
    try:
        with zipfile.ZipFile(RAW / score["mxl"]) as z:
            name = next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith((".xml", ".musicxml")))
            with tempfile.TemporaryDirectory() as d:
                xml = Path(d) / "s.xml"
                xml.write_bytes(z.read(name))
                ekern, why = musicxml_to_ekern_or_reason(xml)
    except (zipfile.BadZipFile, StopIteration, KeyError):
        c["conversion_failed: unreadable mxl"] += 1
        return res
    except UnicodeDecodeError:   # musicxml2hum output that kern_target cannot decode as text
        c["conversion_failed: output not utf-8"] += 1
        return res
    if ekern is None:
        c[f"conversion_failed: {why}"] += 1
        return res
    c["converted"] += 1
    found = chunks(ekern, cid)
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
        png = OUT / "images" / cid[2:4] / f"{cid}_{k:02d}.png"
        why = render(text, png, FONTS[int(hashlib.md5(f"{cid}{k}".encode()).hexdigest(), 16) % len(FONTS)])
        if why != "ok":
            c[f"dropped_render: {why}"] += 1
            continue
        c["kept"] += 1
        res["rows"].append({"id": f"pdmx-piano/{cid}_{k:02d}", "image": str(png), "ekern": text, "score": cid,
                            "measures": measures, "tokens": len(toks)})
    return res


# ---- driver --------------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-scores", type=int, default=10 ** 9)
    ap.add_argument("--max-lines", type=int, default=80_000)
    ap.add_argument("--workers", type=int, default=32)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    scores, report = select_scores()
    scores = scores[:args.max_scores]
    extract(scores)
    journal_path = OUT / "journal.jsonl"
    done = {}
    if journal_path.exists():
        for line in open(journal_path):
            r = json.loads(line)
            done[r["score"]] = r
    todo = [s for s in scores if s["mxl"] not in done]
    kept = sum(len(r["rows"]) for r in done.values())
    print(f"{len(scores)} scores, {len(done)} done, {len(todo)} to do, {kept} lines kept", flush=True)
    with open(journal_path, "a") as journal, multiprocessing.Pool(args.workers) as pool:
        for n, res in enumerate(pool.imap(process, todo, chunksize=4), 1):
            journal.write(json.dumps(res) + "\n")
            journal.flush()
            done[res["score"]] = res
            kept += len(res["rows"])
            if n % 500 == 0:
                print(f"{n}/{len(todo)} scores, {kept} lines", flush=True)
            if kept >= args.max_lines:
                pool.terminate()
                break
    finish(scores, done, report)


def finish(scores, done, report):
    ordered = [done[s["mxl"]] for s in scores if s["mxl"] in done]
    rows, totals = [], collections.Counter()
    for r in ordered:
        totals.update(r["counts"])
        rows += r["rows"]
    write_atomic(OUT / "train.jsonl", "".join(json.dumps({k: v for k, v in row.items() if k not in ("measures", "tokens")}) + "\n" for row in rows))
    toks = sorted(r["tokens"] for r in rows)
    report = dict(report)
    unknown = {k: v for k, v in totals.most_common() if k.startswith("unknown_token")}
    report.update({"scores_processed": len(ordered), **dict(sorted((k, v) for k, v in totals.items() if k not in unknown)),
                   "unknown_tokens_top20": dict(list(unknown.items())[:20]), "lines_kept": len(rows),
                   "unique_scores_kept": len({r["score"] for r in rows}),
                   "median_tokens": toks[len(toks) // 2] if toks else None, "max_tokens": toks[-1] if toks else None,
                   "measures_histogram": dict(sorted(collections.Counter(r["measures"] for r in rows).items()))})
    write_atomic(OUT / "build_report.json", json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
