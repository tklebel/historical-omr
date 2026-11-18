"""A bench-* result dir (decode speed benchmarks) must not be picked up by the table code (D-2026-11-18-a); a real stage dir without manifest still is."""
import json
from pathlib import Path
from train import decide


def test_bench_dirs_are_ignored_and_the_detector_still_fires(tmp_path, monkeypatch):
    res = tmp_path / "eval" / "results"
    for name in ("bench-dec3-newfp32", "stg.armA.n8000"):
        (res / name).mkdir(parents=True)
        (res / name / "olimpic-scanned.tuning.json").write_text(json.dumps({"scored_at": "2026-11-18T00:00:00Z"}))
    monkeypatch.setattr(decide, "DATA", tmp_path)
    runs = tmp_path / "runs"; runs.mkdir()
    flags = decide.budget_audit({"stage": "stg", "arms": {"armA": {"budget_flops": 1}}}, runs)
    assert any("stg.armA.n8000" in f for f in flags)      # detector fires on a stage dir with no manifest
    assert not any("bench-dec3" in f for f in flags)           # the planted bench dir is invisible
    assert not list((Path("data/eval/results")).glob("bench-*"))   # and none sits in the real results folder
