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


def test_all_wins_prints_claim(cl):
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_deleting_a_result_downgrades_the_claim(cl):
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    text = cl.render("ours", "confirm")
    assert "NO SOTA CLAIM" in text and "1 not run" in text


def commit_at(cfg, date, msg="c"):
    import os
    env = dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
    subprocess.run(["git", "add", "-A"], cwd=cfg, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg], cwd=cfg, check=True, env=env)


def mark_unusable(cl, declared_date, committed_at, commit=True, reason="ground truth not released"):
    cfg = cl._tmp / "cfg"
    (cfg / "unusable_sets.jsonl").write_text(json.dumps({"eval_set": "setB", "date": declared_date,
                                                         "reason": reason}))
    if commit:
        commit_at(cfg, committed_at)
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()  # we have no result on setB


def first_baseline(cl, *ats):
    with open(cl._tmp / "eval" / "baselines.jsonl", "a") as f:
        for at in ats or ("2026-10-10T00:00:00Z",):
            f.write(json.dumps({"at": at}) + "\n")


def test_unusable_mark_committed_after_first_baseline_is_ignored_even_if_backdated(cl):
    first_baseline(cl)
    mark_unusable(cl, declared_date="2026-10-01", committed_at="2026-11-01T00:00:00Z")  # text says before, git says after
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")


def test_unusable_mark_committed_before_first_baseline_is_accepted(cl):
    first_baseline(cl)
    mark_unusable(cl, declared_date="2099-01-01", committed_at="2026-10-09T00:00:00Z")  # text says 2099, git says before
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_uncommitted_unusable_mark_is_ignored(cl):
    first_baseline(cl)
    mark_unusable(cl, declared_date="2026-10-01", committed_at="", commit=False)
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")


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


def _edit_ned(cl):
    cfg = cl._tmp / "cfg"
    rows = [json.loads(l) for l in (cfg / "competitors.jsonl").read_text().splitlines()]
    rows[0]["ned"] = 0.60  # make the competitor weaker so we look better
    (cfg / "competitors.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    return cfg


def test_editing_a_published_competitor_number_uncommitted_is_detected(cl):
    _edit_ned(cl)
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "edited" in text and "setA/legato" in text


def test_editing_a_published_competitor_number_and_committing_it_is_detected(cl):
    commit_at(_edit_ned(cl), "2026-10-02T00:00:00Z", "tidy")
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "edited" in text and "setA/legato" in text


def test_untouched_competitor_rows_still_allow_the_claim(cl):
    assert "edited" not in cl.render("ours", "confirm")


def test_no_baselines_file_accepts_no_unusable_entry(cl):
    (cl._tmp / "cfg" / "unusable_sets.jsonl").write_text(json.dumps({"eval_set": "setB", "date": "2099-01-01",
                                                                  "reason": "hide it"}))
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    (cl._tmp / "eval" / "baselines.jsonl").unlink()
    assert not (cl._tmp / "eval" / "baselines.jsonl").exists()
    assert cl.valid_unusable() == {}
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "unusable (committed before the first baseline run): none" in text


@pytest.mark.parametrize("reason", ["", None, "   "])
def test_unusable_entry_without_a_reason_is_refused(cl, reason):
    first_baseline(cl)
    mark_unusable(cl, declared_date="2026-10-01", committed_at="2026-10-09T00:00:00Z", reason=reason)
    assert cl.valid_unusable() == {}
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")


def test_unusable_is_judged_against_the_FIRST_baseline_run_not_the_last(cl):  # N41
    first_baseline(cl, "2026-10-01T00:00:00Z", "2026-10-20T00:00:00Z")
    mark_unusable(cl, declared_date="2026-09-01", committed_at="2026-10-10T00:00:00Z")  # between the two runs
    assert cl.valid_unusable() == {}
    assert "NO SOTA CLAIM" in cl.render("ours", "confirm")


def _set_baselines(cl, *rows):
    (cl._tmp / "eval" / "baselines.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


@pytest.mark.parametrize("rows", [[], [gate("unreproduced")], [gate("reproduced", "2026-10-11T00:00:00Z"),
                                                               gate("unreproduced", "2026-10-13T00:00:00Z")]])
def test_reproduced_competitor_without_a_reproduced_gate_verdict_is_refused(cl, rows):  # B13
    _set_baselines(cl, *rows)
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "NO CLAIM: refused" in text
    assert "setB/transcoda" in text and "competitors.jsonl says reproduced" in text


def test_quoted_competitor_with_a_reproduced_verdict_is_a_disagreement(cl):  # B13
    _set_baselines(cl, gate("reproduced"), {"model": "legato", "eval_set": "setA", "status": "reproduced",
                                            "at": "2026-10-12T00:00:00Z"})
    text = cl.render("ours", "confirm")
    assert "NO CLAIM: refused" in text and "setA/legato: competitors.jsonl says quoted" in text


def _stamp(cl, model, eval_set, hash_):
    p = cl._tmp / "eval" / "results" / model / f"{eval_set}.confirm.json"
    r = json.loads(p.read_text())
    r["harness_hash"] = hash_
    p.write_text(json.dumps(r))


def test_results_from_different_harness_versions_are_refused_naming_the_hashes(cl):  # B14
    _stamp(cl, "transcoda", "setB", "bbbb")
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "NO CLAIM: refused" in text
    assert "ours " + cl.harness_hash() in text and "transcoda bbbb" in text and "current " + cl.harness_hash() in text


def test_our_result_from_an_old_harness_is_refused_even_against_a_quoted_number(cl):  # B14
    _stamp(cl, "ours", "setA", "aaaa")
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "ours aaaa" in text


def test_both_results_from_an_old_harness_are_refused_even_if_they_agree(cl):  # B14: same old hash twice
    _stamp(cl, "ours", "setB", "aaaa")
    _stamp(cl, "transcoda", "setB", "aaaa")
    assert "CLAIM: beats every" not in cl.render("ours", "confirm")


def test_quoted_number_is_compared_against_our_ci_not_our_point(cl):  # N40
    # ours averages 0.435 (< 0.44) but swings 34/53 per page: the CI spans 0.44, so it is a tie, not a win
    write_result(cl._tmp, "ours", "setA", [34 if i % 2 else 53 for i in range(40)])
    cell = [c for c in cl.cells("ours", "confirm") if c["eval_set"] == "setA"][0]
    assert cell["ours"] < 0.44 < cell["ours_ci"][1] and cell["verdict"] == "tie", cell
