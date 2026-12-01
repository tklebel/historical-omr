# P6 E6: x-consistency on P1's five-system candidate pool (feature delivery + one simple rule test)

Written 2026-12-01 04:20Z (real UTC), before any E6 compute. Inputs read-only from P1: the pool candidates (P1 E3 cands.{tuning,smb}.jsonl,
copied with md5) and P1's per-candidate table results/features/pool.{set}.pkl (ed/ng/np, bar validity, pool medoid score), plus P1's
frozen R1 rule (results/r1: bar validity, then pool medoid score; tuning 0.1237, SMB 0.0949).

## Hypothesis (falsifiable)
Adding the x-consistency penalty of the ruler-ft witnesses to P1's R1 rule (score = validity * 1e7 - medscore - w * C) lowers tuning
OMR-NED by more than 0.005 versus R1 on the same pool.

## Method
- x^: each candidate teacher-forced by each of the three E4 ruler-ft witnesses (ruler-ft-s0/s1/s2 last.pt, in-training heads);
  x^ = mean over the three witnesses; C = S1 + S2 (scripts/lmx_onsets.penalty) on the candidate's own onsets. Also per-bar C.
- w chosen on SMB dev2 (grid {0, 1, 2, 5, 10, 20, 50, 100} medscore units per picture height; lowest SMB OMR-NED), tuning scored
  once at that w. w = 0 must reproduce R1 exactly (0.1237 / 0.0949) with P1's tie-break (pool index k).
- Decision: n = 1 pool (no starts), so: gain > 0.005 and the song-bootstrap CI (2,000) excludes zero, tuplet-free lines not worse.
- Also reported: per-candidate rank correlation of C with candidate NED within lines (SMB and tuning), rhythm on changed lines.
- Delivery (whatever the result): results/e6_pool/xfeat.{tuning,smb}.jsonl with page_id, k, C, S1, S2, n_notes and per-bar C for every
  pool candidate, for P1's learned reranker (the lead decides whether to use it).

## Really tested
The witnesses are the E4 ruler-ft models (SMB decreasing-x^ share ~9%). C separates candidates in most lines.

## Cost
MUSICA GPU (3 witnesses x 86k candidates teacher-forced, minutes per witness), CPU features minutes.

## This does not test
The learned pool reranker with x features (that is P1's pipeline), the E5 re-fitted heads, per-bar recombination.
