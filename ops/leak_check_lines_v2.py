"""G6 leak check v2 for line-level training sets (data/datasets/<set>/train.jsonl, ekern lines), same rules as
ops/leak_check_sources.py (firewall/leak_v2.py, rule set v2b or LEAK_RULES=v2a: containment of the eval page in the line with K and T, run rule for short eval pages),

plus the two reverse-direction rules of firewall/leak_v2.verdict_all (file_in_page, file_run: a system that is a piece of a longer eval
page; R_rev 16 in v2a, 17 in v2b). No work keys: a line carries no composer or title (train/olimpic_work_exclusion.py and work_exclusion.json cover that, separately).
Output: data/datasets/<set>/leak_check_v2.json (the v2a file is kept once as leak_check_v2.json.v2a) {n_lines, excluded: {id: [score, eval page, rule] | "unparsable"}, ...}. train/leak_check_lines.py
and its leak_check.json are untouched.
usage: python ops/leak_check_lines_v2.py <set> [workers] [--merge]   (--merge adds the exclusions to leak_check.json and records the run; the chain uses it)
"""
import json
import os
import shutil
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall import leak_v2  # noqa: E402
from firewall.leak_record import write_json  # noqa: E402

V = leak_v2


def parse(ekern: str):
    import music21
    return music21.converter.parse(ekern.replace("·", "").replace("**ekern_1.0", "**kern"), format="humdrum")


def line_verdict(score):
    v = V.verdict_all(score)
    return None if v is None else [v[1], v[2], v[0]]    # [score, eval page, rule]


def check(row):
    try:
        return row["id"], line_verdict(parse(row["ekern"])), None
    except Exception as e:  # noqa: BLE001  music21's humdrum parser raises many types; the line is excluded and counted
        return row["id"], None, type(e).__name__


def keep_v2a(path: Path):
    """The file the v2a rules wrote is kept once as <name>.v2a before a v2b run replaces it."""
    keep = path.with_name(path.name + ".v2a")
    if path.exists() and not keep.exists() and "min_pc" not in json.loads(path.read_text()).get("rules", {}):
        shutil.copy2(path, keep)


def run(source: str, workers: int = 12, root: Path = ROOT / "data" / "datasets") -> dict:
    rows = [json.loads(l) for l in open(root / source / "train.jsonl")]
    V.load()
    with Pool(workers) as p:
        res = p.map(check, rows, chunksize=64)
    excluded = {i: ("unparsable" if err else v) for i, v, err in res if err or v}
    by_rule = defaultdict(int)
    for v in excluded.values():
        by_rule["unparsable" if v == "unparsable" else v[2]] += 1
    out = {"version": 2, "rule_version": V.VERSION, "n_lines": len(rows), "n_excluded": len(excluded), "by_rule": dict(by_rule), "rules": V.RULES,
           "eval_answer_files": len(V.EVAL), "excluded": excluded}
    path = root / source / "leak_check_v2.json"
    keep_v2a(path)
    tmp = path.with_name(".leak_check_v2.json.tmp")
    tmp.write_text(json.dumps(out, indent=0))
    os.replace(tmp, path)
    return out


def merge(source: str, o: dict, root: Path = ROOT / "data" / "datasets") -> int:
    """Add the v2 exclusions to leak_check.json "excluded" (what train_smt.excluded() reads) and record the v2 run in its "versions"."""
    leak = root / source / "leak_check.json"
    d = json.loads(leak.read_text())
    added = {k: v for k, v in o["excluded"].items() if k not in d["excluded"]}
    d["excluded"].update(added)
    d["n_excluded"] = len(d["excluded"])
    d["v2_added"] = len(added)
    d["versions"] = {**d.get("versions", {}), "v2": {"rule_version": o["rule_version"], "eval_answers": o["eval_answer_files"], "n_added": len(added),
                     "n_excluded_by_v2": o["n_excluded"], "collabscore_pages": sum(k.startswith("collabscore") for k in json.loads(V.CACHE.read_text())["pages"])}}
    write_json(leak, d)
    return len(added)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = run(a[0], int(a[1]) if len(a) > 1 else 12)
    if "--merge" in sys.argv:
        print(f"{a[0]} v2 merged into leak_check.json: {merge(a[0], o)} lines added")
    print(f"{a[0]} n_lines={o['n_lines']} n_excluded={o['n_excluded']} by_rule={o['by_rule']}")
