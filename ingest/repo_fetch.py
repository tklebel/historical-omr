"""`repo` adapter: download a whole dataset/model repository (Hugging Face, Zenodo, LINDAT, git release).

Order, every time: allowlist check -> size from the host's API -> budget reservation (G2) -> download into
data/raw/<source>/<id>@<rev>/ -> verify every file (G1 sniff/decode rules) -> ledger row per file ->
release the reservation. Gated repositories are refused: accepting terms is Ruggero's decision.

Network: the metadata call (`hf_info`) goes through Polite (allowlist, 1 request/s, circuit breaker). The bulk
file transfer is done by huggingface_hub, not Polite: it is a single host (huggingface.co and its CDN) at its
own rate limits, so G4's pacing does not cover it. Verification happens afterwards, per file, by extension:
images are fully decoded, pdf/json/parquet/zip are checked with the store's rules (json error bodies and
truncated parquet/zip are failures); files over BIG are only checked by magic bytes; other extensions get a
size check only and the ledger row says `verified: size-only`.

usage: python ingest/repo_fetch.py hf-dataset PRAIG/polish-scores [revision]
       python ingest/repo_fetch.py hf-model btrkeks/transcoda-59M-zeroshot-v1 [revision]
"""
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from huggingface_hub.utils import filter_repo_objects

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import budget, store  # noqa: E402
from ingest.polite import Polite, Refused, allowed_hosts  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
os.environ.setdefault("HF_HOME", str(store.ROOT / "hf-cache"))
os.environ.setdefault("HF_TOKEN_PATH", str(Path.home() / ".cache" / "huggingface" / "token"))  # HF_HOME moved; the login token stays in home


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


KIND_BY_EXT = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".tif": "tiff", ".tiff": "tiff", ".jp2": "jp2",
               ".gif": "gif", ".pdf": "pdf", ".json": "json", ".parquet": "parquet", ".zip": "zip", ".mxl": "zip"}
BIG = 256 << 20  # above this a file is not read into memory; only its magic bytes are checked


def _patterns_key(allow_patterns: list[str] | None) -> str:
    return hashlib.sha256(json.dumps(sorted(allow_patterns or [])).encode()).hexdigest()[:8]


def stage_name(repo_id: str, revision: str, allow_patterns: list[str] | None) -> str:
    """Ledger stage per repo + revision + patterns: a different file set is a different stage to reconcile."""
    return f"fetch-{repo_id.replace('/', '__')}-{revision[:12]}-{_patterns_key(allow_patterns)}"


def _verify_json(data: bytes, nbytes: int) -> None:
    """Whole-file JSON, or JSON Lines under a .json name (common on HF): every non-empty line must parse."""
    try:
        store.verify(data, "json", nbytes)
    except store.Rejected as e:
        lines = [l for l in data.splitlines() if l.strip()]
        if "not well-formed" not in str(e) or len(lines) < 2:
            raise
        for n, line in enumerate(lines, 1):
            try:
                json.loads(line)  # rows may legitimately look like {"message": ...}: parse only, no error-body rule
            except ValueError as err:
                raise store.Rejected(f"jsonl line {n} not well-formed: {err}")


def verify_file(p: Path, size: int | None) -> str:
    """Raise store.Rejected if the file fails the store's rules; return the kind checked ('size-only' if none)."""
    nbytes = p.stat().st_size
    if size is not None and nbytes != size:
        raise store.Rejected(f"size {nbytes} != {size}")
    kind = KIND_BY_EXT.get(p.suffix.lower())
    if kind is None:
        return "size-only"
    if nbytes > BIG:
        with open(p, "rb") as f:
            head = f.read(512)
            f.seek(-4, os.SEEK_END)
            tail = f.read(4)
        if store.sniff(head) != kind and kind != "json":
            raise store.Rejected(f"expected {kind}, got {store.sniff(head)}")
        if kind == "parquet" and tail != b"PAR1":
            raise store.Rejected("parquet without trailing PAR1 magic (truncated)")
        return kind
    if kind == "json":
        _verify_json(p.read_bytes(), nbytes)
    else:
        store.verify(p.read_bytes(), kind, nbytes)
    if kind == "zip":
        try:
            with zipfile.ZipFile(p) as z:
                bad = z.testzip()
        except zipfile.BadZipFile as e:
            raise store.Rejected(f"zip unreadable (truncated?): {e}")
        if bad:
            raise store.Rejected(f"zip member {bad} is corrupt")
    return kind


def _snapshot_download(**kw):
    from huggingface_hub import snapshot_download
    return snapshot_download(**kw)


def hf_info(kind: str, repo_id: str, revision: str = "main") -> dict:
    api = "datasets" if kind == "hf-dataset" else "models"
    r = Polite().get(f"https://huggingface.co/api/{api}/{repo_id}/revision/{revision}?blobs=true")
    r.raise_for_status()
    return r.json()


def granted(kind: str) -> set[str]:
    """Gated HF repos whose terms Ruggero signed off: a registry/sources row with "ACCESS GRANTED" in `access`."""
    sources = Path(os.environ.get("OMR_SOURCES", PROJECT / "registry" / "sources"))
    out = set()
    for f in sources.glob("*.yaml"):
        row = yaml.safe_load(f.read_text())
        u = urlsplit(row.get("url") or "")
        if u.netloc == "huggingface.co" and "ACCESS GRANTED" in str(row.get("access")):
            parts = u.path.strip("/").split("/")
            if (parts[0] == "datasets") == (kind == "hf-dataset"):
                out.add("/".join(parts[1:3] if parts[0] == "datasets" else parts[:2]))
    return out


def fetch_hf(kind: str, repo_id: str, revision: str = "main", allow_patterns: list[str] | None = None) -> Path:
    if "huggingface.co" not in allowed_hosts():
        raise Refused("huggingface.co not on the allowlist")
    info = hf_info(kind, repo_id, revision)
    if info.get("gated") and repo_id not in granted(kind):
        raise Refused(f"{repo_id} is gated ({info['gated']}): accepting terms is Ruggero's call")
    sha = info["sha"]
    # the same matcher snapshot_download uses, so the files we verify are the files that arrive
    files = list(filter_repo_objects(info["siblings"], allow_patterns=allow_patterns, key=lambda s: s["rfilename"]))
    if not files:  # a typo'd pattern (case, trailing slash) must not come back as a successful empty fetch
        raise RuntimeError(f"{repo_id}@{sha[:12]}: allow_patterns {allow_patterns} matches no file of its {len(info['siblings'])}")
    unsized = [s["rfilename"] for s in files if s.get("size") is None]
    if unsized:  # no size means no reservation and no size check (issue #12): refuse before reserving anything
        raise RuntimeError(f"{repo_id}@{sha[:12]}: listing gives no size for {unsized[:5]}; cannot budget or verify")
    nbytes = sum(s["size"] for s in files)
    dest = store.ROOT / "raw" / "hf" / f"{repo_id.replace('/', '__')}@{sha[:12]}-{_patterns_key(allow_patterns)}"  # one folder per file set, so .fetch.json lists all of it
    led = store.Ledger(stage_name(repo_id, sha, allow_patterns), tool_version=sha[:12])
    rid = budget.reserve(f"repo_fetch {repo_id}", int(nbytes * 1.05) + 1)
    try:
        _snapshot_download(repo_id=repo_id, repo_type="dataset" if kind == "hf-dataset" else "model", revision=sha,
                           local_dir=dest, allow_patterns=allow_patterns)
        expected = {s["rfilename"]: s.get("size") for s in files}
        on_disk = {str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and ".cache" not in p.relative_to(dest).parts
                   and p.name != ".fetch.json"}
        unverified = sorted(set(filter_repo_objects(on_disk, allow_patterns=allow_patterns)) - set(expected))
        if unverified:
            raise RuntimeError(f"{repo_id}: downloaded but not in the listing, so not verified: {unverified[:5]}")
        for name, size in expected.items():
            p = dest / name
            if not p.exists():
                led.record(name, "failed", "missing after download", source=repo_id)
            else:
                try:
                    checked = verify_file(p, size)
                except store.Rejected as e:
                    led.record(name, "failed", str(e), source=repo_id)
                    continue
                led.record(name, "done", source=repo_id, sha256=_sha256(p), bytes=p.stat().st_size, verified=checked)
        counts = led.reconcile(set(expected))
    finally:
        budget.release(rid)
    (dest / ".fetch.json").write_text(json.dumps({"repo": repo_id, "kind": kind, "revision": sha,
                                                  "files": len(files), "bytes": nbytes, "ledger": counts}))
    return dest


if __name__ == "__main__":
    kind, repo = sys.argv[1], sys.argv[2]
    rev = sys.argv[3] if len(sys.argv) > 3 else "main"
    print(fetch_hf(kind, repo, rev))
