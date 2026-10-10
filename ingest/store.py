"""G1: content-addressed write-once store + per-item stage ledger.

A fetched file is written to a temp name, verified (magic bytes, decodes, size matches the
Content-Length, not an HTML error page), then renamed to its sha256. Anything that fails verification
goes to quarantine/ with the reason, never into the store.

The ledger is append-only jsonl, one file per (stage, worker) so concurrent writers on NFS never share
a file. The latest row per item wins. `reconcile` refuses to pass a stage unless
done + failed + skipped == the stage's input set.
"""
import hashlib
import io
import json
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("OMR_DATA", Path(__file__).resolve().parent.parent / "data"))

MAGIC = {
    b"\xff\xd8\xff": "jpeg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"II*\x00": "tiff",
    b"MM\x00*": "tiff",
    b"\x00\x00\x00\x0cjP  ": "jp2",
    b"%PDF-": "pdf",
    b"PK\x03\x04": "zip",  # mxl, zip archives
    b"GIF8": "gif",
}
IMAGE_KINDS = {"jpeg", "png", "tiff", "jp2", "gif"}
BINARY_KINDS = set(MAGIC.values())


class Rejected(Exception):
    pass


def sniff(data: bytes) -> str:
    for magic, kind in MAGIC.items():
        if data.startswith(magic):
            return kind
    head = data[:512].lstrip().lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html") or b"<body" in head:
        return "html"
    if head.startswith(b"<?xml") or head.startswith(b"<score-partwise") or head.startswith(b"<mei"):
        return "xml"
    if head.startswith(b"{") or head.startswith(b"["):
        return "json"
    return "unknown"


def verify(data: bytes, expected_kind: str | None, content_length: int | None) -> str:
    """Return the detected kind or raise Rejected with the reason."""
    if not data:
        raise Rejected("empty")
    if content_length is not None and len(data) != content_length:
        raise Rejected(f"size {len(data)} != content-length {content_length}")
    kind = sniff(data)
    if kind == "html" and expected_kind != "html":
        raise Rejected("html page where a file was expected")
    if expected_kind and kind != expected_kind:
        raise Rejected(f"expected {expected_kind}, got {kind}")
    if not expected_kind and kind not in BINARY_KINDS | {"xml", "json"}:
        raise Rejected(f"unexpected {kind} content with no expected kind")
    if kind == "xml":
        try:
            ET.fromstring(data)
        except ET.ParseError as e:
            raise Rejected(f"xml not well-formed: {e}")
    if kind == "json":
        try:
            json.loads(data)
        except ValueError as e:
            raise Rejected(f"json not well-formed: {e}")
    if kind in IMAGE_KINDS:
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()  # full decode: catches truncated files
        except Exception as e:  # PIL raises many types for corrupt data; all mean "does not decode"
            raise Rejected(f"does not decode: {type(e).__name__}: {e}")
    if kind == "pdf" and b"%%EOF" not in data[-2048:]:
        raise Rejected("pdf without %%EOF trailer (truncated)")
    return kind


def path_for(sha: str) -> Path:
    return ROOT / "store" / sha[:2] / sha[2:4] / sha


def put(data: bytes, record: dict, expected_kind: str | None = None,
        content_length: int | None = None) -> str:
    """Verify and store bytes; return sha256. Writes a sidecar record. Raises Rejected after quarantining."""
    sha = hashlib.sha256(data).hexdigest()
    try:
        kind = verify(data, expected_kind, content_length)
    except Rejected as e:
        _quarantine(data, sha, record, str(e))
        raise
    final = path_for(sha)
    final.parent.mkdir(parents=True, exist_ok=True)
    if not final.exists():  # write-once: same content already stored is not rewritten
        _atomic_write(final, data)
    sidecar = final.with_name(sha + ".json")
    if sidecar.exists():
        return sha
    # new file, or a crash between the data rename and the sidecar write: (re)write the sidecar
    meta = dict(record, sha256=sha, kind=kind, bytes=len(data), stored_at=_now())
    _atomic_write(sidecar, json.dumps(meta, sort_keys=True))
    return sha


def _quarantine(data: bytes, sha: str, record: dict, reason: str):
    q = ROOT / "quarantine" / sha[:2]
    q.mkdir(parents=True, exist_ok=True)
    _atomic_write(q / sha, data)
    _atomic_write(q / (sha + ".json"), json.dumps(dict(record, sha256=sha, reason=reason, at=_now())))


def _atomic_write(path: Path, content):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    if isinstance(content, str):
        tmp.write_text(content)
    else:
        tmp.write_bytes(content)
    os.replace(tmp, path)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---- stage ledger ---------------------------------------------------------------------------------

STATUSES = {"done", "failed", "skipped"}


class Ledger:
    def __init__(self, stage: str, worker: str = "w0", tool_version: str = "0"):
        self.dir = ROOT / "ledger" / stage
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"{worker}.jsonl"
        self.stage, self.tool_version = stage, tool_version
        self.unparseable_lines = 0  # set by latest(): lines skipped (torn writes)

    def record(self, item: str, status: str, error: str = "", **extra):
        assert status in STATUSES, status
        row = dict(item=item, stage=self.stage, status=status, error=error,
                   tool_version=self.tool_version, at=_now(), **extra)
        with open(self.path, "a+b") as f:  # a killed writer may have left a line without its newline
            f.seek(0, os.SEEK_END)
            if f.tell() and (f.seek(-1, os.SEEK_END), f.read(1))[1] != b"\n":
                f.write(b"\n")
        with open(self.path, "a") as f:
            f.write(json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def latest(self) -> dict[str, dict]:
        """Latest row per item. Torn lines (a killed writer, anywhere in the file) are skipped and
        counted in self.unparseable_lines; the affected item is simply redone."""
        rows, bad = {}, 0
        for p in sorted(self.dir.glob("*.jsonl")):
            for line in p.read_text(errors="replace").splitlines():
                try:
                    r = json.loads(line)
                    rows[r["item"]] = r
                except (ValueError, KeyError, TypeError):
                    bad += 1
        self.unparseable_lines = bad
        return rows

    def done(self) -> set[str]:
        return {i for i, r in self.latest().items() if r["status"] == "done"}

    def reconcile(self, inputs: set[str]) -> dict:
        """Raise unless every input has a terminal status. Returns counts + failures by key."""
        latest = self.latest()
        missing = inputs - latest.keys()
        extra = latest.keys() - inputs
        counts = {s: sum(1 for i in inputs if latest.get(i, {}).get("status") == s) for s in STATUSES}
        if missing or extra or sum(counts.values()) != len(inputs):
            raise RuntimeError(f"stage {self.stage} does not reconcile: {counts}, "
                               f"{len(missing)} inputs without a row, {len(extra)} rows not in inputs")
        return counts

    def failure_report(self, key: str = "source") -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.latest().values():
            if r["status"] == "failed":
                k = f"{r.get(key, '?')}: {r['error'][:60]}"
                out[k] = out.get(k, 0) + 1
        return out


def _extras(meta: dict) -> dict:
    """Item metadata (source, era, ...) stored on the row so failure_report can group by any key."""
    reserved = {"item", "stage", "status", "error", "tool_version", "at"}
    return {"source": "?", **{k: v for k, v in meta.items() if k not in reserved}}


def run_stage(ledger: Ledger, items: dict[str, dict], fn) -> dict:
    """Run fn(item_id, meta) over items not yet done. fn returns None (done) or raises Rejected
    (failed, kept with its reason). Any other exception propagates: a bug should stop the stage."""
    finished = {i for i, r in ledger.latest().items() if r["status"] in STATUSES}
    for item, meta in items.items():
        if item in finished:
            continue
        try:
            fn(item, meta)
        except Rejected as e:
            ledger.record(item, "failed", str(e), **_extras(meta))
            continue
        ledger.record(item, "done", **_extras(meta))
    return ledger.reconcile(set(items))
