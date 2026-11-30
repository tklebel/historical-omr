"""Token cost of the three lyric schemes on the systems cut by ops/multipart_systems.py (docs/reviews/multipart_feasibility_1130.md).
  A  marker + side list : lyric:<syllabic> in the stream, the text in a separate list (train/lmxmulti_target.py as written)
  B  characters         : lyric:<syllabic> then one token per character of the text (about 120 distinct characters)
  C  syllable vocabulary: lyric:<syllabic> then ONE token if the lower-cased syllable is among the K most frequent syllables of the other Lieder, else its characters
usage: python ops/multipart_cost.py SYSTEM_DIR   (SYSTEM_DIR/manifest.jsonl from multipart_systems.py; project venv)"""
import collections, glob, json, re, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import lmxmulti_target as mt
d = Path(sys.argv[1])
rows = [json.loads(l) for l in open(d / "manifest.jsonl")]
res = mt.run_workers(["--linearize"], [r["gt"] for r in rows])
ok = [(r, x) for r, x in zip(rows, res) if "tokens" in x]
used = {r["source"] for r, _ in ok}
syl = re.compile(r"<lyric[^>]*>(.*?)</lyric>", re.S)
txt = re.compile(r"<text[^>]*>([^<]*)</text>")
freq = collections.Counter()
src = ROOT / "data/raw/github.com/OpenScore__Lieder@38c5db510224/scores"
for f in glob.glob(str(src / "**/*.mxl"), recursive=True):
    if str(Path(f).relative_to(src)) in used:
        continue
    z = zipfile.ZipFile(f)
    t = z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml"))).decode("utf-8", "replace")
    for m in syl.findall(t):
        freq.update(s.lower() for s in txt.findall(m))
print("syllable types in the other Lieder:", len(freq), "tokens:", sum(freq.values()))
out = {"systems": len(ok)}
base = [len(x["tokens"].split()) for _, x in ok]                       # A: tokens incl. the lyric markers
nl = [len([t for t in x["tokens"].split() if not t.startswith("lyric:")]) for _, x in ok]
chars = [sum(len(s) for s in x["lyrics"]) for _, x in ok]
nsyl = [len(x["lyrics"]) for _, x in ok]
def stat(name, v):
    v = sorted(v)
    out[name] = {"total": sum(v), "mean": round(sum(v) / len(v), 1), "median": v[len(v) // 2], "p95": v[int(0.95 * len(v))], "max": v[-1], "over_1510": sum(x > 1510 for x in v)}
stat("no_lyrics", nl); stat("A_marker_sidecar", base)
stat("B_chars", [b + c for b, c in zip(base, chars)])
for K in (1000, 4000, 16000):
    top = {s for s, _ in freq.most_common(K)}
    cov_tok = cov_all = 0; cost = []
    for _, x in ok:
        c = 0
        for s in x["lyrics"]:
            for piece in s.split(mt.ELISION):
                cov_all += 1
                if piece.lower() in top:
                    cov_tok += 1; c += 1
                else:
                    c += len(piece)
        cost.append(len([t for t in x["tokens"].split()]) + c)
    stat(f"C_vocab_{K}", cost)
    out[f"C_vocab_{K}"]["syllable_coverage"] = round(cov_tok / cov_all, 3)
out["lyric_syllables_total"] = sum(nsyl); out["lyric_chars_total"] = sum(chars)
out["distinct_chars"] = len({c for _, x in ok for s in x["lyrics"] for c in s})
print(json.dumps(out, indent=1))
