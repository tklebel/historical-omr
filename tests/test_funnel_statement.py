"""FUNNEL_COMPLETENESS.json must carry the denominators in words and must never say 'we have all of it' while a row is non-terminal or a catalogue is not enumerated (Manager audit 11-18, T99)."""
import json
from pathlib import Path

import pytest

F = Path(__file__).resolve().parent.parent / "FUNNEL_COMPLETENESS.json"
if not F.exists():
    pytest.skip("FUNNEL_COMPLETENESS.json is a lab-only generated file (untracked since 2026-11-27); this test runs on the lab machine", allow_module_level=True)
D = json.loads(F.read_text())


def test_statement_gives_denominators_and_no_claim_of_all():
    s = D["statement"]
    assert f"{D['catalogs_enumerated_n']} of {D['catalogs_n']}" in s and f"{D['non_terminal']} non-terminal" in s
    if D["non_terminal"] or D["catalogs_enumerated_n"] < D["catalogs_n"]:
        assert "not all" in s.lower() and "we have all of it" not in s.lower()
