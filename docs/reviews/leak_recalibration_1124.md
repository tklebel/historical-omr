# T178: recalibrating the pseudo-label leak check for the 3,472-entry file (in advance, not on the T163 lines)

Date (date -u): Tue Nov 24 11:09 UTC 2026. Repo HEAD 29a34eb5. Nothing applied: no change to train/select.py, firewall/keys.py, any threshold or eval_grams.json. T163 flags and data/tmp-pl-sample were not read. Scripts: ops/t178_prepare.py (parses the 1,972 competitor outputs of ops/calibrate_sym.py and takes melodic lines of 300 clean OLiMPiC systems), ops/t178_measure.py (all numbers below, tmp/t178/measure.json), ops/t178_residual.py (item 5). Run under systemd-run MemoryMax=24G, .venv, CPU only.

## Sets used
- Entries: data/firewall/eval_grams.json, 3,472 = olimpic-scanned-calib 2,529 + musicorpus-test 309 + openscore-quartets-camera 252 + musicorpus-calib 206 + polish-scores 112 + openscore-lieder-camera 64. (The four eval sets = 737 page answers.)
- Positives P1 (as calibrate_sym.py): copista-28m, copista-2m, Audiveris output of eval pages vs the page's own answer; a page counts as caught if any tool is caught; measurable if some tool has min(grams) >= 20. 681 measurable pages (75 of 1,972 predictions do not parse, as in 10-13).
- Positives P2 (planted-error variants, my addition): 300 clean OLiMPiC tuning systems with >= 20 grams (Random(0)), melodic lines copied with per-note error rate 5%, 10%, 20% (substitution of 1 or 2 semitones, deletion, stray insertion in equal parts), 3 random seeds each = 900 copies per rate, vs the clean entry of the same system. The 10-13 run had no OLiMPiC; the number of seeds (3) follows the 10-16 checker runs.
- Negatives N1 (as calibrate_sym.py): each of the 1,703 measurable predictions vs every entry of a different set name, now over all 3,472 entries.
- Negatives N2 (clean OLiMPiC tuning ground truth): 675 of the 1,396 tuning-tier lines have >= 20 grams (tier "tuning" of data/eval/olimpic-scanned/manifest.jsonl). Each is compared with all entries except its own and except every system of the same song (song id from the calibration manifest source_filename, all 2,529 systems). Small = the line has < 50 grams (642 lines), large = >= 50 (33 lines).
- FAR = share of true leaks missed (1 minus recall). Upper 95% = one-sided Clopper-Pearson bound on that share. The 10-13 decision text gives recall per set, not a FAR number; I define FAR as the miss share and call the 0.10 bound on it the bar.

## 1. Reproduction with the old file (four eval sets)
- N1 against the four eval sets: 8 of 1,703 predictions flagged. Stored value reproduced.
- P1 at 0.25, caught share per set: quartets 252/252 (100%), Lieder 62/64 (96.9%), Polish 94/112 (83.9%), handwritten MusiCorpus 12/253 (4.7%). The 10-13 text gives 100 / 97 / 84 / 5: reproduced.
- FAR upper 95% of the current rule, P1: quartets 0.012, Lieder 0.095, Polish 0.229, handwritten 0.972, the three printed sets together 20 missed of 428 = 0.047, upper 0.067; all 681 pages 261 missed = 0.38, upper 0.415. Note: FAR <= 0.10 never held for Polish or handwritten pages, also in 10-13 (that decision already accepts it: "handwritten NOT covered"). I therefore apply the 0.10 bar to the printed pool (428 pages) and to planted 5% copies, and report the rest.
- The full 3,472-entry file does not change P1 at all (each page is compared with its own answer, and the any-entry flag can only add catches): numbers above are the numbers for the full file.
- N1 against all 3,472 entries: 326 of 1,703 (19.1%), as in T176. N2 with only the own entry removed: 362 of 675, as in T176. N2 with the same song removed: 86 of 675 (12.7%); T176 gave 119 of 675 because it removed only the same-song systems of the tuning tier, I remove all 2,529 systems' song mates.

## 2. Candidate rules and results
Rule on one pair (line q, entry e): s = shared 6-grams, m = min(|q|,|e|), E = |e|. Flag iff m >= 20 and s/m >= threshold; every rule keeps the MIN_GRAMS = 20 floor. base: threshold 0.25. min<k>: also s >= k. scale<k>: threshold max(0.25, k/E). minlen<M>: base with floor M instead of 20. A line is flagged if any entry flags it.

Columns: P1 printed = missed of 428 printed real-OMR pages (upper 95%); P2 5% / 10% / 20% = upper 95% of the miss share of the planted copies (900 each; the 5% value comes with missed/900); N2 small = clean lines < 50 grams flagged of 642 (upper 95%); N2 large = of 33; N1 = real predictions flagged of 1,703 against all entries (0.25 base: 326).

| rule | P1 printed missed/428 (up95) | P2 5% missed/900 (up95) | P2 10% up95 | P2 20% up95 | N2 small /642 (up95) | N2 large /33 | N1 full /1703 | N1 four sets /1703 |
|---|---|---|---|---|---|---|---|---|
| base 0.25 (now) | 20 (0.067) | 17 (0.028) | 0.125 | 0.549 | 84 (0.155) | 2 | 326 | 8 |
| min6 | 20 (0.067) | 18 (0.030) | 0.130 | 0.558 | 80 (0.148) | 2 | 295 | 8 |
| min8 | 20 (0.067) | 26 (0.040) | 0.171 | 0.615 | 67 (0.126) | 2 | 221 | 8 |
| min9 | 20 (0.067) | 31 (0.046) | 0.195 | 0.652 | 56 (0.108) | 2 | 175 | 6 |
| min10 | 20 (0.067) | 40 (0.058) | 0.236 | 0.704 | 45 (0.089) | 1 | 148 | 6 |
| **min11** | 20 (0.067) | 58 (0.080) | 0.277 | 0.739 | 34 (0.070) | 1 | 118 | 5 |
| min12 | 20 (0.067) | 82 (0.109) | 0.322 | 0.797 | 27 (0.058) | 1 | 88 | 1 |
| min15 | 20 (0.067) | 174 (0.216) | 0.479 | 0.899 | 11 (0.028) | 1 | 36 | 0 |
| min20 | 22 (0.073) | 363 (0.431) | 0.725 | 0.977 | 2 (0.010) | 0 | 6 | 0 |
| scale8 | 20 (0.067) | 26 (0.040) | 0.171 | 0.613 | 83 (0.153) | 2 | 221 | 8 |
| scale10 | 20 (0.067) | 40 (0.058) | 0.236 | 0.700 | 79 (0.147) | 1 | 148 | 6 |
| scale12 | 20 (0.067) | 82 (0.109) | 0.322 | 0.796 | 76 (0.141) | 1 | 88 | 1 |
| scale15 | 20 (0.067) | 174 (0.216) | 0.476 | 0.893 | 74 (0.138) | 1 | 36 | 0 |
| scale20 | 22 (0.073) | 358 (0.425) | 0.723 | 0.975 | 73 (0.136) | 1 | 6 | 0 |
| minlen30 | 20 (0.067) | 508 (0.592) | 0.628 | 0.811 | 29 (0.061) | 1 | 175 | 8 |
| minlen40 | 21 (0.070) | 776 (0.881) | 0.890 | 0.948 | 5 (0.016) | 1 | 46 | 4 |
| minlen50 | 21 (0.070) | 854 (0.960) | 0.964 | 0.989 | 0 (0.005) | 1 | 8 | 0 |

Reading:
- A minimum of shared grams fixes the small-line false flags, because the generic matches are 5 to 12 grams (T176). Size-scaled thresholds (scale) do almost nothing on N2 small: the problem pair is a short line against a LARGE page answer, where k/E is below 0.25; the floor on shared grams is what helps, not the scaling.
- Raising the floor of grams (minlen) ends the check on small answers: the planted copies of single systems are then missed (up95 0.59 to 0.96 at 5% noise). Not an option if short answers must stay covered.
- Cost of any min<k> on true leaks: none on printed real OMR pages up to min15 (the answers there have hundreds of grams). On planted OLiMPiC copies the miss share rises with k: at 5% noise 0.020 now, 0.068 at min11 (up95 0.084).
- P2 at 10% and 20% noise already fails 0.10 with the current rule (0.125 and 0.549): the existing rule does not catch heavily corrupted copies of 28-gram answers. No candidate repairs that; larger k only worsens it. Noisy machine lines of short pieces are partly caught by the current rule only through chance matches.
- Real positives with a small answer: only 12 of 681 pages (11 missed even now). The real-OMR evidence for small entries is thin; P2 is the only evidence for them and is planted, not real.

## 3. Choice
Bar fixed for this choice: upper 95% of the miss share <= 0.10 on (a) printed real-OMR pages (P1 printed) and (b) planted 5% copies (P2); among rules that meet both, lowest false-flag rate on clean OLiMPiC lines (N2). Caveat on how the bar was set: I first ran a version with a tier bug (all 2,472 OLiMPiC lines instead of the 1,396 tuning lines); I saw its P2 5% values (min10 about 0.08, min12 about 0.11) before writing item (b) down, and I added min9 and min11 to the grid after seeing min10 and min12. The grid and all numbers are recorded above; the bar on 5% noise is a judgement of mine, not a number from an earlier decision.

Rules meeting both: base, min6, min8, min9, min10, min11 (scale8, scale10 too). min12 fails (b) at 0.109. Lowest N2 false-flag rate among them: min11.

Chosen: the current containment threshold 0.25 AND at least 11 shared 6-grams (floor of 20 grams per set unchanged).
- Bar (a): upper 95% 0.067 on printed real pages, equal to the current rule. Bar (b): 0.080 on planted 5% copies (58 of 900 missed; now 17 of 900).
- Clean OLiMPiC lines, same song excluded: small 34 of 642 (5.3%, up95 0.070) against 84 of 642 (13.1%) now; large 1 of 33 against 2 of 33.
- Real OMR output against all entries (N1): 118 of 1,703 (6.9%) against 326 (19.1%) now; against the four eval sets 5 against 8.

Not solved:
- 34 of 642 clean small lines and 118 of 1,703 real predictions are still flagged. Item 5 (below): these are not same-title matches and come mostly from the large eval pages, not OLiMPiC entries (8 of 35 matching-entry-sets by OLiMPiC at min11 against 310 at base: counts of matching entries 8 of 215 at min11 against 310 of 1,795 at base). A min of 11 shared grams against a page of 300 grams is still a coincidence for generic runs. Raising k further costs short true leaks (min12 breaks bar b; min15 misses 0.216 of 5% copies).
- No candidate keeps the FAR bound for heavy noise (10%, 20% copies), the Polish set (0.229) or handwritten pages (0.972); these were already outside the bar.
- Bar (b) rests on planted copies of single printed systems with my error model, not on real OMR output of short pieces. The first measurement on real machine output of short lines will be the check of this rule, and it must not be used to tune k afterwards.

## 5. Residual look (ops/t178_residual.py)
Clean lines flagged with the same-song systems removed: base 86 of 675, min11 35 of 675 (the 34 + 1 above). Same composer+title between the line and every flagging entry (olimpic_work_meta.tsv): 0 of 86 and 0 of 35, so the residual flags are not the same work under another song id. Entries flagging at min11, by set: quartets 110, musicorpus-test 38, Lieder 28, musicorpus-calib 22, Polish 11, OLiMPiC 8 (base: quartets 684, musicorpus-test 357, OLiMPiC 310, musicorpus-calib 254, Lieder 114, Polish 72).

## Could not reproduce / differences
- The 10-13 "0.7% of pages wrongly flagged" (any tool per page): I reproduce the per-prediction 8 of 1,703 (0.47%) only; I did not compute the per-page count.
- T176 reported 119 of 675 for N2 with song mates removed; I get 86 because I remove all systems of the song, not only the tuning-tier ones. The own-entry-only number (362) matches.
- No FAR number exists in the 10-13 decision; the 0.10 bar and the 200-planted-errors-x-3-seeds design come from the 10-16 checker calibration (ops/calibrate_checkers.py), and I applied the bar to the miss share here by the Manager's brief.
- P2 uses 300 sources x 3 seeds = 900 copies per rate, not 200 per type; the sources are tuning lines with >= 20 grams.

RULE: leak flag only when containment is at least 0.25 and at least 11 interval 6-grams are shared (20-gram floor kept); FAR upper95 0.07; FALSE-FLAG small 34 of 642, large 1 of 33
VERDICT: DRAFT
