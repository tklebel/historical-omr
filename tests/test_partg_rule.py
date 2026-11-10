"""Part G win rule (eval/partg_verdict.py): gap >= 0.02, song-level paired CI excludes 0, symbol ratio in [0.97, 1.03],
failed conversions and hit_max_len <= incumbent + 5. Synthetic results; each clause is shown to block a win on its own."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.partg_verdict import verdict  # noqa: E402

H = dict(harness_hash="h", eval_set="e", tier="t", gt_hash="g")


def res(ed_per_song, seed=0, ratio=1.0, failed=0, hit=0, n_songs=40):
    pages = [{"page_id": f"p{s}_{k}", "song": f"s{s}", "ed": ed_per_song, "numsyms": 50 + round(50 * ratio), "gt_numsyms": 50}
             for s in range(n_songs) for k in range(2)]
    d = {**H, "model": "m", "pages": pages, "omr_ned": ed_per_song / 100, "n_failed_lines": failed, "n_replaced_by_placeholder": 0, "hit_max_len": hit}
    return d


def three(**kw):
    return [res(seed=s, **kw) for s in range(3)]


def test_clear_win():
    v = verdict(three(ed_per_song=20), three(ed_per_song=30))
    assert v["win"] is True and v["failed_clauses"] == []


def test_gap_below_002_blocks():
    v = verdict(three(ed_per_song=29), three(ed_per_song=30))   # gap 0.01
    assert v["win"] is False and "gap" in v["failed_clauses"]


def test_symbol_ratio_blocks():
    v = verdict(three(ed_per_song=20, ratio=0.9), three(ed_per_song=30))
    assert v["win"] is False and "symbol_ratio" in v["failed_clauses"]


def test_failures_and_max_len_block():
    v = verdict(three(ed_per_song=20, failed=7), three(ed_per_song=30, failed=1))
    assert v["win"] is False and "failed_conversion" in v["failed_clauses"]
    v = verdict(three(ed_per_song=20, hit=9), three(ed_per_song=30, hit=1))
    assert v["win"] is False and "hit_max_len" in v["failed_clauses"]


def test_ci_including_zero_blocks():
    a = three(ed_per_song=20)
    for r in a:                      # odd songs better by 22, even worse by 17 => mean gap 0.025, CI spans 0
        for i, p in enumerate(r["pages"]):
            p["ed"] = 8 if int(p["song"][1:]) % 2 else 39
    b = three(ed_per_song=30)
    for r in b:
        for p in r["pages"]:
            p["ed"] = 30 if int(p["song"][1:]) % 2 else 22
    v = verdict(a, b)
    assert v["win"] is False and "ci" in v["failed_clauses"]


def test_needs_three_seeds():
    try:
        verdict(three(ed_per_song=20)[:2], three(ed_per_song=30))
    except ValueError:
        return
    raise AssertionError("2 vs 3 seeds must be refused")
