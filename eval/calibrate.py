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

ERROR_TYPES = ("octave", "accidental", "rhythm", "tie", "drop_note")


# ---- planting errors -------------------------------------------------------------------------------

def corrupt(score: m21.stream.Score, kind: str, rnd: random.Random) -> m21.stream.Score:
    s = copy.deepcopy(score)
    notes = [n for n in s.recurse().notes if not n.isChord]
    n = notes[rnd.randrange(len(notes))]
    if kind == "octave":
        n.pitch.octave += rnd.choice((-1, 1))
    elif kind == "accidental":
        alter = n.pitch.alter or 0  # one semitone, same letter: natural->sharp, flat->natural, sharp->natural
        n.pitch.accidental = m21.pitch.Accidental(alter + 1 if alter <= 0 else alter - 1)
    elif kind == "rhythm":
        n.duration.quarterLength *= 2
    elif kind == "tie":
        tied = [x for x in notes if x.tie is not None]
        if tied:
            tied[rnd.randrange(len(tied))].tie = None
        else:
            n.tie = m21.tie.Tie("start")
    elif kind == "drop_note":
        n.activeSite.remove(n)
    else:
        raise ValueError(kind)
    return s


# ---- a real checker: measures add up to the time signature ---------------------------------------------

def measure_durations_ok(score: m21.stream.Score) -> bool:
    """Accept iff every non-pickup, non-final measure in every voice fills its time signature exactly."""
    for part in score.parts:
        ms = list(part.getElementsByClass(m21.stream.Measure))
        ts = None
        for i, m in enumerate(ms):
            ts = m.timeSignature or ts
            if ts is None or i == 0 or i == len(ms) - 1:
                continue
            voices = list(m.voices) or [m]
            for v in voices:
                total = sum(x.duration.quarterLength for x in v.notesAndRests)
                if abs(total - ts.barDuration.quarterLength) > 1e-6:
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
    """Plant `per_type` errors of each type into the clean calibration scores; report FAR per type and FRR."""
    rnd = random.Random(seed)
    out = {}
    for kind in ERROR_TYPES:
        accepted = sum(checker(corrupt(clean_scores[i % len(clean_scores)], kind, rnd)) for i in range(per_type))
        out[kind] = {"far": accepted / per_type, "far_ci": wilson(accepted, per_type), "n": per_type}
    rejected = sum(not checker(s) for s in clean_scores)
    out["_clean"] = {"frr": rejected / len(clean_scores), "frr_ci": wilson(rejected, len(clean_scores)),
                     "n": len(clean_scores)}
    return out


def trusted_types(measured: dict, far_bound: float) -> set[str]:
    """Error types this checker may be used to filter: FAR upper 95% bound under far_bound."""
    return {k for k, v in measured.items() if not k.startswith("_") and v["far_ci"][1] <= far_bound}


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
