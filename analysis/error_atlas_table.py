"""Per-line table of the error atlas: one row per (set, line, model) with OMR-NED and the count of every mistake kind.

usage: python analysis/error_atlas_table.py OUT.tsv SET=BUILD_DIR:SITE_DIR [SET=BUILD_DIR:SITE_DIR ...] [--models m1,m2,...]
  BUILD_DIR  holds records.jsonl from analysis/error_atlas.py
  SITE_DIR   holds data/summary.js from analysis/error_atlas_site.py (for the per-line OMR-NED of the result files)
Counts are in the unit of the kind (true notes, rests, added notes, bars, lines, staves, marks), as in the tool.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.error_atlas import KINDS  # noqa: E402


def main():
    out, args = Path(sys.argv[1]), sys.argv[2:]
    keep = None
    if "--models" in args:
        i = args.index("--models"); keep = set(args[i + 1].split(",")); args = args[:i] + args[i + 2:]
    kinds = list(KINDS)
    cols = ["set", "page_id", "song", "model", "omr_ned", "true_notes", "true_notes_wrong", "no_output"] + kinds
    with open(out, "w") as f:
        f.write("\t".join(cols) + "\n")
        for spec in args:
            name, rest = spec.split("=", 1)
            build, site = map(Path, rest.split(":", 1))
            S = json.loads((site / "data/summary.js").read_text()[len("ATLAS_SUMMARY("):-3])
            ned = {l["id"]: l["ned"] for l in S["lines"]}
            for line in open(build / "records.jsonl"):
                r = json.loads(line)
                m = r["model"]
                if (keep and m not in keep) or m not in S["models"]:
                    continue
                c = Counter()
                for e in r["errors"]:
                    c[e["k"]] += e.get("n") or (len(e["g"]) if e["g"] else max(len(e["p"]), 1))
                row = [name, r["page_id"], r.get("song") or "", m, ned[r["page_id"]].get(m), r.get("n_gt_notes", 0),
                       r["stats"].get("gt_notes_wrong", r.get("n_gt_notes", 0) if r.get("failed") else 0), int(bool(r.get("failed")))] + [c.get(k, 0) for k in kinds]
                f.write("\t".join("" if v is None else str(v) for v in row) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
