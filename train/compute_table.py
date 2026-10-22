"""Compute table for RESULTS.md, built from train/runs/*/manifest.json only.
usage: python train/compute_table.py <issue>   (prints markdown)"""
import json
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs"
COLS = ["recipe", "lines", "seed", "steps", "target_tokens", "images", "gpu_hours", "flops", "hardware"]


def build(runs_dir, issue):
    done, unfinished = [], []
    for p in sorted(Path(runs_dir).glob("*/manifest.json")):
        name = p.parent.name
        m = json.loads(p.read_text())
        if m["issue"] != issue or name.startswith(("INVALID", "diag")):
            continue
        row = {c: m[c] for c in COLS}
        (done if m["status"] == "done" else unfinished).append((name, row))
    out = ["| run | recipe | lines | seed | steps | train tokens | images | GPU-h | FLOPs | hardware |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in done:
        out.append(f"| {name} | {r['recipe']} | {r['lines']} | {r['seed']} | {r['steps']} | {r['target_tokens']:,} | {r['images']:,} | {r['gpu_hours']:.2f} | {r['flops']:.2e} | {r['hardware']} |")
    out.append(f"| total ({len(done)} runs) | | | | | {sum(r['target_tokens'] for _, r in done):,} | {sum(r['images'] for _, r in done):,} | {sum(r['gpu_hours'] for _, r in done):.2f} | {sum(r['flops'] for _, r in done):.2e} | |")
    if unfinished:
        out.append(f"\nnot finished: {', '.join(n for n, _ in unfinished)}")
    return "\n".join(out)


if __name__ == "__main__":
    print(build(RUNS, int(sys.argv[1])))
