"""G11 proofs: all wins -> claim printed; delete one result -> claim downgraded; an 'unusable' entry
dated after the first baseline run is ignored; a reproduced competitor needs a reproduced gate verdict; results
from another harness version are refused; a quoted number is compared against our CI, not our point."""
import importlib
import json
import subprocess

import pytest


def page(pid, ed, n=100):
    return {"page_id": pid, "archive": "A", "song": pid, "ed": ed, "numsyms": n, "errors": {}}


def write_manifest(tmp, eval_set, tier="confirm", n=40):
    p = tmp / "eval" / eval_set / "manifest.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps({"page_id": f"p{i}", "gt": "x", "archive": "A", "tier": tier}) + "\n" for i in range(n)))


def write_result(tmp, model, eval_set, eds, tier="confirm"):
    pages = [page(f"p{i}", e) for i, e in enumerate(eds)]
    ned = sum(eds) / (100 * len(eds))
    r = {"model": model, "eval_set": eval_set, "tier": tier, "n_pages": len(pages), "n_seeds": 3,
         "omr_ned": ned, "pages": pages, "gt_hash": "gt1"}
    import eval.harness as h
    r["ci95"] = h.bootstrap_ci(pages)
    r["harness_hash"] = h.harness_hash()
    p = tmp / "eval" / "results" / model / f"{eval_set}.{tier}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(r))
    return p


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True)


TRANSCODA_EDS = [30 + i % 7 for i in range(40)]
TRANSCODA_NED = sum(TRANSCODA_EDS) / (100 * len(TRANSCODA_EDS))


def gate(status, at="2026-10-12T00:00:00Z", **kw):
    """A complete verdict as reproduction_gate writes it, for the fixture's competitor row and result files."""
    import eval.harness as h
    return {"model": "transcoda", "eval_set": "setB", "status": status, "at": at, "tolerance": 0.05,
            "harness_hash": h.harness_hash(), "published": 0.0, "ours": TRANSCODA_NED, "gt_hash": "gt1", **kw}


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
        {"eval_set": "setB", "competitor": "transcoda", "ned": 0.0, "kind": "reproduced", "tolerance": 0.05, "source": "rerun"},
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
    for name in ("setA", "setB"):
        write_manifest(tmp_path, name)
    write_result(tmp_path, "ours", "setA", [20 + i % 5 for i in range(40)])
    write_result(tmp_path, "ours", "setB", [10 + i % 3 for i in range(40)])
    write_result(tmp_path, "transcoda", "setB", TRANSCODA_EDS)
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


# ---- round 5 ----
def _refused(cl, tier="confirm", needle=""):
    text = cl.render("ours", tier)
    assert "CLAIM: beats every" not in text and "NO CLAIM: refused" in text and needle in text, text
    return text


def _result_path(cl, model, eval_set, tier="confirm"):
    return cl._tmp / "eval" / "results" / model / f"{eval_set}.{tier}.json"


def _rewrite(p, **kw):
    d = json.loads(p.read_text())
    d.update(kw)
    p.write_text(json.dumps(d))


def _add_competitor(cl, **row):
    import os
    path = os.environ["OMR_COMPETITORS"]
    rows = [json.loads(l) for l in open(path)] + [row]
    open(path, "w").write("\n".join(json.dumps(r) for r in rows))


def test_c11_reproduced_competitor_without_result_file_is_refused_not_compared_by_quoted_ned(cl):
    _result_path(cl, "transcoda", "setB").unlink()  # its row says ned 0.0, which we would otherwise beat or not
    _refused(cl, needle="setB/transcoda: reproduced but no result file")


@pytest.mark.parametrize("ned", [52.40, -0.1, 1.01, float("nan"), float("inf")])
def test_c7_a_quoted_ned_outside_zero_one_is_refused_naming_it(cl, ned):
    _add_competitor(cl, eval_set="setA", competitor="smt", ned=ned, kind="quoted", source="paper T3")
    _refused(cl, needle="setA/smt: ned")


def test_c7_boundary_values_zero_and_one_are_fractions(cl):
    _add_competitor(cl, eval_set="setA", competitor="smt", ned=1.0, kind="quoted", source="paper")
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_c3b_a_later_unreproduced_verdict_beats_an_earlier_reproduced_one_by_the_verdicts_own_time(cl):
    # result scored_at ("at") is identical, the verdicts were made at different times, and are on disk in reverse order
    _set_baselines(cl, gate("unreproduced", verdict_at="2026-10-14T00:00:00Z"),
                   gate("reproduced", verdict_at="2026-10-13T00:00:00Z"))
    _refused(cl, needle="has unreproduced")


def test_c3b_same_timestamp_later_line_wins(cl):
    _set_baselines(cl, gate("reproduced"), gate("unreproduced"))
    _refused(cl, needle="has unreproduced")
    _set_baselines(cl, gate("unreproduced"), gate("reproduced"))
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_c4_tolerance_shopping_a_verdict_at_another_tolerance_does_not_count(cl):
    _set_baselines(cl, gate("unreproduced", tolerance=0.05, verdict_at="2026-10-12T00:00:00Z"),
                   gate("reproduced", tolerance=0.5, verdict_at="2026-10-12T00:00:05Z"))
    _refused(cl, needle="has unreproduced")
    _set_baselines(cl, gate("reproduced", tolerance=0.5))  # only a verdict at a tolerance nobody fixed
    _refused(cl, needle="no verdict")


def test_c4_competitor_without_a_fixed_tolerance_is_refused(cl):
    row = {"eval_set": "setB", "competitor": "transcoda", "ned": 0.0, "kind": "reproduced", "source": "rerun"}
    assert "no tolerance fixed" in cl.gate_disagreement(row, [gate("reproduced")])


def test_c4_changing_the_fixed_tolerance_afterwards_is_an_edit(cl):
    cfg = cl._tmp / "cfg"
    rows = [json.loads(l) for l in (cfg / "competitors.jsonl").read_text().splitlines()]
    rows[1]["tolerance"] = 0.5
    (cfg / "competitors.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    _set_baselines(cl, gate("reproduced", tolerance=0.5))
    text = cl.render("ours", "confirm")
    assert "CLAIM: beats every" not in text and "edited" in text and "setB/transcoda" in text


def test_c1_a_reproduced_verdict_under_another_harness_hash_does_not_count(cl):
    _set_baselines(cl, gate("reproduced", harness_hash="0ld0ld0ld0ld0ld0"))
    _refused(cl, needle="no verdict at the current harness hash")
    _set_baselines(cl, {k: v for k, v in gate("reproduced").items() if k != "harness_hash"})  # no hash at all
    _refused(cl, needle="no verdict at the current harness hash")


def test_c2_a_confirm_named_file_holding_another_tier_or_set_or_model_is_refused(cl):
    for field, value in (("tier", "tuning"), ("eval_set", "some_other_set"), ("model", "someone_else")):
        write_result(cl._tmp, "ours", "setA", [20 + i % 5 for i in range(40)])
        _rewrite(_result_path(cl, "ours", "setA"), **{field: value})
        _refused(cl, needle="setA/ours confirm: file holds")


def test_c2_their_reproduced_file_is_checked_by_content_too(cl):
    _rewrite(_result_path(cl, "transcoda", "setB"), tier="tuning")
    _refused(cl, needle="setB/transcoda confirm: file holds")


def test_c9_c10_a_result_over_fewer_pages_than_the_manifest_is_refused(cl):
    import eval.harness as h
    p = _result_path(cl, "ours", "setA")
    d = json.loads(p.read_text())
    d["pages"], d["n_pages"] = d["pages"][:1], 1
    d["ci95"] = h.bootstrap_ci(d["pages"])
    p.write_text(json.dumps(d))
    _refused(cl, needle="file has 1 pages (n_pages 1), manifest has 40")


def test_c9_same_count_but_other_page_ids_is_refused(cl):
    p = _result_path(cl, "ours", "setA")
    d = json.loads(p.read_text())
    d["pages"][0]["page_id"] = "not_in_manifest"
    p.write_text(json.dumps(d))
    _refused(cl, needle="page ids differ")


def test_c9_missing_manifest_is_refused(cl):
    (cl._tmp / "eval" / "setA" / "manifest.jsonl").unlink()
    _refused(cl, needle="manifest has 0")


def _to_test_tier(cl):
    for s in ("setA", "setB"):
        write_manifest(cl._tmp, s, tier="test")
    write_result(cl._tmp, "ours", "setA", [20 + i % 5 for i in range(40)], tier="test")
    write_result(cl._tmp, "ours", "setB", [10 + i % 3 for i in range(40)], tier="test")
    write_result(cl._tmp, "transcoda", "setB", [30 + i % 7 for i in range(40)], tier="test")


def _ledger(cl, *rows):
    (cl._tmp / "eval" / "sealed_access.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def _scored(cl, model, eval_set):
    return {"event": "scored", "model": model, "eval_set": eval_set, "checkpoint_sha256": "x",
            "omr_ned": json.loads(_result_path(cl, model, eval_set, "test").read_text())["omr_ned"]}


def test_c10_test_tier_claim_needs_a_scored_row_in_the_sealed_ledger(cl):
    _to_test_tier(cl)
    _refused(cl, "test", "no matching 'scored' row in sealed_access.jsonl")  # no ledger file at all
    _ledger(cl, _scored(cl, "ours", "setA"), _scored(cl, "ours", "setB"))
    _refused(cl, "test", "setB/transcoda test: no matching 'scored' row")  # a reproduced competitor needs its own row
    _ledger(cl, _scored(cl, "ours", "setA"), _scored(cl, "ours", "setB"), _scored(cl, "transcoda", "setB"))
    assert "CLAIM: beats every" in cl.render("ours", "test")


def test_c10_attempted_or_failed_rows_and_other_numbers_do_not_count(cl):
    _to_test_tier(cl)
    rows = [_scored(cl, "ours", "setA"), _scored(cl, "ours", "setB"), _scored(cl, "transcoda", "setB")]
    _ledger(cl, *[dict(r, event="attempted") for r in rows])
    _refused(cl, "test", "no matching 'scored' row")
    _ledger(cl, *[dict(r, omr_ned=r["omr_ned"] + 0.01) for r in rows])  # file was edited after the look
    _refused(cl, "test", "no matching 'scored' row")


def test_c6_paired_comparison_needs_the_same_gt_hash_in_both_files(cl):
    _rewrite(_result_path(cl, "transcoda", "setB"), gt_hash="gt0")
    _refused(cl, needle="gt_hash missing or different")
    p = _result_path(cl, "transcoda", "setB")
    d = json.loads(p.read_text())
    del d["gt_hash"]
    p.write_text(json.dumps(d))
    _refused(cl, needle="gt_hash missing or different")


def test_c9_empty_result_with_no_manifest_rows_is_not_a_match(cl):
    (cl._tmp / "eval" / "setA" / "manifest.jsonl").write_text("")
    _rewrite(_result_path(cl, "ours", "setA"), pages=[], n_pages=0)
    _refused(cl, needle="manifest has 0")


def test_c10_a_scored_row_of_another_model_or_set_does_not_count(cl):
    _to_test_tier(cl)
    rows = [_scored(cl, "ours", "setA"), _scored(cl, "ours", "setB"), _scored(cl, "transcoda", "setB")]
    _ledger(cl, *[dict(r, model="someone_else") for r in rows])
    _refused(cl, "test", "no matching 'scored' row")
    _ledger(cl, *[dict(r, eval_set="elsewhere") for r in rows])
    _refused(cl, "test", "no matching 'scored' row")


def _regt(cl, gt_hash):
    for model in ("ours", "transcoda"):
        p = _result_path(cl, model, "setB")
        r = json.loads(p.read_text())
        r["gt_hash"] = gt_hash
        p.write_text(json.dumps(r))


def test_g11b_a_reproduced_verdict_made_on_old_ground_truth_does_not_count(cl):  # (a) GT revised, no new gate run
    _regt(cl, "gt2")  # both files rescored on revised GT: they agree with each other, the verdict is still gt1
    _refused(cl, needle="gt_hash")


def test_g11b_a_verdict_without_a_gt_hash_does_not_count(cl):
    _set_baselines(cl, {k: v for k, v in gate("reproduced").items() if k != "gt_hash"})
    _refused(cl, needle="gt_hash")


def test_g11b_b_verdict_made_against_another_published_number_does_not_count(cl):
    _set_baselines(cl, gate("reproduced", published=0.33))
    _refused(cl, needle="published")


def test_g11b_c_competitor_rescored_since_the_verdict_does_not_count(cl):  # 0.599 vs 0.33, same GT
    write_result(cl._tmp, "transcoda", "setB", [59 + i % 3 for i in range(40)])
    text = _refused(cl, needle="score")
    assert "transcoda" in text


def test_g11b_c_verdict_without_a_recorded_score_does_not_count(cl):
    _set_baselines(cl, {k: v for k, v in gate("reproduced").items() if k != "ours"})
    _refused(cl, needle="score")


def test_g11b_c_verdict_harness_hash_must_match_the_result_files(cl):
    p = _result_path(cl, "transcoda", "setB")
    r = json.loads(p.read_text())
    r["harness_hash"] = "0ld0ld0ld0ld0ld0"
    p.write_text(json.dumps(r))
    _refused(cl, needle="harness")


def test_g11b_d_verdict_at_another_tolerance_does_not_count(cl):
    _set_baselines(cl, gate("reproduced", tolerance=0.5))
    _refused(cl)


def test_g11b_clean_complete_fixture_still_claims(cl):
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


# ---- kind "rescored": the competitor's own outputs scored by our harness (its published number came from another
# scorer, so it cannot be a bar); it counts only if a rerun reproduced the published number on the competitor's
# OWN scorer (an "own-scorer" verdict in baselines.jsonl) and the row's ned is its result file's number.

def own(status="reproduced", **kw):
    return {"model": "transcoda", "eval_set": "setB", "status": status, "scorer": "own", "at": "2026-10-12T00:00:00Z",
            "tolerance": 0.03, "published": 0.6576, "ours": 0.6742, **kw}


def _rescored(cl, ned=TRANSCODA_NED, tolerance=0.03, verdicts=None, kind="rescored"):
    cfg = cl.COMPETITORS.parent
    subprocess.run(["rm", "-rf", str(cfg / ".git")], check=True)
    git(cfg, "init", "-q")
    cl.COMPETITORS.write_text("\n".join(json.dumps(c) for c in [
        {"eval_set": "setA", "competitor": "legato", "ned": 0.44, "kind": "quoted", "source": "paper T2"},
        {"eval_set": "setB", "competitor": "transcoda", "ned": ned, "kind": kind, "tolerance": tolerance,
         "source": "their outputs, our harness"}]))
    git(cfg, "add", "-A")
    git(cfg, "commit", "-qm", "rows")
    _set_baselines(cl, *([own()] if verdicts is None else verdicts))


def test_rescored_with_own_scorer_reproduction_and_matching_file_claims(cl):
    _rescored(cl)
    assert "CLAIM: beats every" in cl.render("ours", "confirm")


def test_rescored_is_paired_against_the_result_file(cl):  # theirs better than ours -> a loss, not a quoted compare
    _rescored(cl)
    write_result(cl._tmp, "ours", "setB", [40 + i % 3 for i in range(40)])
    assert "| loss |" in cl.render("ours", "confirm")


@pytest.mark.parametrize("verdicts", [[], [own("unreproduced")], [own(tolerance=0.5)],
                                      [gate("reproduced")],   # a harness verdict is not an own-scorer verdict
                                      [own(), own("unreproduced", at="2026-10-13T00:00:00Z")]])
def test_rescored_without_a_current_own_scorer_reproduction_is_refused(cl, verdicts):
    _rescored(cl, verdicts=verdicts)
    _refused(cl, needle="setB/transcoda: competitors.jsonl says rescored")


def test_rescored_ned_must_equal_its_result_file(cl):
    _rescored(cl, ned=0.6576)   # the published number typed in instead of our harness's
    _refused(cl, needle="result file")


def test_rescored_without_result_file_is_refused(cl):
    _rescored(cl)
    _result_path(cl, "transcoda", "setB").unlink()
    _refused(cl, needle="no result file")


def test_an_own_scorer_verdict_does_not_count_for_a_reproduced_row(cl):
    _set_baselines(cl, dict(gate("reproduced"), scorer="own"))
    _refused(cl, needle="says reproduced")


def test_an_unknown_kind_is_refused(cl):  # e.g. "measured": no rule says when it counts, so it never does
    _rescored(cl, kind="measured")
    _refused(cl, needle="unknown kind")


def test_claim_line_names_its_tier(cl):
    """Issue #16: a claim made on the tuning or confirm tier must not read like a test-tier claim."""
    (line,) = [l for l in cl.render("ours", "confirm").splitlines() if l.startswith("CLAIM:")]
    assert line.endswith("Tier: confirm.")
    (cl._tmp / "eval" / "results" / "ours" / "setB.confirm.json").unlink()
    (line,) = [l for l in cl.render("ours", "confirm").splitlines() if l.startswith("NO SOTA CLAIM:")]
    assert line.endswith("Tier: confirm.")
