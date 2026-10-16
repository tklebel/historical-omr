"""G7: every automatic signal is measured on the calibration set before it is trusted, per error type.

Calibration set = existing human transcriptions that never train. For a checker (any function
score -> accept/reject) we measure, per error type t:
    false-accept rate FAR_t = P(accept | label carries an error of type t)
    false-reject rate FRR   = P(reject | label is correct)
with Wilson 95% intervals. The filter policy uses a checker only for error types whose FAR upper bound is
under a written bound. Errors are planted with `corrupt` on clean ground truth at known rates, so the
measurement is checked against the truth.

Also here: teacher error correlation (effective independence) and the proxy tripwire.
"""
import copy
import math
import random

import music21 as m21

ERROR_TYPES = ("octave", "accidental", "rhythm", "tie", "drop_note", "enharmonic", "voice", "clef", "ornament")


# ---- planting errors -------------------------------------------------------------------------------

def _measure_of(n):
    return n.getContextByClass(m21.stream.Measure)


def _voice_candidates(notes):
    """Notes inside a measure that has 2+ voices (the only place a voice error can be planted)."""
    return [(pi, n) for pi, n in notes if isinstance(n.activeSite, m21.stream.Voice)
            and len(_measure_of(n).voices) >= 2]


def _pitched_notes(score):
    """(part index, note) for every single pitched note: the only places a note error is planted."""
    return [(pi, n) for pi, part in enumerate(score.parts) for n in part.recurse().notes if isinstance(n, m21.note.Note)]


def can_plant(score: m21.stream.Score, kind: str) -> bool:
    """False when this score has nowhere to plant `kind` (e.g. no pitched note in a multi-voice measure for "voice")."""
    if kind == "voice":
        return bool(_voice_candidates(_pitched_notes(score)))
    if kind == "clef":
        return any(len(p.getElementsByClass(m21.stream.Measure)) > 1 for p in score.parts)
    return bool(_pitched_notes(score))


def corrupt(score: m21.stream.Score, kind: str, rnd: random.Random) -> m21.stream.Score:
    """Return a deep copy with one planted error of `kind`. Where it went is on the result:
    `.planted == {"kind", "part": part index, "measure": measure number}`."""
    if kind not in ERROR_TYPES:
        raise ValueError(kind)
    if not can_plant(score, kind):
        raise ValueError(f"cannot plant {kind!r}: no suitable place in this score")
    s = copy.deepcopy(score)
    notes = _pitched_notes(s)
    if kind == "voice":
        notes = _voice_candidates(notes)
    if kind == "clef":
        parts = [pi for pi, p in enumerate(s.parts) if len(p.getElementsByClass(m21.stream.Measure)) > 1]
        pi = parts[rnd.randrange(len(parts))]
        measures = list(s.parts[pi].getElementsByClass(m21.stream.Measure))
        m = measures[1 + rnd.randrange(len(measures) - 1)]
        was = m.getContextByClass(m21.clef.Clef)
        for old in m.getElementsByClass(m21.clef.Clef):
            m.remove(old)
        m.insert(0, m21.clef.TrebleClef() if was is not None and was.sign == "F" else m21.clef.BassClef())
        s.planted = {"kind": kind, "part": pi, "measure": m.number}
        return s
    pi, n = notes[rnd.randrange(len(notes))]
    tied = [(i, x) for i, x in notes if x.tie is not None]
    ornamented = [(i, x) for i, x in notes if x.expressions]
    drop_ornament = kind == "ornament" and ornamented and rnd.random() < 0.5
    if kind == "tie" and tied:
        pi, n = tied[rnd.randrange(len(tied))]
    if drop_ornament:
        pi, n = ornamented[rnd.randrange(len(ornamented))]
    s.planted = {"kind": kind, "part": pi, "measure": _measure_of(n).number}  # read before n is moved/removed
    if kind == "octave":
        n.pitch.octave += rnd.choice((-1, 1))
    elif kind == "accidental":
        alter = n.pitch.alter or 0  # one semitone, same letter: natural->sharp, flat->natural, sharp->natural
        n.pitch.accidental = m21.pitch.Accidental(alter + 1 if alter <= 0 else alter - 1)
    elif kind == "enharmonic":
        n.pitch = n.pitch.getEnharmonic()  # same sounding pitch, other spelling (C# <-> D-)
    elif kind == "rhythm":
        n.duration.quarterLength *= 2
    elif kind == "tie":
        n.tie = None if tied else m21.tie.Tie("start")
    elif kind == "drop_note":
        n.activeSite.remove(n)
    elif kind == "voice":  # move the note into another voice of its measure, same offset
        voice = n.activeSite
        other = rnd.choice([v for v in _measure_of(n).voices if v is not voice])
        voice.remove(n)
        other.insert(n.offset, n)
    elif kind == "ornament":
        if drop_ornament:
            n.expressions = []
        else:
            n.expressions.append(rnd.choice((m21.expressions.Trill, m21.expressions.Mordent))())
    return s


# ---- a real checker: measures add up to the time signature ---------------------------------------------

def measure_durations_ok(score: m21.stream.Score) -> bool:
    """Accept iff in every measure no voice overflows the time signature and the fullest voice fills it exactly (a
    second voice may cover only part of the bar, as MusicXML allows), except the first and last measure
    of each excerpt (pickup, final bar). A page can hold several excerpts: a new one starts where the bar numbers
    restart (a number not above the previous one)."""
    for part in score.parts:
        ms = list(part.getElementsByClass(m21.stream.Measure))
        starts = {0} | {i for i in range(1, len(ms)) if ms[i].number <= ms[i - 1].number}
        ends = {i - 1 for i in starts if i} | {len(ms) - 1}
        ts = None
        for i, m in enumerate(ms):
            ts = m.timeSignature or ts
            if ts is None or i in starts or i in ends:
                continue
            bar = ts.barDuration.quarterLength
            totals = [sum(x.duration.quarterLength for x in v.notesAndRests) for v in (list(m.voices) or [m])]
            if abs(max(totals) - bar) > 1e-6:
                return False
    return True


# ---- measuring -------------------------------------------------------------------------------------

def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def measure_checker(checker, clean_scores: list, per_type: int = 40, seed: int = 0) -> dict:
    """Plant `per_type` errors of each type into the clean calibration scores; report FAR per type and FRR.
    Per type, only scores that can carry that error are used; a type no score can carry gets n=0 (far None,
    CI (0, 1)), which filter_policy refuses. out[kind]["planted"] lists where each error went."""
    rnd = random.Random(seed)
    out = {}
    for kind in ERROR_TYPES:
        usable = [s for s in clean_scores if can_plant(s, kind)]
        accepted, planted = 0, []
        for i in range(per_type if usable else 0):
            bad = corrupt(usable[i % len(usable)], kind, rnd)
            accepted += bool(checker(bad))
            planted.append(bad.planted)
        n = len(planted)
        out[kind] = {"far": accepted / n if n else None, "far_ci": wilson(accepted, n), "n": n, "planted": planted}
    rejected = sum(not checker(s) for s in clean_scores)
    out["_clean"] = {"frr": rejected / len(clean_scores), "frr_ci": wilson(rejected, len(clean_scores)),
                     "n": len(clean_scores)}
    return out


def filter_policy(measured: dict, far_bound: float, frr_bound: float = 0.2) -> dict[str, tuple[str, str]]:
    """Per error type: ("use", reason) iff the FAR upper 95% bound is under far_bound AND the checker keeps clean
    labels (FRR upper 95% bound under frr_bound), else ("refuse", reason). A checker that rejects everything has
    FAR 0 but is useless, so the FRR condition applies to every type."""
    policy = {}
    clean = measured.get("_clean")
    frr_hi = clean["frr_ci"][1] if clean else 1.0
    for kind, v in measured.items():
        if kind.startswith("_"):
            continue
        hi = v["far_ci"][1]
        if frr_hi > frr_bound:
            policy[kind] = ("refuse", f"rejects too many clean labels: FRR upper 95% bound {frr_hi:.2f} > {frr_bound}")
        elif v["n"] == 0:
            policy[kind] = ("refuse", "no calibration scores can carry this error type, FAR unmeasured")
        elif hi <= far_bound:
            policy[kind] = ("use", f"FAR {v['far']:.2f}, upper 95% bound {hi:.2f} <= {far_bound} (n={v['n']})")
        else:
            policy[kind] = ("refuse", f"FAR {v['far']:.2f}, upper 95% bound {hi:.2f} > {far_bound} (n={v['n']})")
    return policy


def trusted_types(measured: dict, far_bound: float) -> set[str]:
    """Error types this checker may be used to filter."""
    return {k for k, (decision, _) in filter_policy(measured, far_bound).items() if decision == "use"}


def error_correlation(errs_a: list[bool], errs_b: list[bool]) -> float:
    """Phi coefficient between two teachers' per-page error indicators (1 = page wrong).
    Agreement between highly correlated teachers is not independent evidence."""
    n = len(errs_a)
    n11 = sum(a and b for a, b in zip(errs_a, errs_b))
    n1_, n_1 = sum(errs_a), sum(errs_b)
    den = math.sqrt(n1_ * (n - n1_) * n_1 * (n - n_1))
    return (n * n11 - n1_ * n_1) / den if den else 0.0


def proxy_tripwire(rounds: list[dict], min_proxy_gain: float = 0.02, patience: int = 2) -> bool:
    """rounds: [{"proxy": higher-is-better, "calib_ned": float, "calib_ci": [lo, hi]}, ...].
    Trip when the proxy rose by min_proxy_gain over `patience` rounds while the calibration NED did not
    improve beyond its CI (the proxy is being gamed or has decoupled from quality)."""
    if len(rounds) <= patience:
        return False
    a, b = rounds[-patience - 1], rounds[-1]
    proxy_up = b["proxy"] - a["proxy"] >= min_proxy_gain
    calib_better = b["calib_ci"][1] < a["calib_ned"]
    return proxy_up and not calib_better
