# What our training runs cost (measured), 2026-11-30

Our runs, not audited. Every run below used **one H100 card** on MUSICA (Linz), through the free idle queue. Wall time is the Slurm "Elapsed" of the whole job (training plus the decode of the 1,396 test lines, which is small); `gpu_hours` is the field in each run's `manifest.json`. Time-limit stops and re-runs are not included. Queue time is separate.

One step = 16 training pictures. One pass over 8,000 lines = 500 steps; over 16,000 lines = 1,000 steps.

| kind of run (our SMT, 10.9 M parameters) | steps | cards | H100-hours per run | per 1,000 steps | notes |
|---|---|---|---|---|---|
| short test run, no damage | 40,000 | 1 | 0.95 to 1.2 | about 0.025 | format and data-size runs on H100 (manifest values) |
| control, no damage | 256,000 | 1 | 6.06 to 6.21 (3 starts) | 0.024 | `smt.matched.lmx.s0..s2` |
| scan damage | 256,000 | 1 | 7.80 and 7.83 (starts 1 and 2; Slurm 7 h 53 min and 7 h 51 min) | 0.030 | `beat1.agepaper.s1,s2`; start 0 took 16.9 H100-hours and is not used here |
| scan damage plus 8,000 drawn lines (round B) | 256,000 | 1 | 8.42 (Slurm 8 h 28 min) | 0.033 | `beat2.agerender.s0`; round C starts run the same recipe |
| picture height 384, no damage | 256,000 | 1 | 11.30 (Slurm 11 h 21 min) | 0.044 | `beat1.h384d.s0` |
| twice the steps, no damage | 512,000 | 1 | 17.59 | 0.034 | `beat1.s512k.s0` |
| 7B image-and-text model, LoRA (other model) | 2,000 | 1 | 6.39 | 3.2 | `vlm.a3.lmx.s0..s2`; one step is much heavier |
| homr transformer (other model) | 46,728 (epochs 7 to 12) | 1 | about 36 (2.8 s per step, DECISIONS D-2026-11-27-b) | about 0.78 | jobs 228993 (hit the 24 h limit) and 228994 (10 h 11 min); the re-do after the limit is included in the elapsed time, not in the step count |

Epoch cost of the SMT control: 500 steps, about 0.012 H100-hours (under one minute of H100 time).

## Waiting before a run starts (Slurm submit to start)

0 seconds to 22 hours in the free idle queue: jobs 231896, 232687, 235165 and 235166 started within a minute; jobs 229208 and 229209 waited 22 h 18 min. Plan for a day if you need results by a deadline.

## Plain example

A 3-start experiment of 256,000 steps with scan damage plus 8,000 drawn lines costs about 3 x 8.4 = 25 H100-hours. With 3 cards at the same time it takes about 8.5 hours of waiting for the result, plus the queue time. On one card it takes 25 hours. The budget for the whole project is 520 H100-hours.

## Job ids (notes, not for the slide)

Control: from the three `smt.matched.lmx` starts (jobs in `data/models/linz_runs/*/manifest.json`, field `job`, if present). Damage: 229208, 229209 (starts 1, 2). Round B: 232687. Height 384: 231896. Round C: 235165, 235166 (finished 2026-11-30; manifest gpu_hours 8.428 and 8.433; round B job 232687: 8.424; Slurm accounting saved in docs/slurm_accounting_round_c.txt). homr transformer: 228993, 228994. Slurm accounting: `ssh musica-lnz`, `source ~/musica-env.sh`, `sacct -j <id> -X -o JobID,Elapsed,AllocTRES,Submit,Start`.
