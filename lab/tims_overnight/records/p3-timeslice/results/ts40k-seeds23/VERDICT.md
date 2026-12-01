# VERDICT ts40k-seeds23 (PREREG 20261201T0300Z-ts40k-seeds23; addenda 20261201T0500Z reset, 20261201T0620Z guard G1)

Valid (not a gain over 4 starts). Under recipe round C (as ts40k), at budget 40,000 steps, greedy decode, seeds 2 and 3 run on MUSICA
Linz H100 (TS and LMX of one seed on one GPU; package set identical to hydra, uv-managed CPython 3.12.13), seeds 0 and 1 on hydra H200.
Seeds 2, 3 alone: TS vs LMX tuning -0.0648 [-0.0863, -0.0446] (per seed -0.0699, -0.0596), SMB -0.0237 [-0.0563, +0.0060] (per seed -0.0382, -0.0092).
Preregistered 4-start analysis, TS 0.4073 vs LMX 0.4313 on tuning: -0.0240 [-0.0376, -0.0108] (per seed -0.0008, +0.0342, -0.0699, -0.0596); starts disagree in sign,
so not a gain by the rule (margin 0.005). Non-tuplet lines -0.0222 [-0.0367, -0.0077] (per seed +0.0355, +0.0481, -0.0954, -0.0770). SMB dev2 +0.0200 [-0.0013, +0.0388] (per seed +0.0524, +0.0752, -0.0382, -0.0092).

With P7's reset (4 starts): reset on LMX tuning -0.0174 [-0.0213, -0.0141] (per seed -0.0181, -0.0229, -0.0119, -0.0168); TS vs LMX+reset tuning -0.0066 [-0.0203, +0.0066] (per seed +0.0173, +0.0570, -0.0580, -0.0428), SMB +0.0374 [+0.0153, +0.0572] (per seed +0.0702, +0.0941, -0.0253, +0.0108);
TS+reset vs LMX+reset tuning -0.0049 [-0.0184, +0.0083] (per seed +0.0196, +0.0581, -0.0562, -0.0409).
Guard G1 (per-bar token cap from training data; amendment 20261201T0620Z): kill check passed on the unseen seeds 2/3 (max share of
non-runaway lines changed 0.0015 <= 0.02; seeds 0/1 0.0023). G1 lowers NED for both formats in all 4 starts: TS tuning
-0.0173 [-0.0236, -0.0113] (per seed -0.0184, -0.0321, -0.0048, -0.0138), SMB -0.0383 [-0.0503, -0.0269] (per seed -0.0318, -0.0731, -0.0046, -0.0435); LMX tuning -0.0124 [-0.0180, -0.0074] (per seed -0.0084, -0.0036, -0.0079, -0.0296), SMB -0.0132 [-0.0219, -0.0058] (per seed -0.0077, -0.0016, -0.0308, -0.0126).
Deploy paths, TS+G1 vs LMX+G1+reset: seeds 2/3 tuning -0.0403 [-0.0569, -0.0253] (per seed -0.0546, -0.0260); 4 starts tuning -0.0111 [-0.0233, +0.0005] (per seed +0.0077, +0.0287, -0.0546, -0.0260), SMB +0.0127 [-0.0018, +0.0257] (per seed +0.0463, +0.0227, +0.0015, -0.0197).
G (both caps) failed its check again on seeds 2/3 (max share 0.0953); descriptive only.

Checks: as ts40k (pulled checkpoints md5-checked; 0 conversion failures; same lines and order in both arms; preflight on MUSICA).
Runaway decodes (hit the 1,512 cap) vary by seed in both formats: tuning TS 32, 119, 11, 20,
LMX 13, 14, 13, 32 lines (seeds 0-3).
Cost: MUSICA 2 H100 x 3.0 h; CPU minutes for scoring.
This does not show: a format difference that survives seed variance at 40k (start-to-start spread is larger than the TS-LMX
difference); longer training (ts120k, running); hardware effects (each seed pair is matched on one GPU, sites differ between pairs).
