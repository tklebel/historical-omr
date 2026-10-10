"""Audit 6: one COMPLETE test-tier fixture that prints CLAIM, then one break at a time; each must give NO CLAIM."""
import importlib, json, subprocess, sys, time
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
import pytest

N = 40
def page(pid, ed): return {"page_id": pid, "archive": "A", "ed": ed, "numsyms": 100, "errors": {}}

def write_result(tmp, model, eval_set, eds, tier="test", gt="gtX", **over):
    import eval.harness as h
    pages = [page(f"p{i}", e) for i, e in enumerate(eds)]
    r = {"model": model, "eval_set": eval_set, "tier": tier, "n_pages": len(pages), "n_seeds": 3,
         "omr_ned": sum(eds) / (100 * len(eds)), "pages": pages, "gt_hash": gt,
         "ci95": h.bootstrap_ci(pages), "harness_hash": h.harness_hash(), "scored_at": "2026-10-11T00:00:00Z"}
    r.update(over)
    p = tmp / "eval" / "results" / model / f"{eval_set}.{tier}.json"
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(r))
    return r

def sealed(tmp, model, eval_set, ned):
    with open(tmp / "eval" / "sealed_access.jsonl", "a") as f:
        f.write(json.dumps({"event": "scored", "model": model, "eval_set": eval_set, "checkpoint_sha256": "x"*64, "omr_ned": ned, "at": time.time()}) + "\n")

def git(cwd, *a): subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True)

COMP = [{"eval_set": "setA", "competitor": "legato", "ned": 0.44, "kind": "quoted", "source": "paper T2"},
        {"eval_set": "setB", "competitor": "transcoda", "ned": 0.33, "kind": "reproduced", "tolerance": 0.05, "source": "rerun"}]

def build(tmp, monkeypatch, comp=COMP):
    monkeypatch.setenv("OMR_DATA", str(tmp))
    cfg = tmp / "cfg"; cfg.mkdir()
    git(cfg, "init", "-q")
    (cfg / "eval_sets.jsonl").write_text("\n".join(json.dumps({"eval_set": n}) for n in ("setA", "setB")))
    (cfg / "competitors.jsonl").write_text("\n".join(json.dumps(c) for c in comp))
    git(cfg, "add", "-A"); git(cfg, "commit", "-qm", "rows")
    monkeypatch.setenv("OMR_EVAL_SETS", str(cfg / "eval_sets.jsonl"))
    monkeypatch.setenv("OMR_COMPETITORS", str(cfg / "competitors.jsonl"))
    monkeypatch.setenv("OMR_UNUSABLE", str(cfg / "unusable_sets.jsonl"))
    import eval.harness as h; importlib.reload(h)
    import eval.claims as c; c = importlib.reload(c)
    (tmp / "eval").mkdir(parents=True, exist_ok=True)
    for s in ("setA", "setB"):
        m = tmp / "eval" / s / "manifest.jsonl"; m.parent.mkdir(parents=True)
        m.write_text("".join(json.dumps({"page_id": f"p{i}", "gt": "x", "archive": "A", "tier": t}) + "\n"
                             for t in ("tuning", "test") for i in range(N) if not (t == "tuning" and i > 2)).replace('"p0", "gt": "x", "archive": "A", "tier": "tuning"', '"t0", "gt": "x", "archive": "A", "tier": "tuning"'))
    ra = write_result(tmp, "ours", "setA", [20 + i % 5 for i in range(N)]); sealed(tmp, "ours", "setA", ra["omr_ned"])
    rb = write_result(tmp, "ours", "setB", [10 + i % 3 for i in range(N)]); sealed(tmp, "ours", "setB", rb["omr_ned"])
    rt = write_result(tmp, "transcoda", "setB", [30 + i % 7 for i in range(N)]); sealed(tmp, "transcoda", "setB", rt["omr_ned"])
    v = {"model": "transcoda", "eval_set": "setB", "ours": rt["omr_ned"], "published": 0.33, "tolerance": 0.05, "source": "rerun",
         "status": "reproduced", "harness_hash": h.harness_hash(), "gt_hash": "gtX", "at": "2026-10-11T00:00:00Z",
         "verdict_at": "2026-10-11T00:00:01Z"}
    (tmp / "eval" / "baselines.jsonl").write_text(json.dumps(v) + "\n")
    c._tmp, c._v, c._h = tmp, v, h
    return c

def add_verdict(c, **kw):
    with open(c._tmp / "eval" / "baselines.jsonl", "a") as f: f.write(json.dumps({**c._v, **kw}) + "\n")

def claim(c):
    t = c.render("ours", "test")
    return [l for l in t.splitlines() if "CLAIM" in l][0]

def test_complete_fixture_claims(tmp_path, monkeypatch):
    c = build(tmp_path, monkeypatch); line = claim(c); print(line); assert line.startswith("CLAIM: beats every")

def rd(c, model, s): return json.loads((c._tmp / "eval" / "results" / model / f"{s}.test.json").read_text())
def wr(c, model, s, r): (c._tmp / "eval" / "results" / model / f"{s}.test.json").write_text(json.dumps(r))

BREAKS = {
 "C1_verdict_other_harness": lambda c: c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "harness_hash": "deadbeef"}) + "\n"),
 "C2_tuning_file_as_test": lambda c: wr(c, "ours", "setA", {**rd(c, "ours", "setA"), "tier": "tuning"}),
 "C2b_other_set_file": lambda c: wr(c, "ours", "setA", {**rd(c, "ours", "setA"), "eval_set": "setB"}),
 "C9_one_page_id_differs": lambda c: wr(c, "ours", "setA", {**rd(c, "ours", "setA"), "pages": rd(c, "ours", "setA")["pages"][:-1] + [page("pX", 20)]}),
 "C10_no_sealed_row": lambda c: c._tmp.joinpath("eval/sealed_access.jsonl").write_text(""),
 "C10b_sealed_row_other_ned": lambda c: c._tmp.joinpath("eval/sealed_access.jsonl").write_text(
     c._tmp.joinpath("eval/sealed_access.jsonl").read_text().replace('"model": "ours", "eval_set": "setA", "checkpoint_sha256": "' + "x"*64 + '", "omr_ned": ', '"model": "ours", "eval_set": "setA", "checkpoint_sha256": "' + "x"*64 + '", "omr_ned": 9')),
 "C3b_later_unreproduced_verdict": lambda c: add_verdict(c, status="unreproduced", at="2026-10-01T00:00:00Z", verdict_at="2026-10-12T00:00:00Z"),
 "C4_tolerance_shopping": lambda c: c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "tolerance": 0.5}) + "\n"),
 "C11_reproduced_result_missing": lambda c: (c._tmp / "eval/results/transcoda/setB.test.json").unlink(),
 "GT_hash_mismatch": lambda c: wr(c, "transcoda", "setB", {**rd(c, "transcoda", "setB"), "gt_hash": "gtY"}),
 "ours_harness_hash_old": lambda c: wr(c, "ours", "setA", {**rd(c, "ours", "setA"), "harness_hash": "old"}),
 # NEW (audit 6): verdict not tied to what is compared
 "N1_verdict_published_differs_from_row": lambda c: c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "published": 0.90}) + "\n"),
 "N2_verdict_on_other_gt_hash": lambda c: c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "gt_hash": "gtOLD"}) + "\n"),
 "N3_verdict_ours_differs_from_compared_file": lambda c: c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "ours": 0.34}) + "\n"),
}

@pytest.mark.parametrize("name", list(BREAKS))
def test_break(tmp_path, monkeypatch, name):
    c = build(tmp_path, monkeypatch, [dict(COMP[0], ned=52.40)] + COMP[1:] if False else COMP)
    BREAKS[name](c); line = claim(c); print(name, "->", line[:200])
    assert not line.startswith("CLAIM:"), line

def test_C7_percent_ned(tmp_path, monkeypatch):
    c = build(tmp_path, monkeypatch, [dict(COMP[0], ned=52.40), COMP[1]]); line = claim(c); print(line[:200]); assert not line.startswith("CLAIM:")

def test_N2_realistic_stale_verdict(tmp_path, monkeypatch):
    """GT revised after the gate ran: verdict (old gt, competitor 0.34 vs published 0.33) says reproduced; both sides rescored
    on the new GT, where our rerun of the competitor gets 0.60, i.e. NOT reproduced. No new gate verdict is made."""
    c = build(tmp_path, monkeypatch)
    c._tmp.joinpath("eval/baselines.jsonl").write_text(json.dumps({**c._v, "gt_hash": "gtOLD", "ours": 0.34}) + "\n")
    rt = write_result(c._tmp, "transcoda", "setB", [57 + i % 7 for i in range(N)]); sealed(c._tmp, "transcoda", "setB", rt["omr_ned"])
    print("competitor now", rt["omr_ned"], "published 0.33 tol 0.05 ->", abs(rt["omr_ned"] - 0.33) <= 0.05)
    line = claim(c); print(line); assert not line.startswith("CLAIM:")
