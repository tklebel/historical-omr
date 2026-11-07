"""Leak check v1b (ops/leak_check_lines_v1b.py): a planted 19-note excerpt of an eval answer (transposed) is excluded, so are not its inversion or
reversal (null), an unrelated short line passes, a 5-note line is unjudgeable. BREAK_V1B=1 empties the eval index: the planted case must then fail."""
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ops import leak_check_lines_v1b as v  # noqa: E402


def kern_line(midis):
    import music21
    names = []
    for m in midis:
        p = music21.pitch.Pitch(m)
        letter = p.step.lower() if p.octave >= 4 else p.step.upper()
        letter = letter * (p.octave - 3) if p.octave >= 4 else letter * (4 - p.octave)
        names.append("4" + letter + ("#" if p.accidental and p.accidental.alter == 1 else "") + ("-" if p.accidental and p.accidental.alter == -1 else ""))
    return "**ekern_1.0\n*clefG2\n*M4/4\n" + "\n".join(names) + "\n=\n*-\n"


def planted_midis():
    import json
    cache = json.loads((Path(v.ROOT) / "data/firewall/eval_grams_v2.json").read_text())["files"]
    for f in cache.values():
        for seq in f["seqs"]:
            if len(seq) >= 50:
                iv = list(seq[0]) + [g[-1] for g in seq[1:]]
                out = [64]
                for d in iv[10:28]:
                    out.append(out[-1] + d)
                if 40 <= min(out) and max(out) <= 90:
                    return out
    raise AssertionError("no eval excerpt in range")


def run(midis):
    if os.environ.get("BREAK_V1B"):
        v.INDEX.clear()
    return v.check({"id": "x", "ekern": kern_line(midis)})


def test_planted_copy_excluded():
    _, a, _ = run(planted_midis())
    assert isinstance(a, float) and a == 1.0, a


def test_unrelated_line_passes():
    r = random.Random(7)
    m = [64]
    for _ in range(22):
        m.append(m[-1] + r.choice([-7, -5, 4, 6, 8, -9, 11, -11]))
    _, a, _ = run([x if 40 <= x <= 90 else 64 for x in m])
    assert isinstance(a, float) and a == 0.0, a


def test_five_notes_unjudgeable():
    _, a, _ = run([60, 62, 64, 65, 67])
    assert a == "unjudgeable"


def test_inverted_and_reversed_plant_pass():
    m = planted_midis()
    inv = [m[0] - (x - m[0]) for x in m]
    _, a, _ = run(inv)
    _, b, _ = run(m[::-1])
    assert a == 0.0 and b == 0.0, (a, b)
