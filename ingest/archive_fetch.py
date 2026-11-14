"""`archive` adapters: download from Zenodo, DSpace/LINDAT repositories and public GitHub repos.

Same order as repo_fetch.fetch_hf: allowlist -> size from the host -> budget reservation (G2) -> download into a
temp dir beside the destination -> verify every file -> ledger row per file -> atomic rename to
data/raw/<host>/<id>@<rev>/ -> release the reservation. A finished destination is never overwritten; running again
on one is a no-op. If any file fails (checksum, size, store rules, over its advertised size) nothing is renamed:
the temp dir is deleted and the ledger keeps the failed rows, so a re-run starts clean.

Routes (each checked against robots.txt by ingest/polite.py before it is requested; every request is appended to
data/archive_fetch_requests.jsonl):
  zenodo  <record_id>      /records/<id>/export/json (the /api/ path is disallowed by robots) for names, sizes, md5;
                           files from /records/<id>/files/<name>?download=1
  dspace  <handle or URL>  LINDAT DSpace 7 REST at /repository/server/api (pid/find, bundles, bitstreams: names,
                           sizes, MD5); content from each bitstream's own content link. Both OLiMPiC (11234/1-5419)
                           and MusiCorpus (20.500.12800/1-6147) live on lindat.mff.cuni.cz, so hdl.handle.net is not
                           contacted: the handle is read from the URL and resolved by LINDAT itself.
  git     <https url> [ref]  shallow clone. Reservation = GIT_FACTOR x the GitHub API 'size' (the pack, plus the
                           working tree which can be larger than the pack), enforced by killing git when the
                           directory grows past it. .git is deleted afterwards; the commit sha is the rev.
                           One ledger row per repo. Branch or tag refs only (default: the default branch).
Limits: git LFS pointers are not resolved; files without an advertised size are refused (no reservation possible).

usage: python -m ingest.archive_fetch [--list] zenodo 19068882
       python -m ingest.archive_fetch [--list] dspace http://hdl.handle.net/11234/1-5419
       python -m ingest.archive_fetch [--list] git https://github.com/OpenScore/Lieder [ref]
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, urlsplit

import requests

from ingest import budget, store
from ingest.polite import USER_AGENT, Polite, Refused, allowed_hosts
from ingest.repo_fetch import verify_file

ZENODO = "https://zenodo.org"
DSPACE_API = "https://lindat.mff.cuni.cz/repository/server/api"
GITHUB_API = "https://api.github.com"
GITHUB = "https://github.com"
GIT_FACTOR = 4          # reservation = GIT_FACTOR x API size (pack + checkout during the clone)
SKIP_BUNDLES = {"THUMBNAIL", "TEXT"}   # DSpace-derived copies, not the deposited files


@dataclass
class Item:
    name: str
    size: int
    url: str
    checksum: tuple[str, str] | None = None   # (hashlib algorithm, hex digest)
    exact: bool = True   # False: size is only a cap (a file rendered on the fly, no Content-Length); real size recorded


@dataclass
class Plan:
    kind: str
    host: str          # directory under data/raw/
    ident: str
    rev: str
    items: list[Item] = field(default_factory=list)
    reserve: int = 0   # bytes to reserve
    meta: dict = field(default_factory=dict)


def _log_request(url: str, status):
    p = store.ROOT / "archive_fetch_requests.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "url": url, "status": status}) + "\n")


def _get(client: Polite, url: str, **kw):
    """Polite GET (allowlist, robots, pacing) plus a log line. A refusal is logged and re-raised."""
    try:
        r = client.get(url, **kw)
    except Refused as e:
        _log_request(url, f"refused: {e}")
        raise
    _log_request(url, r.status_code)
    return r


def _json(client: Polite, url: str) -> dict:
    # 11-07: api.github.com allows 60 unauthenticated calls an hour and tripped the host breaker after 5 x 403 (45 humdrum repos need ~90 calls);
    # with GITHUB_TOKEN in the environment (gh auth token, never written to a file) the limit is 5,000 an hour
    tok = os.environ.get("GITHUB_TOKEN")
    r = _get(client, url, headers={"Authorization": f"Bearer {tok}"}) if tok and url.startswith(GITHUB_API) else _get(client, url)
    r.raise_for_status()
    return r.json()


def _require_allowed(*urls: str):
    allowed = allowed_hosts()
    for u in urls:
        host = urlsplit(u).netloc
        if host not in allowed:
            raise Refused(f"host not on allowlist: {host}")


# -- planning: names, sizes and checksums from the host --------------------------------------------------------

def zenodo_plan(record_id: str, client: Polite) -> Plan:
    _require_allowed(ZENODO)
    d = _json(client, f"{ZENODO}/records/{record_id}/export/json")
    if d.get("access", {}).get("files") == "restricted":
        raise Refused(f"zenodo {record_id}: files are restricted")
    entries = d["files"].get("entries") or {}
    if not entries:
        raise RuntimeError(f"zenodo {record_id}: listing has no files")
    items = []
    for key, e in entries.items():
        algo, _, digest = (e.get("checksum") or "").partition(":")
        items.append(Item(key, e["size"], f"{ZENODO}/records/{record_id}/files/{quote(key)}?download=1",
                          (algo, digest) if digest else None))
    return Plan("zenodo", urlsplit(ZENODO).netloc, str(record_id), f"r{d['revision_id']}", items,
                reserve=sum(i.size for i in items), meta={"title": d["metadata"].get("title")})


def handle_of(handle_url: str) -> str:
    """'http://hdl.handle.net/11234/1-5419', 'hdl:11234/1-5419' or '11234/1-5419' -> '11234/1-5419'."""
    s = handle_url.strip()
    if "://" in s:
        s = urlsplit(s).path
    return s.removeprefix("hdl:").strip("/")


def _pages(client: Polite, url: str, embedded_key: str):
    page = 0
    while True:
        d = _json(client, f"{url}{'&' if '?' in url else '?'}size=100&page={page}")
        yield from d["_embedded"][embedded_key] if "_embedded" in d else []
        page += 1
        if page >= d["page"]["totalPages"]:
            return


def dspace_plan(handle_url: str, client: Polite) -> Plan:
    handle = handle_of(handle_url)
    _require_allowed(DSPACE_API)
    item = _json(client, f"{DSPACE_API}/pid/find?id=hdl:{handle}")
    items = []
    for bundle in _pages(client, f"{DSPACE_API}/core/items/{item['uuid']}/bundles", "bundles"):
        if bundle["name"] in SKIP_BUNDLES:
            continue
        for b in _pages(client, bundle["_links"]["bitstreams"]["href"], "bitstreams"):
            if b.get("sizeBytes") is None:
                raise RuntimeError(f"dspace {handle}: no size for {b['name']}; cannot budget or verify")
            cs = b.get("checkSum") or {}
            name = f"{bundle['name']}/{b['name']}"
            if name.startswith("/") or ".." in Path(name).parts:
                raise RuntimeError(f"dspace {handle}: unsafe file name {name!r}")
            items.append(Item(name, b["sizeBytes"], b["_links"]["content"]["href"],
                              (cs["checkSumAlgorithm"].lower(), cs["value"]) if cs.get("value") else None))
    if not items:
        raise RuntimeError(f"dspace {handle}: listing has no files")
    rev = "".join(c for c in item["lastModified"][:19] if c.isdigit())  # 2026-05-07T11:08:01 -> 20260507110801
    return Plan("dspace", urlsplit(DSPACE_API).netloc, handle.replace("/", "__"), rev, items,
                reserve=sum(i.size for i in items), meta={"title": item["name"], "handle": handle})


def github_slug(url: str) -> str:
    parts = urlsplit(url)
    if parts.netloc != "github.com":
        raise Refused(f"not a github.com URL: {url}")
    slug = "/".join(parts.path.strip("/").split("/")[:2]).removesuffix(".git")
    if slug.count("/") != 1:
        raise ValueError(f"cannot read owner/repo from {url}")
    return slug


def git_plan(url: str, ref: str | None, client: Polite) -> Plan:
    slug = github_slug(url)
    _require_allowed(GITHUB_API, GITHUB)
    info = _json(client, f"{GITHUB_API}/repos/{slug}")
    ref = ref or info["default_branch"]
    sha = _json(client, f"{GITHUB_API}/repos/{slug}/commits/{quote(ref, safe='')}")["sha"]
    # git itself requests these two paths; robots has to allow them before we hand the clone to git
    for path in (f"/{slug}.git/info/refs?service=git-upload-pack", f"/{slug}.git/git-upload-pack"):
        u = GITHUB + path
        if not client._robots_allows(u, urlsplit(GITHUB).netloc, urlsplit(GITHUB).scheme):
            _log_request(u, "refused: robots")
            raise Refused(f"robots.txt disallows {u}")
        _log_request(u, "robots ok (requested by git)")
    advertised = info["size"] * 1024
    return Plan("git", urlsplit(GITHUB).netloc, slug.replace("/", "__"), sha[:12], [],
                reserve=_git_factor() * advertised + (1 << 20),
                meta={"slug": slug, "ref": ref, "sha": sha, "advertised_bytes": advertised, "url": f"{GITHUB}/{slug}.git"})


# -- download ---------------------------------------------------------------------------------------------------

class Overrun(RuntimeError):
    pass


_T0 = time.time()   # one fetch per process (jobs/fetch_*.sh call it once per source): wall clock of the download for the bytes/s row
CHUNK = 1 << 20    # bytes per read; bytes of a chunk cut off by a broken connection are fetched again on resume
MAX_RESUMES = 20   # a dropped connection is picked up with a Range request from the byte reached (Zenodo dropped PDMX twice)


def _stream_to(client: Polite, item: Item, path: Path) -> str | None:
    """Stream one file to `path`, never writing more than the advertised size. Returns the hex digest of the
    item's checksum algorithm (None if it has none). Raises Overrun (partial deleted) past the cap. A connection
    that breaks mid-file is resumed from the byte reached, but only if the server answers 206 from exactly there."""
    h = hashlib.new(item.checksum[0]) if item.checksum else None
    written = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        for attempt in range(MAX_RESUMES + 1):
            headers = {"Accept-Encoding": "identity"}
            if written:
                headers["Range"] = f"bytes={written}-"
            r = _get(client, item.url, stream=True, headers=headers)
            try:
                if written == 0 and r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}")
                if written and (r.status_code != 206 or not r.headers.get("Content-Range", "").startswith(f"bytes {written}-")):
                    raise RuntimeError(f"resume at byte {written} refused: HTTP {r.status_code} "
                                       f"Content-Range {r.headers.get('Content-Range')!r}")
                for chunk in r.iter_content(CHUNK):
                    written += len(chunk)
                    if written > item.size:
                        f.close()
                        path.unlink()
                        raise Overrun(f"{item.name}: more than the advertised {item.size} bytes; stopped and deleted")
                    f.write(chunk)
                    if h:
                        h.update(chunk)
                return h.hexdigest() if h else None
            except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError) as e:
                if attempt == MAX_RESUMES:
                    raise
                _log_request(item.url, f"connection broke at byte {written}: {str(e)[:120]}; resuming")
            finally:
                r.close()


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _finish(plan: Plan, tmp: Path, dest: Path, counts: dict, client: Polite, files: int, nbytes: int):
    (tmp / ".fetch.json").write_text(json.dumps({
        "kind": plan.kind, "id": plan.ident, "rev": plan.rev, "files": files, "bytes": nbytes, "ledger": counts,
        "meta": plan.meta, "robots": client.state(plan.host).get("robots_path")}))
    os.rename(tmp, dest)   # fails if dest appeared meanwhile: never overwrites
    secs = max(time.time() - _T0, 1e-3)
    with open(store.ROOT / "polite" / "probe_log.jsonl", "a") as f:   # same log as ops/probe.py: the speed table reads one file
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": "download", "host": plan.host, "url": f"{plan.kind}:{plan.ident}",
                            "bytes": nbytes, "seconds": round(secs, 2), "bytes_per_s": round(nbytes / secs), "task": os.environ.get("GRID_TASK")}) + "\n")


def _dest_and_tmp(plan: Plan) -> tuple[Path, Path]:
    raw = store.ROOT / "raw" / plan.host
    raw.mkdir(parents=True, exist_ok=True)
    dest = raw / f"{plan.ident}@{plan.rev}"
    for stale in raw.glob(f".{dest.name}.*.tmp"):   # leftovers of a crashed run whose process is gone
        pid = stale.name.rsplit(".", 2)[-2]
        if pid.isdigit() and not Path(f"/proc/{pid}").exists():
            shutil.rmtree(stale, ignore_errors=True)
    return dest, raw / f".{dest.name}.{os.getpid()}.tmp"


def _already_done(dest: Path) -> bool:
    if not dest.exists():
        return False
    if not (dest / ".fetch.json").exists():
        raise RuntimeError(f"{dest} exists without .fetch.json: not a finished fetch, not overwriting")
    return True


def fetch_files(plan: Plan, client: Polite) -> Path:
    """Download plan.items (zenodo, dspace)."""
    _require_allowed(*[i.url for i in plan.items])
    dest, tmp = _dest_and_tmp(plan)
    if _already_done(dest):
        return dest
    led = store.Ledger(f"fetch-{plan.host}-{plan.ident}-{plan.rev}", tool_version=plan.rev)
    rid = budget.reserve(f"archive_fetch {plan.kind} {plan.ident}", plan.reserve)
    try:
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        nbytes = 0
        for it in plan.items:
            p = tmp / it.name
            try:
                digest = _stream_to(client, it, p)
                if it.checksum and digest != it.checksum[1]:
                    raise store.Rejected(f"{it.checksum[0]} {digest} != published {it.checksum[1]}")
                checked = verify_file(p, it.size if it.exact else None)
            except (Refused, store.Rejected, RuntimeError, requests.RequestException) as e:  # Overrun is a RuntimeError
                led.record(it.name, "failed", str(e), source=plan.ident)
                p.unlink(missing_ok=True)   # a file that failed its checks is not kept; fail fast, nothing is renamed
                raise RuntimeError(f"{plan.kind} {plan.ident}@{plan.rev}: {it.name} failed: {e}") from e
            size = it.size if it.exact else p.stat().st_size
            nbytes += size
            led.record(it.name, "done", source=plan.ident, sha256=_sha256(p), bytes=size, verified=checked,
                       checksum=f"{it.checksum[0]}:{it.checksum[1]}" if it.checksum else None)
        counts = led.reconcile({i.name for i in plan.items})
        _finish(plan, tmp, dest, counts, client, len(plan.items), nbytes)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # no-op after a successful rename
        budget.release(rid)
    return dest


def _git_factor() -> int:
    """GIT_FACTOR, or OMR_GIT_FACTOR for a repo whose checkout is bigger than 4x its pack."""
    return int(os.environ.get("OMR_GIT_FACTOR", GIT_FACTOR))


def _tree_bytes(root: Path) -> int:
    total = 0
    for dirpath, _, names in os.walk(root):
        for n in names:
            try:
                total += os.lstat(os.path.join(dirpath, n)).st_size
            except FileNotFoundError:
                pass
    return total


def _clone(url: str, ref: str, target: Path, limit: int) -> str:
    """Shallow clone into `target`; kill git if the directory grows past `limit`. Returns the HEAD sha."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    cmd = ["git", "-c", f"http.userAgent={USER_AGENT}", "clone", "--quiet", "--depth", "1", "--single-branch",
           "--branch", ref, url, str(target)]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    over = False
    while proc.poll() is None:
        time.sleep(0.2)
        if target.exists() and _tree_bytes(target) > limit:
            over = True
            proc.kill()   # our own child, by Popen handle
            break
    _, err = proc.communicate()
    over = over or (proc.returncode == 0 and _tree_bytes(target) > limit)   # finished between two polls
    if over:
        shutil.rmtree(target, ignore_errors=True)
        raise Overrun(f"git clone of {url} grew past its reservation of {limit} bytes; stopped and deleted")
    if proc.returncode != 0:
        raise RuntimeError(f"git clone failed ({proc.returncode}): {err.decode(errors='replace')[:500]}")
    return subprocess.run(["git", "-C", str(target), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()


def fetch_git(plan: Plan, client: Polite) -> Path:
    dest, tmp = _dest_and_tmp(plan)
    if _already_done(dest):
        return dest
    slug, sha = plan.meta["slug"], plan.meta["sha"]
    led = store.Ledger(f"fetch-{plan.host}-{plan.ident}-{plan.rev}", tool_version=plan.rev)
    rid = budget.reserve(f"archive_fetch git {slug}", plan.reserve)
    try:
        shutil.rmtree(tmp, ignore_errors=True)   # the clone creates the directory itself
        try:
            head = _clone(plan.meta["url"], plan.meta["ref"], tmp, plan.reserve)
            if head != sha:
                raise store.Rejected(f"cloned {head}, API said {sha} for {plan.meta['ref']} (moved during the fetch)")
        except (Overrun, store.Rejected, RuntimeError) as e:
            led.record(slug, "failed", str(e), source=slug)
            raise
        shutil.rmtree(tmp / ".git")
        files = sum(len(names) for _, _, names in os.walk(tmp))
        nbytes = _tree_bytes(tmp)
        led.record(slug, "done", source=slug, rev=sha, files=files, bytes=nbytes, verified="git-head-sha")
        counts = led.reconcile({slug})
        _finish(plan, tmp, dest, counts, client, files, nbytes)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        budget.release(rid)
    return dest


# -- entry points -----------------------------------------------------------------------------------------------

def plan_for(kind: str, target: str, ref: str | None = None, client: Polite | None = None) -> Plan:
    client = client or Polite()
    if kind == "zenodo":
        return zenodo_plan(target, client)
    if kind == "dspace":
        return dspace_plan(target, client)
    if kind == "git":
        return git_plan(target, ref, client)
    raise ValueError(f"unknown kind {kind!r}")


def fetch(kind: str, target: str, ref: str | None = None, client: Polite | None = None) -> Path:
    client = client or Polite()
    plan = plan_for(kind, target, ref, client)
    return fetch_git(plan, client) if kind == "git" else fetch_files(plan, client)


def describe(plan: Plan) -> str:
    out = [f"{plan.kind} {plan.ident}@{plan.rev}  host={plan.host}  {plan.meta.get('title') or plan.meta.get('slug')}"]
    for it in plan.items:
        out.append(f"{it.size:>16,}  {it.name}  {it.checksum[0] + ':' + it.checksum[1] if it.checksum else 'no checksum'}")
    if plan.kind == "git":
        out.append(f"GitHub API size {plan.meta['advertised_bytes']:,} bytes (pack, full history); ref {plan.meta['ref']} = {plan.meta['sha']}; "
                   f"file list known only after cloning")
        out.append(f"reservation (x{_git_factor()} + 1 MiB): {plan.reserve:,} bytes")
    else:
        out.append(f"{len(plan.items)} files, total {sum(i.size for i in plan.items):,} bytes; reservation {plan.reserve:,} bytes")
    return "\n".join(out)


if __name__ == "__main__":
    args = sys.argv[1:]
    list_only = "--list" in args
    args = [a for a in args if a != "--list"]
    kind, target, ref = args[0], args[1], (args[2] if len(args) > 2 else None)
    kind = "git" if kind == "github" else kind   # 'github' is accepted as an alias of 'git'
    if list_only:
        print(describe(plan_for(kind, target, ref)))
    else:
        print(fetch(kind, target, ref))
