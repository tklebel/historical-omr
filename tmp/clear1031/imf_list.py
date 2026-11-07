"""Build tmp/clear1031/imf_list.json ({name,url}): for each of the pieces in /pieces?xml=1 (100 per page, 40 pages) its MusicXML
and its original scan image(s) (files/media/..., not the styles/ derivatives). Pages cached in tmp/clear1031/imf_pages/ so a rerun
resumes. Through ingest/polite.py (robots read, Crawl-delay 10 s honoured, 2 consecutive 429s trip the host)."""
import html, json, re
from collections import Counter
from pathlib import Path
from urllib.parse import quote
import ingest.polite as polite
polite.TRIP_AFTER = 2
here = Path(__file__).parent
pages = here / "imf_pages"; pages.mkdir(exist_ok=True)
out = here / "imf_list.json"
B = "https://musicatradicional.imf.csic.es"
p = polite.Polite()

def cached(fname, url):
    f = pages / fname
    if not f.exists():
        r = p.get(url)
        assert r.status_code == 200, (url, r.status_code)
        f.write_text(r.text)
    return f.read_text()

ids, n = [], 0
while True:
    t = cached(f"list_{n}.html", f"{B}/pieces?xml=1&page={n}")
    got = re.findall(r'href="/piece/(\d+)"', t)
    if not got:
        break
    ids += [i for i in got if i not in ids]
    n += 1
    if n % 10 == 0: print("listing pages", n, "pieces", len(ids), flush=True)
total = int(re.search(r"of (\d+)", cached("list_0.html", "")).group(1)) if False else None
print("listing pages", n, "pieces", len(ids), flush=True)
assert 3960 <= len(ids) <= 3965, len(ids)  # site says 3965; 3963 found after de-duplicating ids (10-26)
L, c = [], Counter()
for k, i in enumerate(ids):
    t = cached(f"piece_{i}.html", f"{B}/piece/{i}")
    xml = sorted(set(html.unescape(x) for x in re.findall(r'files/musicxml/[^"\'\s<>]+', t)))
    img = sorted(set(html.unescape(x) for x in re.findall(r'files/media/(?!styles/)[^"\'\s<>]+\.(?:jpe?g|png|tiff?)', t, re.I)))
    c["no_xml"] += not xml; c["xml"] += len(xml); c["img"] += len(img)
    for path in xml + img:
        L.append({"name": f"{i}_{path.rsplit('/', 1)[1]}", "url": f"{B}/{quote(path)}"})
    if k % 200 == 0: print("pieces", k, dict(c), flush=True)
json.dump(L, open(out.with_suffix(".tmp"), "w"), indent=0)
out.with_suffix(".tmp").rename(out)
print("files", len(L), dict(c))
