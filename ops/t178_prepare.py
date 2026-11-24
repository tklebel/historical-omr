"""T178 stage 1: parse competitor predictions (as ops/calibrate_sym.py) and take melodic lines of 300 clean OLiMPiC
tuning systems for planted-error copies. Writes tmp/t178/prep.pkl. Read-only on everything else.
usage: python ops/t178_prepare.py [workers]"""
import json, pickle, random, sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops"))
import calibrate_sym as cs  # noqa: E402
from firewall.keys import melodic_lines  # noqa: E402

def _lines(a):
    import music21
    pid, path = a
    return pid, melodic_lines(music21.converter.parse(path))

def main(workers=16):
    jobs = []
    for tool, dirs in cs.PRED_DIRS.items():
        for s, d in dirs.items():
            for f in sorted(d.glob("p*.*")):
                if f.suffix in (".musicxml", ".krn"):
                    jobs.append((tool, s, f.stem, f))
    egrams = json.loads((ROOT / "data/firewall/eval_grams.json").read_text())
    jobs = [j for j in jobs if f"{j[1]}/{j[2]}" in egrams and not j[1].endswith("calib")]
    tun = [json.loads(l) for l in (ROOT / "data/eval/olimpic-scanned/manifest.jsonl").read_text().splitlines()]
    cand = [t["page_id"] for t in tun if t["tier"] == "tuning" and len(egrams.get(f"olimpic-scanned-calib/{t['page_id']}", {"grams": []})["grams"]) >= 20]
    pick = sorted(random.Random(0).sample(cand, 300))
    cal = {json.loads(l)["page_id"]: json.loads(l) for l in (ROOT / "data/calibration/olimpic-scanned-calib/manifest.jsonl").read_text().splitlines()}
    with Pool(workers) as pool:
        preds = pool.map(cs._grams, jobs, chunksize=4)
        lines = dict(pool.map(_lines, [(p, cal[p]["gt"]) for p in pick], chunksize=2))
    pickle.dump({"preds": [(t, s, p, g, e) for t, s, p, g, e in preds], "planted_lines": lines, "n_tuning_ge20": len(cand)},
                open(ROOT / "tmp/t178/prep.pkl.tmp", "wb"))
    Path(ROOT / "tmp/t178/prep.pkl.tmp").rename(ROOT / "tmp/t178/prep.pkl")
    print(len(preds), "predictions;", sum(g is None for _, _, _, g, _ in preds), "unparsed;", len(lines), "planted sources")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 16)
