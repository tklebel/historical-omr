"""Error atlas: every mistake of a line-level OMR model against the true score, located to the note, for a browsable tool.

What it does (no change to eval/harness.py, OMR-NED stays the project's score):
1. Reads MusicXML directly (own reader, not music21) and gives every <note> element an id (n1, n2, ... in file order),
   so the tool can colour exactly the notes involved in a mistake.
2. Per staff and bar (bars aligned by position in the line) it aligns the onset groups of the true score and the
   prediction as sequences (edit distance), as an earlier sequence-mode taxonomy did, so one wrong length is one
   mistake and not a shift of every later note. Inside aligned groups notes pair by exact pitch, then by nearest
   staff position. Every pair or unpaired note gets a kind (taxonomy below).
3. Counts notation elements per bar (Thomas Klebel's table: dynamics, hairpins, text, tuplet marks, slurs, beams,
   plus ties, articulations, fermatas, ornaments, pedal marks, grace notes, arpeggios, octave lines) in the true
   score and the prediction, and records bars where the prediction has fewer or more.
4. Line start: key signature, time signature, clef per staff, number of bars.

usage: python analysis/error_atlas.py OUT_DIR MODEL=PRED_DIR [MODEL=PRED_DIR ...]
       (tuning rows of data/eval/olimpic-scanned/manifest.jsonl, or of ATLAS_MANIFEST; prediction files PRED_DIR/<page_id>.musicxml)
Writes OUT_DIR/records.jsonl (one row per model and line) for analysis/error_atlas_site.py.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import os
MANIFEST = Path(os.environ.get("ATLAS_MANIFEST", ROOT / "data/eval/olimpic-scanned/manifest.jsonl"))   # other line-level sets: ATLAS_MANIFEST=...
STEPS = "CDEFGAB"

# kind -> (category, label shown in the tool). Order here is the order in the tool.
KINDS = {
    "onset":            ("Timing", "Right note on the wrong beat (up to one beat off)"),
    "tuplet_lost":      ("Timing", "Tuplet read as plain notes"),
    "tuplet_added":     ("Timing", "Plain notes read as a tuplet"),
    "tuplet_other":     ("Timing", "Wrong tuplet ratio"),
    "dot":              ("Timing", "Dot missing or added (length x1.5)"),
    "half_double":      ("Timing", "Half or double length (one flag or beam)"),
    "length_other":     ("Timing", "Other wrong length"),
    "rest_length":      ("Timing", "Rest with wrong length"),
    "note_as_rest":     ("Timing", "Note read as a rest"),
    "rest_as_note":     ("Timing", "Rest read as a note"),
    "accidental":       ("Pitch", "Wrong sharp, flat or natural"),
    "octave":           ("Pitch", "Wrong octave"),
    "step1":            ("Pitch", "One staff step off (line or space)"),
    "step2":            ("Pitch", "Two staff steps off (a third)"),
    "step_far":         ("Pitch", "Three or four staff steps off"),
    "accidental_key":   ("Pitch", "Wrong accidental from a misread key signature"),
    "octave_8va":       ("Pitch", "Wrong octave under an 8va or 8vb line"),
    "enharmonic":       ("Pitch", "Same sound, other spelling"),
    "chord_missed":     ("Harmony", "Chord tone missing"),
    "chord_extra":      ("Harmony", "Chord tone added"),
    "note_missed":      ("Missing or extra", "Note or chord missing"),
    "note_extra":       ("Missing or extra", "Note or chord added"),
    "rest_missed":      ("Missing or extra", "Rest missing"),
    "rest_extra":       ("Missing or extra", "Rest added"),
    "bar_missed":       ("Missing or extra", "Whole bar missing"),
    "line_failed":      ("Missing or extra", "Whole line not read (no usable output)"),
    "bar_extra":        ("Missing or extra", "Whole bar added"),
    "key":              ("Line start", "Key signature wrong"),
    "time_invented":    ("Line start", "Time signature added (none printed)"),
    "time_wrong":       ("Line start", "Time signature wrong"),
    "time_missed":      ("Line start", "Time signature missing"),
    "clef":             ("Line start", "Clef wrong"),
    "bar_count":        ("Line start", "Number of bars wrong"),
}
ELEMENTS = ["dynamics", "hairpin", "words", "tuplet mark", "slur", "beam", "tie", "articulation", "fermata",
            "ornament", "pedal", "grace note", "arpeggio", "octave line", "clef change"]
for _e in ELEMENTS:
    KINDS[f"el_missing:{_e}"] = ("Notation elements", f"{_e[0].upper() + _e[1:]} missing")
    KINDS[f"el_extra:{_e}"] = ("Notation elements", f"{_e[0].upper() + _e[1:]} added")

# added 2026-12-01 after the stickler review; appended so the per-line TSV keeps its earlier columns in place
KINDS["tuplet_lost_hidden"] = ("Timing", "Tuplet without a number in the true score read as plain notes")
KINDS["staff_swap"] = ("Missing or extra", "Right note written on the other staff")
KINDS["tremolo_lost"] = ("Timing", "Two-note tremolo read with plain lengths")
TYPE_Q = {"maxima": Fraction(32), "long": Fraction(16), "breve": Fraction(8), "whole": Fraction(4), "half": Fraction(2), "quarter": Fraction(1),
          "eighth": Fraction(1, 2), "16th": Fraction(1, 4), "32nd": Fraction(1, 8), "64th": Fraction(1, 16), "128th": Fraction(1, 32),
          "256th": Fraction(1, 64)}

TYPE_NAME = {"whole": "whole", "half": "half", "quarter": "quarter", "eighth": "8th", "16th": "16th", "32nd": "32nd",
             "64th": "64th", "128th": "128th", "breve": "breve"}


def _t(el, path, default=None):
    x = el.find(path)
    return x.text.strip() if x is not None and x.text else default


def read(path: Path) -> dict:
    """Own MusicXML reader. Returns {"staves": {staff_no: [bar, ...]}, "head": {staff_no: {...}}, "n_bars", "elements":
    [Counter per bar], "xml": text with ids}. A bar is {"notes": [...], "rests": [...], "number": str}.
    Only the first <part> is read (all true scores and nearly all predictions have one part with two staves)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    k = [0]

    def tag(m):
        k[0] += 1
        return f'<note id="n{k[0]}"{m.group(1)}'
    text = re.sub(r'<note(?:\s+id="[^"]*")?(\s|>|/)', tag, text)   # ids in file order; any old id replaced
    root = ET.fromstring(text.encode("utf-8"))
    parts = root.findall("part")
    if not parts:
        raise ValueError("no <part>")
    part = parts[0]
    if len(parts) > 1:   # a prediction written as several one-staff parts: merge them into one part, part k = staff k
        merged = ET.Element("part")
        ms = [p.findall("measure") for p in parts]
        for mi in range(max(len(x) for x in ms)):
            meas = ET.SubElement(merged, "measure", number=str(mi + 1))
            for k, x in enumerate(ms):
                if mi >= len(x):
                    continue
                if k:
                    bk = ET.SubElement(meas, "backup"); ET.SubElement(bk, "duration").text = "999999"
                    bk.set("_src", str(k))
                for child in x[mi]:
                    c = child
                    c.set("_src", str(k))
                    if c.tag in ("note", "direction"):
                        st = c.find("staff")
                        if st is None:
                            st = ET.SubElement(c, "staff")
                        st.text = str(k + 1)
                    if c.tag == "attributes":
                        for cl in c.findall("clef"):
                            cl.set("number", str(k + 1))
                        for ky in c.findall("key"):
                            ky.set("number", str(k + 1))
                    meas.append(c)
        part = merged
    divs = {}     # divisions per source part (merged multi-part predictions keep their own)
    cur = {"key": {}, "time": None, "clef": {}}
    head = None
    bars = []
    elements = []
    n_staves = 1
    shift = defaultdict(int)     # active octave line per staff
    open_tup, stop_tup = {}, set()   # (part, voice) -> the open tuplet prints its number; groups whose stop was seen
    fs_clef, fs_key = {}, {}     # clef and key of each staff at its first note or rest of bar 1 in file order (fallback)
    clef_ev, key_ev, min_on = defaultdict(list), defaultdict(list), {}   # bar 1: (position, clef or key) per staff, earliest onset per staff
    for mi, meas in enumerate(part.findall("measure")):
        pos = Fraction(0)
        last_on = Fraction(0)
        notes, rests = [], []
        el = Counter()
        signs = set()
        ends = defaultdict(Fraction)
        for ci, child in enumerate(meas):
            if child.tag == "attributes":
                d = _t(child, "divisions")
                if d:
                    divs[child.get("_src", "0")] = Fraction(d)
                st = _t(child, "staves")
                if st:
                    n_staves = int(st)
                for key in child.findall("key"):
                    num = key.get("number")
                    f = _t(key, "fifths")
                    for s in ([int(num)] if num else range(1, max(n_staves, 2) + 1)):
                        cur["key"][s] = int(f) if f is not None else 0
                        if mi == 0:
                            key_ev[s].append((pos, ci, cur["key"][s]))
                tm = child.find("time")
                if tm is not None:
                    cur["time"] = f"{_t(tm, 'beats')}/{_t(tm, 'beat-type')}"
                for clef in child.findall("clef"):
                    s = int(clef.get("number", "1"))
                    if mi > 0 or pos > 0:
                        el["clef change"] += 1
                    cur["clef"][s] = f"{_t(clef, 'sign')}{_t(clef, 'line', '')}"
                    if mi == 0:
                        clef_ev[s].append((pos, ci, cur["clef"][s]))
            elif child.tag == "backup":
                pos = max(Fraction(0), pos - Fraction(_t(child, "duration", "0")) / divs.get(child.get("_src", "0"), Fraction(1)))
            elif child.tag == "forward":
                pos += Fraction(_t(child, "duration", "0")) / divs.get(child.get("_src", "0"), Fraction(1))
            elif child.tag == "direction":
                for dt in child.findall("direction-type"):
                    if dt.find("dynamics") is not None:
                        el["dynamics"] += 1
                    w = dt.find("wedge")
                    if w is not None and w.get("type") in ("crescendo", "diminuendo"):
                        el["hairpin"] += 1
                    if dt.find("words") is not None and (_t(dt, "words") or ""):
                        el["words"] += 1
                    p = dt.find("pedal")
                    if p is not None and p.get("type") in ("start", "sostenuto", "resume"):
                        el["pedal"] += 1
                    o = dt.find("octave-shift")
                    if o is not None:
                        st_o = int(_t(child, "staff", "1"))
                        if o.get("type") in ("up", "down"):
                            el["octave line"] += 1
                            shift[st_o] = int(o.get("size", "8")) * (1 if o.get("type") == "down" else -1)
                        elif o.get("type") == "stop":
                            shift[st_o] = 0
            elif child.tag == "note":
                if head is None and mi == 0:   # the line starts where the first note is: clef, key, time before it
                    head = {"key": dict(cur["key"]), "time": cur["time"], "clef": dict(cur["clef"])}
                grace = child.find("grace") is not None
                chord = child.find("chord") is not None
                dur = Fraction(_t(child, "duration", "0")) / divs.get(child.get("_src", "0"), Fraction(1))
                tmod = child.find("time-modification")
                tup = (int(_t(tmod, "actual-notes", "1")), int(_t(tmod, "normal-notes", "1"))) if tmod is not None else None
                ty = _t(child, "type")
                if tup and ty in TYPE_Q and tup[0]:   # tuplet lengths rounded by the divisions (e.g. 9:8 32nds as 53/480): use the exact value
                    nominal = TYPE_Q[ty] * (2 - Fraction(1, 2 ** len(child.findall("dot")))) * tup[1] / tup[0]
                    if abs(dur - nominal) < Fraction(1, 64):
                        dur = nominal
                on = last_on if chord else pos
                if not chord and not grace:
                    last_on = pos
                    on = pos
                    pos += dur
                staff = int(_t(child, "staff", "1"))
                voice = _t(child, "voice", "1")
                nots = child.find("notations")
                if mi == 0 and staff not in fs_clef:
                    fs_clef[staff], fs_key[staff] = cur["clef"].get(staff), cur["key"].get(staff)
                tkey = (child.get("_src", "0"), voice)      # by voice, not staff: cross-staff tuplets keep one state
                if not grace:
                    if not chord and tkey in stop_tup:       # the group ended at the previous chord
                        open_tup.pop(tkey, None); stop_tup.discard(tkey)
                    for tp in (nots.findall("tuplet") if nots is not None else []):
                        if tp.get("type") == "start":
                            open_tup[tkey] = tp.get("show-number") != "none"
                        elif tp.get("type") == "stop":
                            stop_tup.add(tkey)
                tup_shown = open_tup.get(tkey) if tup else None     # True number printed, False show-number="none", None no tuplet mark
                if mi == 0 and not grace and child.get("print-object") != "no":
                    if staff not in min_on or on < min_on[staff][0]:     # earliest onset and the file position of its first note
                        min_on[staff] = (on, ci)
                if nots is not None:      # one mark per printed sign: chord notes that repeat a sign add nothing
                    sv = (staff, _t(child, "voice", "1"), on)
                    for tp in nots.findall("tuplet"):
                        if tp.get("type") == "start":
                            signs.add(("tuplet mark", sv, tp.get("number", "1")))
                    for sl in nots.findall("slur"):
                        if sl.get("type") == "start":
                            signs.add(("slur", sv, sl.get("number", "1")))
                    for td in nots.findall("tied"):
                        if td.get("type") == "start":
                            el["tie"] += 1           # every tied note has its own tie
                    a_ = nots.find("articulations")
                    if a_ is not None:
                        for x in a_:
                            signs.add(("articulation", sv, x.tag))
                    if nots.find("fermata") is not None:
                        signs.add(("fermata", sv, ""))
                    o_ = nots.find("ornaments")
                    if o_ is not None:
                        for x in o_:
                            if x.tag != "accidental-mark":
                                signs.add(("ornament", sv, x.tag))
                    if nots.find("arpeggiate") is not None:
                        signs.add(("arpeggio", (staff, on), ""))
                for b in child.findall("beam"):
                    if b.get("number", "1") == "1" and (b.text or "").strip() == "begin":
                        el["beam"] += 1
                if grace:
                    el["grace note"] += 1
                    continue                     # grace notes: counted as an element, not as timed notes
                if child.get("print-object") == "no":
                    continue                     # not printed (filler rests and notes): time advances, nothing to read
                info = {"id": child.get("id"), "on": on, "dur": dur, "staff": staff, "voice": voice,
                        "type": ty, "dots": len(child.findall("dot")), "tup": tup, "tup_shown": tup_shown, "shift": shift[staff],
                        "trem": nots is not None and any(x.get("type") in ("start", "stop") for x in nots.findall("ornaments/tremolo"))}
                ends[(staff, voice)] = max(ends[(staff, voice)], on + dur)
                if child.find("rest") is not None:
                    rests.append(info)
                    continue
                p = child.find("pitch")
                if p is None:                    # unpitched: treat as a note with no pitch
                    info.update(step="?", oct=0, alter=0, dia=-99, midi=-99)
                else:
                    step, octv = _t(p, "step"), int(_t(p, "octave", "4"))
                    alter = int(round(float(_t(p, "alter", "0"))))
                    info.update(step=step, oct=octv, alter=alter, dia=octv * 7 + STEPS.index(step),
                                midi=12 * (octv + 1) + [0, 2, 4, 5, 7, 9, 11][STEPS.index(step)] + alter)
                notes.append(info)
        for kind_, _, _ in sorted(signs, key=repr):
            el[kind_] += 1
        if head is None:
            head = {"key": dict(cur["key"]), "time": cur["time"], "clef": dict(cur["clef"])}
        elif mi == 0:   # each staff's own head: its clef and key at its first note or rest; a clef change later in bar 1 is not the head
            def at_start(ev, fs, s_):   # the last clef or key set at or before the staff's earliest onset
                if s_ in min_on:
                    o0, c0 = min_on[s_]   # set before that onset, or at it but before its first note in the file
                    ok = [v for p_, c_, v in ev.get(s_, []) if p_ < o0 or (p_ == o0 and c_ < c0)]
                    if ok:
                        return ok[-1]
                return fs.get(s_)
            for s_ in set(fs_clef) | set(clef_ev):
                c_ = at_start(clef_ev, fs_clef, s_)
                if c_ is not None:
                    head["clef"][s_] = c_
            for s_ in set(fs_key) | set(key_ev):
                k_ = at_start(key_ev, fs_key, s_)
                if k_ is not None:
                    head["key"][s_] = k_
            for s_, c_ in cur["clef"].items():      # staves with no note or rest in bar 1 (or a clef only after the first note)
                head["clef"].setdefault(s_, c_)
            for s_, k_ in cur["key"].items():
                head["key"].setdefault(s_, k_)
        bars.append({"notes": notes, "rests": rests, "number": meas.get("number", str(mi + 1)), "time": cur["time"],
                     "fill": max(ends.values()) if ends else Fraction(0)})
        elements.append(el)
    staves = sorted({n["staff"] for b in bars for n in b["notes"] + b["rests"]} | set((head or {}).get("clef", {})) | {1})
    by_staff = {s: [{"notes": [n for n in b["notes"] if n["staff"] == s], "rests": [r for r in b["rests"] if r["staff"] == s],
                     "number": b["number"]} for b in bars] for s in staves}
    return {"staves": by_staff, "head": head or {"key": {}, "time": None, "clef": {}}, "n_bars": len(bars),
            "elements": elements, "xml": text, "bars": bars}


# ---------- description helpers ----------
def pname(n):
    if n.get("step") == "?":
        return "unpitched"
    acc = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "x"}.get(n["alter"], f"({n['alter']})")
    return f"{n['step']}{acc}{n['oct']}"


def lname(n):
    t = TYPE_NAME.get(n.get("type") or "", None)
    if t is None:
        t = f"{n['dur']} quarters"
    t = "dotted " * n.get("dots", 0) + t
    if n.get("tup"):
        t += f" ({n['tup'][0]}:{n['tup'][1]})"
    return t


def beat(on):
    b = on + 1
    return str(int(b)) if b.denominator == 1 else f"{float(b):.3g}"


def desc(n):
    return f"{pname(n)} {lname(n)}" if "step" in n else f"rest {lname(n)}"


# ---------- alignment ----------
def groups(bar):
    on = sorted({n["on"] for n in bar["notes"]} | {r["on"] for r in bar["rests"]})
    return [(o, [n for n in bar["notes"] if n["on"] == o], sorted((r for r in bar["rests"] if r["on"] == o), key=lambda r: r["dur"]))
            for o in on]


def gcost(a, b):
    pa = sorted((n["dia"], n["alter"]) for n in a[1])
    pb = sorted((n["dia"], n["alter"]) for n in b[1])
    da = sorted(n["dur"] for n in a[1]) + [r["dur"] for r in a[2]]
    db = sorted(n["dur"] for n in b[1]) + [r["dur"] for r in b[2]]
    on = 0 if a[0] == b[0] else 0.2       # prefer pairing groups that start on the same beat
    if bool(a[1]) != bool(b[1]):
        return 1.5 + on
    return (0 if pa == pb else 0.6) + (0 if da == db else 0.4) + on


def length_kind(a, b):
    """kind for two notes or rests of the same pitch whose lengths differ."""
    if (a["tup"] is None) != (b["tup"] is None):
        if a["tup"]:
            if a.get("trem") or a["tup"] == (2, 1):    # two-note tremolo: time modification 2:1, no tuplet
                return "tremolo_lost"
            return "tuplet_lost" if a.get("tup_shown", True) else "tuplet_lost_hidden"
        return "tuplet_added"
    if a["tup"] and b["tup"] and a["tup"] != b["tup"]:
        return "tuplet_other"
    r = b["dur"] / a["dur"] if a["dur"] else None
    if r in (Fraction(3, 2), Fraction(2, 3)):
        return "dot"
    if r in (2, Fraction(1, 2)):
        return "half_double"
    return "length_other"


SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"


def key_alter(fifths, step):
    if fifths > 0:
        return 1 if step in SHARP_ORDER[:fifths] else 0
    if fifths < 0:
        return -1 if step in FLAT_ORDER[:-fifths] else 0
    return 0


def align_bar(gb, pb, staff, bi, out, stats, ctx=None):
    """Append error records for one staff-bar; count correct notes in stats.
    Notes that end up unpaired on one side are first offered to an onset pass: a missing true note and an added
    predicted note of the same pitch in the same bar and staff, at different beats, become one "onset" mistake."""
    G, P = groups(gb), groups(pb)
    n, m = len(G), len(P)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + gcost(G[i - 1], P[j - 1]))
    pairs, i, j = [], n, m
    while i or j:
        if i and j and abs(D[i][j] - (D[i - 1][j - 1] + gcost(G[i - 1], P[j - 1]))) < 1e-9:
            pairs.append((G[i - 1], P[j - 1])); i -= 1; j -= 1
        elif i and abs(D[i][j] - (D[i - 1][j] + 1)) < 1e-9:
            pairs.append((G[i - 1], None)); i -= 1
        else:
            pairs.append((None, P[j - 1])); j -= 1

    def rec(kind, g=(), p=(), text=""):
        out.append({"k": kind, "s": staff, "b": bi, "g": [x["id"] for x in g], "p": [x["id"] for x in p], "t": text})

    miss, extra = [], []     # [note, origin, group key]; origin: event / chord / as_rest (miss), event / chord / rest_as_note (extra)
    rest_note = {}           # group key -> (gt rests, pred notes) for rests read as notes
    note_rest = {}           # group key -> (gt notes, pred rests) for notes read as rests

    def rest_pairs(gr, pr, at):
        gr, pr = list(gr), list(pr)
        for a in list(gr):
            b = next((b for b in pr if b["dur"] == a["dur"]), None)
            if b is not None:
                gr.remove(a); pr.remove(b); stats["gt_rests_ok"] += 1
        for a, b in zip(gr, pr):
            k = length_kind(a, b) if (a["tup"] is None) != (b["tup"] is None) or (a["tup"] and b["tup"] and a["tup"] != b["tup"]) else "rest_length"
            rec(k, [a], [b], f"{at}: {desc(a)} read as {desc(b)}")
        for a in gr[len(pr):]:
            rec("rest_missed", [a], (), f"{at}: {desc(a)} not read")
        for b in pr[len(gr):]:
            rec("rest_extra", (), [b], f"{at}: {desc(b)} added")

    for gi, (g, p) in enumerate(reversed(pairs)):
        if g is not None and p is None:
            miss += [[x, "event", gi] for x in g[1]]
            for r in g[2]:
                rec("rest_missed", [r], (), f"beat {beat(g[0])}: {desc(r)} not read")
            continue
        if g is None:
            extra += [[x, "event", gi] for x in p[1]]
            for r in p[2]:
                rec("rest_extra", (), [r], f"beat {beat(p[0])}: {desc(r)} added")
            continue
        at = f"beat {beat(g[0])}"
        if not g[1] and not p[1]:
            rest_pairs(g[2], p[2], at)
            continue
        if not g[1]:
            rest_note[gi] = (g[2], p[1])
            extra += [[x, "rest_as_note", gi] for x in p[1]]
            continue
        if not p[1]:
            note_rest[gi] = (g[1], p[2])
            miss += [[x, "as_rest", gi] for x in g[1]]
            continue
        gl, pl = list(g[1]), list(p[1])
        for a in list(gl):          # same pitch and same length first (two voices may share a pitch at one onset)
            b = next((b for b in pl if b["dia"] == a["dia"] and b["alter"] == a["alter"] and b["dur"] == a["dur"]), None)
            if b is not None:
                gl.remove(a); pl.remove(b); stats["gt_notes_ok"] += 1
        for a in list(gl):
            b = next((b for b in pl if b["dia"] == a["dia"] and b["alter"] == a["alter"]), None)
            if b is None:
                continue
            gl.remove(a); pl.remove(b)
            rec(length_kind(a, b), [a], [b], f"{at}: {desc(a)} read as {desc(b)}")
            stats["gt_notes_wrong"] += 1
        for a in list(gl):
            if not pl:
                break
            b = min(pl, key=lambda b: abs(b["dia"] - a["dia"]))
            dd = abs(a["dia"] - b["dia"])
            if dd > 4 and a["step"] != b["step"]:     # more than a fifth apart: unrelated notes, not a misread pitch
                continue
            gl.remove(a); pl.remove(b)
            kind = ("accidental" if dd == 0 else "enharmonic" if a["midi"] == b["midi"] else
                    "octave" if a["step"] == b["step"] else "step1" if dd == 1 else "step2" if dd == 2 else "step_far")
            if kind == "accidental" and ctx:
                gk, pk = ctx["gk"].get(staff, 0), ctx["pk"].get(staff, 0)
                if gk != pk and b["alter"] - a["alter"] == key_alter(pk, a["step"]) - key_alter(gk, a["step"]) != 0:
                    kind = "accidental_key"
            if kind == "octave" and dd == 7 and a.get("shift", 0) != b.get("shift", 0):
                kind = "octave_8va"
            extra_t = " (length also wrong)" if a["dur"] != b["dur"] else ""
            rec(kind, [a], [b], f"{at}: {desc(a)} read as {desc(b)}{extra_t}")
            stats["gt_notes_wrong"] += 1
        orig = "chord" if len(g[1]) > 1 or len(p[1]) > 1 else "event"
        miss += [[x, orig, gi, g] for x in gl]
        extra += [[x, orig, gi, g] for x in pl]
        rest_pairs(g[2], p[2], at)

    # leftover pass: the same note on both sides (the group alignment can leave it unpaired in multi-voice bars)
    for mi_ in list(miss):
        a = mi_[0]
        e = next((e for e in extra if e[0]["on"] == a["on"] and e[0]["dia"] == a["dia"] and e[0]["alter"] == a["alter"] and e[0]["dur"] == a["dur"]), None)
        if e is not None:
            miss.remove(mi_); extra.remove(e); stats["gt_notes_ok"] += 1
    for mi_ in list(miss):
        a = mi_[0]
        e = next((e for e in extra if e[0]["on"] == a["on"] and e[0]["dia"] == a["dia"] and e[0]["alter"] == a["alter"]), None)
        if e is not None:
            miss.remove(mi_); extra.remove(e)
            rec(length_kind(a, e[0]), [a], [e[0]], f"beat {beat(a['on'])}: {desc(a)} read as {desc(e[0])}")
            stats["gt_notes_wrong"] += 1

    # onset pass: same pitch, other beat, same staff and bar
    for mi_ in sorted(miss, key=lambda e: e[0]["on"]):
        cands = [e for e in extra if e[0]["dia"] == mi_[0]["dia"] and e[0]["alter"] == mi_[0]["alter"] and e[0]["on"] != mi_[0]["on"]
                 and abs(e[0]["on"] - mi_[0]["on"]) <= 1]     # at most one beat (quarter) away; further is missing + added
        if not cands:
            continue
        e = min(cands, key=lambda e: abs(e[0]["on"] - mi_[0]["on"]))
        a, b = mi_[0], e[0]
        extra.remove(e); miss.remove(mi_)
        also = " (length also wrong)" if a["dur"] != b["dur"] else ""
        rec("onset", [a], [b], f"{pname(a)} {lname(a)} on beat {beat(a['on'])} read on beat {beat(b['on'])}{also}")
        stats["gt_notes_wrong"] += 1
    # what is left
    by_group = defaultdict(list)
    for e in miss:
        by_group[(e[1], e[2])].append(e)
    for (origin, gi), es in by_group.items():
        notes = [e[0] for e in es]
        at = f"beat {beat(notes[0]['on'])}"
        stats["gt_notes_wrong"] += len(notes)
        if origin == "event":
            rec("note_missed", notes, (), f"{at}: " + " ".join(desc(x) for x in notes) + " not read")
        elif origin == "chord":
            chord = " ".join(pname(x) for x in es[0][3][1])
            for x in notes:
                rec("chord_missed", [x], (), f"{at}: chord {chord}, {pname(x)} not read")
        else:
            rests = note_rest[gi][1]
            rec("note_as_rest", notes, rests, f"{at}: " + " ".join(desc(x) for x in notes) + " read as " + (" ".join(desc(x) for x in rests)))
    for gi, (gn, pr) in note_rest.items():   # all notes moved by the onset pass: the predicted rest is simply added
        if not by_group.get(("as_rest", gi)):
            for r in pr:
                rec("rest_extra", (), [r], f"beat {beat(r['on'])}: {desc(r)} added")
    by_group = defaultdict(list)
    for e in extra:
        by_group[(e[1], e[2])].append(e)
    for (origin, gi), es in by_group.items():
        notes = [e[0] for e in es]
        at = f"beat {beat(notes[0]['on'])}"
        if origin == "event":
            rec("note_extra", (), notes, f"{at}: " + " ".join(desc(x) for x in notes) + " added")
        elif origin == "chord":
            chord = " ".join(pname(x) for x in es[0][3][1])
            for x in notes:
                rec("chord_extra", (), [x], f"{at}: chord {chord}, {pname(x)} added")
        else:
            rests = rest_note[gi][0]
            rec("rest_as_note", rests, notes, f"{at}: " + " ".join(desc(x) for x in rests) + " read as " + " ".join(desc(x) for x in notes))
    for gi, (gr, pn) in rest_note.items():
        if not by_group.get(("rest_as_note", gi)):
            for r in gr:
                rec("rest_missed", [r], (), f"beat {beat(r['on'])}: {desc(r)} not read")


def compare(gt_path, pred_path):
    G = read(Path(gt_path))
    n_notes = sum(len(b["notes"]) for b in G["bars"])
    n_rests = sum(len(b["rests"]) for b in G["bars"])
    base = {"n_gt_notes": n_notes, "n_gt_rests": n_rests, "n_gt_bars": G["n_bars"],
            "gt_elements": [dict(c) for c in G["elements"]], "gt_bar_numbers": [b["number"] for b in G["bars"]]}
    def failed(why):
        ids = [n["id"] for b in G["bars"] for n in b["notes"]]
        return {**base, "failed": why, "errors": [{"k": "line_failed", "s": 0, "b": 0, "g": ids, "p": [], "t": f"{why}: all {len(ids)} notes count as not read"}],
                "stats": {}, "bar_map": [None] * G["n_bars"]}
    if not pred_path or not Path(pred_path).exists():
        return failed("no prediction file")
    try:
        P = read(Path(pred_path))
    except Exception as e:  # noqa: BLE001
        return failed(f"prediction unreadable ({type(e).__name__})")
    out, stats = [], Counter()
    def keyname(f):
        return "no sharps or flats" if f == 0 else f"{abs(f)} {'sharp' if f > 0 else 'flat'}{'s' if abs(f) > 1 else ''}"
    # line start
    gh, ph = G["head"], P["head"]
    if gh["time"] != ph["time"]:
        k = "time_invented" if gh["time"] is None else "time_missed" if ph["time"] is None else "time_wrong"
        out.append({"k": k, "s": 0, "b": 0, "g": [], "p": [], "t": f"true score: {gh['time'] or 'none printed'}, prediction: {ph['time'] or 'none'}"})
    for s in sorted(set(gh["key"]) | set(ph["key"]) | {1, 2}):
        gk, pk = gh["key"].get(s, 0), ph["key"].get(s, 0)
        if gk != pk:
            out.append({"k": "key", "s": s, "b": 0, "g": [], "p": [], "t": f"{'upper' if s == 1 else 'lower'} staff: {keyname(gk)} read as {keyname(pk)}"})
    for s in sorted(set(gh["clef"]) | set(ph["clef"])):
        if gh["clef"].get(s) != ph["clef"].get(s):
            cn = {"G2": "treble clef", "F4": "bass clef", "C3": "alto clef", "C4": "tenor clef", None: "no clef"}
            out.append({"k": "clef", "s": s, "b": 0, "g": [], "p": [], "t": f"{'upper' if s == 1 else 'lower'} staff: {cn.get(gh['clef'].get(s), gh['clef'].get(s))} read as {cn.get(ph['clef'].get(s), ph['clef'].get(s))}"})
    if G["n_bars"] != P["n_bars"]:
        out.append({"k": "bar_count", "s": 0, "b": 0, "g": [], "p": [], "t": f"{G['n_bars']} bars read as {P['n_bars']}"})
    if not P["bars"]:
        return failed("prediction has no bars")
    # bars: same count -> paired by position; different count -> aligned by content (edit distance over bars)
    bmap = bar_map(G, P)
    after = {}   # predicted bar with no partner -> the true bar it follows (for placing it in the tool)
    last = -1
    inv = {j: i for i, j in enumerate(bmap) if j is not None}
    for j in range(P["n_bars"]):
        if j in inv:
            last = inv[j]
        else:
            after[j] = max(last, 0)
    for bi, j in enumerate(bmap):
        if j is None:
            out.append({"k": "bar_missed", "s": 0, "b": bi, "g": [], "p": [], "t": f"bar {bi + 1} not read"})
    for j, bi in after.items():
        out.append({"k": "bar_extra", "s": 0, "b": bi, "g": [], "p": [], "pb": j, "t": f"a bar added after bar {bi + 1}" if j else "a bar added before bar 1"})
    for s, gbars in G["staves"].items():
        pbars = P["staves"].get(s, [])
        for bi, gb in enumerate(gbars):
            j = bmap[bi] if bi < len(bmap) else None
            if j is None or j >= len(pbars):
                if gb["notes"]:
                    out.append({"k": "note_missed", "s": s, "b": bi, "g": [x["id"] for x in gb["notes"]], "p": [],
                                "t": f"{len(gb['notes'])} notes in a bar the prediction does not have"})
                stats["gt_notes_wrong"] += len(gb["notes"])
                continue
            align_bar(gb, pbars[j], s, bi, out, stats, {"gk": G["head"]["key"], "pk": P["head"]["key"]})
        for j, bi in after.items():
            if j < len(pbars) and pbars[j]["notes"]:
                out.append({"k": "note_extra", "s": s, "b": bi, "g": [], "p": [x["id"] for x in pbars[j]["notes"]], "pb": j,
                            "t": f"{len(pbars[j]['notes'])} notes in an added bar"})
    for s in P["staves"]:
        if s not in G["staves"]:
            for j, pb in enumerate(P["staves"][s]):
                if pb["notes"]:
                    out.append({"k": "note_extra", "s": s, "b": inv.get(j, after.get(j, 0)), "g": [], "p": [x["id"] for x in pb["notes"]],
                                "t": f"{len(pb['notes'])} notes on staff {s}, which the true score does not have"})
    # notation elements per bar (true bar against its partner; added bars count as extra)
    for bi in range(G["n_bars"]):
        j = bmap[bi]
        ge = G["elements"][bi]
        pe = P["elements"][j] if j is not None else Counter()
        for e in ELEMENTS:
            d = pe.get(e, 0) - ge.get(e, 0)
            if d:
                out.append({"k": f"el_{'missing' if d < 0 else 'extra'}:{e}", "s": 0, "b": bi, "g": [], "p": [], "n": abs(d),
                            "t": f"{e}: {ge.get(e, 0)} in the true score, {pe.get(e, 0)} in the prediction"})
    for j, bi in sorted(after.items()):
        for e, v in sorted(P["elements"][j].items()):
            if v and e in ELEMENTS:
                out.append({"k": f"el_extra:{e}", "s": 0, "b": bi, "g": [], "p": [], "n": v, "pb": j,
                            "t": f"{e}: {v} in a bar the true score does not have"})
    staff_swaps(G, P, out)
    stats["n_bars_pred"] = P["n_bars"]
    return {**base, "errors": out, "stats": dict(stats), "pred_elements": [dict(c) for c in P["elements"]], "bar_map": bmap}


def staff_swaps(G, P, out):
    """A true note missing on one staff and the same pitch added at the same beat of the same bar on the other staff is one
    mistake: the right note on the other staff (cross-staff passages, hand-based staves). Changes out in place."""
    gnote = {n["id"]: n for b in G["bars"] for n in b["notes"]}
    pnote = {n["id"]: n for b in P["bars"] for n in b["notes"]}
    cand = defaultdict(list)
    for e in out:
        if e["k"] in ("note_extra", "chord_extra") and "pb" not in e:   # not from bars the true score does not have
            for pid in e["p"]:
                n = pnote.get(pid)
                if n:
                    cand[(e["b"], n["midi"], n["on"])].append((e, pid, n["staff"]))
    swaps, touched = [], set()
    for e in out:
        if e["k"] not in ("note_missed", "chord_missed"):
            continue
        for gid in list(e["g"]):
            g = gnote.get(gid)
            if not g:
                continue
            for c in cand.get((e["b"], g["midi"], g["on"]), []):
                e2, pid, st = c
                if st != g["staff"] and pid in e2["p"]:
                    e["g"].remove(gid); e2["p"].remove(pid); touched.update((id(e), id(e2)))
                    pn = pnote[pid]
                    ln = "" if pn["dur"] == g["dur"] else f", as {lname(pn)}"
                    swaps.append({"k": "staff_swap", "s": g["staff"], "b": e["b"], "g": [gid], "p": [pid],
                                  "t": f"beat {beat(g['on'])}: {desc(g)} written on the {'upper' if st == 1 else 'lower'} staff{ln}"})
                    break
    kept = []
    for e in out:
        if id(e) in touched:
            if not e["g"] and not e["p"]:
                continue
            ns = [gnote[x] for x in e["g"] if x in gnote] if e["g"] else [pnote[x] for x in e["p"] if x in pnote]
            if ns:
                e["t"] = f"beat {beat(min(n['on'] for n in ns))}: " + " ".join(desc(n) for n in ns) + (" not read" if e["g"] else " added") \
                    + " (the rest of this group is on the other staff)"
        kept.append(e)
    out[:] = kept + swaps


def bar_map(G, P):
    """For every true bar the index of its predicted partner or None. Same number of bars: by position.
    Otherwise an edit-distance alignment whose substitution cost is 1 - Dice overlap of the bars' (staff, pitch) multisets."""
    n, m = G["n_bars"], P["n_bars"]
    if n == m:
        return list(range(n))
    def sig(R, i):
        return Counter((nn["staff"], nn["dia"], nn["alter"]) for nn in R["bars"][i]["notes"])
    A = [sig(G, i) for i in range(n)]
    B = [sig(P, j) for j in range(m)]
    def cost(i, j):
        a, b = A[i], B[j]
        tot = sum(a.values()) + sum(b.values())
        return 0.0 if not tot else 1 - 2 * sum((a & b).values()) / tot
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + cost(i - 1, j - 1))
    res, i, j = [None] * n, n, m
    while i or j:
        if i and j and abs(D[i][j] - (D[i - 1][j - 1] + cost(i - 1, j - 1))) < 1e-9:
            res[i - 1] = j - 1; i -= 1; j -= 1
        elif i and abs(D[i][j] - (D[i - 1][j] + 1)) < 1e-9:
            i -= 1
        else:
            j -= 1
    return res


def _job(a):
    model, row, pred = a
    try:
        r = compare(row["gt"], pred)
    except Exception as e:  # noqa: BLE001
        r = {"failed": f"true score unreadable: {e!r}"[:200], "errors": [], "stats": {}}
    r.update(model=model, page_id=row["page_id"], song=row.get("song"))
    return r


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    models = dict(a.split("=", 1) for a in sys.argv[2:])
    rows = [r for r in map(json.loads, MANIFEST.read_text().splitlines()) if r["tier"] == "tuning"]
    jobs = [(m, r, str(Path(d) / f"{r['page_id']}.musicxml")) for m, d in models.items() for r in rows]
    with ProcessPoolExecutor(16) as ex, open(out / "records.jsonl", "w") as f:
        for i, r in enumerate(ex.map(_job, jobs, chunksize=8)):
            f.write(json.dumps(r) + "\n")
    json.dump({"models": models, "kinds": KINDS, "elements": ELEMENTS}, open(out / "meta.json", "w"), indent=1)
    print("wrote", out / "records.jsonl", len(jobs), "rows")


if __name__ == "__main__":
    main()
