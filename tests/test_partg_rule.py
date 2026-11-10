"""Part G win rule (eval/partg_verdict.py). Every threshold is pinned just inside and just outside; each clause blocks a win on its own;
the refusals (seed count, hashes, line ids, songs, duplicates, hardware, family batch, k, types) are tested.
Synthetic results: 80 lines, 40 songs, two lines per song."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import eval.partg_verdict as pv  # noqa: E402
from eval.harness import HarnessRefused  # noqa: E402

H = dict(harness_hash="h", eval_set="e", tier="t", gt_hash="g")


def res(ned, ratio=1.0, failed=0, hit=0, ids="p", h="h", noise=0.0, seed="s0", model="m", replaced=0, batch=4, **over):
    """ned = OMR-NED of the result (ed = ned * numsyms per line); ratio = predicted/GT symbols (gt 1000 per line, numsyms = both scores).
    noise > 0 alternates the per-song ed up and down by noise so the song-level CI has width."""
    gt, pred = 1000, round(1000 * ratio)
    pages = [{"page_id": f"{ids}{s}_{k}", "song": f"s{s}", "ed": (ned + (noise if s % 2 else -noise)) * (gt + pred), "numsyms": gt + pred, "gt_numsyms": gt}
             for s in range(40) for k in range(2)]
    return {**H, "harness_hash": h, "model": model, "seed_label": seed, "pages": pages, "omr_ned": ned, "n_failed_lines": failed,
            "n_replaced_by_placeholder": replaced, "hit_max_len": hit, "decode_batch": batch, **over}


def three(**kw):
    return [res(seed=f"s{i}", **kw) for i in range(3)]


def v(cand_kw, inc_kw=None, k=1, **kw):
    return pv.verdict(three(**cand_kw), three(**(inc_kw or dict(ned=0.30))), k, **kw)


def side(neds, **kw):
    """3 results with the given NEDs and per-seed overrides (lists via kw 'each')."""
    each = kw.pop("each", [{}, {}, {}])
    return [res(ned=n, seed=f"s{i}", **kw, **each[i]) for i, n in enumerate(neds)]


def test_clear_win():
    r = v(dict(ned=0.20))
    assert r["win"] is True and r["failed_clauses"] == []


@pytest.mark.parametrize("cand,win", [(0.2799, True), (0.2800, True), (0.2801, False)])   # gap 0.0201 / 0.0200 (inclusive) / 0.0199
def test_gap_threshold(cand, win):
    assert v(dict(ned=cand))["win"] is win


@pytest.mark.parametrize("cand,win", [(0.2699, True), (0.2700, True), (0.2701, False)])   # after more than 30 candidates the gap needed is 0.03
def test_gap_threshold_after_30_candidates(cand, win):
    assert v(dict(ned=cand), k=31)["win"] is win
    assert v(dict(ned=0.2750), k=30)["win"] is True      # exactly 30 candidates still needs only 0.02


def test_best_of_k_gain_blocks():
    inc = [res(ned=0.30 + d, seed=f"s{i}") for i, d in enumerate((-0.05, 0.0, 0.05))]   # seed sd 0.05: gain at k=20 is 0.05*sqrt(2 ln 20) = 0.1224
    cand = three(ned=0.20)
    assert pv.verdict(cand, inc, 20)["failed_clauses"] == ["best_of_k"]
    assert pv.verdict(cand, inc, 2)["win"] is True        # gain 0.0589 < gap 0.10


def test_gap_equal_to_selection_gain_is_not_blocked(monkeypatch):
    monkeypatch.setattr(pv.statistics, "stdev", lambda xs: 0.01)    # selection gain = 0.01 * sqrt(2 * 0.5) = 0.01 exactly
    monkeypatch.setattr(pv.math, "log", lambda x: 0.5)
    monkeypatch.setattr(pv, "GAP", 0.005)
    r = v(dict(ned=0.29), k=2)
    assert r["gap"] == 0.01 and r["selection_gain"] == 0.01 and "best_of_k" not in r["failed_clauses"]
    monkeypatch.setattr(pv.statistics, "stdev", lambda xs: 0.0100001)
    assert "best_of_k" in v(dict(ned=0.29), k=2)["failed_clauses"]


@pytest.mark.parametrize("upper,blocked", [(-1e-9, False), (0.0, True), (1e-9, True)])   # exactly 0 is not a win
def test_ci_upper_boundary(monkeypatch, upper, blocked):
    monkeypatch.setattr(pv, "paired_bootstrap", lambda a, b: {"delta": -0.05, "ci95": [-0.1, upper]})
    assert ("ci" in v(dict(ned=0.20))["failed_clauses"]) is blocked


@pytest.mark.parametrize("ratio,win", [(0.970, True), (0.969, False), (1.030, True), (1.031, False)])
def test_symbol_ratio_band(ratio, win):
    r = v(dict(ned=0.20, ratio=ratio))
    assert r["win"] is win and (win or r["failed_clauses"] == ["symbol_ratio"])


def test_ratio_is_of_the_candidate_not_the_incumbent():
    r = v(dict(ned=0.20, ratio=1.0), dict(ned=0.30, ratio=0.5))
    assert r["win"] is True


# slack: summed over the three seeds, on top of a NON-ZERO incumbent count (failed + placeholder / hit_max_len)
INC_FAIL = [dict(failed=2, replaced=0), dict(failed=0, replaced=1), dict(failed=1, replaced=0)]    # 4 in all
CAND_OK = [dict(failed=3, replaced=0), dict(failed=3, replaced=1), dict(failed=2, replaced=0)]     # 9 = 4 + 5
CAND_BAD = [dict(failed=3, replaced=0), dict(failed=3, replaced=1), dict(failed=3, replaced=0)]    # 10


@pytest.mark.parametrize("cand_kw,win", [(CAND_OK, True), (CAND_BAD, False)])
def test_failed_conversion_slack_summed_with_incumbent(cand_kw, win):
    r = pv.verdict(side([0.2] * 3, each=cand_kw), side([0.3] * 3, each=INC_FAIL), 1)
    assert r["failed"] == [sum(c["failed"] + c["replaced"] for c in cand_kw), 4]
    assert r["win"] is win and (win or r["failed_clauses"] == ["failed_conversion"])


def test_placeholders_are_counted_as_failures():
    cand = side([0.2] * 3, each=[dict(replaced=0), dict(replaced=0), dict(replaced=6)])
    r = pv.verdict(cand, three(ned=0.3), 1)
    assert r["failed"] == [6, 0] and r["failed_clauses"] == ["failed_conversion"]


INC_HIT = [dict(hit=1), dict(hit=0), dict(hit=2)]       # 3 in all
@pytest.mark.parametrize("cand_hit,win", [([3, 3, 2], True), ([3, 3, 3], False)])     # limit 3 + 5 = 8; the max over seeds would be 3 either way
def test_hit_max_len_slack_summed_with_incumbent(cand_hit, win):
    r = pv.verdict(side([0.2] * 3, each=[dict(hit=h) for h in cand_hit]), side([0.3] * 3, each=INC_HIT), 1)
    assert r["hit_max_len"] == [sum(cand_hit), 3]
    assert r["win"] is win and (win or r["failed_clauses"] == ["hit_max_len"])


def test_ci_including_zero_blocks():
    r = pv.verdict(three(ned=0.28, noise=0.12), three(ned=0.30), 1)       # mean gap 0.02, per-song swings of 0.12 widen the CI past 0
    assert r["win"] is False and r["failed_clauses"] == ["ci"]


def test_pooling_uses_all_three_seeds():
    r = pv.verdict(side([0.10, 0.30, 0.50]), three(ned=0.30, model="n"), 1)     # mean 0.30 = incumbent; seed 0 alone would be a clear win
    assert abs(r["gap"]) < 1e-9 and "ci" in r["failed_clauses"] and r["ci95_delta"][1] >= 0      # the CI is built from the pooled lines, not seed 0


def test_refusals():
    with pytest.raises(ValueError):                                  # 2 seeds
        pv.verdict(three(ned=0.2)[:2], three(ned=0.3), 1)
    with pytest.raises(ValueError):                                  # more than 3: choose the 3 seeds before looking
        pv.verdict(three(ned=0.2) + [res(ned=0.2, seed="s3")], three(ned=0.3), 1)
    with pytest.raises(ValueError):                                  # seeds with different hashes
        pv.verdict(side([0.2] * 3, each=[{}, {}, dict(h="x")]), three(ned=0.3), 1)
    with pytest.raises(HarnessRefused):                              # candidate and incumbent under different hashes
        pv.verdict(three(ned=0.2, h="x"), three(ned=0.3), 1)
    with pytest.raises(ValueError):                                  # seeds with different line ids
        pv.verdict(side([0.2] * 3, each=[{}, {}, dict(ids="q")]), three(ned=0.3), 1)
    with pytest.raises(ValueError):                                  # different hardware class
        v(dict(ned=0.2), inc_kw=dict(ned=0.3), hardware=("H100", "L40S"))
    bad = three(ned=0.2)
    del bad[0]["hit_max_len"]
    with pytest.raises(KeyError):                                    # a missing count is never defaulted
        pv.verdict(bad, three(ned=0.3), 1)


@pytest.mark.parametrize("over", [dict(gt_hash="other"), dict(tier="confirm"), dict(eval_set="other")])
def test_seeds_must_share_gt_hash_tier_eval_set(over):
    with pytest.raises(ValueError):
        pv.verdict(side([0.2] * 3, each=[{}, {}, over]), three(ned=0.3), 1)


def test_seeds_must_share_the_song_assignment():
    other = res(ned=0.2, seed="s2")
    for p in other["pages"]:
        p["song"] = "s" + str((int(p["song"][1:]) + 1) % 40)         # same line ids, other songs
    with pytest.raises(ValueError):
        pv.verdict([res(ned=0.2), res(ned=0.2, seed="s1"), other], three(ned=0.3), 1)


def test_duplicate_seed_on_a_side_refused():
    with pytest.raises(ValueError):                                  # same model + seed label + ed twice
        pv.verdict([res(ned=0.2), res(ned=0.2), res(ned=0.2, seed="s2")], three(ned=0.3), 1)
    with pytest.raises(ValueError):                                  # same model + seed label, other numbers
        pv.verdict([res(ned=0.2), res(ned=0.21), res(ned=0.2, seed="s2")], three(ned=0.3), 1)


def test_same_result_on_both_sides_refused():
    shared = three(ned=0.2)
    with pytest.raises(ValueError):
        pv.verdict(shared, [shared[0], res(ned=0.2, seed="x1", model="n"), res(ned=0.2, seed="x2", model="n")], 1)


@pytest.mark.parametrize("bad", [-50, True, 1.5, "3", None])
@pytest.mark.parametrize("key", ["hit_max_len", "n_failed_lines", "n_replaced_by_placeholder"])
def test_counts_are_non_negative_ints(key, bad):
    cand = three(ned=0.2)
    cand[1][key] = bad
    with pytest.raises(ValueError):
        pv.verdict(cand, three(ned=0.3), 1)


@pytest.mark.parametrize("fam,batches,refused", [(("smt", "smt"), (4, 8), True), (("smt", "smt"), (4, 4), False), (("smt", "vlm"), (48, 4), False),
                                                  (("smt", "smt"), (4, None), True), (("smt", "smt"), (None, None), True), (("smt", "vlm"), (None, 4), False)])
def test_decode_batch_compared_within_a_family_only(fam, batches, refused):
    cand, inc = three(ned=0.2, batch=batches[0]), three(ned=0.3, batch=batches[1])
    if refused:
        with pytest.raises(ValueError):
            pv.verdict(cand, inc, 1, family=fam)
    else:
        r = pv.verdict(cand, inc, 1, family=fam)
        assert r["decode_batch"] == [[batches[0]] * 3, [batches[1]] * 3]


def test_decode_batch_parsed_from_log(tmp_path):
    f = tmp_path / "decode.log"
    f.write_text("loading\nEXIT_CODE 0 (batch 4, fresh decode)\n")
    assert pv.decode_batch(f) == 4
    f.write_text("EXIT_CODE 0 (batch-4 re-decode of the first 624 pages)\n")
    assert pv.decode_batch(f) == 4
    f.write_text("warn\n48 / 1396\n96 / 1396\nEXIT_CODE 0\n")     # SMT logs only show progress; the first step is the batch
    assert pv.decode_batch(f) == 48
    f.write_text("nothing to see\n")
    assert pv.decode_batch(f) is None


# ---- from_spec / load_side over files
def write_side(tmp, name, neds, model="m", hw="NVIDIA H100", log="EXIT_CODE 0 (batch 4, fresh decode)\n", stdout_over=None, each=None, family="vlm"):
    seeds = []
    for i, n in enumerate(neds):
        r = res(ned=n, seed=f"s{i}", model=model, **(each[i] if each else {}))
        d = tmp / name / f"s{i}"
        d.mkdir(parents=True)
        out = {k: r[k] for k in ("hit_max_len", "n_failed_lines")}
        rr = {k: x for k, x in r.items() if k not in ("hit_max_len", "n_failed_lines", "decode_batch")}
        (d / "result.json").write_text(json.dumps(rr))
        (d / "score.stdout").write_text("noise\n" + json.dumps({"model": model, "omr_ned": n, **out, **(stdout_over or {})}) + "\n")
        (d / "manifest.json").write_text(json.dumps({"hardware": hw}))
        (d / "decode.log").write_text(log)
        seeds.append({"result": str(d / "result.json"), "stdout": str(d / "score.stdout")})
    return {"family": family, "seeds": seeds}


def ledger(tmp, models, h="h", extra=()):
    """score rows for models under hash h, a row of another hash, then any extra lines (dicts)."""
    p = tmp / "ledger.jsonl"
    rows = [{"model": m, "seed": "", "harness_hash": h} for m in models] + [{"model": "old", "harness_hash": "zzz"}] + list(extra)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return p


def role(model, h="h", r="oracle"):
    return {"event": "role", "model": model, "harness_hash": h, "role": r, "at": 1.0}


@pytest.fixture
def specs(tmp_path):
    spec = {"candidate": write_side(tmp_path, "c", [0.2] * 3, model="mc"), "incumbent": write_side(tmp_path, "i", [0.28, 0.30, 0.32], model="mi")}
    return spec, ledger(tmp_path, ["mc", "mi", "a", "b", "c", "c"])        # 5 distinct under "h"; the old-hash row does not count


def run(spec, led, **kw):
    return pv.from_spec(spec, ledger=led, current_hash="h", **kw)


def test_k_is_computed_from_the_tuning_ledger(specs):
    spec, led = specs
    r = run(spec, led)
    raw = led.read_bytes()
    assert r["k_tested"] == 5 and r["selection_gain"] > 0
    assert r["ledger"] == {"rows": 7, "sha256": hashlib.sha256(raw).hexdigest(), "k": 5}
    assert r["hardware"] == [["NVIDIA H100"] * 3, ["NVIDIA H100"] * 3] and "not verified" in r["hardware_note"]


def test_a_spec_cannot_pin_k(specs):
    spec, led = specs
    for k in (4, 7):
        with pytest.raises(ValueError):
            run({**spec, "k_tested": k}, led)


def test_oracle_rows_with_a_role_marker_are_not_candidates(tmp_path, specs):
    spec, _ = specs
    led = ledger(tmp_path, ["mc", "mi", "oracle.x", "oracle.y"], extra=[role("oracle.x"), role("oracle.y")])
    assert run(spec, led)["k_tested"] == 2


def test_an_unmarked_oracle_named_row_is_a_candidate(tmp_path, specs):
    spec, _ = specs
    led = ledger(tmp_path, ["mc", "mi", "oracle.x"], extra=[])
    assert run(spec, led)["k_tested"] == 3
    led = ledger(tmp_path, ["mc", "mi", "oracle.x"], extra=[role("oracle.x", h="other")])   # a marker under another hash does not exempt it
    assert run(spec, led)["k_tested"] == 3


def test_a_row_with_no_model_and_no_marker_is_refused(tmp_path, specs):
    spec, _ = specs
    led = ledger(tmp_path, ["mc", "mi"], extra=[{"harness_hash": "h", "path": "weird/row.json"}])
    with pytest.raises(ValueError, match="weird/row.json"):
        run(spec, led)
    led = ledger(tmp_path, ["mc", "mi"], extra=[{"model": "", "harness_hash": "h", "path": "empty/model.json"}])
    with pytest.raises(ValueError, match="empty/model.json"):
        run(spec, led)
    led = ledger(tmp_path, ["mc", "mi"], extra=[{"event": "other", "model": "x", "harness_hash": "h"}])      # unknown event kinds are refused too
    with pytest.raises(ValueError):
        run(spec, led)


def test_results_must_be_under_the_current_hash(specs):
    spec, led = specs
    with pytest.raises(ValueError):
        pv.from_spec(spec, ledger=led, current_hash="other")


def test_hardware_is_read_from_manifests(specs, tmp_path):
    spec, led = specs
    Path(spec["incumbent"]["seeds"][2]["stdout"]).with_name("manifest.json").write_text(json.dumps({"hardware": "NVIDIA L40S"}))
    with pytest.raises(ValueError):                                  # differs within a side
        run(spec, led)
    spec2 = {"candidate": spec["candidate"], "incumbent": write_side(tmp_path, "i2", [0.3] * 3, model="mi2", hw="NVIDIA L40S")}
    with pytest.raises(ValueError):                                  # differs across sides
        run(spec2, led)
    Path(spec["candidate"]["seeds"][0]["stdout"]).with_name("manifest.json").write_text("{}")
    with pytest.raises(KeyError):                                    # never typed in, never defaulted
        run(spec, led)


def test_same_file_twice_or_on_both_sides_refused(specs):
    spec, led = specs
    dup = {**spec["candidate"], "seeds": [spec["candidate"]["seeds"][0]] * 3}
    with pytest.raises(ValueError):
        run({**spec, "candidate": dup}, led)
    both = {**spec["incumbent"], "seeds": [spec["candidate"]["seeds"][0]] + spec["incumbent"]["seeds"][1:]}
    with pytest.raises(ValueError):
        run({**spec, "incumbent": both}, led)


def test_family_batch_rule_through_the_spec(tmp_path):
    led = ledger(tmp_path, ["mc", "mi"])
    c = write_side(tmp_path, "c", [0.2] * 3, model="mc", log="48 / 1396\n", family="smt")
    i = write_side(tmp_path, "i", [0.3] * 3, model="mi", log="EXIT_CODE 0 (batch 4, fresh decode)\n", family="vlm")
    r = run({"candidate": c, "incumbent": i}, led)
    assert r["decode_batch"] == [[48] * 3, [4] * 3]                 # recorded, across families not refused
    with pytest.raises(ValueError):
        run({"candidate": {**c, "family": "vlm"}, "incumbent": i}, led)


@pytest.mark.parametrize("over", [dict(model="other"), dict(omr_ned=0.5)])
def test_load_side_refuses_a_stdout_of_another_result(tmp_path, over):
    s = write_side(tmp_path, "c", [0.2] * 3, stdout_over=over)
    with pytest.raises(ValueError):
        pv.load_side(s)


@pytest.mark.parametrize("key", ["hit_max_len", "n_failed_lines"])
def test_load_side_missing_count_is_an_error(tmp_path, key):
    s = write_side(tmp_path, "c", [0.2] * 3)
    p = Path(s["seeds"][1]["stdout"])
    last = json.loads(p.read_text().splitlines()[-1])
    del last[key]
    p.write_text("noise\n" + json.dumps(last) + "\n")
    with pytest.raises(KeyError):
        pv.load_side(s)


def test_expect_compares_every_number_and_list_length(specs):
    spec, led = specs
    r = run(spec, led)
    assert pv.matches(r, json.loads(json.dumps(r))) is True
    assert pv.matches(r, {**r, "ci95_delta": r["ci95_delta"][:1]}) is False                  # truncated list
    assert pv.matches(r, {**r, "ci95_delta": r["ci95_delta"] + [0.0]}) is False
    assert pv.matches(r, {**r, "gap": r["gap"] + 1e-6}) is False                              # changed gap
    assert pv.matches(r, {**r, "win": not r["win"]}) is False
    assert pv.matches(r, {k: x for k, x in r.items() if k != "decode_batch"}) is False        # missing key


def test_expect_exit_codes(specs, tmp_path, capsys):
    spec, led = specs
    sp = tmp_path / "spec.json"
    sp.write_text(json.dumps(spec))
    exp = tmp_path / "exp.json"
    exp.write_text(json.dumps(run(spec, led)))
    argv = ["x", str(sp), "--expect", str(exp)]
    kw = dict(ledger=led, current_hash="h")
    assert pv.main(argv, **kw) == 0                                                  # identical
    d = json.loads(exp.read_text())
    d["gap"] += 1e-6
    exp.write_text(json.dumps(d))
    assert pv.main(argv, **kw) == 1                                                  # a number differs, ledger unchanged
    d["gap"] -= 1e-6
    exp.write_text(json.dumps(d))
    led.write_text(led.read_text() + json.dumps({"model": "new", "harness_hash": "h"}) + "\n")
    capsys.readouterr()
    assert pv.main(argv, **kw) == 3                                                  # ledger grew: INCONCLUSIVE
    assert "ledger grew from 7 to 8 rows, regenerate" in capsys.readouterr().out
    d.pop("ledger")
    exp.write_text(json.dumps(d))
    assert pv.main(argv, **kw) == 3                                                  # an expected file with no ledger record is INCONCLUSIVE too


def test_expect_ledger_with_same_rows_but_other_bytes_is_inconclusive(specs):
    spec, led = specs
    r = run(spec, led)
    assert pv.expect_code(r, {**r, "ledger": {**r["ledger"], "sha256": "0" * 64}})[0] == 3


def test_docs_never_claim_a_lane_or_site():
    assert "H100 Linz" not in (Path(__file__).resolve().parent.parent / "docs/reviews/partG_verdict_1110.md").read_text()
