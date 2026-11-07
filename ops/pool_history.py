"""Appends one point to data/pool_history.jsonl and answers the trainboard rows (trainboard/collector/specs/historical-omr.yaml).

usage: python3 ops/pool_history.py update          measure everything and append one point (run by the loop tick, ~10 s)
       python3 ops/pool_history.py show <key>      print one number from the newest point (the board calls this; fast, reads one line)
Exit 1 when the number does not exist yet (the board then shows nothing, never a made-up value).

Point = {at, size_at, pages, files, lmx_tokens, per_source{src:{pages,files,lmx_tokens}}, funnel{state:count}, states{id:state},
         training{dataset:lines}, converted_source_lines_in_training, upstream{...}}.
Sources of every number: SIZE.json (pages, files; written by ops/size_json.py), data/converted/<src>/lmx_mp/*.lmx (tokens = whitespace
separated words of the LMX transcription), data/sweep/funnel.tsv + funnel.tsv.acquire.tsv + funnel_stage.tsv (candidates), data/datasets/*/train.jsonl.
"""
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).absolute().parent.parent
DATA = ROOT / "data"
HIST = DATA / "pool_history.jsonl"
NOT_WESTERN = {"huggingface.co-99135630", "huggingface.co-5e3151a8"}   # jianpu corpus, gangqinpu: not staff notation, left out of the 5,300 estimate
HUMDRUM = "github.com-0f536695"   # state downloaded, but only its 37-file list repo is on disk (audit 11-07)
PAGES_PER_FILE = 0.62   # 36,321 pages / 58,310 files, SIZE.json 2026-11-06 (deduplicated, each measure once per score)
STATE_ORDER = ["found", "checked", "downloaded", "converted", "cleared", "in_training"]


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lmx_tokens(src: str) -> tuple[int, int]:
    """(files, whitespace-separated tokens) of data/converted/<src>/lmx_mp; lmx when lmx_mp does not exist."""
    d = DATA / "converted" / src / "lmx_mp"
    if not d.is_dir():
        d = DATA / "converted" / src / "lmx"
    n = t = 0
    if d.is_dir():
        for p in d.glob("*.lmx"):
            n += 1
            t += len(p.read_text(errors="replace").split())
    return n, t


def tsv(path: Path) -> list[dict]:
    return list(csv.DictReader(open(path, newline=""), delimiter="\t"))


def funnel() -> tuple[dict, dict, dict]:
    """(states{id: furthest state}, counts{state: n}, upstream facts). One state per candidate; the counts add up to the rows of funnel.tsv."""
    cands = {r["id"]: r for r in tsv(DATA / "sweep" / "funnel.tsv")}
    sib = {r["id"]: r for r in tsv(DATA / "sweep" / "funnel.tsv.acquire.tsv")}
    stage = {}
    for r in tsv(DATA / "sweep" / "funnel_stage.tsv"):
        stage[r["id"]] = r["stage"]          # the last row of an id is its state
    states = {}
    for i in cands:
        st, sb = stage.get(i), sib.get(i, {}).get("state", "")
        if st == "in_dataset":
            states[i] = "cleared"
        elif st == "converted":
            states[i] = "converted"
        elif st == "downloaded":
            states[i] = "downloaded"
        elif st == "duplicate":
            states[i] = "duplicate"
        elif (st or "").startswith("rejected") or sb.startswith("rejected:"):
            states[i] = "rejected"
        elif sb.startswith("deferred:"):
            states[i] = "deferred"
        elif sb in ("to_download", "to_verify", "needs_access", "retry", "scans_later", "disputed", "disputed_hand"):
            states[i] = "checked"
        else:
            states[i] = "found"
    counts = {}
    for s in states.values():
        counts[s] = counts.get(s, 0) + 1
    def items(i):   # the acquire step's estimate (est_items) when it has one, else the finding step's count
        for v in (sib.get(i, {}).get("est_items", ""), cands[i]["items"]):
            v = v.replace(",", "").strip()
            if v.isdigit():
                return int(v)
        return 0
    stuck = [i for i, s in states.items() if s == "downloaded" and i != HUMDRUM]
    up = {
        "downloaded_not_converted_sources": len(stuck),
        "downloaded_not_converted_est_items": sum(items(i) for i in stuck),
        "downloaded_not_converted_est_pages_staff": round(PAGES_PER_FILE * sum(items(i) for i in stuck if i not in NOT_WESTERN)),
        "humdrum_claimed_files": items(HUMDRUM),
        "humdrum_est_pages": round(PAGES_PER_FILE * items(HUMDRUM)),
        "deferred_scans_rows": sum(1 for r in sib.values() if r["state"].startswith("deferred:")),
        "deferred_scans_est_items": sum(int(r["est_items"]) for r in sib.values() if r["state"].startswith("deferred:") and r["est_items"].isdigit()),
    }
    return states, counts, up


def training_lines() -> dict:
    out = {}
    for p in sorted((DATA / "datasets").glob("*/train.jsonl")):
        with open(p, "rb") as f:
            out[p.parent.name] = sum(1 for _ in f)
    return out


def update() -> dict:
    size = json.load(open(ROOT / "SIZE.json"))
    cm = size["converted_measured"]
    per = {}
    for src, v in cm["per_source"].items():
        files, tok = lmx_tokens(src)
        per[src] = {"pages": v["pages_per_score"], "files": v["files"], "lmx_files": files, "lmx_tokens": tok}
    for v in per.values():   # pages whose file has an LMX transcription (pro rata by files: SymbTr 2,197 files, 431 with LMX; microtonal accidentals)
        v["pages_lmx"] = round(v["pages"] * v["lmx_files"] / v["files"]) if v["files"] else 0
    states, counts, up = funnel()
    pot = size["potential_found"]
    up["found_not_downloaded_est_pages"] = pot["pages"]
    up["found_not_downloaded_sources"] = pot["sources"]
    up["unlabelled_scan_pages"] = sum(1 for _ in open(DATA / "pools" / "scans.jsonl"))
    point = {
        "at": utc(), "size_at": size["at"],
        "pages": cm["pages_counting_each_measure_once_per_score"], "files": cm["files"], "sources": cm["sources"],
        "lmx_tokens": sum(v["lmx_tokens"] for v in per.values()), "per_source": per,
        "funnel": counts, "states": states, "training": training_lines(),
        "converted_source_pages_in_training": 0,   # no train.jsonl is built from data/converted (audit 11-07: no pool builder yet); replaced by a count when one exists
        "upstream": up,
    }
    with open(HIST, "a") as f:
        f.write(json.dumps(point) + "\n")
    # SIZE.json is the one counts file (Ruggero 2026-11-07, DATASET_COUNTS_RULE.md): the board reads these keys, nobody retypes a number
    size["pool"] = {k: point[k] for k in ("at", "lmx_tokens", "funnel", "upstream", "training", "converted_source_pages_in_training")}
    size["pool"]["pages_with_lmx_estimate"] = sum(v["pages_lmx"] for v in per.values())
    size["pool"]["files_with_lmx"] = sum(v["lmx_files"] for v in per.values())
    size["pool"]["candidates"] = sum(point["funnel"].values())
    tmp = ROOT / "SIZE.json.new"
    tmp.write_text(json.dumps(size, indent=1) + "\n")
    tmp.replace(ROOT / "SIZE.json")
    return point


def newest() -> dict:
    with open(HIST, "rb") as f:
        return json.loads(f.readlines()[-1])


def moved_24h(p: dict):
    """Candidates whose state differs from the newest point that is at least 24 h old; None when no such point exists yet."""
    cut = time.time() - 24 * 3600
    old = None
    for line in open(HIST):
        q = json.loads(line)
        if datetime.strptime(q["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() <= cut:
            old = q
    if old is None:
        return None
    return sum(1 for i, s in p["states"].items() if old["states"].get(i) != s)


def show(key: str) -> None:
    p = newest()
    size = json.load(open(ROOT / "SIZE.json"))
    cm, pool = size["converted_measured"], size["pool"]
    if key == "pages": v = cm["pages_counting_each_measure_once_per_score"]
    elif key == "files": v = cm["files"]
    elif key == "sources": v = cm["sources"]
    elif key == "lmx_tokens": v = pool["lmx_tokens"]
    elif key == "pages_lmx": v = pool["pages_with_lmx_estimate"]
    elif key == "in_training": v = pool["converted_source_pages_in_training"]
    elif key == "moved_24h": v = moved_24h(p)
    elif key == "decided_24h":
        cut = datetime.fromtimestamp(time.time() - 24 * 3600, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        v = sum(1 for r in tsv(DATA / "sweep" / "funnel.tsv.acquire.tsv") if r["decided_at"] >= cut)
    elif key.startswith("funnel_"): v = pool["funnel"].get(key[7:], 0)
    elif key.startswith("up_"): v = pool["upstream"][key[3:]]
    elif key == "age_h": v = round((time.time() - datetime.strptime(p["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()) / 3600, 1)
    else: sys.exit(f"unknown key {key}")
    if v is None:
        sys.exit(1)
    print(v)


if __name__ == "__main__":
    if sys.argv[1] == "update":
        p = update()
        print(utc(), "pages", p["pages"], "files", p["files"], "lmx_tokens", p["lmx_tokens"], "funnel", p["funnel"], "moved_24h", moved_24h(p))
    else:
        show(sys.argv[2])
