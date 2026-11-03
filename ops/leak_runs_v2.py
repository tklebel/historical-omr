"""Per trained run: how many of the lines it trained on are excluded by the v2 line check (ops/leak_check_lines_v2.py).
Reproduces each run's lines with the selection code of train/train_smt.py (tokens, row_tokens, select are read out of that file
with ast and executed here, excluded is replaced by excluded_v1 below: it cannot be imported on this venv, which has no torch), applies the same token-length filter and checks
the sha256 of the ids against data_ids_sha in train/runs/<run>/manifest.json. No training, no change to train_smt.py.
usage: python ops/leak_runs_v2.py   -> markdown table on stdout (runs with the same ids are one row)
"""
import ast
import json
import random
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "train" / "train_smt.py").read_text()
ns = {"json": json, "random": random, "sys": sys, "Path": Path, "DATASETS": ROOT / "data" / "datasets", "MAX_LEN": 1512}
for node in ast.parse(SRC).body:
    if isinstance(node, ast.FunctionDef) and node.name in ("tokens", "row_tokens", "excluded", "select"):
        exec(compile(ast.Module([node], []), "train_smt.py", "exec"), ns)
V2 = {}


def excluded_v1(src):
    """What train_smt.excluded returned on 2026-11-02, when the runs were selected: leak_check.json.v1 (the v1 line check) plus work_exclusion.json.
    data/datasets/<set>/leak_check.json now holds the v2 exclusions merged in (2026-11-03) and would select other lines."""
    d = ROOT / "data" / "datasets" / src
    out = set(json.loads((d / "leak_check.json.v1").read_text())["excluded"])
    work = d / "work_exclusion.json"
    return out | set(json.loads(work.read_text())["excluded_lines"]) if work.exists() else out


ns["excluded"] = excluded_v1


def v2(src):
    base = src.removesuffix("-lmx")
    if base not in V2:
        V2[base] = json.loads((ROOT / "data" / "datasets" / base / "leak_check_v2.json").read_text())["excluded"]
    return V2[base]


def main():
    groups = defaultdict(list)
    for m in sorted((ROOT / "train" / "runs").glob("*/manifest.json")):
        man = json.loads(m.read_text())
        if "data_ids_sha" in man:
            groups[(man["recipe"], man["lines"], man.get("target", "kern"), man["data_ids_sha"])].append(m.parent.name)
    print("| run(s) | recipe | target | lines selected | excluded by v2 | share | by rule | by eval set | ids sha reproduced |")
    print("|---|---|---|---|---|---|---|---|---|")
    tot_lines = tot_ex = 0
    for (recipe, n, target, sha), names in groups.items():
        needs = ("kern", "lmx") if target == "kern-lmx" else (target,)
        for variant in ("train.jsonl", "train.jsonl.before_fix"):   # olimpic-synthetic* were rebuilt after the early runs
            ns["open"] = lambda p, v=variant: open(str(p).replace("train.jsonl", v) if "olimpic-synthetic" in str(p) else p)
            try:
                selected = ns["select"](recipe, n)
            except FileNotFoundError:
                continue
            rows = [r for r in selected if all(len(ns["row_tokens"](r, t)) + 2 <= ns["MAX_LEN"] for t in needs)]
            ok = sha256("\n".join(r["id"] for r in rows).encode()).hexdigest() == sha
            if ok:
                break
        ok = f"{ok} ({variant})"
        hit = [(r["id"], v2(r["source"]).get(r["id"])) for r in rows]
        hit = [(i, v) for i, v in hit if v]
        rule = Counter("unparsable" if v == "unparsable" else v[2] for _, v in hit)
        eset = Counter("unparsable" if v == "unparsable" else v[1].split("/")[0] for _, v in hit)
        tot_lines += len(rows) * len(names); tot_ex += len(hit) * len(names)
        print(f"| {', '.join(names)} | {recipe} | {target} | {len(rows)} | {len(hit)} | {len(hit) / len(rows):.4f} | {dict(rule)} | {dict(eset)} | {ok} |")
    print(f"\nsum over {sum(len(v) for v in groups.values())} runs: {tot_lines} lines selected, {tot_ex} excluded")


if __name__ == "__main__":
    main()
