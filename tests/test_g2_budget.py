"""G2 proofs: an over-budget reservation is refused; crossing 80% pauses and mails exactly once."""
import importlib

import pytest


@pytest.fixture
def budget(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(10**9))  # fake 1 GB budget
    mails = tmp_path / "mails.log"
    stub = tmp_path / "notify.sh"
    stub.write_text(f'#!/bin/bash\necho "$@" >> {mails}\n')
    stub.chmod(0o755)
    monkeypatch.setenv("OMR_NOTIFY", str(stub))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")  # artemis / is 96% full; tested separately below
    import ingest.budget as b
    b = importlib.reload(b)
    b._mails = mails
    return b


def test_two_gb_request_refused_on_one_gb_budget(budget, tmp_path):
    with pytest.raises(budget.BudgetRefused, match="whole budget"):
        budget.reserve("big-download", 2 * 10**9, root=tmp_path)
    assert not budget.status(root=tmp_path)["paused"]  # one bad request must not pause everything


def test_reservations_count_against_budget(budget, tmp_path):
    budget.reserve("a", 500 * 10**6, root=tmp_path)
    with pytest.raises(budget.BudgetRefused):  # 500 + 400 MB > 800 MB pause line
        budget.reserve("b", 400 * 10**6, root=tmp_path)


def test_filling_past_80_percent_pauses_and_mails_once(budget, tmp_path):
    with open(tmp_path / "fill.bin", "wb") as f:  # sparse: du -sb counts 790 MB, the disk spends ~0
        f.truncate(790 * 10**6)
    budget.reserve("small", 5 * 10**6, root=tmp_path)            # 795 MB: still under
    for _ in range(3):
        with pytest.raises(budget.BudgetRefused):
            budget.reserve("next", 20 * 10**6, root=tmp_path)
    assert budget.status(root=tmp_path)["paused"]
    assert len(budget._mails.read_text().splitlines()) == 1


def test_nearly_full_filesystem_refuses(budget, tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "FS_MIN_FREE", 1.01)  # no filesystem is ever 101% free
    with pytest.raises(budget.BudgetRefused, match="filesystem"):
        budget.reserve("tiny", 1, root=tmp_path)
