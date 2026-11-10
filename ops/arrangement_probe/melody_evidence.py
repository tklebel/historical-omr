"""Evidence columns for the melody top-100: longest run of consecutive identical melodic intervals shared between the pool score and the eval work (any line of either, doc and top-voice lines),
the key signature and time signature of the score, and the first 8 pitches of its first line. Writes out/melody_top100_evidence.tsv."""
import csv, io, sys, zipfile, tarfile, json
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
for p in (ROOT, ROOT / "ops", ROOT / "train", ROOT / "ops/arrangement_probe"): sys.path.insert(0, str(p))
import melody_search as MS
ids, pages = MS.eval_pages()
top = list(csv.DictReader(open(OUT / "melody_top100.tsv"), delimiter="\t"))
need = {r["mxl"] for r in top}
data = {}
with tarfile.open(ROOT / "data/raw/zenodo.org/15571083@r4/mxl.tar.gz", "r|gz") as tar:
    for m in tar:
        if m.name.lstrip("./") in need:
            data[m.name.lstrip("./")] = tar.extractfile(m).read()
            if len(data) == len(need): break


def ivs(lines): return [[b - a for a, b in zip(l, l[1:])] for l in lines if len(l) > 1]


def longest_common(a_lines, b_lines, k=6):
    idx = {}
    for j, b in enumerate(b_lines):
        for i in range(len(b) - k + 1): idx.setdefault(tuple(b[i:i + k]), []).append((j, i))
    best = 0
    for a in a_lines:
        for i in range(len(a) - k + 1):
            for j, p in idx.get(tuple(a[i:i + k]), ()):
                b = b_lines[j]; n = k
                while i + n < len(a) and p + n < len(b) and a[i + n] == b[p + n]: n += 1
                best = max(best, n)
    return best


cache = {}
out = []
for r in top:
    w = r["eval_work"]
    if w not in cache:
        cache[w] = [x for p in pages[w] for x in ivs(MS.lines_of(Path(p).read_bytes()))]
    with zipfile.ZipFile(io.BytesIO(data[r["mxl"]])) as z:
        xml = z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml")))
    ls = MS.lines_of(xml)
    root = ET.fromstring(xml)
    k = root.find(".//key/fifths"); t = root.find(".//time")
    first = next((l[:8] for l in ls if len(l) > 7), [])
    out.append({**r, "longest_shared_interval_run": longest_common(ivs(ls), cache[w]), "key_sharps": k.text if k is not None else "", "time": (t.findtext("beats") + "/" + t.findtext("beat-type")) if t is not None else "", "first8": " ".join(map(str, first))})
with open(OUT / "melody_top100_evidence.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), delimiter="\t"); w.writeheader(); w.writerows(out)
for r in out[:100]:
    print(r["n"], r["mxl"][-10:-4], r["eval_work"][-24:], r["longest_shared_interval_run"], r["pdmx_title"][:28], "|", r["key_sharps"], r["time"], r["bars"])
