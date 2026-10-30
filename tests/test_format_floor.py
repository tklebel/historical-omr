"""Proof for ops/format_floor.py: identity scores 0, a corrupted copy scores > 0, an unconvertible file counts as failed."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ops"))
import format_floor as ff  # noqa: E402


def gts(n=3):
    rows = [json.loads(l) for l in (ROOT / "data/eval/olimpic-scanned/manifest.jsonl").read_text().splitlines()][:n]
    return [r["gt"] for r in rows]


def test_identity_is_zero():
    g = gts(3)
    scored = ff.score_pairs([(p, p) for p in g])
    ned, ed, syms = ff.pooled_ned(scored)
    assert len(scored) == 3 and syms > 0 and ed == 0 and ned == 0


def test_deleted_note_scores_above_zero(tmp_path):
    g = gts(3)
    text = Path(g[0]).read_text()
    broken = re.sub(r"<note[ >].*?</note>", "", text, count=1, flags=re.S)
    assert broken != text
    (tmp_path / "b.musicxml").write_text(broken)
    scored = ff.score_pairs([(g[0], str(tmp_path / "b.musicxml"))])
    assert ff.pooled_ned(scored)[0] > 0


def test_unconvertible_file_is_failed_not_skipped(tmp_path):
    bad = tmp_path / "bad.musicxml"
    bad.write_text("this is not musicxml")
    good = gts(1)[0]
    rows = [{"gt": good}, {"gt": str(bad)}]
    rep = ff.run_set("collabscore", "kern", rows, tmp_path / "w", nproc=2)
    assert rep["pages_tried"] == 2 and rep["failed"] == 1 and rep["scored"] == 1
    assert sum(rep["failed_by_reason"].values()) == 1
