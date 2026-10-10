"""G5: canonical score representation (IR) and the views we train or score on.

MusicXML is the stored source of truth. The IR is a plain, comparable structure extracted from it:

    {"parts": [{"staves": n, "measures": [{"number", "attrs": {clef/key/time changes},
                "voices": {voice_id: [event, ...]}}]}],
     "unrepresentable": {element class: count}}

event = {"kind": note|rest|chord, "offset": "a/b", "dur": "a/b", "pitches": ["C#4", ...],
         "tie": [per pitch: start|stop|continue|""], "grace": bool, "tuplet": "3:2"|"",
         "artic": [...], "orn": [...]}
(music21 splits a multi-staff part into one PartStaff per staff, so a piano is two IR parts.)

Everything music21 parses that the IR does not model is COUNTED in `unrepresentable` by class name,
never silently dropped, so per-era loss can be reported. Views (kern, MusicXML re-export) declare
which IR fields they lose; `roundtrip` asserts IR -> view -> IR is identity outside those fields.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path

import music21 as m21

MODELLED = {
    "Note", "Rest", "Chord", "Measure", "Part", "PartStaff", "Score", "Voice", "Clef", "KeySignature",
    "Key", "TimeSignature", "Metadata", "StaffGroup", "Instrument", "Barline", "Tie", "Tuplet",
    "Beam", "Beams", "Duration", "Pitch", "Accidental", "LayoutBase", "SystemLayout", "PageLayout",
    "StaffLayout", "ScoreLayout", "TextBox", "MetronomeMark", "Print",
}
# Classes counted as unrepresentable when found: anything not in MODELLED and not an Articulation /
# Expression we model. Clef subclasses (TrebleClef, Treble8vbClef, ...) are modelled via the clef string.


def _frac(x) -> str:
    f = Fraction(x).limit_denominator(10000)
    return f"{f.numerator}/{f.denominator}"


def _pitch(p: m21.pitch.Pitch) -> str:
    return p.nameWithOctave  # spelled: C#4, B-3, F##5 — enharmonics stay distinct


def _clef(c: m21.clef.Clef) -> str:
    return f"{c.sign}{c.line or ''}{'' if not c.octaveChange else f'{c.octaveChange:+d}'}"


def _event(el, unrep: Counter) -> dict:
    kind = "chord" if isinstance(el, m21.chord.Chord) else "rest" if el.isRest else "note"
    notes = list(el.notes) if kind == "chord" else ([] if kind == "rest" else [el])
    ev = {
        "kind": kind,
        "offset": _frac(el.offset),
        "dur": _frac(el.duration.quarterLength),
        "pitches": [_pitch(n.pitch) for n in notes],
        "tie": [(n.tie.type if n.tie else "") for n in notes],
        "grace": bool(el.duration.isGrace),
        "tuplet": ",".join(f"{t.numberNotesActual}:{t.numberNotesNormal}" for t in el.duration.tuplets),
        "artic": sorted(a.name for a in el.articulations),
        "orn": sorted(type(e).__name__ for e in el.expressions),
    }
    if kind == "chord" and len(set(ev["pitches"])) != len(ev["pitches"]):
        unrep["DuplicatePitchInChord"] += 1
    for e in el.expressions:
        if not isinstance(e, (m21.expressions.Ornament, m21.expressions.Fermata)):
            unrep[f"expr:{type(e).__name__}"] += 1
    return ev


def from_score(score: m21.stream.Score) -> dict:
    unrep: Counter = Counter()
    parts = []
    for part in score.parts:
        measures = []
        for m in part.getElementsByClass(m21.stream.Measure):
            attrs = {}
            for c in m.getElementsByClass(m21.clef.Clef):
                attrs.setdefault("clef", []).append([_frac(c.offset), _clef(c)])
            for k in m.getElementsByClass(m21.key.KeySignature):
                attrs.setdefault("key", []).append([_frac(k.offset), k.sharps])
            for t in m.getElementsByClass(m21.meter.TimeSignature):
                attrs.setdefault("time", []).append([_frac(t.offset), t.ratioString])
            voices = {}
            vs = list(m.voices) or [m]
            for i, v in enumerate(vs):
                vid = str(getattr(v, "id", i)) if v is not m else "1"
                voices[vid] = [_event(el, unrep) for el in v.notesAndRests]
            # anything else living in the measure that we do not model
            for el in m.recurse():
                name = type(el).__name__
                if name in MODELLED or isinstance(el, (m21.clef.Clef, m21.note.GeneralNote)):
                    continue
                if isinstance(el, (m21.articulations.Articulation, m21.expressions.Expression)):
                    continue
                unrep[name] += 1
            measures.append({"number": str(m.number) + (m.numberSuffix or ""), "attrs": attrs,
                             "voices": _renumber_voices(voices)})
        parts.append({"measures": measures})
    for sp in score.spannerBundle:
        name = type(sp).__name__
        if name not in {"Tie"}:
            unrep[f"spanner:{name}"] += 1
    return {"parts": parts, "unrepresentable": dict(unrep)}


def _renumber_voices(voices: dict) -> dict:
    """Voice ids differ between formats (MusicXML '1','2' vs music21 auto ids); key them by order."""
    return {str(i + 1): evs for i, (_, evs) in enumerate(voices.items()) if evs or len(voices) == 1}


def from_musicxml(path: str | Path) -> dict:
    return from_score(m21.converter.parse(str(path), format="musicxml"))


# ---- views ------------------------------------------------------------------------------------------

# Fields each view is allowed to lose. Anything else differing after a round trip is a converter bug.
DECLARED_LOSSES = {
    "musicxml": set(),
    "kern": {"orn"},  # provisional; tightened once measured on real corpora
}
# Unrepresentable classes a view may lose, written "unrep:<class>"; put them in DECLARED_LOSSES[view] too.
# "unrep:*" declares every class lost. Empty by default: a converter that drops slurs/dynamics shows up.


def write_view(score: m21.stream.Score, view: str, out: Path) -> Path:
    if view == "musicxml":
        return Path(score.write("musicxml", fp=str(out.with_suffix(".musicxml")), makeNotation=False))
    if view == "kern":
        import converter21
        converter21.register()
        return Path(score.write("humdrum", fp=str(out.with_suffix(".krn")), makeNotation=False))
    raise ValueError(view)


def read_view(path: Path, view: str) -> m21.stream.Score:
    if view == "kern":
        import converter21
        converter21.register()
        return m21.converter.parse(str(path), format="humdrum")
    return m21.converter.parse(str(path), format="musicxml")


def diff(a: dict, b: dict, ignore: set[str] = frozenset()) -> Counter:
    """Count differences by category between two IRs. Empty Counter = identical."""
    out: Counter = Counter()
    ua, ub = a.get("unrepresentable", {}), b.get("unrepresentable", {})
    for cls in set(ua) | set(ub):
        if ua.get(cls, 0) != ub.get(cls, 0) and "unrep:*" not in ignore and f"unrep:{cls}" not in ignore:
            out[f"unrep:{cls}"] += abs(ua.get(cls, 0) - ub.get(cls, 0))
    if len(a["parts"]) != len(b["parts"]):
        out["part_count"] += 1
        return out
    for pa, pb in zip(a["parts"], b["parts"]):
        if len(pa["measures"]) != len(pb["measures"]):
            out["measure_count"] += 1
            continue
        for ma, mb in zip(pa["measures"], pb["measures"]):
            if ma["attrs"] != mb["attrs"]:
                for k in set(ma["attrs"]) | set(mb["attrs"]):
                    if ma["attrs"].get(k) != mb["attrs"].get(k):
                        out[k] += 1
            if len(ma["voices"]) != len(mb["voices"]):
                out["voice_count"] += 1
                continue
            for va, vb in zip(ma["voices"].values(), mb["voices"].values()):
                if len(va) != len(vb):
                    out["event_count"] += 1
                    continue
                for ea, eb in zip(va, vb):
                    for k in ea:
                        if k not in ignore and ea[k] != eb.get(k):
                            out[k] += 1
    return out


def roundtrip(path: str | Path, view: str, workdir: Path) -> Counter:
    score = m21.converter.parse(str(path))
    ir = from_score(score)
    out = write_view(score, view, workdir / Path(path).stem)
    return diff(ir, from_score(read_view(out, view)), ignore=DECLARED_LOSSES[view])
