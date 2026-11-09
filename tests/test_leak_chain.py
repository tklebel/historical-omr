"""Plan review 2026-11-09 findings 6 and 7, each shown failing once (BREAK_CHAIN=1 skips the step the case depends on).
(6) A line copied from a CollabScore answer is invisible to v1 (train/leak_check_lines.py: no collabscore in eval_grams.json). The chain
    v1 -> v2 --merge -> v1b --merge -> firewall/leak_record.py must exclude it, and the gate must fail for a set where v2 or v1b never ran.
(7) A short (17-note, 16-interval) line copied from an eval answer, which v1 cannot judge, must be excluded by v1b, and a 5-note line is
    dropped as unjudgeable; with --out the live leak_check.json stays untouched."""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from firewall import leak_record  # noqa: E402
from ops import leak_check_lines_v1b as v1b  # noqa: E402
from ops import leak_check_lines_v2 as v2  # noqa: E402
from train import leak_check_lines as v1  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BREAK = bool(os.environ.get("BREAK_CHAIN"))


def kern(midis):
    import music21
    names = []
    for m in midis:
        p = music21.pitch.Pitch(m)
        n = (p.step.lower() * (p.octave - 3)) if p.octave >= 4 else p.step * (4 - p.octave)
        names.append("4" + n + ("#" if p.accidental and p.accidental.alter == 1 else "") + ("-" if p.accidental and p.accidental.alter == -1 else ""))
    return "**ekern_1.0\n*clefG2\n*M4/4\n" + "\n".join(names) + "\n=\n*-\n"


def midis_from(seq, n, start_at=0):
    iv = list(seq[0]) + [g[-1] for g in seq[1:]]
    out = [60]
    for d in iv[start_at:start_at + n - 1]:
        out.append(out[-1] + d)
    shift = 64 - min(out) if min(out) < 40 else (90 - max(out) if max(out) > 90 else 0)
    return [m + shift for m in out]


def eval_seq(prefix, min_len):
    c = json.loads((ROOT / "data/firewall/eval_grams_v2.json").read_text())
    for k, sha in c["pages"].items():
        if k.startswith(prefix):
            for s in c["files"][sha]["seqs"]:
                m = midis_from(s, 34)
                if len(s) >= min_len and 40 <= min(m) and max(m) <= 90:
                    return s
    raise AssertionError("no eval excerpt in range")


def dataset(tmp_path, rows):
    d = tmp_path / "set"
    d.mkdir()
    (d / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return d


def test_collabscore_line_caught_by_the_chain_not_by_v1(tmp_path):
    planted = {"id": "plant", "ekern": kern(midis_from(eval_seq("collabscore", 60), 34))}
    assert v1.check(planted)[1][0] < 0.25, "v1 is blind to CollabScore (premise of finding 6)"
    d = dataset(tmp_path, [planted])
    v1.main("set", 1, tmp_path)
    assert "plant" not in json.loads((d / "leak_check.json").read_text())["excluded"]
    assert leak_record.missing(json.loads((d / "leak_check.json").read_text())) == ["v2: no record", "v1b: no record"]
    with pytest.raises(SystemExit):
        leak_record.require("set", tmp_path)
    if not BREAK:
        v2.merge("set", v2.run("set", 1, tmp_path), tmp_path)
    v1b.main("set", 1, True, "", tmp_path)
    leak = json.loads((d / "leak_check.json").read_text())
    assert "plant" in leak["excluded"], "the chain did not exclude a line copied from a CollabScore answer"
    leak_record.require("set", tmp_path)
    assert leak["versions"]["v2"]["collabscore_pages"] == 172 and leak["versions"]["v1b"]["eval_answers"] > 3000


def test_gate_fails_when_v2_never_ran(tmp_path):
    d = dataset(tmp_path, [{"id": "a", "ekern": kern([60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 90, 91, 93, 95, 96, 98, 100])}])
    v1.main("set", 1, tmp_path)
    v1b.main("set", 1, True, "", tmp_path)
    assert leak_record.missing(json.loads((d / "leak_check.json").read_text())) == ["v2: no record"]
    with pytest.raises(SystemExit):
        leak_record.require("set", tmp_path)


def test_short_olimpic_line_excluded_and_live_file_untouched(tmp_path):
    seq = eval_seq("olimpic-scanned", 40)
    short = midis_from(seq, 17)                                  # 17 notes = 16 intervals
    rows = [{"id": "short16", "ekern": kern(short)}, {"id": "five", "ekern": kern([60, 62, 64, 65, 67])},
            {"id": "short_other", "ekern": kern([60, 67, 61, 68, 62, 69, 63, 70, 64, 71, 65, 72, 66, 73, 60, 68, 62])}]
    d = dataset(tmp_path, rows)
    v1.main("set", 1, tmp_path)
    live = (d / "leak_check.json").read_text()
    if BREAK:
        v1b.INDEX.clear()
    v1b.main("set", 1, False, "leak_check.v1b_candidate.json", tmp_path)
    assert (d / "leak_check.json").read_text() == live
    cand = json.loads((d / "leak_check.v1b_candidate.json").read_text())
    assert cand["excluded"]["short16"][0] == 1.0, cand["excluded"]
    assert cand["excluded"]["five"] == "unjudgeable"
    assert "short_other" not in cand["excluded"]
    assert cand["versions"]["v1b"]["eval_answers"] > 3000
