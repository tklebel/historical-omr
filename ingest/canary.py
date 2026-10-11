"""G3: canary before scale. A new source (or a new stage on a source) first runs on ~1k items; the bulk
run is allowed only if the canary's measured numbers clear the written gate.

Gate numbers come from the stage ledger (G1) and the stored files: decode rate, duplicate rate
(sha256 and, once G6 is wired in, perceptual-hash clusters), checker pass rate (when a checker applies),
survivors per GB, seconds per item. The verdict is appended to data/canary/verdicts.jsonl, which the
bulk runner reads; no PASS row for (source, stage) means no bulk run.

Every ingest adapter's bulk path must call `bulk_allowed(source, stage)` before it starts and refuse on
False. Nothing calls it yet (audit round 2): wiring it into the adapters happens later, until then the
guarantee is only as good as the adapter author's memory.
"""
import hashlib
import json
import os
import time
from pathlib import Path

DATA = Path(os.environ.get("OMR_DATA", Path(__file__).resolve().parent.parent / "data"))

GATE = {  # written down before any canary ran; change only with a dated line in STATE.md
    "min_items": 200,
    "min_decode_rate": 0.90,
    "max_duplicate_rate": 0.30,
    "min_checker_pass_rate": 0.50,   # only when a checker applies to the source
    "min_survivors_per_gb": 2000,    # pages kept per GB stored (~500 KB/page or smaller)
    "max_seconds_per_item": 10.0,    # was 5.0; raised 2026-10-11 (STATE): 1 req/s per host + robots per node host make 5 s unreachable for IA
}


def gate_hash(gate: dict | None = None) -> str:
    return hashlib.sha256(json.dumps(GATE if gate is None else gate, sort_keys=True).encode()).hexdigest()


def measure_from_ledger(stage_ledger, items_meta: dict[str, dict]) -> dict:
    """Canary numbers from a G1 Ledger plus stored sidecars. One canary item per key of items_meta.
    Status comes from the ledger (done = decoded, anything else, or no row = not decoded). `sha`,
    `seconds`, `checker_pass`, `phash_cluster` come from the ledger row's extras or items_meta (meta wins);
    bytes come from the stored sidecar of `sha` (items_meta may give `bytes` if there is no sidecar)."""
    latest = stage_ledger.latest()
    items = []
    for item, meta in items_meta.items():
        row = latest.get(item, {})
        d = {**row, **meta}
        sha = d.get("sha")
        if row.get("status") == "done" and not sha:
            raise ValueError(f"{item}: done row has no sha (stage did not record it); the canary cannot measure it")
        sidecar = DATA / "store" / sha[:2] / sha[2:4] / (sha + ".json") if sha else None
        nbytes = json.loads(sidecar.read_text())["bytes"] if sidecar and sidecar.exists() else d.get("bytes", 0)
        items.append({"decoded": row.get("status") == "done", "sha": sha, "phash_cluster": d.get("phash_cluster"),
                      "checker_pass": d.get("checker_pass"), "bytes": nbytes, "seconds": d.get("seconds", 0.0)})
    return measure(items)


def measure(items: list[dict]) -> dict:
    """items: one dict per canary item: {"decoded": bool, "sha": str|None, "phash_cluster": str|None,
    "checker_pass": bool|None, "bytes": int, "seconds": float}"""
    n = len(items)
    decoded = [i for i in items if i["decoded"]]
    keys = [i.get("phash_cluster") or i["sha"] for i in decoded]
    unique = len(set(keys))
    checked = [i for i in decoded if i.get("checker_pass") is not None]
    survivors = unique if not checked else len({k for i, k in zip(decoded, keys) if i.get("checker_pass") is not False})
    gb = sum(i["bytes"] for i in decoded) / 1e9
    return {
        "n": n,
        "decode_rate": len(decoded) / n if n else 0.0,
        "duplicate_rate": 1 - unique / len(decoded) if decoded else 1.0,
        "checker_pass_rate": (sum(i["checker_pass"] for i in checked) / len(checked)) if checked else None,
        "survivors_per_gb": survivors / gb if gb else 0.0,
        "seconds_per_item": sum(i["seconds"] for i in items) / n if n else float("inf"),
    }


def judge(source: str, stage: str, items: list[dict]) -> dict:
    """The gate is the module's GATE, never a caller argument."""
    return judge_measured(source, stage, measure(items))


def judge_measured(source: str, stage: str, m: dict) -> dict:
    gate = GATE
    fails = []
    if m["n"] < gate["min_items"]:
        fails.append(f"only {m['n']} items")
    if m["decode_rate"] < gate["min_decode_rate"]:
        fails.append(f"decode rate {m['decode_rate']:.2f}")
    if m["duplicate_rate"] > gate["max_duplicate_rate"]:
        fails.append(f"duplicate rate {m['duplicate_rate']:.2f}")
    if m["checker_pass_rate"] is not None and m["checker_pass_rate"] < gate["min_checker_pass_rate"]:
        fails.append(f"checker pass rate {m['checker_pass_rate']:.2f}")
    if m["survivors_per_gb"] < gate["min_survivors_per_gb"]:
        fails.append(f"survivors/GB {m['survivors_per_gb']:.0f}")
    if m["seconds_per_item"] > gate["max_seconds_per_item"]:
        fails.append(f"{m['seconds_per_item']:.1f} s/item")
    verdict = {"source": source, "stage": stage, "verdict": "FAIL" if fails else "PASS", "fails": fails,
               "measured": m, "gate": gate, "gate_hash": gate_hash(gate), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    p = DATA / "canary" / "verdicts.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(verdict) + "\n")
    return verdict


def bulk_allowed(source: str, stage: str) -> bool:
    """The latest verdict for (source, stage) must be a PASS given under the current GATE."""
    p = DATA / "canary" / "verdicts.jsonl"
    rows = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
    rows = [r for r in rows if r["source"] == source and r["stage"] == stage]
    return bool(rows) and rows[-1]["verdict"] == "PASS" and rows[-1].get("gate_hash") == gate_hash()
