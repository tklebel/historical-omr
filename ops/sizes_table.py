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
    if f == "kern": eight = scores("kern.v226.olimpic8k.s*")
    elif f == "kernlmx": eight = {**scores("size.8k.kernlmx.s*"), **{k: v for k, v in scores("format2.olimpic8k.kernlmx.s*").items() if k >= 3}}   # Linz seeds 0-2 + H100 seeds 3-4
    elif f == "both": eight = scores("size.8k.both.s*")
    else: eight = scores("format2.olimpic8k.lmx.s*")
    rows.append(f"| {LABEL[f]} | {cell(scores(f'size.2k.{f}.s*'))} | {cell(scores(f'size.4k.{f}.s*'))} | {cell(eight)} |")
old = scores("format2.olimpic8k.kern.s*")
text = ("# Stage 2: OMR-NED by format and training size (SMT from scratch, 40,000 steps x 16, OLiMPiC scanned tuning-dev, 1,396 lines; lower is better; not audited)\n\n" + "\n".join(rows) +
        f"\n\n8,000-line column, all Linz or other H100 (D-2026-11-08-a): kern = 226-token rerun (the 219-token hel row was {cell(old)}); LMX = format2 H100 seeds 0-4; kern then LMX = Linz seeds 0-2 (407 tokens) plus H100 seeds 3-4 (400 tokens); kern+sep+LMX = Linz seeds 0-2 (407 tokens). The earlier hel rows were kern then LMX {cell(scores('format2.olimpic8k.kernlmx.s*') and {k: v for k, v in scores('format2.olimpic8k.kernlmx.s*').items() if k < 3})} and kern+sep+LMX {cell(scores('format2.olimpic8k.both.s*'))}: the Linz means are 0.018 and 0.022 higher than hel in the same direction; inside the larger sd, but an effect of about 0.02 cannot be ruled out at n=3. Kern-then-LMX seeds 3-4 used the 400-token vocabulary. 2,000 and 4,000: all Linz H100, vocabularies 226 (kern) and 407 (the two mixed formats). Lower is better; not audited.\n")
(R / "results/stage2_sizes_table.md").write_text(text); print(text)
