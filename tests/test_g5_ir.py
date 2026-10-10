"""G5 proofs: MusicXML -> view -> IR is identity on real files; a converter that drops a voice or a tie
is caught; symbols the IR does not model are counted, not dropped."""
import copy

import music21 as m21
import pytest

from ir import score_ir as ir

# small real MusicXML files shipped with music21: a 4-voice chorale and a multi-voice keyboard piece
FILES = ["bach/bwv66.6", "bach/bwv7.7", "schoenberg/opus19/movement2"]


def path(name):
    return m21.corpus.getWork(name)


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("view", ["musicxml", "kern"])
def test_roundtrip_is_identity(name, view, tmp_path):
    d = ir.roundtrip(path(name), view, tmp_path)
    assert not d, f"{name} via {view}: {dict(d)}"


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
