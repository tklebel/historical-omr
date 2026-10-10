"""G11 proofs: all wins -> claim printed; delete one result -> claim downgraded; an 'unusable' entry
dated after the first baseline run is ignored."""
import importlib
import json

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


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    comp = tmp_path / "competitors.jsonl"
    comp.write_text("\n".join(json.dumps(c) for c in [
        {"eval_set": "setA", "competitor": "legato", "ned": 0.44, "kind": "quoted", "source": "paper T2"},
        {"eval_set": "setB", "competitor": "transcoda", "ned": 0.0, "kind": "reproduced", "source": "rerun"},
    ]))
    monkeypatch.setenv("OMR_COMPETITORS", str(comp))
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
