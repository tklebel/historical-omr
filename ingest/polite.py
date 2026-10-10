"""G4: one politeness controller for all crawling.

- Only hosts on the allowlist are contacted (registry/allowed_hosts.txt, one host per line).
- Per-host minimum interval (default 1 request/s), shared across processes through a lock file.
- robots.txt: reachable and disallowing -> refused; unreachable -> proceed (Ruggero, 2026-09-25).
  Which path each host took is recorded.
- 403/429/503: exponential backoff (honouring Retry-After) with a cap. After TRIP_AFTER consecutive
  such answers the host is tripped: no further requests, one email, until data/polite/<host>.json is
  reset by hand. Never tight-retry.
- Honest User-Agent, no personal email.
"""
import fcntl
import json
import os
import subprocess
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

import requests

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("OMR_DATA", PROJECT / "data"))
ALLOWLIST = Path(os.environ.get("OMR_ALLOWLIST", PROJECT / "registry" / "allowed_hosts.txt"))
NOTIFY = os.environ.get("OMR_NOTIFY", str(Path.home() / "claude-code-config/bin/notify.sh"))
USER_AGENT = ("historical-omr/0.1 (academic research crawler, IDea_Lab, University of Graz; "
              "optical music recognition of historical scores; 1 req/s)")
BLOCKING = {403, 429, 503}
TRIP_AFTER = 5
BACKOFF_BASE_S = float(os.environ.get("OMR_BACKOFF_BASE_S", 2.0))
BACKOFF_CAP_S = 300.0


class Refused(Exception):
    pass


class HostTripped(Refused):
    pass


def allowed_hosts() -> set[str]:
    if not ALLOWLIST.exists():
        return set()
    return {l.split("#")[0].strip() for l in ALLOWLIST.read_text().splitlines() if l.split("#")[0].strip()}


class Polite:
    def __init__(self, min_interval_s: float = 1.0, timeout_s: float = 60.0):
        self.min_interval_s, self.timeout_s = min_interval_s, timeout_s
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.dir = DATA / "polite"
        self.dir.mkdir(parents=True, exist_ok=True)

    # -- per-host persistent state ---------------------------------------------------------------
    def _state_path(self, host: str) -> Path:
        return self.dir / f"{host.replace(':', '_')}.json"

    def state(self, host: str) -> dict:
        p = self._state_path(host)
        return json.loads(p.read_text()) if p.exists() else {"consecutive_blocks": 0, "tripped": False}

    def _save_state(self, host: str, st: dict):
        p = self._state_path(host)
        tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(st, sort_keys=True))
        os.replace(tmp, p)

    # -- rate limit across processes ---------------------------------------------------------------
    def _wait_turn(self, host: str):
        with open(self.dir / f"{host.replace(':', '_')}.lock", "a+") as f:
            fcntl.lockf(f, fcntl.LOCK_EX)
            f.seek(0)
            last = float(f.read() or 0)
            delay = last + self.min_interval_s - time.time()
            if delay > 0:
                time.sleep(delay)
            f.seek(0)
            f.truncate()
            f.write(str(time.time()))
            f.flush()
            fcntl.lockf(f, fcntl.LOCK_UN)

    # -- robots ------------------------------------------------------------------------------------
    def _robots_allows(self, url: str, host: str, scheme: str) -> bool:
        if host not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._wait_turn(host)
                r = self.session.get(f"{scheme}://{host}/robots.txt", timeout=self.timeout_s)
                reachable = r.status_code < 500 and r.status_code not in BLOCKING
            except requests.RequestException:
                reachable = False
            if reachable and r.status_code == 200:
                rp.parse(r.text.splitlines())
                path = "robots fetched"
            elif reachable:  # 404 and similar: no robots file, everything allowed
                rp.parse([])
                path = f"robots absent ({r.status_code})"
            else:
                rp = None
                path = "robots unreachable, assumed open"
            self.robots[host] = rp
            st = self.state(host)
            st["robots_path"] = path
            self._save_state(host, st)
        rp = self.robots[host]
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    # -- the one entry point -----------------------------------------------------------------------
    def get(self, url: str, **kw) -> requests.Response:
        parts = urlsplit(url)
        host = parts.netloc
        if host not in allowed_hosts():
            raise Refused(f"host not on allowlist: {host}")
        if self.state(host)["tripped"]:
            raise HostTripped(f"{host} is tripped; reset {self._state_path(host)} by hand")
        if not self._robots_allows(url, host, parts.scheme):
            raise Refused(f"robots.txt disallows {url}")
        while True:
            self._wait_turn(host)
            r = self.session.get(url, timeout=self.timeout_s, **kw)
            st = self.state(host)
            if r.status_code not in BLOCKING:
                st["consecutive_blocks"] = 0
                self._save_state(host, st)
                return r
            st["consecutive_blocks"] += 1
            if st["consecutive_blocks"] >= TRIP_AFTER:
                st["tripped"] = True
                st["tripped_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                self._save_state(host, st)
                subprocess.run([NOTIFY, "mail", f"historical-omr stopped crawling {host}: {TRIP_AFTER} "
                                f"consecutive {r.status_code} answers. Nothing more is sent to it.",
                                f"historical-omr: {host} blocked us"], check=False)
                raise HostTripped(f"{host} tripped after {TRIP_AFTER} x {r.status_code}")
            self._save_state(host, st)
            retry_after = r.headers.get("Retry-After", "")
            wait = BACKOFF_BASE_S * 2 ** (st["consecutive_blocks"] - 1)
            if retry_after.isdigit():
                wait = max(wait, float(retry_after))
            time.sleep(min(wait, BACKOFF_CAP_S))
