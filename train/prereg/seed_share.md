# EXP: two random starts sharing one GPU (no result claimed, under 0.5 GPU-h)
Hypothesis: two training processes of the same arm (seeds 0 and 1) on one artemis L40S (GPU 3) run at least 1.5x more steps per GPU-hour than one process, and seed 0 reproduces the losses of the single run at steps 100-1000 within 1e-3 (bf16 noise allowed, reported).
Method: olimpic-synthetic:1, 8,000 lines, batch 16, lr 1e-4, 1,000 steps, --no-wandb, train/runs/bench-seedshare.solo (seed 0) then bench-seedshare.pair0 / pair1 (seeds 0, 1 at once). Metric: steps per second per process and in total; loss at steps 100..1000; CPU load shown.
Kill: if the pair gives under 1.2x total steps/s, keep one run per card.
