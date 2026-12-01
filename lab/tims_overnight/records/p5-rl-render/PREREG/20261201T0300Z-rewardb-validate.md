# PREREG rewardb-validate (2026-12-01 03:00Z)

## Question
Does a truth-free render-and-compare score (reward B, `scripts/rewardb.py`) of an LMX hypothesis track its line error, both across lines
and, more importantly for a group-normalised policy gradient, among the hypotheses of one line?

## Hypothesis (falsifiable)
On the held-out half H of the tuning songs, the chosen reward-B variant has a within-line Spearman with line NED below -0.10
(mean over lines whose 8 beam hypotheses differ in NED; higher reward = lower NED), with a song-bootstrap 95% interval below zero.

## Data and split
- Round C start 0 (`beat2.agerender.s0.last.pt`) beam-8 n-best on OLiMPiC scanned tuning, stored and already scored:
  `shared/inputs/roundc_s0_beam8/beam8_scored.jsonl` (11,168 hypotheses, 1,396 lines) and its greedy decode.
- Tuning only. Songs split by `int(sha256(song), 16) % 2`: 0 = design half D, 1 = held-out half H.
- Design (choice of variant among f1 / prec / rec / dtw cost and the constants R, G, TOL, HPEN, blur) uses D only. After the choice is
  frozen (written to FINDINGS.md with the time), H is scored once. Everything is labelled "chosen on tuning".

## Metrics (all from script output, `results/rewardb_validate/`)
1. Within-line Spearman(reward, NED) over the 8 hypotheses, mean over lines with >1 distinct NED; song-bootstrap 95% CI (2,000).
2. Across-line Spearman(reward of beam top-1, NED of beam top-1).
3. Rerank by reward (argmax over the 8): pooled NED vs beam top-1 (stored 0.1877 on all tuning), paired song bootstrap.
4. #53 samebars rule with reward B instead of log-prob as the tie-break: pooled NED vs #53 (stored 0.1743).
5. Sanity: reward of the rendered TRUE score vs the beam top-1 per line (truth should score higher on most lines); reward of degenerate
   outputs (first bar only; all notes turned into rests of the same duration) must be lower than the top-1 on most lines (hacking probe).

## Gate for using reward B in RL
Use B in RL only if, on H: metric 1 mean < -0.10 with CI below zero, AND metric 3 does not make NED worse (CI upper bound < +0.005),
AND sanity 5 holds on >= 70% of lines. Otherwise RL runs use reward A (plus NED where truth exists) only, and B is reported as failed.

## Baseline
Log-prob ranking of the same hypotheses (beam top-1) and the #53 rule; same checkpoint, data, scorer (stored scores, reproduced:
greedy 0.1967, top-1 0.1877, #53 0.1743 from the stored files, checked 2026-12-01 02:40Z).

## Cost
CPU only: about 11k Verovio renders + DTW, est. 0.3 s each, ~1 CPU hour per full pass; run with 64 workers.

## Kill criteria
If the staff finder fails on more than 10% of tuning scans or renders after two fixes, stop and report reward B as not workable.
