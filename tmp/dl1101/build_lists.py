"""Build list_fetch lists (2026-11-01): ricercar MEI via wayback CDX, vgmusic NES MIDI from the index page.
usage: PYTHONPATH=$PWD .venv/bin/python tmp/dl1101/build_lists.py"""
import json, re
from urllib.parse import quote, unquote, urljoin
from ingest.polite import Polite

p = Polite()
D = "tmp/dl1101/"

# ricercar: latest 200 snapshot per original .mei URL, raw bytes via the id_ form
cdx = ("https://web.archive.org/cdx/search/cdx?url=ricercar.croatia.cesr.univ-tours.fr/files/original/*"
       "&output=json&fl=timestamp,original,mimetype,statuscode,digest&filter=statuscode:200")
latest = {}
for ts, orig, *_ in p.get(cdx).json()[1:]:
    if orig.endswith(".mei") and ts > latest.get(orig, ("", ""))[0]:
        latest[orig] = (ts, orig)
L = [{"name": o.rsplit("/", 1)[-1], "url": f"https://web.archive.org/web/{ts}id_/{o}"} for ts, o in sorted(latest.values(), key=lambda x: x[1])]
json.dump(L, open(D + "ricercar_mei_list.json", "w"), indent=0)
print("ricercar", len(L))

# vgmusic: every .mid link on the NES index page (one page lists all)
base = "https://www.vgmusic.com/music/console/nintendo/nes/"
hrefs = re.findall(r'href="([^"]+\.mid)"', p.get(base).text, flags=re.I)
seen, V = set(), []
for h in hrefs:
    u = urljoin(base, h)
    if u not in seen:
        seen.add(u)
        V.append({"name": unquote(h.rsplit("/", 1)[-1]), "url": u})
names = [v["name"] for v in V]
assert len(set(names)) == len(names), "duplicate names"
CH = 2000   # chunks: sizing precedes download in list_fetch, so one list of 31k would land nothing for hours
for i in range(0, len(V), CH):
    json.dump(V[i:i + CH], open(D + f"vgmusic_nes_{i // CH:02d}.json", "w"), indent=0)
print("vgmusic", len(V), "chunks", -(-len(V) // CH))
