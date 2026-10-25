"""G2: the page fetcher must hold a budget reservation before it writes images (audit 2026-10-24: it wrote 100+ GB unreserved)."""
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "jobs/pagecls/fetch_pages.py").read_text()


def test_fetch_pages_reserves_before_first_request():
    assert "budget.reserve(" in SRC
    assert SRC.index("budget.reserve(") < SRC.index("p.get(")


def test_fetch_pages_releases_at_the_end():
    assert "budget.release(" in SRC
