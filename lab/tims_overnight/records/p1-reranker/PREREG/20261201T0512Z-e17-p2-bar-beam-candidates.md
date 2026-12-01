# E17: P2 constrained bar-beam candidates in the pool (both reset arms; SMB)

Written before any E17 compute. Lead's request (2026-12-01): add P2's constrained bar-beam outputs to the pool, keep song-level CV,
report SMB, and report every LMX result with and without P7's voice-block reset. E15 added only P2's *selected* repaired lines
(one per system); E17 adds P2's per-bar candidate sets.

## Candidates (read-only from projects/p2-candidates/work; ask nothing)
For each round C start (s0, s1, s2; P2 W=128/K=32 local beam, work/redecode_w128) and each MuSViT start (m0, m1; work/redecode_musvit),
and each target bar of that start's #53 pick (P2's inputs, work/inputs/<set>.<start>.jsonl): the 8 candidate bars with the highest
P2-stored full-line log-prob under that start's own model (full_lp; truth-free), each spliced alone into the pick exactly as P2 does
(toks[:a+1] + bar + toks[b:]). Lines with several target bars get single-bar substitutions only (no combinations; P2's own combined
lines are already in E15 and are kept here too). Each start's substitutions form a pseudo-system (rank = full_lp order).
Pool = five beams (E4a) + P2 selected lines (E15) + these substitutions; same feature recipe (E12 builder; candidates' own-model score
= full_lp), forced log-probs under the five models, pinned distances.
Check before use: the spliced lines for P2's own choice must reproduce P2's stored selected lines where P2 changed a single bar.

## Arms
noreset and reset (P7 cursor-mode reset on every LMX candidate's MusicXML, vendored code md5 in scripts/vendor_p7/MD5.txt).

## Hypothesis (falsifiable)
In the noreset arm, E17 beats E15 (same pool without the substitutions; tuning salt mean 0.1074) by more than 0.005 on the tuning
salt mean (salts same sign, CI excludes zero for p1, tuplet-free not worse); the reset arm is compared with E15 + reset (built in the
same run). SMB (trained on all tuning) reported for both arms (P2 chose its T on SMB: not fully held out).

## Cost
Tuning <= 5 x ~1,800 x 8 = ~70k... in practice ~25k substitutions (target bars only); SMB ~20k. Conversion + pinned scoring + distances on
CPU; forced log-probs on a free lab GPU before 06:00Z or MUSICA (idle queue, account p201276; recorded in gpu_claims.jsonl).
