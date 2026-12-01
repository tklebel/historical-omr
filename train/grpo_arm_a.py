"""Arm A of issue #138 at the same GPU time as the GRPO arms (#145 review): the start model's own supervised training continued.

train_smt.py has no GPU-hour limit, so A is set by steps: read the GPU-hours of the finished GRPO runs (B, C; their manifest field
gpu_hours) and the start run's own supervised step rate (manifest step / gpu_hours, same model and hardware), then
    A steps = start step + round(max GRPO hours x start step rate).
For a round C start this prints the train_smt.py resume command (copy the start run folder first, as docs/HACKATHON.md says).
For a hero start (a run kept with --keep-every, still training) A is free: the hero's own kept checkpoint nearest that step
(step_<N>.pt) is arm A, and nothing has to run.
With --out the plan is also written to <out>/arm_a_plan.json, the record of how A was set (paste it into the issue too).

usage: python train/grpo_arm_a.py --start data/models/linz_runs/beat3.agerender.s1 --grpo RUNS/hack.138.grpo.B.s1 RUNS/hack.138.grpo.C.s1 [--out RUNS/hack.138.sft.A.s1]
       python train/grpo_arm_a.py --start HERO --start-ckpt step_256000.pt --grpo RUNS/hack.138.grpo.C.hero.s0 --hero [--keep-every 32000]
"""
import argparse
import json
from pathlib import Path


def plan(start_man: dict, start_step: int, grpo_hours: list[float], keep_every: int = 0) -> dict:
    """Arm A steps from the start run's supervised rate (manifest step / gpu_hours over its whole lineage) and the GRPO hours."""
    if not start_man.get("gpu_hours") or not start_man.get("step"):
        raise SystemExit("the start manifest has no step / gpu_hours: the supervised step rate is unknown")
    rate = start_man["step"] / start_man["gpu_hours"]   # steps per GPU-hour of this model on its hardware
    hours = max(grpo_hours)
    steps = start_step + round(hours * rate)
    out = {"start_step": start_step, "grpo_gpu_hours": grpo_hours, "matched_gpu_hours": hours, "sft_steps_per_gpu_hour": rate,
           "arm_a_steps": steps, "method": "A steps = start step + round(max GRPO gpu_hours x start run step/gpu_hours)"}
    if keep_every:   # kept checkpoints sit at multiples of keep_every counted from step 0; the nearest one after the start
        kept = max(start_step + keep_every, round(steps / keep_every) * keep_every)
        out |= {"kept_checkpoint": f"step_{kept}.pt", "kept_checkpoint_gpu_hours_after_start": (kept - start_step) / rate}
    return out


def resume_command(man: dict, steps: int, out: str) -> str:
    """The train_smt.py command that resumes the copied start run to `steps` with the start run's own settings."""
    args = [f"--recipe {man['recipe']}", f"--lines {man['lines']}", f"--seed {man['seed']}", f"--target {man['target']}",
            f"--age {man.get('age', 'none')}", f"--age-share {man.get('age_share') or 1.0}", "--issue 138", f"--steps {steps}", f"--out {out}"]
    if man.get("encoder") and man["encoder"] != "convnext":
        args += [f"--encoder {man['encoder']}", f"--encoder-lr {man.get('encoder_lr')}"]
    if man.get("d_model", 256) != 256 or man.get("dim_ff", 256) != 256:
        args += [f"--d-model {man.get('d_model', 256)}", f"--dim-ff {man.get('dim_ff', 256)}"]
    return "python train/train_smt.py " + " ".join(args)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=Path, required=True, help="the start run folder (manifest.json)")
    ap.add_argument("--start-ckpt", default=None, help="the weights file GRPO started from (default: the manifest step)")
    ap.add_argument("--grpo", type=Path, nargs="+", required=True, help="finished GRPO run folders (B, C) of the same start")
    ap.add_argument("--hero", action="store_true", help="the start run keeps training with --keep-every: name its kept checkpoint")
    ap.add_argument("--keep-every", type=int, default=32000)
    ap.add_argument("--out", default=None, help="arm A run folder (round C starts): the command resumes there; the plan is written there")
    a = ap.parse_args()
    man = json.loads((a.start / "manifest.json").read_text())
    grpo = [json.loads((g / "manifest.json").read_text()) for g in a.grpo]
    for g, m in zip(a.grpo, grpo):
        if m.get("kind") != "grpo" or not str(m.get("status", "")).startswith(("done", "stopped")):
            raise SystemExit(f"{g}: not a finished GRPO run (kind {m.get('kind')}, status {m.get('status')})")
    starts = {m.get("init_step") for m in grpo}
    if len(starts) != 1:
        raise SystemExit(f"the GRPO runs started from different steps {starts}")
    start_step = starts.pop()   # recorded by grpo_smt.py from the weights it loaded
    if start_step is None:
        start_step = int(Path(a.start_ckpt).stem.split("_")[-1]) if a.start_ckpt else man["step"]
    p = plan(man, start_step, [m["gpu_hours"] for m in grpo], a.keep_every if a.hero else 0)
    p |= {"start": str(a.start), "grpo_runs": [str(g) for g in a.grpo]}
    if a.hero:
        p["arm_a"] = f"{a.start}/{p['kept_checkpoint']} (the hero run's own supervised training; nothing to run)"
    else:
        p["arm_a"] = resume_command(man, p["arm_a_steps"], a.out or "<copy of the start run folder>")
    print(json.dumps(p, indent=1))
    if a.out and not a.hero:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "arm_a_plan.json").write_text(json.dumps(p, indent=1))
        print(f"wrote {a.out}/arm_a_plan.json")


if __name__ == "__main__":
    main()
