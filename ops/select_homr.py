"""Per-line selector between our predictions and homr's (docs/reviews/complement_homr_1130.md). No training.
usage: python ops/select_homr.py <our pred dir> <homr musicxml dir> <out pred dir> [--rule bar|t2bar]
  <our pred dir>   .../pred/<set>.tuning with <id>.musicxml next to .../pred/<set>.tuning.jsonl (rows {"page_id","lmx"})
  <out pred dir>   new folder in the scorer's layout: <id>.musicxml (ours or homr's copy per line) + choice.jsonl; refuses to overwrite
rules: bar    take homr only if its LMX has strictly fewer bar-sum violations than ours (ties ours); set-agnostic
       t2bar  also take homr where ours has no tuplet token, homr has one and its violations are <= ours (tuned on OLiMPiC; unchecked on SMB)
Needs data/tools/lmxenv (env LMX_PYTHON) to linearize homr's MusicXML."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import lmx_rewards_145 as L
ours, homr, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rule = sys.argv[sys.argv.index("--rule") + 1] if "--rule" in sys.argv else "bar"
assert rule in ("bar", "t2bar") and not out.exists(), f"bad rule or {out} exists"
LMX_PY = os.environ.get("LMX_PYTHON", "/data/nfs/ruggsea/historical-omr/data/tools/lmxenv/bin/python")
jl = ours.parent / (ours.name + ".jsonl")
our_lmx = {r["page_id"]: r["lmx"] for r in map(json.loads, open(jl)) if "lmx" in r}
tmp = out.parent / (out.name + ".tmp"); tmp.mkdir(parents=True, exist_ok=True)
subprocess.run([LMX_PY, str(Path(__file__).parent / "complement_linearize.py"), str(homr), str(tmp / "homr.jsonl")], check=True)
homr_lmx = {r["page_id"]: r["lmx"] for r in map(json.loads, open(tmp / "homr.jsonl")) if "lmx" in r}
RATIO = re.compile(r"^\d+in\d+$"); ntup = lambda t: sum(bool(RATIO.match(x)) for x in t.split())
rows = []
for f in sorted(ours.glob("*.musicxml")):
    i = f.stem; pick = "ours"
    if i in homr_lmx and i in our_lmx:
        vo, vh = len(L.check(our_lmx[i])["bar_sum"]), len(L.check(homr_lmx[i])["bar_sum"])
        if vh < vo or (rule == "t2bar" and ntup(our_lmx[i]) == 0 and ntup(homr_lmx[i]) > 0 and vh <= vo):
            pick = "homr"
    shutil.copy(homr / f"{i}.musicxml" if pick == "homr" else f, tmp / f"{i}.musicxml")
    rows.append({"page_id": i, "pick": pick})
(tmp / "choice.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows)); (tmp / "homr.jsonl").unlink()
tmp.rename(out)
print(f"{len(rows)} lines, homr picked on {sum(r['pick']=='homr' for r in rows)}; wrote {out}")
