"""T203 STRATA. Fetch IMSLP work-page text (api.php action=parse, METADATA only, no file/scan request) through ingest/polite.py
for tuning songs whose IMSLP file id is in no cached page. Cache: data/strata/imslp_cache/<title>.json. Resumable."""
import sys, os, json, csv, urllib.parse, yaml
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
from ingest.polite import Polite
R = "/data/nfs/ruggsea/historical-omr/"; C = R + "data/strata/imslp_cache/"
y = yaml.safe_load(open(R + "data/raw/git/olimpic-icdar24/app/datasets/splits/data/dev_scores.yaml"))
todo = [l.split()[0] for l in open(R + "data/strata/need_fetch.txt")]
p = Polite()
def api(**kw):
    kw["format"] = "json"; r = p.get("https://imslp.org/api.php?" + urllib.parse.urlencode(kw)); return r.json()
def cands(path, name):
    comp, setn, _ = path.split("/", 2)
    comp = comp.replace("_", " "); setn = setn.replace("_", " ")
    return [f"{name} ({comp})"] if setn.strip() == "" or setn == "" else [f"{setn} ({comp})", f"{name} ({comp})"]
out = {}
for s in todo:
    d = y[int(s)]; fid = d["imslp"].lstrip("#"); got = None; tried = []
    for t in cands(d["path"], d["name"]):
        f = C + urllib.parse.quote(t, safe="") + ".json"; tried.append(t)
        if os.path.exists(f): got = (t, f); break
        j = api(action="parse", page=t, prop="text", redirects=1)
        if "parse" in j:
            tmp = f + ".tmp"; json.dump({"title": j["parse"]["title"], "text": j["parse"]["text"]["*"]}, open(tmp, "w")); os.replace(tmp, f); got = (t, f); break
    if not got:   # fallback: title search
        j = api(action="query", list="search", srsearch=f'intitle:"{d["path"].split("/")[1].replace("_"," ")}" {d["path"].split("/")[0].split(",")[0]}', srlimit=3)
        tried.append("search:" + json.dumps([h["title"] for h in j.get("query", {}).get("search", [])]))
    out[s] = {"imslp": fid, "tried": tried, "page": got[0] if got else None}
    print(s, fid, out[s], flush=True)
json.dump(out, open(R + "data/strata/imslp_fetch_log.json", "w"), indent=1)
