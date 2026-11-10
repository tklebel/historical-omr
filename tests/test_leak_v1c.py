"""Leak check v1c (ops/leak_check_lines_v1c.py), fixtures from the unchanged-eval-answer controls (data/datasets/arrangement-leak-probe-controls):
o0226 (a *^ spine split music21 reads as one merged part) and o2411 (a line of 3,3,3,-9 with only 2 distinct intervals) were kept by v1+v2+v1b;
v1c must exclude both. A planted transposed excerpt is excluded. Real training lines of the synthetic OLiMPiC set mostly stay.
BREAK_V1C=1 empties the eval index: every exclusion-by-match case must then fail."""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ops import leak_check_lines_v1b as b1b  # noqa: E402
from ops import leak_check_lines_v1c as v  # noqa: E402
from test_leak_v1b import kern_line, planted_midis  # noqa: E402

D = Path(v.ROOT) / "data" / "datasets"


def control(page):
    for l in open(D / "arrangement-leak-probe-controls" / "train.jsonl"):
        r = json.loads(l)
        if r["id"] == f"planted/ident/{page}":
            return r
    raise AssertionError(page)


def run(row):
    if os.environ.get("BREAK_V1C"):
        v.INDEX.clear()
        v.ANS_HIST[:] = 0
    return v.check(row)


def test_v1b_keeps_both_controls():   # documents the hole
    for p in ("o0226", "o2411"):
        _, a, _ = b1b.check(control(p))
        assert a in ("judged_by_v1", 0.0), (p, a)


@pytest.mark.xfail(strict=True, reason="o0226: the kern line has 31 notes, the answer 39, longest shared run 7, pitch overlap 0.52: no rule found inside the noise budget")
def test_merged_spine_control_excluded():
    _, a, _ = run(control("o0226"))
    assert a == 1.0, a


def test_same_notes_other_order_excluded():   # o0816: 57 notes both, longest shared run 13 < 16; caught by the pitch-histogram rule
    _, a, _ = run(control("o0816"))
    assert a == 1.0, a


@pytest.mark.xfail(strict=True, reason="13 of 2,422 unchanged answers stay after v1c (list in WORKER_STATE_V1C.md)")
def test_control_set_zero_kept():
    d = D / "arrangement-leak-probe-controls-v1c"
    n = sum(1 for _ in open(d / "train.jsonl"))
    assert n - len(json.loads((d / "leak_check.json").read_text())["excluded"]) == 0


def test_two_distinct_intervals_control_unjudgeable():
    _, a, _ = run(control("o2411"))
    assert a == "unjudgeable", a


def test_planted_copy_excluded():
    _, a, _ = run({"id": "x", "ekern": kern_line(planted_midis())})
    assert a == 1.0, a


def test_synthetic_training_lines_mostly_stay():
    rows = [json.loads(l) for i, l in enumerate(open(D / "olimpic-synthetic-lmx" / "train.jsonl")) if i % 70 == 0][:200]
    res = [run(r) for r in rows]
    n_exc = sum(1 for _, a, _ in res if a == "unjudgeable" or a == "unparsable" or a == 1.0)
    print("excluded", n_exc, "of", len(rows))
    assert n_exc / len(rows) < 0.5
