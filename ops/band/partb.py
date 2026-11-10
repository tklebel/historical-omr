import sys, json, collections
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "ops/band")
from classes import count
from train.lmx_target import lmx_to_musicxml
rows = [json.loads(l) for l in open("data/eval/olimpic-scanned/manifest.jsonl")]
tun = [r for r in rows if r["tier"] == "tuning"]
sel = tun[::70]
B = Path("tmp/band/zeus_lenient_xml"); B.mkdir(exist_ok=True)
zp = {json.loads(l)["page_id"]: json.loads(l) for l in open("data/runs/zeus-olimpic-1.0/pred/olimpic-scanned.tuning.jsonl")}
tot = {k: collections.Counter() for k in ("GT", "Zeus", "SMT256k s0", "Oracle LMX")}
miss = collections.Counter()
for r in sel:
    p = r["page_id"]
    how = lmx_to_musicxml(zp[p]["lmx"], B / f"{p}.musicxml", strict=False)
    files = {"GT": r["gt"], "Zeus": B / f"{p}.musicxml" if how == "ok" else None, "Oracle LMX": f"tmp/band/lmx_xml/{p}.musicxml", "SMT256k s0": f"data/runs/lenient/matched.s0/pred/olimpic-scanned.tuning/{p}.musicxml"}
    for k, f in files.items():
        if f is None: miss[k] += 1; continue
        tot[k].update(count(str(f)))
print("pages:", [r["page_id"] for r in sel], "missing predictions:", dict(miss))
keys = sorted(set().union(*tot.values()), key=lambda k: -tot["GT"][k])
print(f"{'class':42s}{'GT':>7s}{'Oracle':>8s}{'O/GT':>7s}{'Zeus':>7s}{'Z/GT':>7s}{'SMT s0':>8s}{'S/GT':>7s}")
for k in keys + ["TOTAL"]:
    g, o, z, s = (sum(t.values()) if k == "TOTAL" else t[k] for t in (tot["GT"], tot["Oracle LMX"], tot["Zeus"], tot["SMT256k s0"]))
    d = lambda a: a / g if g else float("nan")
    print(f"{k:42s}{g:7d}{o:8d}{d(o):7.3f}{z:7d}{d(z):7.3f}{s:8d}{d(s):7.3f}")
