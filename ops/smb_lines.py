"""SMB (PRAIG Sheet Music Benchmark, pianoform pages) -> single-system line sets in our training format (T201, D-2026-11-24-ak).

Split: data/firewall/smb_split_1124.json (ft_pages / dev2_pages, by work group; read, never written; its sha256 is checked).
Parquet = one row per PAGE (page image + regions[{bbox in percent of the page, raw, kern, ekern}]); one region = one system.
Per region: image = page crop by bbox; label = region kern -> hum2xml -> one piano part with two staves (as kern_target.ekern_to_musicxml)
-> ekern (ops/convert_multipart.to_kern_mp, the path of every rendered set) and LMX (convert_multipart.LmxClient). Same drop rules as the
label path of ops/render_lines.py (kern conversion, LMX failure or token outside vocab_lmx, too long, ekern token outside vocab_bekern_v2);
extra for SMB: the converter must be hum2xml (no lenient fallback), and a round trip check: note and bar counts of the ekern read back from
the MusicXML equal those of the ekern read straight from the region kern. Rows: {"id","score","image","ekern","lmx","lmx_tokens"} (+ "page", "bbox").
Licence of the source: cc-by-nc-4.0 (research use only; keep out of any released data).

usage: python ops/smb_lines.py <side: ft|dev2> [--workers 4]    -> data/datasets/smb-<side>-lmx/
Resumable: journal.jsonl has one line per finished page.
"""
import argparse
import collections
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMR_VOCAB_BEKERN", "vocab_bekern_v2.json")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))
sys.path.insert(0, str(ROOT / "ops"))
import convert_multipart as cm  # noqa: E402
import build_pdmx_lines as pdmx  # noqa: E402

SRC = ROOT / "data/raw/hf/PRAIG__SMB@1b75cc87bb47-bccfbc8f"
SPLIT = ROOT / "data/firewall/smb_split_1124.json"
LMX_VOCAB = set(json.loads((ROOT / "train/vocab_lmx.json").read_text())["w2i"])
MAX_EKERN_TOKENS, MAX_LMX_TOKENS, MAX_ASPECT = 1400, 1510, 16
LICENCE = ("Source: PRAIG/SMB (Sheet Music Benchmark, https://huggingface.co/datasets/PRAIG/SMB, arXiv 2506.10488), licence cc-by-nc-4.0 "
           "(README front matter: 'license: cc-by-nc-4.0'): research use only, non-commercial; keep out of any released data. "
           "These lines are crops of its page images with labels converted from its region kern by ops/smb_lines.py.")


def write_atomic(path: Path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + f".{os.getpid()}.tmp")
    (tmp.write_bytes if isinstance(data, bytes) else tmp.write_text)(data)
    os.replace(tmp, path)


def check_split():
    d = json.loads(SPLIT.read_text())
    got = hashlib.sha256(json.dumps([d["ft_pages"], d["dev2_pages"]]).encode()).hexdigest()
    if got != d["sha256"]:
        sys.exit(f"split sha256 mismatch: {got} != {d['sha256']}")
    return d


def counts_of(ekern: str):
    toks = pdmx.tokens(ekern)
    lines = ekern.strip("\n").split("\n")
    return (sum(re.fullmatch(r"[a-gA-G]+", t) is not None for t in toks), sum(l.startswith("=") and not l.startswith("=-") for l in lines))


def kern_to_musicxml(kern: str, out: Path) -> str:
    """-> 'ok' or reason. Two spines become one part with two staves (as the OLiMPiC ground truth); only hum2xml counts."""
    from train import kern_target as kt
    from eval.convert_kern import convert
    lines = kern.strip("\n").split("\n")
    if lines[0].count("\t") != 1:
        return f"{lines[0].count(chr(9)) + 1} spines"
    lines[1:1] = ["*part1\t*part1", "*staff2\t*staff1"]
    import music21
    try:
        how = convert("\n".join(lines), str(kt.HUM2XML), out)
    except music21.exceptions21.Music21Exception as e:
        out.unlink(missing_ok=True)
        return f"unconvertible: {type(e).__name__}"
    if how != "hum2xml":
        out.unlink(missing_ok=True)
        return f"hum2xml refused ({how[:50]})"
    out.write_text(kt.merge_parts(out.read_text()))
    return "ok"


_client = None


def label_region(kern: str, work: Path):
    """-> (ekern, lmx, reason or None)."""
    global _client
    xml = work / "system.musicxml"
    why = kern_to_musicxml(kern, xml)
    if why != "ok":
        return None, None, "kern->xml: " + why
    ok, ekern, *_ = cm.to_kern_mp(xml, None)
    if not ok:
        return None, None, ekern
    try:
        direct = cm.humdrum_to_ekern_any("\n".join(l for l in kern.split("\n") if not l.startswith("!")))
    except Exception as e:  # noqa: BLE001  a kern our ekern reader cannot read has no round trip to compare with
        return None, None, "roundtrip: region kern unreadable: " + type(e).__name__
    if counts_of(direct) != counts_of(ekern):
        return None, None, "roundtrip: note/bar counts differ"
    _client = _client or cm.LmxClient()
    r = _client.run(xml, work / "system.lmx")
    if not r["ok"]:
        return ekern, None, r["reason"]
    if r["mode"] == "all_parts" or r["n_oov"]:
        return ekern, None, "lmx: " + ("not one part" if r["mode"] == "all_parts" else f"{r['n_oov']} tokens outside the vocabulary")
    return ekern, " ".join((work / "system.lmx").read_text().split()), None


def do_page(job):
    """job = (out_dir, file_name, page row dict with image bytes) -> (file_name, rows, counts)."""
    from PIL import Image
    out, fname, row = job
    c = collections.Counter()
    rows = []
    img = Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")
    W, H = img.size
    _, comp, work_name, stem = fname.split("/")[0], *fname.split("/")[1:]
    score = f"{comp}_{work_name}"
    for k, reg in enumerate(row["regions"]):
        c["regions"] += 1
        if not reg["kern"]:
            c["dropped_no_kern"] += 1
            continue
        with tempfile.TemporaryDirectory() as tmp:
            ekern, lmx, why = label_region(reg["kern"], Path(tmp))
        if why:
            c["dropped_" + re.sub(r"\d+", "N", why)[:90]] += 1
            continue
        if len(pdmx.tokens(ekern)) > MAX_EKERN_TOKENS or len(lmx.split()) > MAX_LMX_TOKENS:
            c["dropped_too_long"] += 1
            continue
        if set(pdmx.tokens(ekern)) - pdmx.VOCAB:
            c["dropped_ekern_token_outside_vocabulary"] += 1
            continue
        b = reg["bbox"]
        x0, y0 = max(0, round(b["x"] / 100 * W)), max(0, round(b["y"] / 100 * H))
        x1, y1 = min(W, round((b["x"] + b["width"]) / 100 * W)), min(H, round((b["y"] + b["height"]) / 100 * H))
        if x1 - x0 < 16 or y1 - y0 < 16 or (x1 - x0) > MAX_ASPECT * (y1 - y0):
            c["dropped_bad_crop"] += 1
            continue
        png = Path(out) / "images" / comp / work_name / f"{Path(stem).stem}_s{k}.png"
        png.parent.mkdir(parents=True, exist_ok=True)
        tmpf = png.with_name("." + png.name + f".{os.getpid()}.tmp")
        img.crop((x0, y0, x1, y1)).save(tmpf, format="PNG")
        os.replace(tmpf, png)
        rows.append({"id": f"smb/{comp}/{work_name}/{Path(stem).stem}-s{k}", "score": score, "image": str(png), "ekern": ekern, "lmx": lmx,
                     "lmx_tokens": len(lmx.split()), "page": fname, "bbox": [x0, y0, x1, y1]})
        c["kept"] += 1
    return fname, rows, dict(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("side", choices=["ft", "dev2"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-pages", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    split = check_split()
    pages = split[f"{a.side}_pages"][: a.max_pages or None]
    out = Path(a.out) if a.out else ROOT / f"data/datasets/smb-{a.side}-lmx"
    meta = [json.loads(l)["file_name"] for l in open(SRC / "metadata.jsonl")]
    import pyarrow.parquet as pq
    table = pq.read_table(SRC / "data/test-00000-of-00001.parquet")
    index = {fn: i for i, fn in enumerate(meta)}
    journal = out / "journal.jsonl"
    done = {}
    if journal.exists():
        for l in journal.read_text().splitlines():
            j = json.loads(l)
            done[j["page"]] = j
    todo = [p for p in pages if p not in done]
    print(f"{a.side}: {len(pages)} pages, {len(done)} done, {len(todo)} to do", flush=True)

    def jobs():
        for fn in todo:
            r = table.slice(index[fn], 1).to_pylist()[0]
            assert r["page_texture"] == "Pianoform", fn
            yield out, fn, r
    out.mkdir(parents=True, exist_ok=True)
    with Pool(a.workers) as pool, open(journal, "a") as jf:
        for fn, rows, c in pool.imap_unordered(do_page, jobs()):
            jf.write(json.dumps({"page": fn, "rows": rows, "counts": c}) + "\n")
            jf.flush()
            print(fn, c, flush=True)
    done = {}
    for l in journal.read_text().splitlines():
        j = json.loads(l)
        done[j["page"]] = j
    rows = [r for p in pages for r in done[p]["rows"]]
    total = collections.Counter()
    for p in pages:
        total.update(done[p]["counts"])
    write_atomic(out / "train.jsonl", "".join(json.dumps(r) + "\n" for r in sorted(rows, key=lambda r: r["id"])))
    write_atomic(out / "LICENCE.txt", LICENCE + "\n")
    per_work = collections.Counter(r["score"] for r in rows)
    report = {"side": a.side, "split_sha256": split["sha256"], "pages": len(pages), "works": len({p.split("/")[1] + "_" + p.split("/")[2] for p in pages}),
              "regions": total["regions"], "kept": len(rows), "dropped": {k[8:]: v for k, v in total.items() if k.startswith("dropped_")},
              "lines_per_work": dict(sorted(per_work.items())), "works_with_lines": len(per_work)}
    write_atomic(out / "build_report.json", json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "lines_per_work"}))


if __name__ == "__main__":
    main()
