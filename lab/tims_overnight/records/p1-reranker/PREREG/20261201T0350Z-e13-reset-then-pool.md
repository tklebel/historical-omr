# E13: P7's voice-block reset on every pool candidate, then the pool reranker

Written before any E13 compute. P7 (FINISHED) found that the LMX decoders often write a mis-sized <backup>, so whole voices
start early/late, and that resetting every voice block to the bar start (P7 rcsolver mode "cursor"; parameter-free) lowers
NED (greedy: round C -0.0216, MuSViT -0.0130 tuning). P7 recommends feeding reset outputs to consensus/medoid. P7's other
repairs (E1/E2 solver) use homr e12 with released nets as evidence (not fully clean), so only the reset is used here.

## Construction
Reset = vendored copies of P7 scripts/xbar.py and rcmodel.py (md5 recorded), applied exactly as rcsolver "cursor" mode writes
(bars whose voice blocks are shifted are rebuilt with no duration change; files re-serialised by ElementTree; unparsed files
copied unchanged), with no homr input. Check first: reset of the round C greedy outputs (s0, s1, s2, tuning) must reproduce
P7 E9's numbers (0.17997 / 0.17704 / 0.19100).
Then every beam-8 candidate of the five systems (tuning and SMB) is reset, re-scored with the pinned scorer (bar tables from the
reset MusicXML), the #53 samebars picks, medoid5 (#156 rule) and all pinned distances are recomputed on the reset files, and the
E4a feature set is rebuilt (LMX token features and forced log-probs unchanged: the LMX is unchanged).

## Hypothesis (falsifiable)
The pool reranker on reset candidates (E4a procedure, salts p1/p1b/p1c) beats E4a without reset (tuning salt mean 0.1133) by more
than 0.005 (same sign over salts, CI excludes zero for p1, tuplet-free not worse), and SMB (trained on all tuning) improves over
E4a's 0.0904 with CI excluding zero. Secondary: medoid5 on reset candidates vs medoid5 (0.1416 / 0.1023).

## Cost
CPU: ~86k reset + pinned scorings, ~4.8 M pinned comparisons for distances, LightGBM minutes. No GPU.
