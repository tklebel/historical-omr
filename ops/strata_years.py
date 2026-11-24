"""T203 STRATA. Edition year per tuning song from IMSLP edition-block 'Publisher Info' text (cached pages data/olimpic-imslp/t58_cache + pages fetched
by ops/strata_imslp.py into data/strata/imslp_cache). Writes data/strata/edition_years.tsv.
Year rule (fixed before scoring): text before 'Plate'; remove composition spans ('1827-28 b.z.'); last 4-digit year 1500-2029 in it;
a range 'A-B' -> midpoint (low confidence). Year only from the Publisher Info line; plate number or publisher alone => unknown (no plate-date table used)."""
import re, json, csv, glob, html, os, urllib.parse, yaml
R = "/data/nfs/ruggsea/historical-omr/"
man = [json.loads(l) for l in open(R + "data/eval/olimpic-scanned/manifest.jsonl")]
tun = sorted({r["song"] for r in man if r["tier"] == "tuning"})
y = yaml.safe_load(open(R + "data/raw/git/olimpic-icdar24/app/datasets/splits/data/dev_scores.yaml"))
tag = re.compile(r"<[^>]+>")
clean = lambda s: re.sub(r"\s+", " ", html.unescape(tag.sub(" ", s))).strip()
idx = {}   # file id -> (source, page, pub, firstpub)
def add(src, name, h):
    for b in re.split(r'<div class="we"', h)[1:]:
        ids = set(re.findall(r'id="IMSLP0*(\d+)"', b)) | set(re.findall(r'#IMSLP0*(\d+)\b', b)) | set(re.findall(r'IMSLP0*(\d+)[-_]', b))
        m = re.search(r'<th>\s*Pub.{0,140}?Info\.?\s*</th>\s*<td>(.*?)</td>', b, re.S)
        pub = clean(m.group(1)) if m else ""
        for i in ids: idx.setdefault(i, (src, name, pub))
for p in sorted(glob.glob(R + "data/olimpic-imslp/t58_cache/page_*.html")):
    add("cached", os.path.basename(p), open(p, encoding="utf-8", errors="replace").read())
for p in sorted(glob.glob(R + "data/strata/imslp_cache/*.json")):
    add("fetched", os.path.basename(p), json.load(open(p))["text"])
YR = r"(?<!\d)(1[5-9]\d\d|20[0-2]\d)(?!\d)"
def year(pub):
    t = re.split(r"Plates?\b", pub)[0]
    t = re.sub(r"\b1[5-9]\d\d(?:-\d{2,4})?\s*b\.z\.", " ", t)         # composition span
    rng = re.findall(r"(1[5-9]\d\d)\s*-\s*(1[5-9]\d\d)", t)
    if rng: a, b = map(int, rng[-1]); return (a + b) // 2, "range %d-%d midpoint" % (a, b), "low"
    ys = re.findall(YR, t)
    if not ys: return None, "", ""
    conf = "medium" if re.search(r"n\.d\.|ca\.", t) else "high"          # n.d.[1862] / ca.1890 = IMSLP editor's estimate
    return int(ys[-1]), "", conf
rows = []
for s in tun:
    fid = y[int(s)]["imslp"].lstrip("#").lstrip("0")
    src, pg, pub = idx.get(fid, (None, "", ""))
    yr, note, conf = year(pub) if pub else (None, "", "")
    how = src if yr else "unknown"
    rows.append(dict(song=s, imslp_file=fid, year=yr or "", how=how, confidence=conf if yr else "", inferred="no" if yr else "", source_line=pub, page=pg, note=note or ("no Publisher Info line" if not pub else ("block found, no year in line" if not yr else ""))))
with open(R + "data/strata/edition_years.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t"); w.writeheader(); w.writerows(rows)
k = [r for r in rows if r["year"]]
print("known", len(k), "cached", sum(r["how"] == "cached" for r in k), "fetched", sum(r["how"] == "fetched" for r in k), "| no pub line", sum(not r["source_line"] for r in rows), "| pub line without year", sum(1 for r in rows if r["source_line"] and not r["year"]))
