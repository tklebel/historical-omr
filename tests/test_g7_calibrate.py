"""G7 proofs: planted error rates are measured back correctly; a checker blind to octaves reports it and the
policy refuses to use it for octaves; all 9 error types are planted for real and report where; a checker with an
exactly known FAR is measured back; FRR forced to 0 is caught; teacher correlation and the proxy tripwire behave."""
import random

import music21 as m21
import pytest

from eval import calibrate as cal


def make_rich():
    """Small synthetic score that can carry all 9 error types: 3 parts x 4 measures; parts 0-1 have two voices
    per measure, part 2 none; one trill; one tie."""
    s = m21.stream.Score()
    for pi in range(3):
        part = m21.stream.Part()
        for mi in range(1, 5):
            m = m21.stream.Measure(number=mi)
            if mi == 1:
                m.insert(0, m21.clef.TrebleClef())
                m.insert(0, m21.meter.TimeSignature("4/4"))
            if pi < 2:
                v1, v2 = m21.stream.Voice(), m21.stream.Voice()
                v1.id, v2.id = "1", "2"
                for name in ("C#4", "D4", "E-4", "F4"):
                    v1.append(m21.note.Note(name, quarterLength=1))
                for name in ("G3", "A3"):
                    v2.append(m21.note.Note(name, quarterLength=2))
                m.insert(0, v1)
                m.insert(0, v2)
            else:
                for name in ("C5", "B4", "A4", "G4"):
                    m.append(m21.note.Note(name, quarterLength=1))
            part.append(m)
        s.insert(0, part)
    notes = list(s.parts[1].recurse().notes)
    notes[1].expressions.append(m21.expressions.Trill())
    notes[2].tie = m21.tie.Tie("start")
    return s


@pytest.fixture(scope="module")
def rich():
    return make_rich()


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
    print({k: v.get("far", v.get("frr")) for k, v in m.items()})
    assert m["octave"]["far"] == 1.0          # the measure-sum check cannot see octave errors...
    assert m["rhythm"]["far"] <= 0.2          # ...but sees most rhythm errors (misses pickup/final bars)
    assert m["_clean"]["frr"] == 0.0          # all 25 clean chorales were selected to pass
    trusted = cal.trusted_types(m, far_bound=0.3)
    assert "octave" not in trusted and "accidental" not in trusted and "rhythm" in trusted
    assert "rhythm" not in cal.trusted_types(m, far_bound=0.2)  # 5/40 misses: upper bound ~0.26


def test_known_false_accept_rate_is_measured_back(rich):
    # Checker with an exactly known FAR: it compares the candidate to the clean original and rejects only when
    # part 0 differs. An octave error planted outside part 0 is accepted, so the true FAR is the fraction of
    # planted errors not in part 0, computable from where corrupt() says it planted.
    original = [n.pitch.midi for n in rich.parts[0].recurse().notes]

    def sees_part0_only(candidate):
        return [n.pitch.midi for n in candidate.parts[0].recurse().notes] == original

    m = cal.measure_checker(sees_part0_only, [rich], per_type=60)
    planted = m["octave"]["planted"]
    expected = sum(p["part"] != 0 for p in planted) / len(planted)
    assert 0 < expected < 1                      # both outcomes occur, so this is not a constant
    assert m["octave"]["far"] == expected
    lo, hi = m["octave"]["far_ci"]
    assert lo <= expected <= hi
    assert m["_clean"]["frr"] == 0.0             # the clean original always passes


def test_checker_rejecting_everything_measures_frr_one(rich):
    m = cal.measure_checker(lambda s: False, [rich, rich], per_type=3)
    assert m["_clean"]["frr"] == 1.0 and m["_clean"]["frr_ci"][0] > 0.3
    assert all(m[k]["far"] == 0.0 for k in cal.ERROR_TYPES)
    m = cal.measure_checker(lambda s: True, [rich], per_type=3)
    assert m["_clean"]["frr"] == 0.0 and all(m[k]["far"] == 1.0 for k in cal.ERROR_TYPES)


def test_filter_policy_refuses_octave_blind_checker_with_reason(rich):
    # measure_durations_ok never looks at pitches
    m = cal.measure_checker(cal.measure_durations_ok, [rich], per_type=20)
    assert m["octave"]["far"] == 1.0
    pol = cal.filter_policy(m, far_bound=0.3, frr_bound=1.0)  # one clean score cannot bound FRR; isolate the FAR rule
    assert pol["octave"][0] == "refuse" and "0.3" in pol["octave"][1] and "FAR 1.00" in pol["octave"][1]
    assert cal.filter_policy(m, far_bound=1.0, frr_bound=1.0)["octave"][0] == "use"   # the same measurement passes a loose bound
    assert "upper 95% bound" in pol["octave"][1]
    assert set(pol) == set(cal.ERROR_TYPES)
    assert {k for k, (d, _) in cal.filter_policy(m, 0.3, 1.0).items() if d == "use"} == {k for k, (d, _) in pol.items() if d == "use"}


def test_filter_policy_refuses_types_that_could_not_be_measured(clean):
    # Bach chorales have no multi-voice measures: voice errors cannot be planted, so FAR is unmeasured
    m = cal.measure_checker(lambda s: False, clean[:1], per_type=2)
    assert m["voice"]["n"] == 0 and m["voice"]["far"] is None
    assert cal.filter_policy(m, 0.3)["voice"][0] == "refuse"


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


def test_all_nine_types_planted_for_real_with_location(rich):
    from ir import score_ir as ir
    base = ir.from_score(rich)
    midi = lambda sc: [n.pitch.midi for n in sc.recurse().notes]
    assert set(cal.ERROR_TYPES) == {"octave", "accidental", "rhythm", "tie", "drop_note", "enharmonic", "voice",
                                    "clef", "ornament"}
    for kind in cal.ERROR_TYPES:
        for seed in range(6):
            c = cal.corrupt(rich, kind, random.Random(seed))
            d = ir.diff(base, ir.from_score(c))
            assert c.planted["kind"] == kind and 0 <= c.planted["part"] < 3, (kind, seed)
            if kind == "enharmonic":
                assert midi(c) == midi(rich) and d["pitches"] == 1, dict(d)   # 0 semitones, other spelling
            elif kind == "clef":
                assert midi(c) == midi(rich) and d["clef"] == 1 and sum(d.values()) == 1, dict(d)
            elif kind == "voice":
                assert d["event_count"] + d["voice_count"] >= 1 and sorted(midi(c)) == sorted(midi(rich)), dict(d)
            elif kind == "ornament":
                assert d["orn"] == 1 and sum(d.values()) == 1, dict(d)
            else:
                assert sum(d.values()) >= 1, (kind, seed, dict(d))


def test_planted_location_matches_the_change(rich):
    from ir import score_ir as ir
    base = ir.from_score(rich)
    for kind in cal.ERROR_TYPES:
        for seed in range(6):
            c = cal.corrupt(rich, kind, random.Random(seed))
            ci = ir.from_score(c)
            changed = [pi for pi, (pa, pb) in enumerate(zip(base["parts"], ci["parts"]))
                       if ir.diff({"parts": [pa]}, {"parts": [pb]})]
            assert changed == [c.planted["part"]], (kind, seed, changed, c.planted)


def test_clef_and_voice_refuse_scores_without_a_place(clean):
    with pytest.raises(ValueError):
        cal.corrupt(clean[0], "voice", random.Random(0))
    with pytest.raises(ValueError):
        cal.corrupt(clean[0], "nonsense", random.Random(0))


def test_reject_everything_checker_is_refused_for_every_type(clean):
    m = cal.measure_checker(lambda s: False, clean[:3], per_type=5)
    assert all(m[k]["far"] == 0 for k in ("octave", "rhythm") if m[k]["n"])  # perfect FAR...
    policy = cal.filter_policy(m, far_bound=0.3)
    assert all(d == "refuse" and "clean labels" in r for d, r in policy.values())  # ...but useless


def test_no_calibration_samples_is_refused():
    m = {"voice": {"far": None, "far_ci": (0.0, 1.0), "n": 0}, "_clean": {"frr": 0.0, "frr_ci": (0.0, 0.05), "n": 50}}
    assert cal.filter_policy(m, far_bound=0.3)["voice"][0] == "refuse"


def _rounds(proxies, ned=0.30):
    return [{"proxy": p, "calib_ned": ned, "calib_ci": [ned - 0.02, ned + 0.02]} for p in proxies]


def test_tripwire_patience_sets_the_comparison_window():
    slow_climb = _rounds([0.50, 0.55, 0.56])   # +0.06 over 2 rounds, only +0.01 over the last 1
    assert cal.proxy_tripwire(slow_climb)                                  # default patience 2 trips
    assert not cal.proxy_tripwire(slow_climb, patience=1)                  # window of 1 round does not
    assert cal.proxy_tripwire(_rounds([0.50, 0.50, 0.50, 0.55]), patience=3)
    assert cal.proxy_tripwire(_rounds([0.50, 0.55, 0.60, 0.60]), patience=3)  # +0.10 over 3 rounds
    assert not cal.proxy_tripwire(_rounds([0.50, 0.55]))                   # fewer rounds than patience+1: never trips
    assert not cal.proxy_tripwire(_rounds([0.50, 0.50, 0.50]))             # no proxy gain: no trip


def test_error_correlation_uses_both_teachers_marginals():
    a = [True, True, False, False, False, False]
    b = [True, False, False, False, False, False]
    # n=6, both wrong on 1 page, a wrong on 2, b wrong on 1: (6*1 - 2*1) / sqrt(2*4*1*5)
    assert cal.error_correlation(a, b) == pytest.approx(4 / 40 ** 0.5)
    assert cal.error_correlation(a, b) == pytest.approx(cal.error_correlation(b, a))


def test_unpitched_notes_are_never_chosen_for_a_pitch_error():
    """Real calibration answers carry percussion (Unpitched) notes; a pitch error can only go on a pitched note."""
    m = m21.stream.Measure([m21.note.Unpitched(), m21.note.Unpitched(), m21.note.Note("C4")])
    score = m21.stream.Score([m21.stream.Part([m])])
    rnd = random.Random(0)
    for kind in ("octave", "accidental", "enharmonic"):
        for _ in range(20):
            bad = cal.corrupt(score, kind, rnd)
            assert [type(x).__name__ for x in bad.recurse().notes].count("Unpitched") == 2


def test_voice_error_needs_a_pitched_note_in_the_multi_voice_measure():
    """A two-voice measure holding only chords and percussion has nowhere to plant a voice error."""
    m = m21.stream.Measure([m21.stream.Voice([m21.chord.Chord(["C4", "E4"])]), m21.stream.Voice([m21.note.Unpitched()])])
    score = m21.stream.Score([m21.stream.Part([m, m21.stream.Measure([m21.note.Note("G4")])])])
    assert not cal.can_plant(score, "voice")
    assert cal.can_plant(score, "octave")


def _bars(fills, ts="2/4", numbers=None):
    """One part; each bar holds quarter notes summing to `fill` quarters. The first bar carries `ts` if given."""
    part = m21.stream.Part()
    for i, fill in enumerate(fills):
        m = m21.stream.Measure(number=(numbers or range(1, len(fills) + 1))[i])
        if i == 0 and ts:
            m.insert(0, m21.meter.TimeSignature(ts))
        for _ in range(int(fill)):
            m.append(m21.note.Note("C4", quarterLength=1))
        part.append(m)
    return m21.stream.Score([part])


def test_a_restart_of_bar_numbers_starts_a_new_excerpt_whose_first_and_last_bars_may_be_partial():
    # a handwritten page holding two excerpts: bars 1-4 then 1-4 again, the second opening on a 1-beat pickup
    two_excerpts = _bars([2, 2, 2, 1, 1, 2, 2, 2], numbers=[1, 2, 3, 4, 1, 2, 3, 4])
    assert cal.measure_durations_ok(two_excerpts)
    short_inside = _bars([2, 2, 2, 2, 1, 2, 1, 2], numbers=[1, 2, 3, 4, 1, 2, 3, 4])
    assert not cal.measure_durations_ok(short_inside)


def test_carried_time_signature_lets_the_check_see_a_line_without_one():
    from ops.calibrate_checkers import carry_time_signatures
    first, second = _bars([2, 2, 2]), _bars([2, 3, 2, 2], ts=None)  # second line of the song: bar 2 over-full
    assert cal.measure_durations_ok(second)  # no time signature in the answer: nothing to check against
    rows = [{"source_filename": "samples/7/p1-s1"}, {"source_filename": "samples/7/p1-s2"}]
    carry_time_signatures(rows, [first, second])
    assert not cal.measure_durations_ok(second)


def _two_voice_middle_bar(v1, v2):
    """Three 2/4 bars; the middle one holds two voices of v1 and v2 quarters."""
    s = _bars([2, 0, 2])
    m = s.parts[0].getElementsByClass(m21.stream.Measure)[1]
    for fill in (v1, v2):
        v = m21.stream.Voice()
        for _ in range(fill):
            v.append(m21.note.Note("E4", quarterLength=1))
        m.insert(0, v)
    return s


def test_a_second_voice_may_cover_only_part_of_the_bar_but_no_voice_may_overflow_and_one_must_fill():
    assert cal.measure_durations_ok(_two_voice_middle_bar(2, 1))       # partial second voice: legal notation
    assert not cal.measure_durations_ok(_two_voice_middle_bar(3, 1))   # a voice overflows the bar
    assert not cal.measure_durations_ok(_two_voice_middle_bar(1, 1))   # no voice fills the bar
