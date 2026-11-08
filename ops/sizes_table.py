"""Builds results/stage2_sizes_table.md from the score files: OMR-NED on OLiMPiC scanned tuning-dev, mean and sd over seeds, per format and size.
8,000-line rows: format2.* (kern: kern.v226 rerun, 226 tokens, the reference; the 219-token format2 kern row as a second line). 2,000/4,000: size.* runs. Lower is better; not audited."""
import json, statistics as st
from pathlib import Path
R = Path(__file__).resolve().parent.parent
FORMATS = ["kern", "lmx", "kernlmx", "both"]
LABEL = {"kern": "kern", "lmx": "LMX", "kernlmx": "kern then LMX", "both": "kern+sep+LMX"}
def scores(pattern):
    out = {}
    for base in (R / "data/runs", R / "train/runs"):
        for f in sorted(base.glob(pattern + "/score.olimpic-scanned.tuning.json")):
            j = json.load(open(f)); out[j["seed"]] = j["omr_ned"]
    return out
def cell(d):
    if not d: return "-"
    v = list(d.values())
    return f"{st.mean(v):.4f} (n={len(v)}, sd {st.stdev(v):.4f})" if len(v) > 1 else f"{v[0]:.4f} (n=1)"
rows = ["| format | 2,000 lines | 4,000 lines | 8,000 lines |", "|---|---|---|---|"]
for f in FORMATS:
    eight = scores("kern.v226.olimpic8k.s*") if f == "kern" else scores(f"format2.olimpic8k.{f}.s*")
    rows.append(f"| {LABEL[f]} | {cell(scores(f'size.2k.{f}.s*'))} | {cell(scores(f'size.4k.{f}.s*'))} | {cell(eight)} |")
old = scores("format2.olimpic8k.kern.s*")
text = ("# Stage 2: OMR-NED by format and training size (SMT from scratch, 40,000 steps x 16, OLiMPiC scanned tuning-dev, 1,396 lines; lower is better; not audited)\n\n" + "\n".join(rows) +
        f"\n\n8,000-line kern is the 226-token rerun (the reference); the 219-token row was {cell(old)}. 2,000 and 4,000: all Linz H100, vocabularies 226 (kern) and 407 (kern then LMX, kern+sep+LMX). 8,000 lines, by row: LMX all H100 (184 tokens); kern+sep+LMX all hel Blackwell, 400-token vocabulary; kern then LMX seeds 0-2 hel Blackwell and seeds 3-4 H100, 400-token vocabulary; Linz H100 reruns of the two hel rows with 407 tokens are queued (D-2026-11-08-a), until they land the 8,000 order is provisional.\n")
(R / "results/stage2_sizes_table.md").write_text(text); print(text)
