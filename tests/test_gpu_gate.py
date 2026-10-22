"""A07: no GPU job without an open EXP issue and a prereg file that names that issue."""
import json

import pytest

from ops import gpu_gate


def prereg(tmp_path, issue):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"issue": issue}))
    return p


def issue(state="OPEN", title="EXP: x"):
    return lambda n: {"state": state, "title": title}


def test_open_exp_issue_with_matching_prereg_passes(tmp_path):
    assert gpu_gate.check(32, prereg(tmp_path, 32), issue()) == []


def test_closed_issue_refused(tmp_path):
    assert any("not open" in r for r in gpu_gate.check(32, prereg(tmp_path, 32), issue("CLOSED")))


def test_non_experiment_issue_refused(tmp_path):
    assert any("EXP" in r for r in gpu_gate.check(32, prereg(tmp_path, 32), issue(title="Fix bug")))


def test_prereg_naming_another_issue_refused(tmp_path):
    assert any("names issue 28" in r for r in gpu_gate.check(32, prereg(tmp_path, 28), issue()))


def test_missing_prereg_refused(tmp_path):
    assert any("no prereg" in r for r in gpu_gate.check(32, tmp_path / "none.json", issue()))


def test_unreadable_issue_is_refusal_not_pass(tmp_path):
    def boom(n):
        raise RuntimeError("gh failed")
    assert any("cannot read issue" in r for r in gpu_gate.check(32, prereg(tmp_path, 32), boom))
