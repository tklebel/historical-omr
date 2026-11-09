"""G6 leak check of the second dev set (data/datasets/openscore-dev2, eval/ingest_openscore_dev2.py) against the TRAINING lines.

Same rules and code as ops/leak_check_lines_v2.py (firewall/leak_v2.verdict_all: containment of the eval answer in the line, run rule for
short answers, reverse rules), but the "eval answers" are the dev lines' MusicXML (a private cache, the shared data/firewall/eval_grams_v2.json
is not touched) and the lines checked are every row of the training sets listed in SETS (the -norm variant where one exists; the
un-normalised twins hold the same lines). Positive control first: one training line the shared check already excludes for an eval page
is checked against a private cache that holds that eval page's fingerprint as a fake dev line; if it is not flagged the run stops.

Output: data/datasets/openscore-dev2/leak_check_vs_train.json {rule_version, dev_lines, sets: {set: {n_lines, n_hits, n_unparsable, by_rule,
hits: {line id: [score, dev line, rule]}}}, control}. A dev line with any hit is listed under "dev_lines_hit" (candidates to drop from the manifest).
usage: python ops/leak_check_dev2.py [workers]
"""
import hashlib
import json
import os
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ops"))
from firewall import eval_grams_v2, leak_v2 as V  # noqa: E402
from leak_check_lines_v2 import check as check_line  # noqa: E402

D = ROOT / "data" / "datasets"
DEV = D / "openscore-dev2"
SETS = sorted(p.parent.name for p in D.glob("*/train.jsonl")
              if p.stat().st_size and not (D / (p.parent.name + "-norm") / "train.jsonl").exists()
              and p.parent.name not in ("smoke-grandstaff",))


def private_cache(rows, extra=None):
    cache = {"files": {}, "pages": {}}
    todo = {}
    for r in rows:
        sha = hashlib.sha256(Path(r["gt"]).read_bytes()).hexdigest()
        cache["pages"][r["page_id"]] = sha
        todo[sha] = r["gt"]
    with Pool(8) as p:
        for sha, v in p.imap_unordered(eval_grams_v2._one, list(todo.items()), chunksize=8):
            cache["files"][sha] = v
    for k, v in (extra or {}).items():
        cache["pages"][k] = k
        cache["files"][k] = v
    return cache


def run_set(name, workers):
    rows = [json.loads(l) for l in open(D / name / "train.jsonl")]
    with Pool(workers) as p:
        res = p.map(check_line, rows, chunksize=64)
    hits = {i: v for i, v, err in res if v}
    bad = sum(1 for _, _, err in res if err)
    by_rule = defaultdict(int)
    for v in hits.values():
        by_rule[v[2]] += 1
    return {"n_lines": len(rows), "n_hits": len(hits), "n_unparsable": bad, "by_rule": dict(by_rule), "hits": hits}


def control():
    """A line the shared check excludes for an eval page must be caught by a private cache that has only that page's fingerprint."""
    shared = json.loads(eval_grams_v2.CACHE.read_text())
    for name in ("pdmx-piano-norm", "src-github.com-0f536695"):
        ex = json.loads((D / name / "leak_check_v2.json").read_text())["excluded"]
        pick = next(((i, v) for i, v in ex.items() if v != "unparsable" and v[2] in ("contain", "containment", "run") and v[0] >= 0.9), None) \
            or next(((i, v) for i, v in ex.items() if v != "unparsable"), None)
        if pick:
            break
    line_id, (score, page, rule) = pick[0], pick[1]
    sha = shared["pages"][page]
    cache = {"files": {"control": shared["files"][sha]}, "pages": {"control-page": "control"}}
    path = DEV / "leak_cache_control.json"
    path.write_text(json.dumps(cache))
    V.load(path)
    row = next(json.loads(l) for l in open(D / name / "train.jsonl") if json.loads(l)["id"] == line_id)
    verdict = check_line(row)[1]
    path.unlink()
    assert verdict and verdict[1] == "control-page", f"control line {line_id} not caught by the private-cache check: {verdict}"
    return {"line": line_id, "source": name, "shared_verdict": [score, page, rule], "private_verdict": verdict}


def main(workers=8):
    rows = [json.loads(l) for l in (DEV / "manifest.jsonl").read_text().splitlines()]
    ctl = control()
    print("control caught:", ctl)
    cache_path = DEV / "leak_cache.json"
    cache = private_cache(rows)
    cache_path.write_text(json.dumps(cache))
    n = V.load(cache_path)
    out = {"rule_version": V.VERSION, "dev_lines": len(rows), "dev_fingerprints": n, "control": ctl, "sets": {}}
    for name in SETS:
        out["sets"][name] = run_set(name, workers)
        s = out["sets"][name]
        print(name, s["n_lines"], "hits", s["n_hits"], s["by_rule"], "unparsable", s["n_unparsable"], flush=True)
    hit = defaultdict(list)
    for name, s in out["sets"].items():
        for i, v in s["hits"].items():
            hit[v[1]].append([name, i, v[0], v[2]])
    out["dev_lines_hit"] = dict(hit)
    tmp = DEV / ".leak_check_vs_train.json.tmp"
    tmp.write_text(json.dumps(out, indent=0))
    os.replace(tmp, DEV / "leak_check_vs_train.json")
    cache_path.unlink()
    print("dev lines with at least one training hit:", len(hit), "of", len(rows))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
