"""Tests must never email: notifications resolve to the conftest stub, and the real notify.sh is refused."""
import os
import subprocess

import pytest

import ingest.budget as budget
import ingest.polite as polite


def test_notifications_resolve_to_the_test_stub():
    for mod in (budget, polite):
        assert not os.environ.get("OMR_NOTIFY", mod.NOTIFY).endswith("claude-code-config/bin/notify.sh")


def test_a_real_send_attempt_fails_the_test(tmp_path, monkeypatch):
    # a look-alike of the real path: if the guard were broken this stub would only write a marker, never mail
    fake_real = tmp_path / "claude-code-config" / "bin" / "notify.sh"
    fake_real.parent.mkdir(parents=True)
    fake_real.write_text(f'#!/bin/bash\ntouch {tmp_path / "SENT"}\n')
    fake_real.chmod(0o755)
    monkeypatch.setenv("OMR_NOTIFY", str(fake_real))
    monkeypatch.setattr(budget, "_dir", lambda: tmp_path)
    with pytest.raises(AssertionError, match="real mail"):
        budget._pause("test pause")
    assert not (tmp_path / "SENT").exists()
