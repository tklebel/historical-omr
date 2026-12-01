# Own best model next to copista-28m on the other collections (T113), first written 2026-11-30 21:40Z, updated 2026-12-01 with the pick

Sets asked for: Lieder camera, Quartets camera, Polish scores, MusiCorpus test, as tuning copies beside copista-28m. Lower is better (OMR-NED, frozen scorer 47ede4e5f495926e for every row of ours). "n" is pages (or systems for SMB dev2); every row is one run of one start unless the cell says otherwise.

## Table 1: page level (homr staff cutter in front of our line reader; results under <model>.pr)

| set | pages scored (n) | our pick, hero1.mix50 step 96k, start 0 (greedy) | earlier models of ours (same cutter) | copista-28m, as released (page reader; different pages, see below) |
|---|---|---|---|---|
| openscore-lieder-camera-dev (tuning, split by song) | 24 | 0.1117 | round C s0 0.1968; MuSViT 40k quick test s0 / s1 0.1456 / 0.1276 | 0.1844 on the 64 test pages (older hash a54b911a); copista-2m 0.1826 |
| openscore-quartets-camera-dev | 82 | 0.8652 (four parts do not fit the piano format) | round C s0 0.8623; MuSViT 40k s0 / s1 0.8884 / 0.879 | 0.0900 on the 252 test pages (older hash) |
| musicorpus-val (handwritten) | 198 | 0.7936 | round C s0 0.8755; MuSViT 40k s0 / s1 0.8277 / 0.8694 | 0.8679 on the 309 test pages (older hash) |
| polish-scores | 0 | not scored (sealed, no development split) | not scored | 0.5599 (copista-28m, 112 pages, older hash); Transcoda 0.5240 |

Why copista's column is not a like-for-like comparison: it was scored on the test halves (64, 252 and 309 pages) with the older scorer fingerprint a54b911a; ours are the development halves (24, 82, 198 pages) with the current one. Copista has not been run on the development pages. The sealed test halves stay sealed until the single opening for the final model.

## Table 2: system level, the usable comparison (SMB dev2, 909 systems)

| model | SMB dev2 (n=909 systems) | OLiMPiC scanned tuning (n=1,396 lines), for reference |
|---|---|---|
| copista-28m-1.3.4 | 0.1518, 1 run | 0.2841, 1 run |
| our pick, hero1.mix50 step 96k, greedy | 0.1173 / 0.1070 / 0.1237, mean 0.1160, 3 starts | 0.1566 / 0.1390 / 0.1618, mean 0.1525, 3 starts |
| our pick, beam 8 + bar-sum rerank | start 0: 0.1073, 1 run | 0.1337 / 0.1186 / 0.1424, mean 0.1316, 3 starts |
| round C (SMT) | start 0: 0.1641, 1 run | mean 0.2043, 3 starts |
| MuSViT 40k quick test | 0.1348 and 0.1236, 2 starts | 0.2096 and 0.1752, 2 starts |

Numbers: data/eval/results/<model>/<set>.tuning.json (page-level folders end in .pr; the pick: hero1.mix50.s0.step96000.pr), copista from README section 4 and data/eval/results/copista-28m-1.3.4. Caveats of the pick: chosen and tuned on the OLiMPiC development lines, converter outside the scorer hash, SMB not called leak-free, encoder pretrained on IMSLP images (LIMITATIONS.md 2026-12-01 05:10Z). Why the older page-level rows read 0.98 to 1.0 in the 2026-11-30 version of this file: those rows were the 40k quick test without a system finder; the page reader (homr cutter) now removes that gap.

VERDICT: On the three page-level development sets our pick scores 0.1117 (Lieder, 24 pages), 0.8652 (Quartets, 82 pages, out of the piano format) and 0.7936 (MusiCorpus validation, 198 pages) with n=1 start, and these cannot be set against copista-28m's test-half numbers (different pages and scorer hash), while on the system-level SMB dev2 (n=909) the pick's three-start mean 0.1160 lies below copista-28m's single run 0.1518.
