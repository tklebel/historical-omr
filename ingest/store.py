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
import re
import threading
import time
import uuid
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
    b"PAR1": "parquet",
}
IMAGE_KINDS = {"jpeg", "png", "tiff", "jp2", "gif"}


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
    if not expected_kind and kind == "unknown":
        raise Rejected("unrecognised content (not a known binary, xml or json) with no expected kind")
    if kind == "xml":
        try:
            root = ET.fromstring(data)
        except ET.ParseError as e:
            raise Rejected(f"xml not well-formed: {e}")
        for el in root.iter():  # OAI-PMH reports failures as <error code="..."> inside a 200 response
            if el.tag.rsplit("}", 1)[-1] == "Error" and el.find("Code") is not None:  # S3/CloudFront
                raise Rejected(f"xml error response (<Error><Code>{el.findtext('Code')}</Code>)")
            if el.tag.rsplit("}", 1)[-1].lower() == "error" and ("code" in el.attrib or (el.text or "").strip() or len(el)):
                raise Rejected(f"xml error response (code {el.attrib.get('code', 'none')}): {(el.text or '')[:60]}")
    if kind == "json":
        try:
            doc = json.loads(data)
        except ValueError as e:
            raise Rejected(f"json not well-formed: {e}")
        if _is_error_envelope(doc):
            raise Rejected(f"json error response: {data[:80]!r}")
    if kind in IMAGE_KINDS:
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()  # full decode: catches truncated files
        except Exception as e:  # PIL raises many types for corrupt data; all mean "does not decode"
            raise Rejected(f"does not decode: {type(e).__name__}: {e}")
    if kind == "pdf" and b"%%EOF" not in data[-2048:]:
        raise Rejected("pdf without %%EOF trailer (truncated)")
    if kind == "parquet" and not data.endswith(b"PAR1"):
        raise Rejected("parquet without trailing PAR1 magic (truncated)")
    return kind


MESSAGE_KEYS = {"message", "msg", "detail", "documentation_url", "errormessage", "reason", "__type", "error_description"}
# keys that only an error answer carries: with a message they settle it, whatever the message says
STRONG_KEYS = {"documentation_url", "errormessage", "__type", "detail", "error_description", "retry_after", "retryafter",
               "requestid", "request_id", "traceid", "trace_id"}
STATUS_KEYS = {"code", "status", "statuscode", "status_code", "httpstatus", "http_status"}
ERROR_WORDS = {"error", "fail", "failed", "failure"}
ERROR_TEXT = re.compile(r"\b(error|fail(ed|ure)?|not found|denied|(un|not )authori[sz]ed|forbidden|invalid|expired|exceeded|"
                        r"rate.?limit|too many|unavailable|time[sd]? ?out|bad (request|gateway)|quota|throttl\w*|not allowed|"
                        r"no such|internal server|slow down|try again)\b", re.I)


def _error_status(v) -> bool:
    """A status/code that says failure: a number >= 400 (also as text) or the word error/fail."""
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
        return int(v) >= 400
    return isinstance(v, str) and v.lower() in ERROR_WORDS


def _is_error_envelope(doc) -> bool:
    """The body says it is an error if: an "error"/"errors"/Apigee "fault" field is FILLED, or `{}` (Internet Archive's
    answer for a missing item), or it carries NO data of its own (every other key is empty, a message, a status, an "ok"
    flag or a request id) and one of: "success"/"ok" is false, a status/code (also meta.status) is >= 400 or "error",
    a key only error answers have (documentation_url, retry_after, requestId, ...), or a message that reads like a failure.
    Anything with a real data field ({"id": 1, "ok": false, "title": ...}, {"message": "Allegro con brio"}) is data.
    A list is an error if every element is an error object. An empty "errors": [] or "error": null is a valid answer."""
    if isinstance(doc, list):
        return bool(doc) and all(isinstance(d, dict) and bool(d.get("error")) for d in doc)
    if not isinstance(doc, dict):
        return False
    if not doc:
        return True
    keys = {k.lower(): v for k, v in doc.items()}
    if keys.get("error") or keys.get("errors") or keys.get("fault"):
        return True
    meta = keys.get("meta") if isinstance(keys.get("meta"), dict) else {}
    statuses = [v for k, v in keys.items() if k in STATUS_KEYS] + [v for k, v in meta.items() if k.lower() in STATUS_KEYS]
    failing = any(_error_status(v) for v in statuses)
    flagged = keys.get("success") is False or keys.get("ok") is False
    quiet = MESSAGE_KEYS | STRONG_KEYS | STATUS_KEYS | {"ok", "success", "meta"} | ({"title", "type", "instance", "path", "timestamp"} if failing else set())
    if any(k not in quiet and v not in (None, "", [], {}) for k, v in keys.items()):
        return False
    if flagged or failing or STRONG_KEYS & keys.keys():
        return True
    return any(isinstance(v, str) and ERROR_TEXT.search(v) for k, v in keys.items() if k in MESSAGE_KEYS)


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
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:6]}.tmp")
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
        row["ts_ns"] = time.time_ns()  # orders same-second rows across workers
        with open(self.path, "a") as f:
            f.write(json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def latest(self) -> dict[str, dict]:
        """Latest row per item. Torn lines (a killed writer, anywhere in the file) are skipped and
        counted in self.unparseable_lines; the affected item is simply redone."""
        parsed, bad = [], 0
        for p in sorted(self.dir.glob("*.jsonl")):
            for line in p.read_text(errors="replace").splitlines():
                try:
                    r = json.loads(line)
                    parsed.append(((r["at"], r.get("ts_ns", 0)), r["item"], r))
                except (ValueError, KeyError, TypeError):
                    bad += 1
        self.unparseable_lines = bad
        rows = {}
        for _, item, r in sorted(parsed, key=lambda t: t[0]):  # stable: same time keeps file/line order
            rows[item] = r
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
    reserved = {"item", "stage", "status", "error", "tool_version", "at", "ts_ns"}
    return {"source": "?", **{k: v for k, v in meta.items() if k not in reserved}}


def run_stage(ledger: Ledger, items: dict[str, dict], fn) -> dict:
    """Run fn(item_id, meta) over items not yet done. fn returns None, the sha256 string from `put`, or a dict
    of extra row fields (done), or raises Rejected (failed, kept with its reason). Every row gets `seconds`;
    a returned sha also gets `sha` and `bytes` (what the canary measures). Any other exception propagates."""
    finished = {i for i, r in ledger.latest().items() if r["status"] in STATUSES}
    for item, meta in items.items():
        if item in finished:
            continue
        t0 = time.perf_counter()
        try:
            out = fn(item, meta)
        except Rejected as e:
            ledger.record(item, "failed", str(e), **_extras(meta), seconds=time.perf_counter() - t0)
            continue
        extra = out if isinstance(out, dict) else {}
        if isinstance(out, str):
            extra = {"sha": out, "bytes": path_for(out).stat().st_size}
        ledger.record(item, "done", **{**_extras(meta), **extra, "seconds": time.perf_counter() - t0})
    return ledger.reconcile(set(items))
