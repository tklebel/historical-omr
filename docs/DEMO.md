# Hackathon demo, interim version (2026-11-29, D-2026-11-29-f)

Label on screen and in every handout: "Demo on tuning-dev scans (not new data, not pool scans). One start (start 2 of 3, the median) of the small model trained with scan damage; not the mean of three. No claim of generalisation, no comparison with homr."

## The 3-minute run (rehearsed from these steps)
1. (0:00) What it is: a small model (10.9 M parameters) reads one line of a scanned piano score and writes the music as text; we score it against the true score. Show `results/hackathon_failure_classes.md` (generated table, n beside each row).
2. (1:00) Show three scanned lines next to the model's text (from `data/eval/results/beat1.agepaper/` per-page rows and the stored predictions of run beat1.agepaper.s2) and say only 'what the model reads'; no line is called right or wrong without a second reader. Failures are shown as they are.
3. (2:00) The test beside the demo: `python ops/score_sample.py samples/olimpic_scanned_20_s2` (CPU, a few seconds) must print `OMR-NED 0.1959 on 20 lines`. Say exactly: '20 lines of OLiMPiC scanned, one model start (start 2 of 3, median), harness hash 47ede4e5f495926e, n=20 lines: a sample, not comparable to the tuning-dev numbers'. The 20 lines are every 70th line of the tuning list by id order (o0000, o0071 ... o1372), not hand-picked; per-line NED runs from 0.003 to 0.841 (median 0.059); bootstrap 95% interval over the lines 0.082 to 0.343. (The older folder samples/olimpic_scanned_20 holds start 0 and prints 0.1344: not for the demo.)
4. (2:30) The one trust check: the stated number can be recomputed by a stranger: `python ops/failure_classes.py` regenerates the table from the result files, and docs/reviews/headline_from_pages.md gives the formula (sum of edit distances over sum of symbols), checked on 95 result files.
5. (3:00) What it does not show: homr 0.7.1 scores 0.2016 on the same lines (n=1); our best of three starts is 0.2249; the mean of three damage starts is 0.2344 against 0.2566 for the control (p = 0.025 Welch, 0.10 permutation); this is the tuning set, never the sealed test.

## Fallback if the machine fails
`data/demo/fallback_run.txt` holds the recorded output of steps 3 and 4 (made 2026-11-29); `results/hackathon_failure_classes.md` is a plain file. The loose-image decode of 20 library-scan crops (job 232201, output in /scratch/fs201276/rl41113/omr-runs/demo_1129 and copied to data/demo when it ends) replaces step 2 when it has landed.

## Labels for the loose-image decode (job 232201), on every output and on the demo page
'one start (start 2 of 3, median), not the mean of three'; 'crops of library scans, not eval data, not the pool'; 'a few crops cut a note head at the edge'; 'no score'. Show the first 5 of the 20 crops by file order (crop00 to crop04), unselected, whatever comes out. Also SHOW the 5 crops that ran to the length limit (crop07, crop08, engraved Bavarian page; crop17, crop18, crop19, handwritten galoppade; 1,511 tokens, hit_max_len true), as they are, with the line on screen: 'the model did not finish these 5 of 20 crops (repeated output up to the length limit)'. Hiding them would claim more than the run did (Manager 11-29).

## Not to say
Any 7B number without the batch note (not batch-invariant); any claim over homr; any score for the 20 crops (they have no ground truth).
