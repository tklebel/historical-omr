import sys, json
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, ".")
from eval import harness
from train.lmx_target import lmx_to_musicxml
from train.kern_target import musicxml_to_ekern_or_reason, ekern_to_musicxml
B = Path("tmp/band"); kind = sys.argv[1]; name = f"oracle.{kind}-roundtrip"
rows = harness.load_manifest("olimpic-scanned", "tuning")
if (Path("data/eval/results") / name / "olimpic-scanned.tuning.s0.json").exists(): sys.exit(f"{name} exists")
out = B / f"{kind}_xml"; out.mkdir(exist_ok=True)

def one(r):
    p = r["page_id"]; f = out / f"{p}.musicxml"
    if kind == "lmx":
        how = lmx_to_musicxml((B / "lmx" / f"{p}.lmx").read_text(), f)
    else:
        ek, why = musicxml_to_ekern_or_reason(r["gt"])
        how = ("to-ekern failed: " + why) if ek is None else ekern_to_musicxml(ek, f)
    return p, how, f if f.exists() and f.stat().st_size else None

if __name__ == "__main__":
    with Pool(6) as pool:
        res = pool.map(one, rows, chunksize=8)
    files = {p: f for p, h, f in res}; conv = {}
    for p, h, f in res: conv[h] = conv.get(h, 0) + 1
    r = harness.score(name, "olimpic-scanned", "tuning", files, seed_label="s0")
    P = r["pages"]; n = sum(x["numsyms"] for x in P); g = sum(x["gt_numsyms"] for x in P)
    print(json.dumps({"model": name, "omr_ned": r["omr_ned"], "ci95": r["ci95"], "placeholders": r["n_replaced_by_placeholder"],
          "sum_numsyms": n, "sum_gt": g, "ratio": (n - g) / g, "conversion": {k[:100]: v for k, v in conv.items()},
          "failed_lines": sum(f is None for f in files.values())}))
