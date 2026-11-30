# Own best model next to copista-28m on the other collections (T113), written 2026-11-30 21:40Z

Sets asked for: Lieder camera, Quartets camera, Polish scores, MusiCorpus test, as tuning copies beside copista-28m.

| set | rows scored | our model | OMR-NED | n | copista-28m (README, n=1) |
|---|---|---|---|---|---|
| openscore-lieder-camera-dev (24 pages, tier tuning, split by song, D-2026-11-30-hack-g) | 24 | musvit40k.ft s0 / s1 (40k quick test) | 0.988 / 0.984 | 2 | 0.1826 (copista-2m, 64 pages) |
| openscore-quartets-camera-dev (82 pages, tier tuning) | 82 | musvit40k.ft s0 / s1 | 0.995 / 0.993 | 2 | 0.0900 (copista-28m, 252 pages) |
| musicorpus-val (206 pages, built 2026-11-30, not committed as a set) | 198 | musvit40k.ft s0 / s1 | 0.995 / 0.996 | 2 | 0.8679 (test, 309 pages) |
| polish-scores | 0 | not scored (no official dev split on disk; sealed) | | | 0.5240 (Transcoda) |
| SMB dev2, 909 systems (system level, the substitute) | 909 | beat2.agerender s0 (round C, 256k) | 0.1641 | 1 | T128 worker running copista on it (2026-11-30 evening) |
| SMB dev2 | 909 | musvit40k.ft s0 / s1 (40k quick test) | 0.1348 / 0.1236 | 2 | same |

Why the first three rows are 0.98 to 1.0: those collections are whole pages (about 1,400 x 1,024 px and larger, 5 to 12 systems each) and our models read one system at a time, so the model emits one system's worth of music against a page's truth. copista and Legato are page readers with a system finder; the comparison on these sets needs a system finder in front of our model (not built). The dev slices stay valid tuning sets for that day; the test slices and the whole Polish, MusiCorpus test and CollabScore sets stay sealed. Recorded in DECISIONS (69fa6321, 26509b66).

Numbers: musvit40k.ft rows from the genscore2 grid (gen_scores.json, result files under data/eval/results/musvit40k.ft/); beat2 SMB from data/eval/results/beat2.agerender/smb-dev2.tuning.json; copista from README section 4 (fingerprint a54b911a for Lieder and MusiCorpus). 40k rows are quick tests, not results (cold audit pending).

VERDICT: NOT COMPARABLE on the four page-level sets (our line reader scores 0.98 to 1.0 there against page readers' 0.09 to 0.87, a system-finder gap, not a reading gap); the usable system-level comparison is SMB dev2, where round C scores 0.1641 (n=1) and the 40k MuSViT quick test 0.1236 / 0.1348, with copista's number on it due from the T128 worker.
