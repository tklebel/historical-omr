# PREREG E2: RL with a truth reward where truth exists (written before E1 results; E1 still training)

## Hypothesis (falsifiable)
RL fine-tuning of round C s0 with a token-level edit-distance reward to the true LMX on the unseen rendered pool (RL-N) lowers greedy
OMR-NED on OLiMPiC scanned tuning by more than 0.005 versus the matched SFT arm of E1 (same data pool newren2, same steps, lr and lines
per step), mean over seeds 0 and 1, both seeds agreeing in sign, song-bootstrap 95% CI excluding zero.
Secondary: RL-AN (reward N on rendered lines plus reward A on the old-scan strips, i.e. truth where it exists and bar validity where it
does not) vs RL-A of E1 and vs SFT.

## Arms (start beat2.agerender.s0.last.pt; scripts/rl_train.py; recipe identical to E1 except the reward and data)
- RL-N:  --mode rl --wA 0 --wN 1 --data newren2:1            (N = 1 - token edit distance / max length, truth LMX)
- RL-AN: --mode rl --wA 1 --wN 1 --data newren2:1,scans:1    (scan lines have no truth: their reward is A only)
- Seeds 0 and 1. B=16, k=8, temperature 1.0, lr 1e-5, beta 0.05, RLOO + batch-std normalisation, 1,500 steps, final checkpoint only.
- Matched control: E1's SFT arm (e1_sft_s0, e1_sft_s1). Baseline: start checkpoint (greedy 0.19667, #53 0.1743 on tuning).

## Metrics, checks, kill criteria
As E1 (greedy primary; #53 on beam-8 and SMB dev2 secondary; non-tuplet lines must not get worse; output-level hacking checks; monitor
kill criteria: held-out rendered token edit distance +25% relative, scan output length -25%, KL > 0.5/token for 50 steps).

## Cost
4 runs x 1,500 steps on MUSICA Linz H100 (2 runs per card), est. 3-4 GPU-hours each; eval decodes as E1.

## What "really tested" means
All 4 runs reach step 1,500 and are scored on all tuning and SMB lines.
