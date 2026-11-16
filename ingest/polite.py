"""G4: one politeness controller for all crawling.

- Only hosts on the allowlist are contacted (registry/allowed_hosts.txt, one host per line).
- Per-host minimum interval (default 1 request/s), shared across processes through a lock file.
- robots.txt: only an ABSENT answer (connection error, timeout, SSL error, 5xx) means proceed (Ruggero,
  2026-09-25). A redirect is followed to the robots.txt it points at; 404/410 = no rules; a 4xx other than
  404/410 (401/403...) or an HTML page instead of rules = no rules, proceed; 429, 202 or an unusable redirect = cannot read the rules -> refused. Fetched once per
  host per process, refetched after 24 h (rules) or 10 min (unreachable/unreadable). Which path each host took is recorded.
- 403/429/503: exponential backoff (honouring Retry-After) with a cap. After TRIP_AFTER consecutive
  such answers the host is tripped: no further requests, one outbox note (level 'beat': logged, NOT
  emailed - a blocked site is not a hard failure; the loop tick lists tripped hosts), until
  data/polite/<host>.json is reset by hand. Never tight-retry.
- Rate per host: 1 request/s, and on big infrastructure (registry/big_hosts.txt) raised by 1 req/s every 5 min while the median
  latency of the last 20 answers stays under 1.5x the latency measured at 1 req/s and no 403/429/503 came back, cap 8 req/s
  (Ruggero, 2026-10-19). A 429/503, or a median latency of 2x the start, halves the rate and holds it for 30 min. A robots
  Crawl-delay always wins. The rate and its changes are kept in data/polite/<host>.json and data/polite/<host>.rate.log.
- Redirects are never followed by requests: each hop (max MAX_HOPS) is re-checked against the allowlist,
  trip state and robots as if it were a fresh request.
- robots.txt rules are matched as RFC 9309 says (class Robots): `*` and `$` wildcards, longest matching rule wins,
  Allow wins a tie, the group naming our token beats `*`, query string and percent-encoding handled.
- A Crawl-delay in robots.txt raises that host's minimum interval.
- Honest User-Agent, no personal email.
"""
import fcntl
import json
import os
import subprocess
import threading
import time
import re
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

import requests

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("OMR_DATA", PROJECT / "data"))
ALLOWLIST = Path(os.environ.get("OMR_ALLOWLIST", PROJECT / "registry" / "allowed_hosts.txt"))
NOTIFY = os.environ.get("OMR_NOTIFY", str(Path.home() / "claude-code-config/bin/notify.sh"))
USER_AGENT = ("historical-omr/0.1 (academic research crawler, IDea_Lab, University of Graz; "
              "optical music recognition of historical scores; 1 req/s)")
BLOCKING = {403, 429, 503}
TRIP_AFTER = 5
SLOWDOWN_HOSTS = {"data.commoncrawl.org"}   # S3 backpressure: a 503 here succeeds on retry; it never trips and never lowers the rate (Manager 2026-11-16, D-2026-11-15-k). 403 still trips.
SLOWDOWN_WAITS = (20, 60, 180)              # four tries in all; the 25%-of-20-answers rate rule is not implemented: at 0.1 req/s it cannot be reached
MIN_RATE = 0.1  # a 429 halves the rate, never below this (above 1 req/s never below 1)
HOST_CAPS = Path(os.environ.get("OMR_HOST_CAPS", PROJECT / "registry" / "host_caps.tsv"))   # host<TAB>req/s: this project's share of a host the fleet shares
BULK_EXEMPT = Path(os.environ.get("OMR_BULK_EXEMPT", PROJECT / "registry" / "robots_bulk_exempt.txt"))   # documented bulk-data hosts whose Disallow targets crawlers (Ruggero 2026-11-09)
BIG_HOSTS = Path(os.environ.get("OMR_BIG_HOSTS", PROJECT / "registry" / "big_hosts.txt"))
RAMP_EVERY_S, HOLD_S, MAX_RATE, LATENCY_WINDOW = 300, 1800, 8, 20
SAME_BURST_S = 10  # a 429/503 within 10 s of the last halving belongs to the same burst and does not halve again
START_RATE = 5.0  # fleet rule (2026-11-14): big infrastructure starts at 5 req/s, +1 per 5 min, cap 8
RECOVER_EVERY_S = 60  # a halved rate (below 1 req/s) doubles every minute of clean answers once its 30 min hold is over
BACKOFF_BASE_S = float(os.environ.get("OMR_BACKOFF_BASE_S", 2.0))
BACKOFF_CAP_S = 300.0
COOLOFF_S = float(os.environ.get("OMR_COOLOFF_S", 1800))   # big infrastructure: a tripped host restarts by itself after this (CRAWL_RESILIENCE_SPEC section 2)
MAX_CYCLES = 3                                             # cool-off cycles at a quarter of the cap; after that one retry per DAILY_S at min(cap, 1 req/s)
DAILY_S = float(os.environ.get("OMR_DAILY_S", 86400))
MAX_HOPS = 5
ROBOTS_TTL_S = 24 * 3600         # rules read (or 404/410): refetch after a day
ROBOTS_RETRY_S = 600             # unreachable (assumed open) or unreadable (refused): retry after 10 min


_ROBOTS: dict = {}  # host -> (parser or None, crawl delay, path note, readable, expires_at)
_ROBOTS_LOCKS: dict[str, threading.Lock] = {}
_ROBOTS_LOCKS_GUARD = threading.Lock()


def _robots_host_lock(host: str) -> threading.Lock:
    with _ROBOTS_LOCKS_GUARD:
        return _ROBOTS_LOCKS.setdefault(host, threading.Lock())


class Robots:
    """RFC 9309 robots.txt: parsed once, then allows(url) and delay. urllib.robotparser cannot do this (no `*`/`$`,
    first match instead of longest match)."""
    TOKEN = "historical-omr"

    def __init__(self, text: str):
        groups, last_was_agent = [], False  # group = {"agents": [...], "rules": [(allow, pattern)], "delay": None}
        for line in text.splitlines():
            field, _, value = line.split("#")[0].partition(":")
            field, value = field.strip().lower(), value.strip()
            if field == "user-agent":
                if not last_was_agent:  # consecutive User-agent lines share one group
                    groups.append({"agents": [], "rules": [], "delay": None})
                groups[-1]["agents"].append(value.lower())
                last_was_agent = True
                continue
            last_was_agent = False
            if not groups:
                continue
            if field in ("allow", "disallow") and value:  # an empty rule matches nothing
                groups[-1]["rules"].append((field == "allow", self._pattern(value)))
                if field == "disallow" and unquote(value) != value:  # "Disallow: /wiki/Special%3A" also covers ":"
                    groups[-1]["rules"].append((False, self._pattern(unquote(value))))
            elif field == "crawl-delay" and re.fullmatch(r"\d+(\.\d+)?", value):
                groups[-1]["delay"] = float(value)
        ours = [g for g in groups if self.TOKEN in g["agents"]] or [g for g in groups if "*" in g["agents"]]
        self.rules = [r for g in ours for r in g["rules"]]  # groups for the same agent are merged
        self.delay = next((g["delay"] for g in ours if g["delay"] is not None), 0.0)

    @staticmethod
    def _normalise(s: str) -> str:
        """RFC 3986 form: percent-encode spaces and non-ASCII, uppercase hex, decode %XX of unreserved characters."""
        s = quote(s, safe="/?&=:@!$'()*+,;%~-._[]")
        def unreserved_decoded(m):
            c = chr(int(m[1], 16))
            return c if c.isascii() and (c.isalnum() or c in "-._~") else m[0].upper()
        return re.sub(r"%([0-9A-Fa-f]{2})", unreserved_decoded, s)

    @classmethod
    def _pattern(cls, rule: str):
        rule = cls._normalise(rule)
        anchored = rule.endswith("$")
        regex = ".*".join(re.escape(part) for part in rule.rstrip("$").split("*")) + ("$" if anchored else "")
        return len(rule), re.compile(regex)

    def allows(self, url: str) -> bool:
        """Refused if the path is disallowed as written OR fully percent-decoded: many servers (MediaWiki: imslp, cpdl)
        serve /wiki/Special%3ASearch as /wiki/Special:Search, so an encoded character must not slip past a rule."""
        parts = urlsplit(url)
        raw = (parts.path or "/") + ("?" + parts.query if parts.query else "")
        return all(self._path_allowed(self._normalise(p)) for p in (raw, unquote(raw)))

    def _path_allowed(self, path: str) -> bool:
        hits = [(length, allow) for allow, (length, rx) in self.rules if rx.match(path)]
        return True if not hits else max(hits)[1]  # longest rule wins; at equal length True (Allow) sorts above False


class Refused(Exception):
    pass


class HostTripped(Refused):
    pass


class SlowDown(RuntimeError):
    """Four 503 SlowDown answers in a row on a backpressure host: not a block, the caller retries later."""


class _Hosts(set):
    """The allowlist. An entry `*.example.org` allows any subdomain of example.org (not example.org itself): Internet
    Archive redirects every download to a numbered node host (ia801508.us.archive.org, dn760009.eu.archive.org)."""
    def __contains__(self, host):
        return super().__contains__(host) or any(h.startswith("*.") and host.endswith(h[1:]) for h in self)


def allowed_hosts() -> set[str]:
    if not ALLOWLIST.exists():
        return _Hosts()
    return _Hosts(l.split("#")[0].strip() for l in ALLOWLIST.read_text().splitlines() if l.split("#")[0].strip())


ORG_BUDGETS = ("archive.org",)   # one rate budget per organisation: ia800123.us.archive.org and archive.org are one server farm (Manager 2026-11-14, Fable lever 5)


def budget_host(host: str) -> str:
    return next((o for o in ORG_BUDGETS if host == o or host.endswith("." + o)), host)


def suggested_workers(host: str, state_dir: Path = None, cap_workers: int = 8) -> int:
    """Threads that fill the allowed rate: ceil(allowed req/s x median latency), at least 1. Allowed = the host's rate in its state file
    (cap or start if none), held to 1/Crawl-delay when robots states one. One thread delivers at most 1/latency."""
    import math
    p = Polite(); host = budget_host(host)
    st = p.state(host)
    allowed = st.get("rate", p._start(host)) if st.get("rate") else p._start(host)
    allowed = min(max(allowed, p._start(host)), p._cap(host)) if p._is_big(host) else max(allowed, 1.0)
    if st.get("crawl_delay"):
        allowed = min(allowed, 1.0 / st["crawl_delay"])
    lat = sorted(st.get("lat", []))
    latency = lat[len(lat) // 2] if lat else st.get("base_latency", 1.0)
    return max(1, min(cap_workers, math.ceil(allowed * latency)))


class Polite:
    def __init__(self, min_interval_s: float = 1.0, timeout_s: float = 60.0):
        self.min_interval_s, self.timeout_s = min_interval_s, timeout_s
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.crawl_delay: dict[str, float] = {}
        self.latencies: dict[str, list[float]] = {}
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

    def _host_lock(self, host: str):
        """flock (per open file, so it also excludes threads) around read-modify-write of the host state."""
        class _Lock:
            def __enter__(l):
                l.f = open(self.dir / f"{host.replace(':', '_')}.state.lock", "a+")
                fcntl.flock(l.f, fcntl.LOCK_EX)

            def __exit__(l, *a):
                fcntl.flock(l.f, fcntl.LOCK_UN)
                l.f.close()
        return _Lock()

    def _count_block(self, host: str) -> dict:
        with self._host_lock(host):
            st = self.state(host)
            st["consecutive_blocks"] += 1
            if st["consecutive_blocks"] >= TRIP_AFTER:
                st["tripped"] = True
                st["tripped_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                now = time.time()
                st["cycle"] = 1 if now - st.get("tripped_epoch", 0) > 2 * DAILY_S else st.get("cycle", 0) + 1
                st["tripped_epoch"] = now
            self._save_state(host, st)
            return st

    def _maybe_resume(self, host: str):
        """Big infrastructure only: a trip is a rate limit, not a wall. After the cool-off (30 min for cycles 1-3, then 24 h) the host restarts
        by itself at a quarter of its cap (cycles 1-3) or min(cap, 1 req/s) (daily tries). Small hosts stay tripped until reset by hand."""
        if not self._is_big(host):
            return
        with self._host_lock(host):
            st = self.state(host)
            if not st["tripped"]:
                return
            wait = COOLOFF_S if st.get("cycle", 1) <= MAX_CYCLES else DAILY_S
            if time.time() < st.get("tripped_epoch", 0) + wait:
                return
            st.update(tripped=False, consecutive_blocks=0, hold_until=0)
            rate = self._cap(host) / 4 if st.get("cycle", 1) <= MAX_CYCLES else min(self._cap(host), 1.0)
            self._set_rate(host, st, rate, f"auto-restart after cool-off, cycle {st.get('cycle', 1)} of {MAX_CYCLES} (tripped {st.get('tripped_at')})")
            self._save_state(host, st)

    def _count_ok(self, host: str):
        with self._host_lock(host):
            st = self.state(host)
            st["consecutive_blocks"] = 0
            self._save_state(host, st)

    # -- adaptive rate ---------------------------------------------------------------------------
    def _is_big(self, host: str) -> bool:
        lines = (l.split("#")[0].strip() for l in BIG_HOSTS.read_text().splitlines()) if BIG_HOSTS.exists() else ()
        return host in set(lines)

    def _cap(self, host: str) -> float:
        caps = dict((l.split("#")[0].split()[0], float(l.split("#")[0].split()[1])) for l in HOST_CAPS.read_text().splitlines() if l.split("#")[0].strip()) if HOST_CAPS.exists() else {}
        return caps.get(host, MAX_RATE)

    def _start(self, host: str) -> float:
        return min(START_RATE, self._cap(host)) if self._is_big(host) else 1.0

    def _rate(self, host: str, st: dict) -> float:
        return st.get("rate", self._start(host))

    def _set_rate(self, host: str, st: dict, rate: float, why: str, hold: bool = False):
        now = time.time()
        st["rate"], st["rate_changed_at"] = rate, now
        st["hold_until"] = now + HOLD_S if hold else st.get("hold_until", 0)
        with open(self.dir / f"{host.replace(':', '_')}.rate.log", "a") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} rate {rate} req/s: {why}\n")

    def _adapt_rate(self, host: str, status: int, seconds: float):
        with self._host_lock(host):
            st = self.state(host)
            lat = st.get("lat", []) + [seconds]   # kept in the state file: probe.py processes are too short to fill a window in memory
            lat = st["lat"] = lat[-LATENCY_WINDOW:]
            rate, now = self._rate(host, st), time.time()
            median = sorted(lat)[len(lat) // 2]
            if rate > self._cap(host) and self._is_big(host):   # a lowered cap (host_caps.tsv) applies at once
                self._set_rate(host, st, self._cap(host), f"cap lowered to {self._cap(host)}")
                rate = self._cap(host)
            if status in BLOCKING and st.get("hold_until", 0) > now and now - st.get("rate_changed_at", 0) < SAME_BURST_S:
                pass   # answers of requests already in flight when the rate was halved (several workers): one halving per burst
            elif status in BLOCKING:
                self._set_rate(host, st, max(1.0 if rate > 1 else MIN_RATE, rate / 2), f"answer {status}, halved, held 30 min", hold=True)
            elif rate < self._start(host) and now >= st.get("hold_until", 0) and now - st.get("rate_changed_at", 0) >= RECOVER_EVERY_S:
                self._set_rate(host, st, min(self._start(host), rate * 2), "hold over, clean answer: rate doubled toward 1 (a robots Crawl-delay still wins)")
            elif len(lat) >= LATENCY_WINDOW and self._is_big(host):
                if "base_latency" not in st:
                    st["base_latency"] = median
                    self._save_state(host, st)
                    return
                base = st.get("base_latency", median)
                if rate > 1 and median >= 2 * base:
                    self._set_rate(host, st, max(1.0, rate / 2), f"median latency {median:.2f}s is 2x the start {base:.2f}s, halved, held 30 min", hold=True)
                elif (rate < self._cap(host) and median < 1.5 * base and now >= st.get("hold_until", 0)
                      and now - st.get("rate_changed_at", 0) >= RAMP_EVERY_S):
                    self._set_rate(host, st, min(rate + 1, self._cap(host)), f"median latency {median:.2f}s vs start {base:.2f}s, no 429/503")
            self._save_state(host, st)

    # -- rate limit across processes ---------------------------------------------------------------
    def _wait_turn(self, host: str):
        with open(self.dir / f"{host.replace(':', '_')}.lock", "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)  # flock is per open file, so it excludes threads too (lockf is per process)
            f.seek(0)
            last = float(f.read() or 0)
            rate = self._rate(host, self.state(host))
            delay = last + max(self.min_interval_s / rate, self.crawl_delay.get(host, 0)) - time.time()
            if delay > 0:
                time.sleep(delay)
            f.seek(0)
            f.truncate()
            f.write(str(time.time()))
            f.flush()
            fcntl.flock(f, fcntl.LOCK_UN)

    # -- robots ------------------------------------------------------------------------------------
    def _fetch_robots(self, host: str, scheme: str):
        """Follow robots.txt redirects (each hop paced, allowlisted, not tripped). Returns (rp, path_note, readable):
        absent answer -> (None, ..., True) proceed; 404/410 -> empty rules; rules -> parsed; anything else -> readable False."""
        url = f"{scheme}://{host}/robots.txt"
        for _ in range(MAX_HOPS + 1):
            hop_host = urlsplit(url).netloc
            if hop_host not in allowed_hosts() or self.state(hop_host)["tripped"]:
                return None, f"robots unreadable (redirect to {hop_host}, not usable)", False
            try:
                self._wait_turn(hop_host)
                r = self.session.get(url, timeout=self.timeout_s, allow_redirects=False)
            except requests.RequestException:
                return None, "robots unreachable, assumed open", True
            if r.status_code in (301, 302, 303, 307, 308) and "Location" in r.headers:
                url = urljoin(url, r.headers["Location"])
                continue
            if r.status_code >= 500:
                return None, "robots unreachable, assumed open", True
            if 400 <= r.status_code < 500 and r.status_code != 429:  # RFC 9309 2.3.1.3 and fleet rule: unavailable file = proceed
                return Robots(""), f"robots absent ({r.status_code})", True
            body = r.content.decode("utf-8-sig", errors="replace")
            looks_html = "html" in r.headers.get("Content-Type", "").lower() or body.lstrip().startswith("<")
            if r.status_code == 200 and not looks_html:
                return Robots(body), "robots fetched", True  # utf-8-sig above: a BOM would hide the first line
            if r.status_code == 200:  # HTML instead of rules (soft 404): unavailable file = proceed (manager ruling 2026-11-08, CLAUDE.md Web access)
                return Robots(""), "robots absent (an HTML page, no rules)", True
            why = f"status {r.status_code}"
            return None, f"robots unreadable ({why}), refused", False
        return None, f"robots unreadable (more than {MAX_HOPS} redirects), refused", False

    def _robots_allows(self, url: str, host: str, scheme: str) -> bool:
        if host in {l.split("#")[0].strip() for l in BULK_EXEMPT.read_text().splitlines()} if BULK_EXEMPT.exists() else False:
            with self._host_lock(host):
                st = self.state(host)
                st["robots_path"] = "bulk-data endpoint, robots Disallow targets crawlers (exemption, Ruggero 2026-11-09)"
                self._save_state(host, st)
            return True
        with _robots_host_lock(host):  # one fetch per host per process, shared by all threads and Polite instances
            if host not in _ROBOTS or _ROBOTS[host][4] <= time.time():
                rp, path, readable = self._fetch_robots(host, scheme)
                delay = rp.delay if rp else 0.0
                ttl = ROBOTS_TTL_S if rp is not None else ROBOTS_RETRY_S
                _ROBOTS[host] = (rp, delay, path, readable, time.time() + ttl)
                with self._host_lock(host):
                    st = self.state(host)
                    st["robots_path"], st["crawl_delay"] = path, delay
                    self._save_state(host, st)
        rp, delay, path, readable, _ = _ROBOTS[host]
        self.crawl_delay[host] = delay
        if not readable:
            raise Refused(f"{host}: {path}; cannot read the rules, not fetching")
        return True if rp is None else rp.allows(url)

    # -- the one entry point -----------------------------------------------------------------------
    def get(self, url: str, **kw) -> requests.Response:
        """GET with manual redirects: every hop is checked like a fresh request."""
        kw.pop("allow_redirects", None)
        for _ in range(MAX_HOPS + 1):
            r = self._get_one(url, **kw)
            if r.status_code not in (301, 302, 303, 307, 308) or "Location" not in r.headers:
                return r
            url = urljoin(url, r.headers["Location"])
        raise Refused(f"more than {MAX_HOPS} redirects, last {url}")

    def _get_one(self, url: str, **kw) -> requests.Response:
        parts = urlsplit(url)
        real_host = parts.netloc
        host = budget_host(real_host)   # rate, hold and trip are kept per organisation (all *.archive.org nodes share one); robots stays per real host
        if parts.scheme not in ("http", "https"):
            raise Refused(f"scheme not allowed: {url}")
        if real_host not in allowed_hosts() and host not in allowed_hosts():
            raise Refused(f"host not on allowlist: {real_host}")
        self._maybe_resume(host)
        if self.state(host)["tripped"]:
            raise HostTripped(f"{host} is tripped; reset {self._state_path(host)} by hand")
        if not self._robots_allows(url, real_host, parts.scheme):
            raise Refused(f"robots.txt disallows {url}")
        slow_tries = 0
        while True:
            self._wait_turn(host)
            t0 = time.time()
            r = self.session.get(url, timeout=self.timeout_s, allow_redirects=False, **kw)
            slowdown = r.status_code == 503 and host in SLOWDOWN_HOSTS
            if not slowdown:
                self._adapt_rate(host, r.status_code, time.time() - t0)
            if r.status_code in BLOCKING:   # the full answer of every block, for telling a WAF from the origin (Manager 2026-11-16, dynaword T191)
                keep = ("Server", "X-Cache", "Via", "X-Amz-Cf-Id", "X-Amz-Cf-Pop", "Retry-After", "Content-Type", "Date")
                with open(self.dir / f"{host.replace(':', '_')}.blocks.jsonl", "a") as f:
                    f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "url": url, "status": r.status_code, "reason": r.reason,
                                        "headers": {k: r.headers.get(k) for k in keep}, "range": kw.get("headers", {}).get("Range"), "body300": r.text[:300]}) + "\n")
            if slowdown:
                if slow_tries >= len(SLOWDOWN_WAITS):
                    raise SlowDown(f"{host} answered 503 SlowDown {slow_tries + 1} times for {url}")
                time.sleep(SLOWDOWN_WAITS[slow_tries])
                slow_tries += 1
                continue
            if r.status_code not in BLOCKING:
                self._count_ok(host)
                return r
            st = self._count_block(host)
            if st["tripped"]:
                subprocess.run([os.environ.get("OMR_NOTIFY", NOTIFY), "beat", f"historical-omr stopped crawling {host}: {TRIP_AFTER} "
                                f"consecutive {r.status_code} answers. Nothing more is sent to it.",
                                f"historical-omr: {host} blocked us"], check=False)
                raise HostTripped(f"{host} tripped after {TRIP_AFTER} x {r.status_code}")
            retry_after = r.headers.get("Retry-After", "")
            wait = BACKOFF_BASE_S * 2 ** (st["consecutive_blocks"] - 1)
            if retry_after.isdigit():
                wait = max(wait, float(retry_after))
            time.sleep(min(wait, BACKOFF_CAP_S))
