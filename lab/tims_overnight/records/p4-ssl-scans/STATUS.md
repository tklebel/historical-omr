# P4 ssl-scans — STATUS

Updated: 2026-12-01 10:37Z

## Experiments (all preregistered; ledger times authoritative)
- E1 simmim40k (PREREG/20261201T0235Z-simmim40k.md): SimMIM pretraining of round C's ConvNeXt on scan strips (4,698 steps) -> 40k
  fine-tunes, 2 seeds. Moved by PREREG/20261201T0510Z-e1b-e2-musica.md: **E1b** = e1pre-s0/s1 (MUSICA) vs e3ctrl-s0/s1 (MUSICA,
  shared control with E3). The freja runs are stopped at 05:58Z (lab 06:00Z rule) and are not analysed.
- E2 maemusvit40k (PREREG/20261201T0245Z-maemusvit40k.md): continued MAE of MuSViT on the strips (15k steps) -> MuSViT 40k
  fine-tunes, base vs cont, 2 seeds. Moved from hydra to MUSICA (all four together, as its prereg allows).
- E3 simmimlong40k (PREREG/20261201T0450Z-simmimlong40k.md): SimMIM 60k steps on a dedicated H100 -> e3pre vs e3ctrl, MUSICA.
- E4 tttmae (PREREG/20261201T0450Z-tttmae.md): test-time MAE per line on musvit40k.ft.s0/s1, K=20 lr 3e-5 vs K=0, MUSICA.
- E5 jointmae (PREREG/20261201T0615Z-jointmae.md): MuSViT fine-tuning + auxiliary MAE loss on scan strips (weight 10) vs e2base, n=4.
- Seeds 2/3 added to E1b, E2, E3 (PREREG/20261201T0535Z-seeds23.md): verdicts on n=4.
- Seeds 4/5 added to E2 and E5 (PREREG/20261201T0800Z-seeds45.md, before any E2/E5 score): verdicts on n=6 if done by 16:15Z.
- Seeds 4/5 added to E3 (PREREG/20261201T0915Z-e3seeds45.md, before any e3pre score).
- E6 maelong (PREREG/20261201T0800Z-maelong.md + 0805Z-maelong-lrfix.md): MAE 2x15k steps; fine-tunes only if E2's tuning gain > 0.
- Seeds 6/7 added to E2 (PREREG/20261201T1030Z-e2seeds67.md, before any E2 treatment score): verdict on n=8 if done by 16:15Z.
- Every LMX result is reported in two arms: as decoded, and with P7's voice-block reset (lead instruction; scripts/score_hyps2.py).

## Done
- Inventory 329,784 leak-filtered pool pages; 412,601 strips (data/strips; copies on hydra and MUSICA Linz verified identical).
- Pipeline checks: round C s0 greedy tuning on freja 0.196668, on MUSICA 0.196663 (= stored, 0 lines differ).
  P7 reset arm reproduces P7 E9 (0.17997).
- E1 pretraining (4,698 steps) done.

## Running (MUSICA Linz, idle queue; all in gpu_claims.jsonl) — progress at 10:22Z
- 237534: e3pre-s0/s1 28k (ETA ~11:35 + decode); steps 11/12 (10:24Z) e2base-s6/s7 + e2cont-s6/s7 (ETA ~14:15 with decodes);
  one card free, kept for E6's fine-tunes if the gate passes (~11:05Z). mae_long done 09:58Z (15k, loss 0.00609, vit md5 58105960).
- 237544: e2cont-s0/s1 38k (ETA ~10:50 decoded); e2base-s4/s5 + e2cont-s4/s5 30k (ETA ~11:45 decoded); e5joint-s4/s5 16k (ETA ~12:45).
- 237568: e2cont-s2/s3 36-38k (ETA ~11:00 decoded); e3pre-s2/s3 26k (ETA ~11:50); e3ctrl-s4/s5 + e3pre-s4/s5 16k (ETA ~12:45).
- 237624 done (E4 lr 1e-4 and E5 TTT decodes scored). pippi: scripts/puller.sh (until 16:45Z) pulls and scores both arms.

## Results so far
- E1b (SimMIM 4.7k steps -> ConvNeXt 40k): **Valid, no gain**: tuning -0.0154 [-0.0292, -0.0032] (n=4, signs +,-,-,-); SMB -0.063.
- E4 (TTT-MAE, frozen original decoder): **Valid, negative**: tuning -0.50, SMB -0.58 (n=2). Exploratory lr 1e-5: -0.21; lr 1e-4: -0.69.
- E5 secondary TTT with the jointly trained decoder (exploratory, n=4): tuning +0.0058 [-0.0022, +0.0148], SMB -0.0301 [-0.0391, -0.0193].
- E5 n=4 (verdict waits for n=6, ~12:30): tuning -0.0130 [-0.0230, -0.0033], seeds -0.042/-0.033/+0.000/+0.023; SMB -0.0035
  [-0.0114, +0.0052]; P7-reset arm -0.0151 / -0.0053. No gain so far (results/e5-jointmae-n4).
- MuSViT 40k control (e2base) is ~0.03 worse than the stored MuSViT 40k runs: training line selection differs upstream (FINDINGS 08:55Z).
- analyze_e1.py: a line the pinned scorer crashes on counts as NED 1 (harness placeholder rule).

## Next
- ~11:05Z: E2 n=4 (e2base vs e2cont seeds 0-3) -> E6 gate (preregistered: tuning mean gain as decoded > 0 -> launch
  scripts/musica_lane9.sh a/b on two free cards; else E6 VERDICT "Not run").
- E3 n=6 (~12:50Z), E5 n=6 (~12:50Z), E2 n=8 (~14:20Z); VERDICTs; FINAL.md; pull and verify everything before 16:45Z.

## Blockers
- MUSICA certificate valid until ~17:00Z; jobs must finish (or be pulled) before then.
