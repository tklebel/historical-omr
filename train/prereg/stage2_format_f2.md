# Stage 2 hackathon table F2: six seeds to make the 8,000-line format table like-with-like

Written 2026-11-11T00:54:55Z, before any run of this arm exists. Ledger row F2 (docs/reviews/hackathon_plan_1111.md); D-2026-11-11-i (Ruggero: the hackathon question is which output format works best). Manager 2026-11-11: go, inside the cap of about 520 H100-h.

## Question
With one lane (Linz H100), one step count (40,000 x 16), one vocabulary per format and n=5 seeds in every row, which format has the lowest OMR-NED on OLiMPiC scanned tuning-dev, and are the gaps larger than the seed spread?

## Runs (6)
Existing Linz H100 rows: LMX s0-4 (format2.olimpic8k.lmx, Linz job 183964-5), kern.v226 s0-2 (226 tokens), kern then LMX size.8k.kernlmx s0-2 (407 tokens), kern+sep+LMX size.8k.both s0-2 (407 tokens). Missing to reach n=5 on the same lane and vocabulary: kern.v226 seeds 3,4; size.8k.kernlmx seeds 3,4 (replaces format2 kernlmx s3-4, which used the 400-token vocabulary on another H100 allocation); size.8k.both seeds 3,4. Same recipe, same lines (olimpic-synthetic-norm:1 for kern, olimpic-synthetic-lmx:1 for the others, 8,000 lines, selection seed 0), same decode as the existing rows. Nothing else changes.

## Input audit
Same lines, targets, eval set and scorer (harness hash 47ede4e5f495926e) as the existing rows; command lines identical to jobs/musica/queue_sizes.*.8k.* and queue_vocab226.* except --seed.

## Pre-registered reading
OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines), lower is better; mean, sd and per-seed values for every format at n=5 on Linz H100, one table (train/format_table.py). Format A is called better than B when its mean is lower by more than the larger sd and the Part G rule agrees. The hel-era rows (kern then LMX 0.3564, kern+sep+LMX 0.3766, kern 0.4425) are kept as their own rows, never mixed. Per run log: training tokens, GPU-hours, estimated FLOPs, hardware, Slurm job.

## Budget and kill
About 1.3 H100-h per run (measured 11-07), 6 runs, about 8 H100-h of the cap of about 520. Kill: a run whose log stalls 15 min is killed by the queue script; stop and report if any run exceeds 3 H100-h.
