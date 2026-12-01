# Hackathon comparison: copista-28m against our models (T128)

Lower is better (OMR-NED, the edit distance of the frozen scorer, fingerprint 47ede4e5f495926e on every row). All rows are tuning-tier numbers.
"n" is the number of scored lines (systems). "Starts" is the number of random starts (seeds) behind the number. ci95 is a bootstrap over songs.

## Table (updated 2026-12-01, with the pick hero1.mix50 step 96,000)

Every cell: score, then the number of random starts or runs, then ci95 (bootstrap over songs) where the result file has one. Sets: OLiMPiC scanned tuning, n = 1,396 lines; SMB dev2, n = 909 systems. All tuning tier, frozen scorer 47ede4e5f495926e, one decode run per start.

| Model | OLiMPiC scanned tuning (n=1,396 lines) | SMB dev2 (n=909 systems) |
|---|---|---|
| copista-28m-1.3.4 (kobimusic, as released, CPU) | 0.2841, 1 run, ci95 0.241 to 0.325 | 0.1518, 1 run, ci95 0.132 to 0.170, 0 of 909 failed |
| homr 0.7.1 (public program) | 0.2016, 1 run, ci95 0.182 to 0.221 (1 of 1,396 crashed, counts 1.0); probably trained on our test songs | 0.2668, 1 run, our run on hel, 909 of 909 answered (docs/reviews/error_atlas_1130.md; not a ledger row) |
| ours, SMT round C (beat2.agerender) | mean 0.2043 of 3 starts (0.1967, 0.1998, 0.2164) | 0.1641, start 0 only, 1 run, ci95 0.137 to 0.190 |
| ours, MuSViT 40,000-step quick test (musvit40k.ft) | 0.2096 and 0.1752, 2 starts, no mean | 0.1348 and 0.1236, 2 starts, no mean |
| ours, 6% share runs, step 256,000 (hero1.musvitplus.s0 / s1 / s2) | 0.2075 / 0.1994 / 0.2325, mean 0.2131, 3 starts | 0.1151 / 0.1031 / 0.1261, mean 0.1148, 3 starts |
| ours, the pick: hero1.mix50 step 96,000, greedy | 0.1566 / 0.1390 / 0.1618, mean 0.1525, 3 starts; ci95 start 0 0.119 to 0.197, start 1 0.107 to 0.176, start 2 0.121 to 0.204 | 0.1173 / 0.1070 / 0.1237, mean 0.1160, 3 starts; ci95 start 0 0.098 to 0.136 |
| ours, the pick with beam 8 + bar-sum rerank (rule tuned on the OLiMPiC lines) | 0.1337 / 0.1186 / 0.1424, mean 0.1316, 3 starts; ci95 start 0 0.103 to 0.165 | start 0 only: 0.1073, 1 run, ci95 0.091 to 0.123 |
| SMB dev2 format floor (true MusicXML through LMX and back) | | 0.0074, n=909, not a result |

Result files: data/eval/results/<model>/<set>.tuning.json (the pick: hero1.mix50.s{0,1,2}.step96000 and .beam8rerank; the 6% share runs: hero1.musvitplus.s{0,1,2}.step256000).

## How the new number was made

- copista-28m-1.3.4 was run unmodified on the 909 SMB dev2 system images with eval/run_copista.py (via ops/copcrop_run.py, 8 workers, CPU, the same way as the OLiMPiC run of issue #24). It does not need a GPU, so hel was not used and no fleet card was touched.
- 909 of 909 systems produced MusicXML; 0 failed; 0 placeholders. Mean 6.1 s per system per worker; the run took about 24 minutes (20:23Z to 20:47Z), scoring 2 minutes under a 20 GB memory cap.
- Scored with the frozen harness (harness.score, tier tuning), as the OLiMPiC copista row was. Harness fingerprint 47ede4e5f495926e, ground-truth fingerprint b74534643d7ea2e1 (same as the round C SMB row).
- Result file: data/eval/results/copista-28m-1.3.4/smb-dev2.tuning.json. Outputs: data/copista-smb-dev2/pred (one MusicXML per image, runs.jsonl with wall times).

## What the numbers do and do not say

- SMB dev2 is system level (one staff pair per image), not the page-level SMB benchmark; the numbers are not comparable with published SMB results.
- Copista on SMB: the gap to round C is 0.0123 on one start of ours. The ci95 ranges overlap (0.132 to 0.170 against 0.137 to 0.190), so one start each does not settle the order.
- Copista on OLiMPiC: 0.2841 against our 0.2043 mean is a clear gap; copista's range (0.241 to 0.325) does not reach our mean-of-3 range for any single start above 0.2164.
- The MuSViT rows are 40,000-step quick tests with two starts, picked to choose the next recipe (issues #131 to #136). They are not in the results table of the README.
- Leak caveat for copista: its PDMX training data overlaps 45 of our 64 Lieder works (L-2026-11-11-c); OLiMPiC lines were not checked, and SMB lines were not checked either. Copista may therefore score better than a fair run would.
- One copista run each; it has no random start we control, and the decoding is deterministic, so a repeat would give the same number (inferred, not run).
- 2026-12-01 additions: the pick was chosen and the rerank rule tuned on the OLiMPiC tuning lines, so its OLiMPiC row is a development number (LIMITATIONS.md, 2026-12-01 05:10Z). The converter from LMX-plus to MusicXML is outside the scorer hash (three-start mean 0.158 without the added direction symbols). SMB dev2 is not called leak-free (exclusion files predate the 2026-11-30 rebuild). The MuSViT encoder was pretrained on IMSLP images. copista's and homr's training data may overlap the test music (above), which favours them.
- Pick against copista: on OLiMPiC the ci95 upper end of every start of the pick (0.197, 0.176, 0.204) is below the lower end of copista's (0.241), so the gap (0.15 against 0.28) is clear. On SMB dev2 the pick's ci95 (0.098 to 0.136, start 0) and copista's (0.132 to 0.170) overlap a little (0.132 to 0.136), so that gap (0.117 against 0.152) is likely but not settled by intervals alone.

VERDICT: On OLiMPiC scanned tuning (n=1,396 lines) the pick hero1.mix50 step 96,000 scores 0.1525 as the mean of 3 starts (0.1316 with the rerank) against 0.2841 for copista-28m and 0.2016 for homr 0.7.1, and on SMB dev2 (n=909 systems) 0.1160 as the mean of 3 starts against 0.1518 for copista-28m and 0.2668 for homr 0.7.1, all one run each for the other programs and all development-set numbers selected by us, not a test on fresh data.
