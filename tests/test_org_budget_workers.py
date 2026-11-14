"""Fable levers 1 and 5 (Manager 2026-11-14): threads = allowed rate x latency; all *.archive.org nodes share one budget."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import polite as P


def test_budget_host_groups_archive_nodes_only():
    assert P.budget_host("ia800123.us.archive.org") == "archive.org"
    assert P.budget_host("archive.org") == "archive.org"
    assert P.budget_host("notarchive.org") == "notarchive.org"
    assert P.budget_host("rism.online") == "rism.online"


def stage(monkeypatch, st, big=False, cap=8.0):
    monkeypatch.setattr(P.Polite, "state", lambda self, h: st)
    monkeypatch.setattr(P.Polite, "_is_big", lambda self, h: big)
    monkeypatch.setattr(P.Polite, "_cap", lambda self, h: cap)


def test_small_host_1_req_s_latency_1_5_gets_two_workers(monkeypatch):
    stage(monkeypatch, {"lat": [1.5] * 20})
    assert P.suggested_workers("h.example") == 2


def test_fast_host_one_worker(monkeypatch):
    stage(monkeypatch, {"lat": [0.2] * 20})
    assert P.suggested_workers("h.example") == 1


def test_robots_delay_5s_means_one_worker(monkeypatch):
    stage(monkeypatch, {"lat": [3.0] * 20, "crawl_delay": 5.0})
    assert P.suggested_workers("rism.online") == 1


def test_big_host_capped_at_3_latency_0_85_gets_three(monkeypatch):
    stage(monkeypatch, {"lat": [0.85] * 20, "rate": 3.0}, big=True, cap=3.0)
    assert P.suggested_workers("ia800.us.archive.org") == 3
