"""Compute table is generated from run manifests only; unfinished and INVALID runs are not mixed in with finished ones."""
import json

import pytest

from train import compute_table


def run(root, name, **kw):
    m = {"issue": 32, "recipe": "pdmx-piano-norm:1", "lines": 8000, "seed": 0, "steps": 40000, "target_tokens": 1000,
         "images": 640000, "gpu_hours": 0.5, "flops": 2e17, "hardware": "H200", "status": "done"} | kw
    (root / name).mkdir()
    (root / name / "manifest.json").write_text(json.dumps(m))


def test_table_has_one_row_per_finished_run_and_totals(tmp_path):
    run(tmp_path, "a.s0"); run(tmp_path, "a.s1", seed=1, gpu_hours=0.25, flops=1e17)
    t = compute_table.build(tmp_path, issue=32)
    assert t.count("\n| a.s") == 2
    assert "0.75" in t.splitlines()[-1] and "3.00e+17" in t.splitlines()[-1]


def test_unfinished_and_invalid_runs_are_left_out_but_named(tmp_path):
    run(tmp_path, "ok"); run(tmp_path, "half", status="running"); run(tmp_path, "INVALID-x")
    t = compute_table.build(tmp_path, issue=32)
    assert "| ok" in t and "| half" not in t and "| INVALID-x" not in t
    assert "not finished: half" in t


def test_other_issue_not_included(tmp_path):
    run(tmp_path, "ok"); run(tmp_path, "old", issue=28)
    assert "| old" not in compute_table.build(tmp_path, issue=32)


def test_missing_field_fails_loudly(tmp_path):
    run(tmp_path, "bad"); p = tmp_path / "bad" / "manifest.json"
    m = json.loads(p.read_text()); del m["flops"]; p.write_text(json.dumps(m))
    with pytest.raises(KeyError):
        compute_table.build(tmp_path, issue=32)
