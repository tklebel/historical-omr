"""predict_smt.convert_lines over several processes (with a source-hash cache) must give the same results and files as the serial loop."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
RUNS = ROOT / "train" / "runs"


def real_lines(run, n):
    f = next((RUNS / run / "pred").glob("*.jsonl"))
    return [json.loads(l) for l in f.read_text().splitlines()[:n]]


def texts_for(target):
    run, key = ("diag-rescore.stage1-data-recipe.olimpic-syn.n8000", "ekern") if target == "kern" else ("format2.olimpic8k.both.s0", "lmx")
    t = {f"p{i}": r[key] for i, r in enumerate(real_lines(run, 14))}
    t.update({"bad0": "", "bad1": "garbage not a score", "bad2": t["p0"][:30], "bad3": "measure", "bad4": t["p1"], "bad5": "x"})
    return t   # 20 lines: real, truncated and empty


def serial_reference(target, texts, d):
    from train.kern_target import ekern_to_musicxml
    from train.lmx_target import lmx_to_musicxml
    d.mkdir()
    conv = ekern_to_musicxml if target == "kern" else lmx_to_musicxml
    return {p: conv(t, d / f"{p}.musicxml") for p, t in texts.items()}


def snapshot(d, texts):
    """File bytes per line; music21 puts a random part id (P + 32 hex) in every file (two serial runs differ in it), so it is blanked."""
    return {p: re.sub(rb"P[0-9a-f]{32}", b"PID", (d / f"{p}.musicxml").read_bytes()) if (d / f"{p}.musicxml").exists() else None for p in texts}


@pytest.mark.parametrize("target", ["lmx", "kern"])
def test_parallel_equals_serial(tmp_path, target):
    from train.predict_smt import convert_lines
    texts = texts_for(target)
    assert len(texts) == 20
    want = serial_reference(target, texts, tmp_path / "serial")
    (tmp_path / "par").mkdir()
    got = convert_lines(target, texts, tmp_path / "par", workers=4)
    assert got == want and list(got) == list(texts)   # same results, same order
    assert snapshot(tmp_path / "par", texts) == snapshot(tmp_path / "serial", texts)
    assert any(v is not None for v in snapshot(tmp_path / "par", texts).values()) and any(v is None for v in snapshot(tmp_path / "par", texts).values())


def test_cache_skips_unchanged_and_reconverts_changed(tmp_path, monkeypatch):
    import train.predict_smt as ps
    texts = texts_for("lmx")
    d = tmp_path / "x"
    d.mkdir()
    first = ps.convert_lines("lmx", texts, d, workers=2)
    before = snapshot(d, texts)
    monkeypatch.setattr(ps, "_convert_one", lambda job: pytest.fail("converted a line whose hash was unchanged"))
    assert ps.convert_lines("lmx", texts, d, workers=1) == first
    assert snapshot(d, texts) == before
    monkeypatch.undo()
    texts["p0"] = texts["p1"]   # one line changed: only that one is redone
    third = ps.convert_lines("lmx", texts, d, workers=1)
    assert snapshot(d, texts)["p0"] == snapshot(d, texts)["p1"] and third["p0"] == first["p1"]
