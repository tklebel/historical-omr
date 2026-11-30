# Hackathon comparison: copista-28m against our models (T128)

Lower is better (OMR-NED, the edit distance of the frozen scorer, fingerprint 47ede4e5f495926e on every row). All rows are tuning-tier numbers.
"n" is the number of scored lines (systems). "Starts" is the number of random starts (seeds) behind the number. ci95 is a bootstrap over songs.

## Table

| Model | OLiMPiC scanned tuning (n=1,396 lines) | SMB dev2 (n=909 systems) |
|---|---|---|
| copista-28m-1.3.4 (kobimusic, as released, CPU) | 0.2841, 1 start (copista has none), ci95 0.241 to 0.325 | 0.1518, 1 run, ci95 0.132 to 0.170, 0 of 909 failed |
| ours, SMT round C (beat2.agerender, result) | 0.2043, mean of 3 starts (0.1967, 0.1998, 0.2164) | 0.1641, start 0 only (n=1 start), ci95 0.137 to 0.190 |
| ours, MuSViT + our decoder after 40,000 steps (musvit40k.ft, quick test, not a result) | 0.2096 (start 0), 0.1752 (start 1); 2 starts, no mean claimed | 0.1348 (start 0), 0.1236 (start 1); 2 starts, no mean claimed |
| SMB dev2 format floor (true MusicXML through LMX and back) | | 0.0074, n=909, not a result |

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

VERDICT: On OLiMPiC scanned tuning our SMT round C leads copista-28m (0.2043 mean of 3 starts against 0.2841, n=1,396), while on SMB dev2 copista-28m leads round C (0.1518 against 0.1641 for start 0, n=909, ci95 ranges overlap); our MuSViT 40,000-step quick tests are below both on both sets (OLiMPiC 0.1752 and 0.2096, SMB 0.1236 and 0.1348) but are not results.
