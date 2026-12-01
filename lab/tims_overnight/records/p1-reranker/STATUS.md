# P1 learned reranker — STATUS

Updated: 2026-12-01 10:21Z — E20 done (rule not met; no v3)

## Results so far (tuning, pooled OMR-NED; all from generated results files)
| exp | what | tuning | SMB dev2 | verdict |
|---|---|---|---|---|
| E1 | LightGBM over one beam, beam-only features (n=3 round C) | 0.1794 vs samebars 0.1803 (-0.0009, CIs incl. 0) | 0.1550 vs 0.1574 (-0.0024) | Valid, no gain (results/e1/VERDICT.md) |
| E3-A | one beam + forced log-probs under 5 models (n=3) | 0.1716 vs 0.1803 (-0.0087, all CIs excl. 0) | 0.1468 vs 0.1574 (-0.0106) | Valid, gain; needs 5 models (results/e3a/VERDICT.md) |
| E2 | five-system pool (~37 cands/line), pinned distances to the 5 picks | **0.1222** vs medoid5 0.1416 (-0.0193 [-0.0332,-0.0057]) | 0.0949 vs 0.1023 (-0.0073) | Valid, gain (results/e2/VERDICT.md) |
| E3-B | E2 + forced log-probs | **0.1198** vs 0.1416 (-0.0217 [-0.0367,-0.0068]) | **0.0912** vs 0.1023 (-0.0111) | Valid, gain; vs E2 -0.0024 (n.s.) (results/e3b/VERDICT.md) |
| R1 | rule: max validity over pool, then medoid score (chosen on tuning) | 0.1237 | 0.0949 (-0.0074, CI upper end 0; tuplet-free +0.0007) | preregistered SMB test not met (results/r1/results.md) |
| E4 | pool + full-pool pinned MBR features; bagging | E4c bagged (primary) salt-mean 0.1207 vs E3-B 0.1188: not met. **E4a nested+MBR 0.1131/0.1137/0.1132 (mean 0.1133)**, salts disagree in sign vs E3-B | E4a 0.0904 | Valid, primary not met (results/e4/VERDICT.md) |
| E6 | small neural listwise ranker (MLP) on E4a features | salt mean 0.1128 vs E4a 0.1133 (salts +0.008/-0.008/-0.002) | 0.0949 vs E4a 0.0904 (worse) | Valid, no gain (results/e6/VERDICT.md) |
| E7 | bar-level repair/vote over the pool | B1 on E4a skeleton +0.0029 (n.s.); B1 on medoid skeleton 0.1416 -> 0.1245 | B1 E4a -0.0026; medoid 0.1023 -> 0.0929 | Valid, primary not met (results/e7/VERDICT.md) |
| E8 | robustness / data size | SMB-only training -> tuning 0.1250 vs medoid5 0.1416 (-0.0165, CI excl. 0); learning curve flat; +SMB rows worse | - | E8a gain; E8b/E8c not met (results/e8/VERDICT.md) |
| E9 | learned bar selector (labels = marginal pinned cost per bar option) | salt mean 0.1172 vs skeleton 0.1133 (worse); **bar oracle 0.0677** | 0.0873 vs 0.0904 (n.s.) | Valid, no gain (results/e9/VERDICT.md) |
| E10 | pool reranker with subsets | round C x3 0.1409 vs consensus53 0.1618; rc_s0+mv_s1 0.1275 vs 0.1561; rc x3+mv_s1 0.1164 vs medoid4 0.1490 | rc x3 0.1164 vs 0.1305 | Valid, gain for every subset (results/e10/VERDICT.md) |
| E11 | + hero1 greedy + homr e12 into the pool (tuning only) | 7-system 0.0933 (homr released nets, NOT fully clean); **fully clean 7-system (homr clean nets) 0.1047** vs its medoid 0.1309; 5+hero1 0.1088 | - | Valid, gain (results/e11/VERDICT.md) |
| E12 | bigger pools (s0 of every lab family) | +3 weak 40k SMT 0.1186 (no better than 5 systems; SMB 0.0897); 13 clean systems 0.1019 vs medoid 0.1498 | E12a 0.0897 vs 0.1076 | E12a met vs own medoid; E12b rule missed by +0.00002 tuplet-free (results/e12b/VERDICT.md) |
| E13 | P7 voice-block reset on all candidates, then pool reranker (5 systems) | 0.1060 vs E4a 0.1133 (all salts negative; p1 CI touches 0) | 0.0869 vs 0.0904 (CI excl. 0) | Valid, rule not met (results/e13/VERDICT.md) |
| E14 | clean 7 systems + reset | 0.1002 vs E11c 0.1047 (salts disagree) | - | Valid, rule not met (results/e14_reset/VERDICT.md) |
| E15 | five-system pool + P2's repaired lines | 0.1074 vs E4a 0.1133 (passes) | 0.0860 vs 0.0904 (P2's T chosen on SMB) | Valid, gain (results/e15/VERDICT.md) |
| E16 | + hero1 + homr clean nets (12 systems' candidates) | **0.0965** vs E11c 0.1047 (all salts lower; tuplet-free +0.00002) | - | Valid, rule missed by a hair (results/e16/VERDICT.md) |
| E5 | single beam, trained on all 5 systems' beams; MuSViT extension | beam-only: no gain (mv +0.0002/-0.0005); +forced: mv -0.0060/-0.0063 (mv_s1 CI touches 0) | +forced mv -0.0044/-0.0019 | rule not met either arm (results/e5_forced/VERDICT.md) |

Pool oracle 0.0726 tuning / 0.0712 SMB. Controls (shuffle, regret leak) pass in E1, E2, E3-B.
Fold-salt variation for the pool reranker is about 0.01 (n=1 pool), so single numbers are uncertain at that level.

## Lead's requests (2026-12-01 ~05:00Z) and where they stand
- (a) five-model scorer over the five-system pool: done = E3-B (0.1198) and E4a (0.1133 tuning, SMB 0.0904); (c) SMB with tuning-only training:
  reported for every pool that has SMB predictions. Reset arm: done for the 5-system pool (E13) and clean-7 (E14); from now on every
  LMX result is reported with and without P7's reset (vendored code, md5 in scripts/vendor_p7/MD5.txt).
- (1) DONE: results/final_pipeline/ (SPEC.md, run_pipeline.py, code/, models/, CHECK.json). Arms reset (E14, primary) and noreset (E11c).
  Checked on tuning only: decode bit-identical (3 lines x 2 models), all truth-free stats identical to the research rows, all non-forced
  features identical, pool forced log-probs bit-identical; song-CV on the pipeline's frames 0.0992 (reset) / 0.1057 (noreset).
  hero1 and homr-clean predictions are external inputs (hero checkpoint on Linz; homr clean nets in the homr-dec harness).
- (2a) DONE E17 (P2 bar-beam candidate sets): no gain beyond P2's selected lines in either arm (noreset 0.1049 vs 0.1081, reset 0.1045 vs
  0.1063, salts disagree); SMB reset arm 0.0824 (lowest SMB so far; not fully held out: P2's T chosen on SMB). results/e17/VERDICT.md
- (2b) DONE E18 (padded hero beams): tuning reset arm 0.0962 vs matched five-beam pool 0.1080, rule met; noreset 0.1052 vs 0.1163,
  every salt lower but p1 CI touches zero. SMB (after the lead restored the files; tuning-trained): reset 0.0860 vs 0.0877, noreset 0.0879
  vs 0.0907, same direction, intervals include zero. Hero labels equal the lead's stored rows on every row (tuning and SMB). results/e18/VERDICT.md
- MUSICA: allowed; will be used for the GPU forced scoring of E17/E18 (record jobs in gpu_claims.jsonl, Innsbruck/Linz storage).

- E19 (lead, ~07:40Z): P8 E3 combo models (chosen on tuning) as extra pool systems. Tuning (frozen-pipeline CV): reset 0.0896 vs v1 0.0992,
  noreset 0.0938 vs 0.1057, both pass; SMB (five beams + P8 vs five beams, tuning-trained): reset 0.0813 vs 0.0877, noreset 0.0823 vs 0.0907
  (CI excl. 0). Met the prereg 'win' rule -> results/final_pipeline_v2 (SPEC.md, run_pipeline.py, models, CHECK.json); v1 untouched.
  v2 checked on tuning: frames equal the E19 training frames in all 256 model features, picks 1,396/1,396; P8 decode via v2 code 8/8 hyps.

- E20 (lead ~09:40Z): v2 pool + hero1.mix50 step-224000 padded beams (P2 export; ADD, v2 had no step-32000 beams). Tuning: reset 0.0793 vs v2
  0.0896, noreset 0.0848 vs 0.0938, every salt lower, but the p1 CI crosses zero in both arms -> rule not met; SMB 0.0804 vs 0.0813 /
  0.0820 vs 0.0823 (no change). No v3 spec; v2 stays. Checks: hero rows = P2's export on every row (both sets), reset agreement 100%,
  rebuilt v2 frames identical to the v2 training frames, v2 baselines reproduce E19 exactly. results/e20/VERDICT.md.

## Running
- Nothing. No GPU claims held (E20 was pippi CPU only).

## Blockers
- MUSICA idle queue starts ~20:00Z for every shape (after the ~17:00Z certificate expiry); Innsbruck setup kept for later use.
