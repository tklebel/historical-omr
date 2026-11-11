# Stage 2 hackathon table F3: the four output formats at 256,000 steps

Written 2026-11-11T07:53:54Z, before any run of this arm exists. Ledger row F3/T83 (docs/reviews/hackathon_plan_1111.md); D-2026-11-11-i; Manager 2026-11-11: go inside the cap of about 520 H100-h, after F2 settles the rule; report the measured cost after the first run, tell the Manager if the 9 runs project above about 80 H100-h.

## Question
Does the format ranking of F2 at 40,000 steps (LMX 0.3396, kern then LMX 0.3702, kern+sep+LMX 0.3951, kern 0.4442, n=5, docs/reviews/format_like_with_like_1119.md) hold at 256,000 steps, where SMT-256k LMX is 0.2548 (n=3)?

## Runs (9)
Formats kern, kern then LMX, kern+sep+LMX x seeds 0,1,2; the LMX row is the existing smt.matched.lmx.256k s0-2 (issue 35, Linz H100, scored under 47ede4e5f495926e). What F2 fixes is kept: Linz H100, 8,000 OLiMPiC synthetic lines (selection seed 0), recipe olimpic-synthetic-norm:1 for kern and olimpic-synthetic-lmx:1 for the others, vocabularies 226 (kern) and 407 (mixed), constant lr 1e-4, batch 16, same decode as the F2 runs, one run per Slurm job with -t 10:00:00 (idle QoS maximum 24 h), resumable from last.pt. Only --steps 256000 changes.

## Input audit
Same lines, targets, eval set and scorer as F2 and as issue 35; command lines identical to jobs/musica/queue_f2.* and queue_matched.* except steps, name and issue.

## Pre-registered reading
OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines), lower is better; mean, sd, per seed, n=3 per format beside the LMX 256k row, one table under harness hash 47ede4e5f495926e. A format is called better than another when its mean is lower by more than the larger sd of the pair. The three new families are scored in ONE batch so Part G is regenerated once (k grows by 3). Per run: training tokens, GPU-hours, estimated FLOPs, hardware, Slurm job.

## Budget and kill
About 6.4 H100-h per run (measured on issue 35), 9 runs about 58 to 65 H100-h of the cap of about 520. Kill: report after the first finished run; if the 9 runs project above 80 H100-h stop and tell the Manager before the rest. A run whose log stalls 15 min is killed by the queue script.
