# P3 time-slice target — STATUS (updated 2026-12-01 10:14Z)

## Done
1. Format designed + converter (scripts/tslib.py). 2. Floor check passed: TS floor = LMX floor = 0.0318 on tuning (identical on every
line); round trip music-exact on 100.000% / 99.970% of the training lines (results/format_checks/results.md).
3. ts40k seeds 0-3 trained, decoded, scored; verdicts results/ts40k/VERDICT.md, results/ts40k-seeds23/VERDICT.md. Preregs in the
ledger: ts40k, ts40k-seeds23, reset addendum, ts120k-guard (+ amendment G1), medoid120k.

## Running
- ts120k (PREREG 20261201T0600Z-ts120k-guard + amendment 0620Z): hydra 5860553/5860554 (seeds 0, 1; at 106k at 10:13Z; training ends
  about 11:05Z, decoded about 11:30Z); MUSICA Linz 237588 (seeds 2, 3; started about 06:41Z; at 88k at 10:13Z; ends about 12:30Z, decoded about 13:00Z).
  pipelines ts120k-hydra / ts120k-musica (pippi, setsid) pull + score; scripts/post_120k.sh (tracked) then runs reset + G1 arms,
  the G1 check, the primary (TS+G1 vs LMX+G1+reset, or TS vs LMX+reset if G1 fails) and secondaries. Then medoid120k.
- ts120k-beam8 (PREREG 20261201T0815Z-ts120k-beam8, ledgered 08:11Z before any 120k output): beam 8 + frozen #53 bar-sum rerank on
  the 120k checkpoints, both formats; primary TS rerank vs LMX rerank + P7 reset. hydra 5860618 / 5860619 (seeds 0/1, pending on the
  training jobs, about 11:55Z-14:00Z); seeds 2/3 submitted automatically by scripts/beam_s23.sh once their checkpoints reach pippi
  (about 13:00Z, done about 15:00Z). pippi: beam_pipeline hydra01 / musica23 (score, rerank, reset), then post_beam.sh (tracked).
  Scoring path verified: a fake n-best of the stored 40k greedy outputs reproduces every stored score (logs/beam_pipeline_test.txt).
- MUSICA checkpoints: finished 40k dirs moved to $SCRATCH (symlinks left); 120k dirs move after the job.

## Last result
- ts40k-seeds23 / 4 starts: not a gain (tuning -0.024 [-0.038, -0.011], starts 2/2 in sign; SMB +0.020). TS vs LMX+reset -0.007
  (n.s.). G1 guard passes its clean test and helps both formats in all starts. Medoid pilot favours TS sets (exploratory).
- ts40k seeds 0/1: not a gain; TS runaway decodes (kill criterion), fixed by G1 for the 120k stage.

## Next
- 120k: VERDICT ts120k (primary per amendment), medoid120k; then VERDICT ts120k-beam8; 256k only if promising by the ts120k prereg.
  Then FINAL.md.

## Blockers
- none (pippi GPUs are used by another project; hydra 2 H200 + MUSICA Linz in use; MUSICA certificate valid until about 17:00Z).
