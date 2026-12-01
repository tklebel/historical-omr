# P8 E5 (mvcombo): the E3 recipe applied to MuSViT 40k (combo vs plain, cooldown fine-tune, starts s0 and s1)

Written 2026-12-01 08:35Z, before any E5 training. CHOSEN ON TUNING: the data (combo) and the recipe (12,000 steps, cooldown 4,000) are
E3's, which won on tuning (results/e3_combo3/VERDICT.md); E5 asks whether the same holds for the stronger MuSViT 40k systems.

## Hypothesis (one sentence)
Fine-tuning each MuSViT 40k checkpoint (s0, s1) for 12,000 steps with a linear lr cooldown on its 16,000 lines plus 4,000 combo lines
gives lower tuning OMR-NED under the #53 rerank than the same fine-tune with the 4,000 plain renders of the same source lines.

## Design
- Starts: ceil_h53_musvit/ckpt/musvit40k.ft.s0 (md5 94072a11) and .s1 (ad78a170), model + AdamW state (2 groups: decoder/projection
  lr 1e-4, ViT encoder lr 2e-5). n = 2 starts; one fine-tune seed (0) per start; combo and plain share start and seed (pairs).
- Code: train/train_smt.py at commit 155b9990 (git archive; md5 3c7c0599 = the MuSViT manifest), --encoder musvit --encoder-lr 2e-5,
  through scripts/ft_wrap_mv.py (start loading + per-group linear cooldown over the last 4,000 of 12,000 steps + #153 batch padding);
  recipe `olimpic-synthetic-lmx:0.4,rendered-128k-lmx:0.4,p8-<arm>-lmx:0.2`, --lines 20000, batch 16, --age olimpic --age-share 1.0
  (that commit's degrade.py, md5 2a51cf7d, the one MuSViT was trained with). Only the 4,000 p8 rows differ between arms.
- Hardware: MUSICA Linz, one 4x H100 node, one run per GPU, then greedy + beam 8 decodes of tuning (1,396) and SMB dev2 (909) on the node.
- Scoring on pippi (pinned scorer), #53 samebars rerank, both without and with P7's voice-block reset.

## Metrics and decision (as E3)
- Primary: tuning rerank NED, combo minus plain, mean over the 2 starts, song bootstrap 2,000; gain if < -0.005, both starts agree, CI
  excludes 0. Guard: lines without tuplets (CI of the difference not entirely above +0.002).
- Reported: greedy, SMB dev2, without the 4 old-glyph songs, plain fine-tune vs its MuSViT start (stored MuSViT 40k rerank outputs are not
  re-decoded here; the comparison uses this pipeline's own decode of the starts only if time allows), per-mode counts.

## Kill criteria
Diverging loss: stop. A run that does not reach 12,000 steps by 2026-12-01 16:00Z (certificate ends ~17:00Z): report as Under-powered.

## Cost
4 x 12,000 steps at about 0.15 s/step on H100 (about 35 min, in parallel) + decoding (about 1 h): about 6 H100-hours.

## This does not test
Other MuSViT starts or longer fine-tunes; which combo feature matters; confirm tier.
