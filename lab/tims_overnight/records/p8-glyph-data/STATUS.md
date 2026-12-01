# P8 glyph-data: STATUS (updated 2026-12-01 10:40Z) - FINISHED

## Running
- nothing. All GPU claims released (pippi, mokosh, hydra, MUSICA Linz). FINAL.md written (scripts/make_final.py).

## Results (tuning tier; results/<exp>/results.md, with_reset/results.md, VERDICT.md; summary in FINAL.md)
- E5 mvcombo: MuSViT 40k + combo cooldown fine-tune vs plain: rerank -0.0156 [-0.0288, -0.0051] (GAIN, n=2); with P7 reset -0.0146;
  best single system MuSViT s1 combo + rerank + reset 0.1111 (mean of 2 starts 0.1191).
- E3 combo3: round C + combo cooldown fine-tune vs plain: -0.0147 [-0.0240, -0.0063] (GAIN, n=3); with reset -0.0148; mean 0.1388.
- E6 mvablate: glyph-only vs tupfig-only: no difference shown; combo beats glyph-only (starts agree): the parts add up.
- E4 scratch40k: combo vs plain from scratch -0.0167 (gain by the rule; n.s. with reset).
- E1 / E2 (constant lr, n=2): under-powered for NED; old-rest confusion -96%, grace +18%; tuplet figures help greedy.
- Step 1: only old-style quarter rests were missing from training; 8va, grace notes, tuplets were present at near-tuning rates.

## Hand-off
- Checkpoints + md5: results/checkpoints.json (E5 combo: run/ckpt/e5combo-s{0,1}; E3 combo: run/ckpt/ft3-combo-s{0,1,2}).
- System outputs (LMX greedy + beam-8 n-best with scores, tuning + SMB dev2): out/<run>/; rerank MusicXML (with/without reset):
  out/e3_rerank_musicxml.tgz, out/e5e6_rerank_musicxml.tgz; analysis inputs: out/analysis_inputs.tgz (restore into /dev/shm/p8 to rerun
  scripts/analyze_*.py).

## Blockers
- none.
