"""G7 proofs: planted error rates are measured back correctly; a checker blind to octaves reports it and the
policy refuses to use it for octaves; teacher correlation and the proxy tripwire behave."""
import random

import music21 as m21
import pytest

from eval import calibrate as cal


@pytest.fixture(scope="module")
def clean():
    paths = m21.corpus.getComposer("bach")[:60]
    out = []
    for p in paths:
        if len(out) == 25:
            break
        s = m21.converter.parse(p)
        if isinstance(s, m21.stream.Score) and len(s.parts) >= 2 and cal.measure_durations_ok(s):
            out.append(s)
    assert len(out) == 25
    return out


def test_octave_blind_checker_is_measured_and_refused_for_octaves(clean):
    m = cal.measure_checker(cal.measure_durations_ok, clean, per_type=40)
    print({k: (round(v.get("far", v.get("frr")), 2)) for k, v in m.items()})
    assert m["octave"]["far"] == 1.0          # the measure-sum check cannot see octave errors...
    assert m["rhythm"]["far"] <= 0.2          # ...but sees most rhythm errors (misses pickup/final bars)
    assert m["_clean"]["frr"] == 0.0          # all 25 clean chorales were selected to pass
    trusted = cal.trusted_types(m, far_bound=0.3)
    assert "octave" not in trusted and "accidental" not in trusted and "rhythm" in trusted
    assert "rhythm" not in cal.trusted_types(m, far_bound=0.2)  # 5/40 misses: upper bound ~0.26


def test_known_false_accept_rate_is_measured_back(clean):
    # a checker that catches octave errors except on a known 30% of calls
    rnd = random.Random(7)

    def leaky(score):
        return rnd.random() < 0.30
    m = cal.measure_checker(leaky, clean[:5], per_type=200)
    lo, hi = m["octave"]["far_ci"]
    assert lo <= 0.30 <= hi and abs(m["octave"]["far"] - 0.30) < 0.08


def test_teacher_error_correlation():
    rnd = random.Random(0)
    a = [rnd.random() < 0.3 for _ in range(2000)]
    assert cal.error_correlation(a, a) == pytest.approx(1.0)
    b = [rnd.random() < 0.3 for _ in range(2000)]
    assert abs(cal.error_correlation(a, b)) < 0.06


def test_proxy_tripwire():
    flat = [{"proxy": 0.50, "calib_ned": 0.30, "calib_ci": [0.28, 0.32]},
            {"proxy": 0.55, "calib_ned": 0.30, "calib_ci": [0.28, 0.32]},
            {"proxy": 0.60, "calib_ned": 0.29, "calib_ci": [0.27, 0.31]}]
    assert cal.proxy_tripwire(flat)
    better = flat[:2] + [{"proxy": 0.60, "calib_ned": 0.22, "calib_ci": [0.20, 0.24]}]
    assert not cal.proxy_tripwire(better)


@pytest.mark.parametrize("kind,category", [("octave", "pitches"), ("accidental", "pitches"), ("rhythm", "dur"),
                                           ("tie", "tie"), ("drop_note", "event_count")])
def test_each_planted_error_is_real_and_of_its_type(clean, kind, category):
    from ir import score_ir as ir
    s = clean[0]
    for seed in range(5):
        c = cal.corrupt(s, kind, random.Random(seed))
        d = ir.diff(ir.from_score(s), ir.from_score(c))
        assert d[category] >= 1, (kind, seed, dict(d))
        if kind in ("octave", "accidental"):
            a = [n.pitch.midi for n in s.recurse().notes if not n.isChord]
            b = [n.pitch.midi for n in c.recurse().notes if not n.isChord]
            assert sorted(abs(x - y) for x, y in zip(a, b) if x != y) == ([12] if kind == "octave" else [1])
