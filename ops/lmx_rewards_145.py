"""Verifiable rewards on LMX token strings for GRPO (issue #138): rule checks plus a token edit distance to the true score.

Pure Python + numpy, no MusicXML and no music21, so a reward costs about a millisecond per answer.

Rules (each check returns a list of violations; empty = pass). False-alarm rates measured 2026-11-30 on the 14,390 true scores of
olimpic-synthetic-lmx (ops/lmx_rule_rates.py):
  bar_sum       (rule 1)  2.7%  inner bars (not the first, not the last of the line): no voice overflows and EACH STAFF has a voice
                                that fills the bar (a full left hand must not hide a short right hand). Bar length = the time
                                signature if the line has one, else the most common fullest-voice length of the inner bars. Other
                                voices may be shorter (partial second voices are legal); a whole-bar rest fills the bar.
  key_natural   (rule 2a) 3.8%  a natural on step s that cancels nothing earlier in the line, outside bar 1, needs a key that alters s.
  key_redundant (rule 2b) 3.8%  a sharp/flat the key already gives, same exclusions.
  tie_pitch     (rule 3a) 1.5%  a tied:stop must close an open tied:start of the same step+octave; ties may cross the line's edges.
  slur_same     (rule 3b) 8.2%  a slur over exactly two consecutive same-pitch notes of one voice ("should be a tie").
In the pilot reward only rules 1 and 3a carry a penalty (issue #138, 2026-11-30); 2a, 2b, 3b are computed and logged.
Durations: base x (2 - 1/2^dots) x tuplet ratio, whatever the order of the dot and ratio words (the true scores write "half 2in1 dot").

What the rules cannot see (#145 review), so the truth-match term and the logged counts (check()) have to guard it:
  - the first and last bar of a line are never checked (pickups, cut bars): an answer of 2 bars has no inner bar and no penalty;
  - without a time signature in the line the bar length is the answer's own most common bar length: an answer short by the same
    amount in every bar passes;
  - a bar replaced by a whole-bar rest passes rule 1;
  - an answer without one of the staves (no left hand at all) passes rules 1 and 3a; check()["staffs"] against the true score's shows it.
"""
import re
from collections import Counter, defaultdict
from fractions import Fraction as F

import numpy as np

TYPES = {"breve": F(8), "whole": F(4), "half": F(2), "quarter": F(1), "eighth": F(1, 2), "16th": F(1, 4), "32nd": F(1, 8),
         "64th": F(1, 16), "128th": F(1, 32), "256th": F(1, 64), "512th": F(1, 128), "1024th": F(1, 256)}
PITCH = re.compile(r"^[A-G][0-9]$")
RATIO = re.compile(r"^(\d+)in(\d+)$")
ACC = {"sharp", "flat", "natural", "double-sharp", "flat-flat", "natural-flat", "natural-sharp"}
SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"
DIRECTION_PREFIXES = ("dynamics:", "wedge:", "pedal:")   # LMX-plus marks (#131, train/lmxplus_target.py)
RULES = ("bar_sum", "key_natural", "key_redundant", "tie_pitch", "slur_same")
COUNTS = ("n_tokens", "n_measures", "n_notes", "n_rests", "n_measure_rests", "n_tuplets", "n_ties", "n_slurs", "n_accidentals")
PILOT_WEIGHTS = {"bar_sum": 0.05, "tie_pitch": 0.05}   # lambda per rule in the pilot; absent rules are logged only


def key_alters(fifths: int) -> set:
    return set(SHARP_ORDER[:fifths]) if fifths > 0 else set(FLAT_ORDER[:-fifths]) if fifths < 0 else set()


def _new_note(voice, staff):
    return {"kind": "note", "pitch": None, "dur": F(0), "chord": False, "grace": False, "voice": voice, "staff": staff, "acc": None,
            "tie_start": False, "tie_stop": False, "slur_start": False, "slur_stop": False, "prefix": False}


def parse(tokens) -> list[dict]:
    """LMX tokens (list or space-separated string) -> measures [{key, time, events}]. Events: notes/rests (pitch, dur, chord, grace,
    voice, staff, acc, tie/slur flags) and backup/forward (dur). voice and staff are sticky: LMX writes them only when they change."""
    toks = tokens.split() if isinstance(tokens, str) else tokens
    measures, cur, ev = [], None, None
    key, time, voice, staff, beats = 0, None, 1, 1, None
    for t in toks:
        if t == "measure":
            cur = {"key": key, "time": time, "events": []}
            measures.append(cur)
            ev = None
        elif cur is None:
            continue
        elif t.startswith("key:fifths:"):
            key = cur["key"] = int(t.split(":")[2])
        elif t.startswith("beats:"):
            beats = int(t.split(":")[1])
        elif t.startswith("beat-type:") and beats is not None:
            time = cur["time"] = F(beats * 4, int(t.split(":")[1]))
            beats = None
        elif t in ("backup", "forward"):
            ev = {"kind": t, "dur": F(0), "voice": None}
            cur["events"].append(ev)
        elif t in ("grace", "chord", "rest") or PITCH.match(t):
            if not (ev is not None and ev.get("prefix")):   # a grace/chord prefix waits for its pitch; anything else starts a note
                ev = _new_note(voice, staff)
                cur["events"].append(ev)
            if t in ("grace", "chord"):
                ev[t] = ev["prefix"] = True
            else:
                ev["prefix"] = False
                if t == "rest":
                    ev["kind"] = "rest"
                else:
                    ev["pitch"] = t
        elif t.startswith("voice:"):
            voice = int(t.split(":")[1])
            if ev is not None:
                ev["voice"] = voice
        elif t.startswith("staff:"):
            staff = int(t.split(":")[1])
            if ev is not None and ev["kind"] in ("note", "rest"):
                ev["staff"] = staff
        elif ev is None:
            continue
        elif t in TYPES:
            if ev["kind"] in ("backup", "forward"):
                ev["dur"] += TYPES[t]
            else:
                ev["dur"], ev["base"], ev["dots"], ev["ratio"] = TYPES[t], TYPES[t], 0, F(1)
        elif t == "dot" and "base" in ev:
            ev["dots"] += 1
            ev["dur"] = ev["base"] * (2 - F(1, 2 ** ev["dots"])) * ev["ratio"]   # dots count before the ratio is applied: "half 2in1 dot"
        elif RATIO.match(t) and ev["kind"] in ("note", "rest"):
            a, b = map(int, RATIO.match(t).groups())
            ev["ratio"] = F(b, a)
            ev["dur"] = ev["dur"] * ev["ratio"] if "base" in ev else ev["dur"]
        elif t in ACC:
            ev["acc"] = t
        elif t == "rest:measure":   # a whole-bar rest: no type token, it fills whatever the bar is
            ev["measure_rest"] = True
        elif t in ("tied:start", "tied:stop", "slur:start", "slur:stop"):
            ev[t.replace("tied", "tie").replace(":", "_")] = True
    for m in measures:   # a forward is an invisible rest: of the voice it introduces, else of the voice it ends
        es = m["events"]
        for j, e in enumerate(es):
            if e["kind"] == "forward":
                nxt = es[j + 1] if j + 1 < len(es) else None
                prev = next((x for x in reversed(es[:j]) if x["kind"] in ("note", "rest")), None)
                e["voice"] = nxt["voice"] if nxt and nxt["kind"] in ("note", "rest") else prev["voice"] if prev else 1
    return measures


def voice_lengths(m: dict, bar=None) -> dict:
    """Length of every voice in the bar. A whole-bar rest counts as `bar` (0 when the bar length is not known yet)."""
    tot = defaultdict(F)
    for e in m["events"]:
        if e["kind"] == "forward" or (e["kind"] in ("note", "rest") and not e["chord"] and not e["grace"]):
            tot[e["voice"]] += (bar or F(0)) if e.get("measure_rest") else e["dur"]
    return tot


def staff_lengths(m: dict, bar=None) -> dict:
    """Per staff, the length of its fullest voice. A voice belongs to the staff of its first note or rest (a cross-staff note
    later in the voice does not move it)."""
    home = {}
    for e in m["events"]:
        if e["kind"] in ("note", "rest"):
            home.setdefault(e["voice"], e["staff"])
    out = defaultdict(F)
    for v, length in voice_lengths(m, bar).items():
        s = home.get(v, 1)
        out[s] = max(out[s], length)
    return out


def bar_sum(ms: list[dict]) -> list[tuple]:
    """Every staff of an inner bar has a voice that fills the bar, and no voice is longer than the bar. Checked per staff because a
    full left hand must not hide a right hand that is a beat short (the example of issue #138)."""
    inner = ms[1:-1]
    if not inner:
        return []
    lens = [max(voice_lengths(m).values(), default=F(0)) for m in inner]   # whole-bar rests count 0 here: they say nothing about the length
    mode = Counter(x for x in lens if x > 0).most_common(1)[0][0] if any(x > 0 for x in lens) else None
    out = []
    for k, m in enumerate(inner, start=1):
        bar = m["time"] if m["time"] is not None else mode
        if bar is None:   # no time signature and no bar with notes: nothing to check against
            continue
        if any(v > bar for v in voice_lengths(m, bar).values()):
            out.append(("overfull", k))
        elif any(length < bar for length in staff_lengths(m, bar).values()):
            out.append(("underfull", k))
    return out


def key_rules(ms: list[dict], skip_first_bar: bool = True) -> tuple[list, list]:
    """Courtesy accidentals (one written earlier in the line on the same step, any bar or staff) say nothing about the key and are
    skipped; so is bar 0, whose courtesy accidentals may refer to the previous line, which the model cannot see."""
    nat, red, line_seen = [], [], set()
    for k, m in enumerate(ms):
        alters, flats, seen, bar_steps = key_alters(m["key"]), m["key"] < 0, set(), set()
        for e in m["events"]:
            if e["kind"] != "note" or not e["pitch"]:
                continue
            step = e["pitch"][0]
            if e["acc"] and (e["staff"], step) not in seen and step not in line_seen and not (skip_first_bar and k == 0):
                if e["acc"] == "natural" and step not in alters:
                    nat.append((k, e["pitch"]))
                if e["acc"] in ("sharp", "flat") and step in alters and (e["acc"] == "flat") == flats:
                    red.append((k, e["pitch"], e["acc"]))
            if e["acc"]:
                seen.add((e["staff"], step))
                bar_steps.add(step)
        line_seen |= bar_steps
    return nat, red


def tie_slur(ms: list[dict]) -> tuple[list, list]:
    notes = [(k, e) for k, m in enumerate(ms) for e in m["events"] if e["kind"] == "note" and e["pitch"] and not e["grace"]]
    bad, open_ties, last = [], defaultdict(list), len(ms) - 1   # per pitch, the bars of the ties still open
    for k, e in notes:
        if e["tie_stop"]:
            if open_ties[e["pitch"]]:
                open_ties[e["pitch"]].pop()   # a tie ends on the next note of its pitch: it closes the most recent open one
            elif k > 0:   # a tie from the previous line may stop in bar 0
                bad.append(("stop_without_start", k, e["pitch"]))
        if e["tie_start"]:
            open_ties[e["pitch"]].append(k)
    bad += [("start_without_stop", k, p) for p, ks in open_ties.items() for k in ks if k != last]   # ties into the next line are legal
    by_voice, same = defaultdict(list), []
    for _, e in notes:
        if not e["chord"]:
            by_voice[e["voice"]].append(e)
    for seq in by_voice.values():
        same += [a["pitch"] for a, b in zip(seq, seq[1:]) if a["slur_start"] and b["slur_stop"] and a["pitch"] == b["pitch"]]
    return bad, same


def well_formed(toks: list[str], ms: list[dict]) -> bool:
    """The answer can be read as a line of music: it starts with a measure, holds at least one note or rest, and every note and rest
    has a duration (a type word), except grace notes and whole-bar rests. A cheap stand-in for "the LMX converts"; the real converter
    runs in its own venv by subprocess, too slow inside the training loop."""
    if not toks or toks[0] != "measure":
        return False
    events = [e for m in ms for e in m["events"] if e["kind"] in ("note", "rest")]
    return bool(events) and all(e["dur"] > 0 or e["grace"] or e.get("measure_rest") for e in events)


def strip_directions(toks: list[str]) -> list[str]:
    """LMX-plus -> LMX for the rules: drop every direction mark and the staff token that follows it. That staff token belongs to the
    mark and does not change the staff of the notes around it (lmxplus_target.strip_plus does the same), so it must not reach parse()."""
    out, skip_staff = [], False
    for t in toks:
        if t.startswith(DIRECTION_PREFIXES):
            skip_staff = True
            continue
        if skip_staff and t.startswith("staff:"):
            skip_staff = False
            continue
        skip_staff = False
        out.append(t)
    return out


def check(tokens) -> dict:
    """All rules on one answer. bar_frac = share of inner bars broken (the rule-1 penalty).
    Counts for the cheating guard (#145 review): the cheapest way to satisfy the rules is to delete notes or ties, insert rests or
    whole-bar rests, drop a staff or shorten the line, so the training log compares each count with the true score: n_tokens,
    n_measures, n_notes, n_rests, n_measure_rests, n_tuplets (ratio words such as 3in2), n_ties, n_slurs, n_accidentals, staffs.
    LMX-plus marks are removed first (strip_directions); other tokens the rules do not know are ignored."""
    toks = strip_directions(tokens.split() if isinstance(tokens, str) else list(tokens))
    ms = parse(toks)
    nat, red = key_rules(ms)
    tie, slur = tie_slur(ms)
    bars = bar_sum(ms)
    n_inner = max(0, len(ms) - 2)
    events = [e for m in ms for e in m["events"] if e["kind"] in ("note", "rest")]
    notes = [e for e in events if e["kind"] == "note" and e["pitch"] is not None]
    return {"well_formed": well_formed(toks, ms), "n_tokens": len(toks), "n_measures": len(ms), "n_notes": len(notes),
            "n_rests": sum(e["kind"] == "rest" for e in events), "n_measure_rests": sum(bool(e.get("measure_rest")) for e in events),
            "n_tuplets": sum(bool(RATIO.match(t)) for t in toks), "n_ties": sum(e["tie_start"] for e in notes),
            "n_slurs": sum(e["slur_start"] for e in notes), "n_accidentals": sum(e["acc"] is not None for e in notes),
            "staffs": sorted({e["staff"] for e in events}),
            "has_time": any(m["time"] is not None for m in ms), "bar_sum": bars, "bar_frac": len(bars) / n_inner if n_inner else 0.0,
            "key_natural": nat, "key_redundant": red, "tie_pitch": tie, "slur_same": slur}


def levenshtein(a, b) -> int:
    """Edit distance of two sequences (insert, delete, substitute cost 1), one numpy pass per element of a."""
    if not len(a) or not len(b):
        return max(len(a), len(b))
    vocab = {t: i for i, t in enumerate(set(a) | set(b))}
    a = np.array([vocab[t] for t in a])
    b = np.array([vocab[t] for t in b])
    j = np.arange(len(b) + 1)
    prev = j.copy()
    for i, x in enumerate(a, start=1):
        tmp = np.empty_like(prev)
        tmp[0] = i
        tmp[1:] = np.minimum(prev[:-1] + (b != x), prev[1:] + 1)   # substitute / delete
        prev = j + np.minimum.accumulate(tmp - j)                   # insert: cur[j] = min_k tmp[k] + (j - k)
    return int(prev[-1])


def ned_tok(pred, truth) -> float:
    """Token edit distance over the tokens of both, the same normalisation as OMR-NED (edits / symbols of both); 0 is perfect."""
    p = pred.split() if isinstance(pred, str) else list(pred)
    t = truth.split() if isinstance(truth, str) else list(truth)
    return levenshtein(p, t) / max(1, len(p) + len(t))


def reward(pred, truth=None, finished: bool = True, weights: dict = PILOT_WEIGHTS) -> tuple[float, dict]:
    """GRPO reward of one sampled answer: -ned_tok to the truth (if given) minus the weighted rule penalties. An answer that never
    ended (hit the length limit) or is not well formed gets -1. Returns (reward, info) with every rule's result for logging."""
    try:
        info = check(pred)
    except Exception as e:   # never let one odd answer stop a training job: it counts as not well formed
        info = {"well_formed": False, "error": repr(e), **{k: 0 for k in COUNTS}, "staffs": [], "has_time": False, "bar_frac": 0.0,
                **{k: [] for k in RULES}}
    info["ned_tok"] = ned_tok(pred, truth) if truth is not None else None
    if not finished or not info["well_formed"]:
        return -1.0, info
    r = -info["ned_tok"] if truth is not None else 0.0
    for rule, lam in weights.items():
        r -= lam * (info["bar_frac"] if rule == "bar_sum" else float(bool(info[rule])))
    return r, info
