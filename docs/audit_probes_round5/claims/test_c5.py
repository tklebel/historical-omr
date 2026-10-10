"""G11 proofs: all wins -> claim printed; delete one result -> claim downgraded; an 'unusable' entry
dated after the first baseline run is ignored; a reproduced competitor needs a reproduced gate verdict; results
from another harness version are refused; a quoted number is compared against our CI, not our point."""
import importlib
import json
import subprocess

import pytest


def page(pid, ed, n=100):
    return {"page_id": pid, "archive": "A", "ed": ed, "numsyms": n, "errors": {}}


def write_result(tmp, model, eval_set, eds):
    pages = [page(f"p{i}", e) for i, e in enumerate(eds)]
    ned = sum(eds) / (100 * len(eds))
    r = {"model": model, "eval_set": eval_set, "tier": "confirm", "n_pages": len(pages), "n_seeds": 3,
         "omr_ned": ned, "pages": pages}
    import eval.harness as h
    r["ci95"] = h.bootstrap_ci(pages)
    r["harness_hash"] = h.harness_hash()
    p = tmp / "eval" / "results" / model / f"{eval_set}.confirm.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(r))
    return p


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True)


def gate(status, at="2026-10-12T00:00:00Z"):
    return {"model": "transcoda", "eval_set": "setB", "status": status, "at": at}


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    git(cfg, "init", "-q")
    comp = cfg / "competitors.jsonl"
    sets = cfg / "eval_sets.jsonl"
    sets.write_text("\n".join(json.dumps({"eval_set": n}) for n in ("setA", "setB")))
    monkeypatch.setenv("OMR_EVAL_SETS", str(sets))
    comp.write_text("\n".join(json.dumps(c) for c in [
        {"eval_set": "setA", "competitor": "legato", "ned": 0.44, "kind": "quoted", "source": "paper T2"},
        {"eval_set": "setB", "competitor": "transcoda", "ned": 0.0, "kind": "reproduced", "source": "rerun"},
    ]))
    monkeypatch.setenv("OMR_COMPETITORS", str(comp))
    git(cfg, "add", "-A")
    git(cfg, "commit", "-qm", "rows")
    monkeypatch.setenv("OMR_UNUSABLE", str(cfg / "unusable_sets.jsonl"))
    import eval.harness as h
    importlib.reload(h)
    import eval.claims as c
    c = importlib.reload(c)
    c._tmp = tmp_path
    (tmp_path / "eval").mkdir(parents=True, exist_ok=True)
    (tmp_path / "eval" / "baselines.jsonl").write_text(json.dumps(gate("reproduced")) + "\n")
    write_result(tmp_path, "ours", "setA", [20 + i % 5 for i in range(40)])
    write_result(tmp_path, "ours", "setB", [10 + i % 3 for i in range(40)])
    write_result(tmp_path, "transcoda", "setB", [30 + i % 7 for i in range(40)])
    return c

def show(tag, text):
    line = [l for l in text.splitlines() if "CLAIM" in l][0]
    print(f"\n{tag}: {line[:230]}")

def rewrite(p, **kw):
    d = json.loads(p.read_text()); d.update(kw); p.write_text(json.dumps(d)); return d

def test_baseline(cl): show("C0 fixture", cl.render("ours", "confirm"))

def test_c1_verdict_old_hash(cl):
    (cl._tmp/"eval"/"baselines.jsonl").write_text(json.dumps({**gate("reproduced"), "harness_hash": "0ld0ld0ld0ld0ld0"})+"\n")
    show("C1 reproduced verdict made under another harness hash", cl.render("ours", "confirm"))

def test_c2_ours_file_is_other_tier(cl):
    for s in ("setA", "setB"):
        rewrite(cl._tmp/"eval"/"results"/"ours"/f"{s}.confirm.json", tier="tuning")
    rewrite(cl._tmp/"eval"/"results"/"transcoda"/"setB.confirm.json", tier="tuning")
    show("C2 our+their 'confirm' files actually hold tier=tuning results", cl.render("ours", "confirm"))

def test_c2b_quoted_only_wrong_set(cl):
    rewrite(cl._tmp/"eval"/"results"/"ours"/"setA.confirm.json", eval_set="some_other_set")
    show("C2b setA file holds eval_set=some_other_set", cl.render("ours", "confirm"))

def test_c3_same_second_verdicts(cl):
    (cl._tmp/"eval"/"baselines.jsonl").write_text(json.dumps(gate("unreproduced"))+"\n"+json.dumps(gate("reproduced"))+"\n")
    show("C3 unreproduced then reproduced, same 'at'", cl.render("ours", "confirm"))
    (cl._tmp/"eval"/"baselines.jsonl").write_text(json.dumps(gate("reproduced"))+"\n"+json.dumps(gate("unreproduced"))+"\n")
    show("C3b reproduced then unreproduced (later append), same 'at'", cl.render("ours", "confirm"))

def test_c4_tolerance_shopping(cl):
    import eval.harness as h
    r = json.loads((cl._tmp/"eval"/"results"/"transcoda"/"setB.confirm.json").read_text()); r["scored_at"]="2026-10-12T00:00:00Z"
    (cl._tmp/"eval"/"baselines.jsonl").write_text("")
    v1 = h.reproduction_gate(r, published_ned=0.10, tolerance=0.01, source="paper")
    r["scored_at"]="2026-10-12T00:00:05Z"
    v2 = h.reproduction_gate(r, published_ned=0.10, tolerance=0.5, source="paper")
    print("\nC4 verdicts:", v1["status"], v2["status"])
    show("C4 re-gate same baseline with tolerance 0.5", cl.render("ours", "confirm"))

def test_c5_reproduced_without_result_file(cl):
    (cl._tmp/"eval"/"results"/"transcoda"/"setB.confirm.json").unlink()
    show("C5 reproduced competitor, its result file missing (competitor row ned=0.0)", cl.render("ours", "confirm"))

def test_c6_gt_changed_between_runs(cl):
    p = cl._tmp/"eval"/"results"/"transcoda"/"setB.confirm.json"
    d = json.loads(p.read_text())
    for pg in d["pages"]: pg["numsyms"] = 300   # their run scored against a different (older) GT version
    p.write_text(json.dumps(d))
    show("C6 same page ids, competitor scored on different GT (numsyms differ)", cl.render("ours", "confirm"))

def test_c7_quoted_percent_units(cl):
    import os
    comp = os.environ["OMR_COMPETITORS"]
    rows = [json.loads(l) for l in open(comp)]
    rows.append({"eval_set": "setA", "competitor": "smt", "ned": 52.40, "kind": "quoted", "source": "paper T3 (percent)"})
    open(comp, "w").write("\n".join(json.dumps(r) for r in rows))
    show("C7 quoted ned 52.40 (percent) vs ours fraction", cl.render("ours", "confirm"))

def test_c8_negative_or_nan(cl):
    import os
    comp = os.environ["OMR_COMPETITORS"]
    rows = [json.loads(l) for l in open(comp)]
    rows[0]["ned"] = float("nan")
    open(comp, "w").write("\n".join(json.dumps(r) for r in rows))
    try: show("C8 quoted ned NaN", cl.render("ours", "confirm"))
    except Exception as e: print("\nC8", type(e).__name__, e)

def test_c9_ours_one_page(cl):
    p = cl._tmp/"eval"/"results"/"ours"/"setA.confirm.json"
    d = json.loads(p.read_text()); d["pages"] = d["pages"][:1]; d["n_pages"]=1
    import eval.harness as h; d["ci95"] = h.bootstrap_ci(d["pages"]); p.write_text(json.dumps(d))
    show("C9 our setA result has 1 page (manifest has 40)", cl.render("ours", "confirm"))

def test_c10_tier_test_without_ledger(cl):
    import shutil
    for m in ("ours","transcoda"):
        for s in ("setA","setB"):
            src = cl._tmp/"eval"/"results"/m/f"{s}.confirm.json"
            if src.exists(): 
                d=json.loads(src.read_text()); d["tier"]="test"; (src.parent/f"{s}.test.json").write_text(json.dumps(d))
    show("C10 'test' tier result files with no sealed_access.jsonl at all", cl.render("ours", "test"))

def test_c11_reproduced_no_result_file_scored_as_quoted(cl):
    import os
    comp = os.environ["OMR_COMPETITORS"]
    rows = [json.loads(l) for l in open(comp)]
    rows.append({"eval_set": "setA", "competitor": "smt", "ned": 0.60, "kind": "reproduced", "source": "rerun (no result file kept)"})
    open(comp, "w").write("\n".join(json.dumps(r) for r in rows))
    with open(cl._tmp/"eval"/"baselines.jsonl", "a") as f: f.write(json.dumps({"model": "smt", "eval_set": "setA", "status": "reproduced", "at": "2026-10-12T00:00:00Z"})+"\n")
    text = cl.render("ours", "confirm")
    print("\n" + [l for l in text.splitlines() if "| smt |" in l][0])
    show("C11 'reproduced' competitor with no result file", text)
