"""Apply docs/MANUAL_LEAK_EXCLUSIONS.tsv to data/converted/<source>/leak_check.json after the rule run (idempotent): each listed file is added
to "excluded" with rule "manual" and the eval page, and counted in "n_manual_excluded". A listed file that is not in the source is an error.
usage: python ops/apply_manual_leak_exclusions.py"""
import csv, json, os
from pathlib import Path
root = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(root / "docs/MANUAL_LEAK_EXCLUSIONS.tsv"), delimiter="\t"))
for src in sorted({r["source"] for r in rows}):
    p = root / "data/converted" / src / "leak_check.json"
    d = json.loads(p.read_text())
    for r in (r for r in rows if r["source"] == src):
        assert (root / "data/converted" / src / "xml" / r["file"]).exists(), r
        d["excluded"][r["file"]] = [1.0, r["eval_page"], "manual"]
    d["n_manual_excluded"] = sum(1 for v in d["excluded"].values() if v[2] == "manual")
    p.with_suffix(".tmp").write_text(json.dumps(d)); os.replace(p.with_suffix(".tmp"), p)
    print(src, "excluded", len(d["excluded"]), "manual", d["n_manual_excluded"])
