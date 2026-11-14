"""T123 (F2): several workers per big host in ops/list_catalogue.py. Same answer as one worker, stops at the same page, the shared per-host
limiter keeps the total rate (staged 503 with the workers on: halves once, holds, ramps again)."""
import sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
import list_catalogue as lc
from test_g4_polite import polite, server, big, _feed  # noqa: F401  (fixtures)

import re
RX = re.compile(r"id(\d+)")


def make_fetch(stop_page=None, status_at=None):
    calls = []

    def fetch(url, task):
        k = int(url.rsplit("=", 1)[1]); calls.append(k)
        time.sleep(0.01)
        if status_at and k == status_at[0]:
            return status_at[1], ""
        if stop_page and k >= stop_page:
            return 200, "id1 id2"          # nothing new: the listing is over
        return 200, f"id{k * 10} id{k * 10 + 1}"
    return fetch, calls


U = lambda k: f"http://h/list?page={k}"


def run(workers, **kw):
    fetch, calls = make_fetch(**kw)
    return lc.list_pages(U(1), U(2), RX, cap=100, task="t", workers=workers, fetch=fetch), calls


def test_four_workers_give_the_same_listing_and_stop_as_one():
    (a, pa, sa), _ = run(1, stop_page=30)
    (b, pb, sb), calls = run(4, stop_page=30)
    assert (list(a), pa, sa) == (list(b), pb, sb) and sa == "no_new_ids"
    assert len(calls) <= 30 + 3          # at most workers-1 pages fetched past the stop


def test_http_error_stops_at_the_same_page():
    (a, pa, sa), _ = run(1, status_at=(12, 503))
    (b, pb, sb), _ = run(4, status_at=(12, 503))
    assert (list(a), pa, sa) == (list(b), pb, sb) and sa == "http_503" and pa == 11


def test_staged_503_with_workers_on_halves_holds_then_ramps(big, server):
    _feed(big, server, 20)
    ts = [threading.Thread(target=big._adapt_rate, args=(server, 503, 0.1)) for _ in range(4)]   # the 4 workers all see a 503
    [t.start() for t in ts]; [t.join() for t in ts]
    st = big.state(server)
    assert st["rate"] == 2.5 and st["hold_until"] > time.time() + 1700
    _feed(big, server, 5)
    assert big.state(server)["rate"] == st["rate"]    # held
    st["hold_until"] = time.time() - 1; big._save_state(server, st)
    _feed(big, server, 3)
    assert big.state(server)["rate"] > st["rate"]
