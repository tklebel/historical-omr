import json, sys
sys.path.insert(0, "tests")
from test_g11_claims import cl, write_result, git  # noqa
def _stamp(tmp, model, s, hh, n_seeds=None):
    p = tmp / "eval" / "results" / model / f"{s}.confirm.json"; r = json.loads(p.read_text()); r["harness_hash"] = hh
    if n_seeds: r["n_seeds"] = n_seeds
    p.write_text(json.dumps(r))
def test_probe_hash_mismatch(cl):
    _stamp(cl._tmp, "ours", "setB", "aaaa"); _stamp(cl._tmp, "transcoda", "setB", "bbbb"); _stamp(cl._tmp, "ours", "setA", "aaaa", n_seeds=1)
    out = cl.render("ours", "confirm"); print("\nHASH-MISMATCH:", [l for l in out.splitlines() if "CLAIM" in l or "setB" in l])
def test_probe_unreproduced_baseline(cl):
    (cl._tmp / "eval" / "baselines.jsonl").write_text(json.dumps({"model": "transcoda", "eval_set": "setB", "status": "unreproduced", "ours": 0.35, "published": 0.05, "at": "2026-10-10T00:00:00Z"}) + "\n")
    out = cl.render("ours", "confirm"); print("\nUNREPRODUCED:", [l for l in out.splitlines() if "CLAIM" in l or "setB" in l])
