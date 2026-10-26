"""Build tmp/clear1031/mustradlib_list.json ({name,url}) from the airs listing (30 per page, deb=offset), .pdf/.png (score) and .mid per air; 3892 of 5651 airs offer the score as png, 1759 as pdf.
Pages cached in tmp/clear1031/must_pages/ so a rerun resumes. Through ingest/polite.py (robots, 1 req/s)."""
import json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from ingest.polite import Polite
here = Path(__file__).parent
pages = here / "must_pages"; pages.mkdir(exist_ok=True)
out = here / "mustradlib_list.json"
p = Polite()
airs, icons, rows = {}, Counter(), 0
deb, total = 0, None
while total is None or deb < total:
    f = pages / f"deb_{deb}.html"
    if not f.exists():
        r = p.get(f"https://www.mustradlib.net/airs_rech_res.php?type=voirtout&deb={deb}")
        assert r.status_code == 200, (deb, r.status_code)
        f.write_text(r.text)
    t = f.read_text()
    if total is None:
        total = int(re.search(r"retourn.\s+(\d+)\s+r", t).group(1))
    blocks = t.split('<div class="air" onclick=')[1:]
    assert blocks, deb
    for b in blocks:
        i, name = re.match(r"\"reveleAir\('([^']+)', '([^']+)'", b).groups()
        ic = re.findall(r"ico-(\w+)-32", b.split('<div class="titre')[0])
        icons.update(ic)
        rows += 1
        airs[(i, name)] = (name, ic)
    deb += 30
print("airs", len(airs), "rows", rows, "of", total, "icons", dict(icons), flush=True)
assert rows == total, (rows, total)  # 52 rows are exact repeats of another (id, name); one entry each
L = []
for (i, _), (name, ic) in airs.items():
    for fmt, ext in (("pdf", "pdf"), ("png", "png"), ("midi", "mid")):
        if fmt in ic:
            safe = re.sub(r"[^\w.-]", "_", name)
            L.append({"name": f"{i}_{safe}.{ext}", "url": f"https://www.mustradlib.net/tel/{quote(name)}.{ext}"})
json.dump(L, open(out.with_suffix(".tmp"), "w"), indent=0)
out.with_suffix(".tmp").rename(out)
print("files", len(L), Counter(x["name"].rsplit(".", 1)[1] for x in L), "airs without pdf/mid:", sum(1 for _, ic in airs.values() if not {"pdf", "midi"} & set(ic)))
