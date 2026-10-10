"""G11 proofs: all wins -> claim printed; delete one result -> claim downgraded; an 'unusable' entry
dated after the first baseline run is ignored."""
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
    p = tmp / "eval" / "results" / model / f"{eval_set}.confirm.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(r))
    return p


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True)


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
    monkeypatch.setenv("OMR_UNUSABLE", str(tmp_path / "unusable.jsonl"))
    import eval.harness as h
    importlib.reload(h)
    import eval.claims as c
    c = importlib.reload(c)
    c._tmp = tmp_path
    write_result(tmp_path, "ours", "setA", [20 + i % 5 for i in range(40)])
    write_result(tmp_path, "ours", "setB", [10 + i % 3 for i in range(40)])
    write_result(tmp_path, "transcoda", "setB", [30 + i % 7 for i in range(40)])
    return c


def test_all_wins_prints_claim(cl):
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_deleting_a_result_downgrades_the_claim(cl):
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    text = cl.render("ours", "confirm")
    assert "NO SOTA CLAIM" in text and "1 not run" in text


def test_late_unusable_entry_is_ignored(cl):
    (cl._tmp / "eval" / "baselines.jsonl").write_text(json.dumps({"at": "2026-10-10T00:00:00Z"}) + "\n")
    (cl._tmp / "unusable.jsonl").write_text(json.dumps({"eval_set": "setB", "date": "2026-11-01",
                                                        "reason": "we lost on it"}))
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")  # cannot hide a set after seeing results
    (cl._tmp / "unusable.jsonl").write_text(json.dumps({"eval_set": "setB", "date": "2026-10-09",
                                                        "reason": "ground truth not released"}))
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_tie_is_not_a_win(cl):
    write_result(cl._tmp, "ours", "setB", [30 + i % 7 for i in range(40)])  # identical to transcoda
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")


def test_slightly_better_but_overlapping_is_a_tie(cl):
    # ours beats transcoda on average by 0.5 symbols/page but swings +-10 per page: CI spans zero
    write_result(cl._tmp, "ours", "setB", [30 + i % 7 + (-10 if i % 2 else 9) for i in range(40)])
    cell = [c for c in cl.cells("ours", "confirm") if c["eval_set"] == "setB"][0]
    assert cell["ours"] < 0.34 and cell["verdict"] == "tie", cell


def test_eval_set_with_no_competitor_row_blocks_the_claim(cl):
    cfg = cl._tmp / "cfg"
    (cfg / "eval_sets.jsonl").write_text("\n".join(json.dumps({"eval_set": n}) for n in ("setA", "setB", "setC")))
    text = cl.render("ours", "confirm")
    assert "NO SOTA CLAIM" in text and "no competitor listed" in text and "setC" in text


def test_deleting_a_competitor_row_cannot_restore_the_claim(cl):
    # a set we lose on gets its competitor row deleted AND is removed from the set list: still refused
    cfg = cl._tmp / "cfg"
    write_result(cl._tmp, "ours", "setB", [40 + i % 3 for i in range(40)])  # we lose on setB
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")
    rows = [json.loads(l) for l in (cfg / "competitors.jsonl").read_text().splitlines()]
    (cfg / "competitors.jsonl").write_text(json.dumps(rows[0]))  # delete the transcoda row
    (cfg / "eval_sets.jsonl").write_text(json.dumps({"eval_set": "setA"}))
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "removed from git history" in text and "transcoda" in text


def test_competitor_row_edit_with_same_key_is_fine(cl):
    cfg = cl._tmp / "cfg"
    rows = [json.loads(l) for l in (cfg / "competitors.jsonl").read_text().splitlines()]
    rows[0]["ned"] = 0.45
    (cfg / "competitors.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_no_baselines_file_accepts_no_unusable_entry(cl):
    (cl._tmp / "unusable.jsonl").write_text(json.dumps({"eval_set": "setB", "date": "2099-01-01",
                                                        "reason": "hide it"}))
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    assert not (cl._tmp / "eval" / "baselines.jsonl").exists()
    assert cl.valid_unusable() == {}
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")
