"""G5 proofs: MusicXML -> view -> IR is identity on real files; a converter that drops a voice or a tie
is caught; symbols the IR does not model are counted, not dropped."""
import copy

import music21 as m21
import pytest

from ir import score_ir as ir

# small real MusicXML files shipped with music21: a 4-voice chorale and a multi-voice keyboard piece
FILES = ["bach/bwv66.6", "bach/bwv7.7", "schoenberg/opus19/movement2"]


# Losses MEASURED on the shipped files (music21 drops one of 4 slurs on re-export; converter21 rewrites
# spanners). Asserting equality, not "<=", so a fix or a new loss both turn the test red.
KNOWN_LOSSES = {
    ("schoenberg/opus19/movement2", "musicxml"): {"unrep:spanner:Slur": 1},
    ("schoenberg/opus19/movement2", "kern"): {"unrep:spanner:Slur": 1, "unrep:SpannerAnchor": 2,
                                              "unrep:spanner:Diminuendo": 1},
}


def path(name):
    return m21.corpus.getWork(name)


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("view", ["musicxml", "kern"])
def test_roundtrip_is_identity(name, view, tmp_path):
    d = ir.roundtrip(path(name), view, tmp_path)
    assert dict(d) == KNOWN_LOSSES.get((name, view), {}), f"{name} via {view}: {dict(d)}"


def _drop_second_voice(score):
    s = copy.deepcopy(score)
    targets = [(m, list(m.voices)[-1]) for m in s.recurse().getElementsByClass(m21.stream.Measure)
               if len(m.voices) > 1]
    assert targets, "test file has no multi-voice measure; the fault would inject nothing"
    for m, v in targets:
        m.remove(v)
    return s


def _drop_ties(score):
    s = copy.deepcopy(score)
    for n in s.recurse().notes:
        for x in (n.notes if n.isChord else [n]):
            x.tie = None
    return s


@pytest.mark.parametrize("fault,expect", [(_drop_second_voice, "voice_count"), (_drop_ties, "tie")])
def test_faulty_converter_is_caught(fault, expect, tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda score, view, out: real(fault(score), view, out))
    d = ir.roundtrip(path("schoenberg/opus19/movement2"), "musicxml", tmp_path)
    assert d[expect] > 0, dict(d)


def test_unrepresentable_symbols_are_counted():
    s = m21.converter.parse(path("bach/bwv66.6"))
    n = s.parts[0].recurse().notes[3]
    n.expressions.append(m21.expressions.TextExpression("dolce"))
    s.parts[0].measure(2).insert(0, m21.dynamics.Dynamic("pp"))
    u = ir.from_score(s)["unrepresentable"]
    assert u.get("expr:TextExpression") == 1 and u.get("Dynamic") == 1, u


def _octave_up_one_note(score):
    s = copy.deepcopy(score)
    n = list(s.recurse().notes)[5]
    (n.notes[0] if n.isChord else n).pitch.octave += 1
    return s


def _drop_ornaments(score):
    s = copy.deepcopy(score)
    for n in s.recurse().notes:
        n.expressions = [e for e in n.expressions if not isinstance(e, m21.expressions.Ornament)]
    return s


def test_octave_error_is_caught(tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_octave_up_one_note(s), v, o))
    assert ir.roundtrip(path("bach/bwv66.6"), "musicxml", tmp_path)["pitches"] == 1


def test_dropped_ornament_is_caught(tmp_path, monkeypatch):
    src = m21.converter.parse(path("bach/bwv66.6"))
    list(src.recurse().notes)[2].expressions.append(m21.expressions.Trill())
    with_trill = src.write("musicxml", fp=str(tmp_path / "trill.musicxml"))
    assert ir.roundtrip(with_trill, "musicxml", tmp_path)["orn"] == 0  # MusicXML keeps the trill
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_drop_ornaments(s), v, o))
    assert ir.roundtrip(with_trill, "musicxml", tmp_path)["orn"] == 1


# ---- unrepresentable counts are compared (a converter that drops slurs / dynamics must show) -------

def _strip(score, cls):
    s = copy.deepcopy(score)
    for el in list(s.recurse().getElementsByClass(cls)):
        s.remove(el, recurse=True)
    return s


@pytest.mark.parametrize("cls,key", [(m21.dynamics.Dynamic, "unrep:Dynamic"),
                                     (m21.spanner.Slur, "unrep:spanner:Slur")])
def test_converter_dropping_unrepresentables_is_caught(cls, key, tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_strip(s, cls), v, o))
    d = ir.roundtrip(path("schoenberg/opus19/movement2"), "musicxml", tmp_path)
    assert d[key] > 0, dict(d)


def test_declared_unrepresentable_loss_is_not_reported():
    a = {"parts": [], "unrepresentable": {"Dynamic": 3}}
    b = {"parts": [], "unrepresentable": {}}
    assert ir.diff(a, b)["unrep:Dynamic"] == 3
    assert not ir.diff(a, b, ignore={"unrep:Dynamic"})
    assert not ir.diff(a, b, ignore={"unrep:*"})
    assert ir.diff(b, a)["unrep:Dynamic"] == 3  # gaining symbols is a difference too


# ---- features the audit found IR-blind: a hand-built score with each, a fault per feature -----------

def hand_built():
    """Treble-8vb clef, 2 sharps, 3/4; bar 1 = grace + quarter + triplet of eighths + quarter."""
    n = m21.note.Note
    m = m21.stream.Measure(number=1)
    m.append([m21.clef.Treble8vbClef(), m21.key.KeySignature(2), m21.meter.TimeSignature("3/4")])
    g = n("D4").getGrace()
    m.append(g)
    m.append(n("C4", quarterLength=1))
    for p in ("E4", "F#4", "G4"):
        t = n(p, quarterLength=1 / 3)
        t.duration.appendTuplet(m21.duration.Tuplet(3, 2))
        m.append(t)
    m.append(n("A4", quarterLength=1))
    part = m21.stream.Part([m])
    return m21.stream.Score([part])


def _write_hand_built(tmp_path):
    return hand_built().write("musicxml", fp=str(tmp_path / "hb.musicxml"), makeNotation=False)


def test_hand_built_score_has_the_features_in_the_ir():
    r = ir.from_score(hand_built())["parts"][0]["measures"][0]
    assert r["attrs"]["clef"][0][1] == "G2-1", r["attrs"]  # octaveChange -1 = one octave down
    assert r["attrs"]["key"][0][1] == 2 and r["attrs"]["time"][0][1] == "3/4"
    evs = r["voices"]["1"]
    assert any(e["grace"] for e in evs)
    assert [e["tuplet"] for e in evs if e["tuplet"]] == ["3:2"] * 3
    assert {e["dur"] for e in evs} >= {"1/3", "1/1"}


def test_hand_built_score_roundtrips(tmp_path):
    assert not ir.roundtrip(_write_hand_built(tmp_path), "musicxml", tmp_path)


def _swap_clef(s):
    s = copy.deepcopy(s)
    for c in s.recurse().getElementsByClass(m21.clef.Clef):
        c.octaveChange = 0
    return s


def _change_key(s):
    s = copy.deepcopy(s)
    for k in s.recurse().getElementsByClass(m21.key.KeySignature):
        k.sharps = 3
    return s


def _change_time(s):
    s = copy.deepcopy(s)
    for t in s.recurse().getElementsByClass(m21.meter.TimeSignature):
        t.numerator, t.denominator = 6, 8
    return s


def _remove_tuplets(s):
    s = copy.deepcopy(s)
    for n in s.recurse().notes:
        n.duration.tuplets = ()
    return s


def _ungrace(s):
    s = copy.deepcopy(s)
    for n in s.recurse().notes:
        if n.duration.isGrace:
            n.duration = m21.duration.Duration(0.5)
    return s


def _stretch(s):
    s = copy.deepcopy(s)
    for n in s.recurse().notes:
        if not n.duration.isGrace and not n.duration.tuplets:
            n.duration = m21.duration.Duration(n.duration.quarterLength * 2)
    return s


@pytest.mark.parametrize("fault,expect", [
    (_swap_clef, "clef"), (_change_key, "key"), (_change_time, "time"),
    (_remove_tuplets, "tuplet"), (_ungrace, "grace"), (_stretch, "dur"),
])
def test_ir_blind_faults_on_hand_built_score_are_caught(fault, expect, tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(fault(s), v, o))
    d = ir.roundtrip(_write_hand_built(tmp_path), "musicxml", tmp_path)
    assert d[expect] > 0, dict(d)


# ---- articulations and measure count (second audit N5a, N5b) -------------------------------------

def _articulated(tmp_path):
    s = m21.converter.parse(path("bach/bwv66.6"))
    notes = list(s.recurse().notes)
    notes[1].articulations.append(m21.articulations.Staccato())
    notes[1].articulations.append(m21.articulations.Tenuto())   # two on one note
    notes[4].articulations.append(m21.articulations.Accent())
    return s.write("musicxml", fp=str(tmp_path / "artic.musicxml"))


def _drop_articulations(score):
    s = copy.deepcopy(score)
    for n in s.recurse().notes:
        n.articulations = []
    return s


def _drop_last_measure(score):
    s = copy.deepcopy(score)
    for p in s.parts:
        p.remove(list(p.getElementsByClass(m21.stream.Measure))[-1])
    return s


def test_articulations_are_in_the_ir_and_survive_musicxml(tmp_path):
    p = _articulated(tmp_path)
    evs = [e for part in ir.from_musicxml(p)["parts"] for m in part["measures"] for v in m["voices"].values() for e in v]
    assert sorted(a for e in evs for a in e["artic"]) == ["accent", "staccato", "tenuto"]
    assert not ir.roundtrip(p, "musicxml", tmp_path)


def test_converter_dropping_articulations_is_caught(tmp_path, monkeypatch):
    p = _articulated(tmp_path)
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_drop_articulations(s), v, o))
    assert ir.roundtrip(p, "musicxml", tmp_path)["artic"] == 2   # two events carry articulations


def test_converter_dropping_the_last_measure_is_caught(tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_drop_last_measure(s), v, o))
    d = ir.roundtrip(path("bach/bwv66.6"), "musicxml", tmp_path)
    assert d["measure_count"] == 4, dict(d)   # 4 parts each lose a measure


def test_diff_flags_measure_count_even_when_leading_measures_match():
    a = ir.from_musicxml(path("bach/bwv66.6"))
    b = copy.deepcopy(a)
    b["parts"][0]["measures"].pop()
    assert ir.diff(a, b) == {"measure_count": 1}


# ---- third audit M16 / M18: time shifts and a dropped note inside a voice -------------------------

def _shift_one_note(score):
    """Pitches and durations intact, one note starts a sixteenth late (rest-free gap in its measure)."""
    s = copy.deepcopy(score)
    s.parts[0].measure(2).notes[-1].offset += 0.25
    return s


def _drop_one_note(score):
    s = copy.deepcopy(score)
    n = list(s.parts[0].measure(2).notes)[1]
    s.parts[0].measure(2).remove(n)
    return s


def test_offsets_are_in_the_ir():
    evs = ir.from_score(hand_built())["parts"][0]["measures"][0]["voices"]["1"]
    assert [e["offset"] for e in evs] == ["0/1", "0/1", "1/1", "4/3", "5/3", "2/1"], [e["offset"] for e in evs]


def test_converter_shifting_a_note_in_time_is_caught(tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_shift_one_note(s), v, o))
    d = ir.roundtrip(path("bach/bwv66.6"), "musicxml", tmp_path)
    assert d["offset"] > 0 and d["pitches"] == 0, dict(d)


def test_diff_flags_an_offset_only_difference():
    a = ir.from_score(hand_built())
    b = copy.deepcopy(a)
    b["parts"][0]["measures"][0]["voices"]["1"][2]["offset"] = "5/4"
    assert dict(ir.diff(a, b)) == {"offset": 1}


def test_converter_dropping_one_note_inside_a_voice_is_caught(tmp_path, monkeypatch):
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(_drop_one_note(s), v, o))
    d = ir.roundtrip(path("bach/bwv66.6"), "musicxml", tmp_path)
    assert d["event_count"] == 1, dict(d)


def test_diff_counts_one_dropped_event():
    a = ir.from_score(hand_built())
    b = copy.deepcopy(a)
    b["parts"][0]["measures"][0]["voices"]["1"].pop(2)
    assert dict(ir.diff(a, b)) == {"event_count": 1}


# ---- round 4: N21 (a tie belongs to one pitch of a chord), N24 (kern may lose ornaments only) -----------

def _chord_with_tie_on_second_note(tie_type):
    c = m21.chord.Chord(["C4", "E4"], quarterLength=1)
    if tie_type:
        c.notes[1].tie = m21.tie.Tie(tie_type)
    m = m21.stream.Measure(number=1)
    m.append(c)
    return m21.stream.Score([m21.stream.Part([m])])


def test_tie_is_recorded_per_pitch_of_a_chord():
    ev = ir.from_score(_chord_with_tie_on_second_note("start"))["parts"][0]["measures"][0]["voices"]["1"][0]
    assert ev["tie"] == ["", "start"], ev


def test_tie_on_a_later_chord_pitch_only_is_a_difference():
    a = ir.from_score(_chord_with_tie_on_second_note("start"))
    b = ir.from_score(_chord_with_tie_on_second_note(None))
    assert ir.diff(a, b)["tie"] == 1


def test_only_ornaments_are_declared_lost_in_kern():
    assert ir.DECLARED_LOSSES == {"musicxml": set(), "kern": {"orn"}}


@pytest.mark.parametrize("fault,expect,name", [(_drop_ties, "tie", "schoenberg/opus19/movement2"),
                                              (_drop_articulations, "artic", "bach/bwv66.6")])
def test_kern_converter_dropping_ties_or_articulations_is_caught(fault, expect, name, tmp_path, monkeypatch):
    src = _articulated(tmp_path) if expect == "artic" else path(name)
    real = ir.write_view
    monkeypatch.setattr(ir, "write_view", lambda s, v, o: real(fault(s), v, o))
    assert ir.roundtrip(src, "kern", tmp_path)[expect] > 0


def test_converter_dropping_a_whole_part_is_caught():   # T103 audit 11-22: removing the part_count early return left every test green
    two = m21.stream.Score([m21.stream.Part([m21.stream.Measure(number=1)]), m21.stream.Part([m21.stream.Measure(number=1)])])
    a, b = ir.from_score(hand_built()), ir.from_score(two)
    assert len(ir.from_score(two)["parts"]) == 2 and len(a["parts"]) == 1
    assert ir.diff(a, b)["part_count"] == 1 and ir.diff(b, a)["part_count"] == 1
    assert ir.diff(a, a) == ir.diff(b, b) == {}
