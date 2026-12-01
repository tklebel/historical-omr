# VERDICT ts40k (PREREG 20261201T0225Z-ts40k; addendum 20261201T0500Z-ts40k-reset-addendum)

Valid (not a gain). Under recipe round C (SMT from scratch, olimpic-synthetic-lmx:1 + rendered-128k-lmx:1, 16,000 lines, batch 16,
lr 1e-4, height 256, scan damage), at budget 40,000 steps per run (hydra H200, TS and LMX of one seed on one card), greedy decode,
the TS target scored 0.4286 (n=2) vs matched plain LMX 0.4119 (n=2) on OLiMPiC scanned tuning:
difference +0.0167 [-0.0089, +0.0425] (per seed -0.0008, +0.0342), margin 0.005. Starts disagree in sign; non-tuplet lines are worse (+0.0418 [+0.0154, +0.0696] (per seed +0.0355, +0.0481)), so D-2026-11-24 fails.
Tuplet lines: -0.0420 [-0.0892, -0.0044] (per seed -0.0871, +0.0031). SMB dev2: +0.0638 [+0.0461, +0.0812] (per seed +0.0524, +0.0752) (both starts worse).

With P7's voice-block reset (lead rule; addendum): reset on LMX -0.0205 [-0.0246, -0.0166] (per seed -0.0181, -0.0229) tuning, -0.0183 [-0.0229, -0.0140] (per seed -0.0178, -0.0189) SMB (replicates P7 E9 on
these models); reset on TS +0.0016 [+0.0009, +0.0024] (per seed +0.0023, +0.0010) tuning (TS output rarely has mis-sized backups; the reset slightly hurts self-overlapping
TS voices). TS+reset vs LMX+reset: tuning +0.0388 [+0.0132, +0.0645] (per seed +0.0196, +0.0581), SMB +0.0838 [+0.0654, +0.1016] (per seed +0.0714, +0.0962). TS vs LMX+reset: tuning +0.0372 [+0.0114, +0.0629] (per seed +0.0173, +0.0570), SMB +0.0821 [+0.0640, +0.1001] (per seed +0.0702, +0.0941).

Checks: scoring copy reproduces the shared #53 round C s0 greedy scores exactly; reset wrapper reproduces P7 E9 files byte-for-byte
and its score; checkpoints pulled with md5 match; 0 conversion failures in any run; same 16,000 lines and order in both arms.
Kill criterion hit: TS greedy decodes reaching the 1,512-token cap on tuning: ts-s0 32, ts-s1 119 of 1,396
(8.5% > 5%); LMX 13, 14. Per the prereg, no longer TS run before this is fixed.
Diagnostics (exploratory): staves agree on bar length in more bars with TS (tuning 0.760 / 0.681 vs LMX
0.610 / 0.620), as designed; runaway decodes hold 11% / 36% of TS's tuning edits (23% / 49% SMB), mostly invented
bars (delbar; results/ts40k/errcats.tuning.md). On the 1238 tuning lines where no run hit the cap (selected on outputs; diagnostic only), TS vs plain
LMX per seed: -0.017, -0.039; vs LMX+reset: +0.003, -0.015; on SMB's 770 such lines vs LMX+reset: +0.037, -0.017.
Both arms are far from round C at 256k steps (about 0.41 vs 0.20): 40k from scratch is a weak regime.
Cost: 2 H200 x about 3.1 h (training + decode); CPU minutes for scoring.
This does not show: longer training (runaways are an undertraining symptom: round C at 256k has none), a decode-time runaway guard,
the MuSViT encoder, or beam search + rerank. Seeds 2 and 3 (PREREG ts40k-seeds23) are reported separately.
