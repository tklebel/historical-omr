import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# No test may ever email Ruggero (2026-10-10 04:18Z: four real "storage paused" mails came from repo_fetch tests).
# Before any project module is imported, notifications go to a stub that only appends to a temp log.
_NOTIFY_DIR = Path(tempfile.mkdtemp(prefix="omr-test-notify-"))
_STUB = _NOTIFY_DIR / "notify.sh"
_STUB.write_text(f'#!/bin/bash\necho "$@" >> {_NOTIFY_DIR / "calls.log"}\n')
_STUB.chmod(0o755)
os.environ["OMR_NOTIFY"] = str(_STUB)
os.environ["NOTIFY_OUTBOX"] = str(_NOTIFY_DIR / "outbox.log")
REAL_NOTIFY_SUFFIX = "claude-code-config/bin/notify.sh"


@pytest.fixture(autouse=True)
def no_real_mail(monkeypatch):
    """Any attempt to run the real notify.sh during a test fails the test instead of sending."""
    real_run = subprocess.run

    def guarded(args, *a, **kw):
        argv0 = str(args[0] if isinstance(args, (list, tuple)) else args).split()[0]
        if argv0.endswith(REAL_NOTIFY_SUFFIX):
            raise AssertionError(f"test tried to send real mail via {argv0}")
        return real_run(args, *a, **kw)

    monkeypatch.setattr(subprocess, "run", guarded)
