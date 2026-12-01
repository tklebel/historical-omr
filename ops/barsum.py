"""Bar-sum: do the notes of every measure of an LMX line add up to the length of the measure? One rule for the beam re-rank
(ops/beam_rerank.py) and the RL reward (ops/lmx_rewards_145.py). Works on the measure dicts of lmx_rewards_145.parse().

The rules (docs/reviews/barsum_unify_1201.md has the measurements behind each choice):
 1. Duration of a note or rest = base x dots x tuplet ratio (parse). Grace notes and chord notes after the first add 0. A forward adds its
    length to its voice. A backup adds nothing: a voice is the sum of its own events. Lengths are exact fractions, no tolerance.
 2. A voice belongs to the staff of its first note or rest. The length of a staff in a bar is the length of its fullest voice. Other voices
    of the staff may be shorter (partial second voices are legal). A voice that moves to the other staff and back stays with its first staff.
 3. A whole-bar rest ("rest:measure") fills the bar, whatever the bar length is.
 4. Bar length E = the time signature in force. Without one, the most common staff length among the bars after the first (all staves,
    lengths above 0), counted over every hypothesis of the line when the caller passes several (the re-rank), else over the line itself.
    Whole-bar rests count 0 for this. No time signature and no bar with notes: nothing is checked (status None).
 5. A bar is broken ("overfull") when a voice is longer than E, or ("underfull") when a staff that has a voice in the bar is shorter than E, or
    ("underfull") when the bar has no note or rest at all. A staff with no voice in the bar is not judged (voices that cross to the other
    staff leave a staff without a home voice in 4% of true bars); a whole missing staff is the job of the staves count in
    lmx_rewards_145.check()["staffs"], not of this rule.
 6. The first and the last bar of a line can be cut by the line edge. There, a short bar whose present staves all have the same length passes
    (pickup, cut bar). An over-full bar, or short staves that disagree, is broken as anywhere else.
 7. Direction marks (LMX-plus) are removed before parse (lmx_rewards_145.strip_directions). Ties, slurs, accidentals, keys and pitches play no role.
Bars checked = all bars with status not None. share_ok is what the re-rank maximises, bar_frac (1 - share of ok among checked bars) is the RL penalty."""
from collections import Counter, defaultdict
from fractions import Fraction as F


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


def bar_length(ms_list: list) -> F | None:
    """The line's bar length when no time signature gives it: most common staff length over the bars after the first, over all the
    parsed hypotheses given (pass [ms] for one answer)."""
    common = Counter()
    for ms in ms_list:
        for m in ms[1:]:
            for length in staff_lengths(m).values():
                if length > 0:
                    common[length] += 1
    return common.most_common(1)[0][0] if common else None


def bar_status(ms: list, line_bar=None) -> list:
    """One entry per bar: "ok", "overfull", "underfull" or None (no bar length known). line_bar = bar_length([ms]) unless the caller pools it."""
    if line_bar is None:
        line_bar = bar_length([ms])
    out, last = [], len(ms) - 1
    for k, m in enumerate(ms):
        E = m["time"] if m["time"] is not None else line_bar
        if E is None:
            out.append(None)
            continue
        voices = voice_lengths(m, E)
        staffs = staff_lengths(m, E)
        if any(v > E for v in voices.values()):
            out.append("overfull")
        elif not staffs or any(length < E for length in staffs.values()):
            cut = k in (0, last) and staffs and len(set(staffs.values())) == 1 and 0 < next(iter(staffs.values()))
            out.append("ok" if cut else "underfull")
        else:
            out.append("ok")
    return out


def bar_sum(ms: list) -> list[tuple]:
    """The broken bars of one answer as [(kind, bar index)], kind "overfull" or "underfull"."""
    return [(s, k) for k, s in enumerate(bar_status(ms)) if s in ("overfull", "underfull")]


def bar_frac(ms: list) -> float:
    """Share of the checked bars that are broken: the RL penalty. 0 when no bar can be checked."""
    st = [s for s in bar_status(ms) if s is not None]
    return sum(s != "ok" for s in st) / len(st) if st else 0.0


def share_ok(ms_list: list) -> list[float]:
    """For the n-best of one line (parsed hypotheses): per hypothesis, bars that are ok / all its bars (an unchecked bar is not ok).
    The bar length is pooled over the hypotheses, so a hypothesis cannot pick its own."""
    line_bar = bar_length(ms_list)
    return [sum(s == "ok" for s in bar_status(ms, line_bar)) / len(ms) if ms else 0.0 for ms in ms_list]
