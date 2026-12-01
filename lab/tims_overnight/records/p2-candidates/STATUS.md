# P2 candidates — STATUS

## State (2026-12-01 09:40Z): lead's task DONE — hero1.mix50 s0/s1/s2 at step 224000. No jobs running; MUSICA claim 237718 released.
- PREREG/20261201T0845Z-hero224-decode.md; results/hero224/{results.md, results.json, VERDICT.md (Valid)}.
- Tuning (n=3): batched greedy 0.1535 -> #53 samebars 0.1367 (-0.0168 [-0.0221, -0.0122]); with the P7 reset on both sides
  0.1409 -> 0.1275 (-0.0134 [-0.0184, -0.0091]); all checks pass in both arms. SMB: 0.1137 -> 0.1023; reset 0.1055 -> 0.0977.
- Checks: s0 batched greedy = the crew's own step-224000 curve decode on every line; padded per-line greedy = batched greedy on every
  line; step-32000 numbers of ceil_h157pad reproduced; score_hyps = score_lines on all selected lines; code md5s and checkpoint md5s match.
- **For P1 (n-best pool): results/export_h224/** — layout in README.json:
  - nbest/<set>.<run>.jsonl (run s0_224|s1_224|s2_224): per line the padded beam-8 n-best (k, lmx, logp, finished, ok, ed, ng, np,
    bars, ts) + the batched greedy line; nbest/<set>.<run>.musicxml.tgz: <page_id>/<k>.musicxml and <page_id>/greedy.musicxml
    (a hypothesis whose LMX fails conversion has no MusicXML and ok=false; 2 such hypotheses in smb.s0_224, none selected).
  - selected/{greedy,samebars53,top1}/<set>.<run>.jsonl: page_id, lmx, ed, ng, np, and reset {ed, ng, np}.
  - raw/: byte copies of the merged decoder and score_hyps files (ceil_h157pad format).
- MUSICA Linz keeps $DATA/omr-lab/p2-candidates/h224/{scripts,manifests,images} and $SCRATCH/.../h224ckpt (md5-verified copies of
  step_224000.pt) for reruns; remote outputs deleted after the verified pull. Certificate valid until about 17:00Z.
- Next (not started; needs the lead's go): P2's constrained bar beam (W128/K32 + five-model judge + skip rule) on these #53 picks.

## Earlier state: finished (2026-12-01 ~06:30Z). All earlier GPU claims released (freja 05:33Z, MUSICA Linz jobs completed).

## Headline numbers (tuning; n=3 unless said; T chosen on SMB; both arms in results/both_arms*)
- idea 1 constrained bar beam, round C: 0.1803 → 0.1711, -0.0092 [-0.0126, -0.0063]
- idea 1 + five-model judge + skip, round C: 0.1803 → 0.1677, -0.0126 [-0.0165, -0.0093]
- round C under the reset's semantics, RESET ARM: 0.1654 → 0.1556, -0.0098 [-0.0131, -0.0070]
- hero1 step 32000, W128 + five-model + skip: 0.2079 → 0.1857, -0.0223 [-0.0279, -0.0173]
- hero1 under the reset's semantics, RESET ARM: 0.1894 → 0.1721, -0.0173 [-0.0212, -0.0138]
- idea 3 token repair v1: 0.1803 → 0.1749, -0.0054 [-0.0080, -0.0031]
- stacked on #161 beam 32: 0.1736 → 0.1642, -0.0094 [-0.0122, -0.0069]
- consensus across round C starts, reset-semantics lines, RESET ARM (n=1): 0.1510 → 0.1413, -0.0097 [-0.0148, -0.0058]
- consensus across hero1 starts, reset-semantics lines, RESET ARM (n=1): 0.1656 → 0.1490, -0.0166 [-0.0232, -0.0108]

## Outputs for other projects (stable format; P1 pooling)
- results/export/selected/<exp>/<set>.<run>.jsonl (page_id, lmx, ed, ng, np, changed) + .musicxml.tgz — round C: base53, bar_redecode,
  three_model_skip, w128_three_model_skip, five_model_skip, rs_five_skip, token_repair, repair_samples_pool(_b), sample_pool, seq.
- results/export/hyps/<source>/<set>.<run>.jsonl per target line: the pick and every candidate (one bar replaced; samples whole lines),
  ed/ng/np, own log-prob, judge deltas, + .musicxml.tgz — sources redecode_w64, redecode_w128, repair_v1, samples_t10p95.
- results/export_hero/... the same for hero1 (LMX-plus): selected hero_five_skip, hero_own_t20, hero_rs_five_skip; hyps redecode_w128.
- Layout: results/export*/README.json. ed/ng/np are the plain-arm scores (no reset).

## Files
- FINAL.md, FINDINGS.md, results/SUMMARY.md, results/<exp>/VERDICT.md (23), PREREG/ (all in the ledger), scripts/.
- P7 reset arm: scripts/score_lines.py reset_xml (P7 md5s in results/reset_arm.json).
- MUSICA Linz: $DATA/omr-lab/p2-candidates keeps code/env/inputs/images and $SCRATCH checkpoints for reruns; outputs copied back and
  verified, remote output copies removed; Innsbruck setup removed (never used for jobs).

## Blockers
- none
