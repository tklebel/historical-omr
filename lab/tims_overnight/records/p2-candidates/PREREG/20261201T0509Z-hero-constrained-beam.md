# PREREG: constrained bar beam (W=128/K=32) + five-model judge on hero1.mix50 step 32000 (padded decode path) — requested by the lead

**System.** hero1.mix50 s0/s1/s2 at step 32000 (ceil_h157/ckpt), MuSViT encoder, LMX-plus target; encoder input padded to the crew batch
width exactly as ceil_h157pad/scripts/decode_hero_pad.py (lines sorted by width, batches of 48, white on the right). Baseline: the padded
beam-8 #53 samebars rerank of the same checkpoints (ceil_h157pad/out/*.beamp.*.scored.jsonl; reproduced exactly here: tuning
0.2089 / 0.1946 / 0.2204, SMB 0.1271 / 0.1555 / 0.1363), scored with the LMX-plus converter of hack/integration 9bd8369 as #157.
**Method (unchanged code, new inputs).** Target bars of the padded #53 pick (invalid, no valid beam-8 hypothesis there); bar-local
constrained beam W=128, K=32 (scripts/bar_redecode.py, tracker lmxtrack: agrees with music21 on 93-97% of hero pick bars; the 21
LMX-plus direction tokens carry no duration); candidates spliced into the pick; **five-model judge** = sum of full-line log-prob deltas
under the three hero1 step-32000 checkpoints (padded input) + MuSViT 40k s0/s1 (LMX models: the 21 LMX-plus direction tokens are
removed from both the original and the candidate line before their teacher forcing; unpadded input as in their own decode);
skip rule (scripts/skiprule.py); T5 grid 0, 2.5, 5, 10, 15, 25, 40, 60, 100, inf chosen on SMB dev2 (mean of 3 starts).
**Hypothesis.** Pooled OMR-NED on OLiMPiC tuning drops by more than 0.005 vs the padded #53 rerank (n=3; all starts lower, CI of the
mean excludes zero, lines without tuplets not worse). **Both arms** reported (without / with the P7 voice-block reset; reset never
applied to truth). Secondary: own-model selection (T fixed at 20) and three-hero judge, same candidates.
**Compute.** MUSICA Innsbruck, one full node (4x H100), idle queue, account p201276; recorded in gpu_claims.jsonl.
**Kill.** If the node does not start within ~6 h, report Not run.
