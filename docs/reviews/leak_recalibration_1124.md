# T178: recalibrating the pseudo-label leak check for the 3,472-entry file (in advance, not on the T163 lines)

Revised 2026-11-24 after the cold audit (supervisor/reviews/historical-omr-leakrule-audit-20261124.md): the Manager chose min9 (min10 is the alternative); min11 is NOT chosen. Items 1 to 6 of the revision are in sections 3, 4 and 6. Not applied anywhere.

Date (date -u): Tue Nov 24 11:09 UTC 2026. Repo HEAD 29a34eb5. Nothing applied: no change to train/select.py, firewall/keys.py, any threshold or eval_grams.json. T163 flags and data/tmp-pl-sample were not read. Scripts: ops/t178_prepare.py (parses the 1,972 competitor outputs of ops/calibrate_sym.py and takes melodic lines of 300 clean OLiMPiC systems), ops/t178_measure.py (all numbers below, tmp/t178/measure.json), ops/t178_residual.py (item 5). Run under systemd-run MemoryMax=24G, .venv, CPU only.

## Sets used
- Entries: data/firewall/eval_grams.json, 3,472 = olimpic-scanned-calib 2,529 + musicorpus-test 309 + openscore-quartets-camera 252 + musicorpus-calib 206 + polish-scores 112 + openscore-lieder-camera 64. (The four eval sets = 737 page answers.)
- Positives P1 (as calibrate_sym.py): copista-28m, copista-2m, Audiveris output of eval pages vs the page's own answer; a page counts as caught if any tool is caught; measurable if some tool has min(grams) >= 20. 681 measurable pages (75 of 1,972 predictions do not parse, as in 10-13).
- Positives P2 (planted-error variants, my addition): 300 clean OLiMPiC tuning systems with >= 20 grams (Random(0)), melodic lines copied with per-note error rate 5%, 10%, 20% (substitution of 1 or 2 semitones, deletion, stray insertion in equal parts), 3 random seeds each = 900 copies per rate, vs the clean entry of the same system. The 10-13 run had no OLiMPiC; the number of seeds (3) follows the 10-16 checker runs.
- Negatives N1 (as calibrate_sym.py): each of the 1,703 measurable predictions vs every entry of a different set name, now over all 3,472 entries.
- Negatives N2 (clean OLiMPiC tuning ground truth): 675 of the 1,396 tuning-tier lines have >= 20 grams (tier "tuning" of data/eval/olimpic-scanned/manifest.jsonl). Each is compared with all entries except its own and except every system of the same song (song id from the calibration manifest source_filename, all 2,529 systems). Small = the line has < 50 grams (642 lines), large = >= 50 (33 lines).
- FAR = share of true leaks missed (1 minus recall). Upper 95% = one-sided Clopper-Pearson bound on that share. The 10-13 decision gives recall per set, not a FAR number, and accepts about 16% missed on Polish (measured here 83.9% caught) and about 95% missed on handwritten pages (4.7% caught). The 0.10 bound does NOT come from 10-13: it comes from DECISIONS.md lines 130-132 (the bar-length checker, FAR upper 95% <= 0.10, 200 planted errors x 3 seeds). I define FAR as the miss share and apply that bound to it by the Manager's brief.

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

## 3. Choice (revised by the Manager's decision)
Chosen: the current containment threshold 0.25 AND at least 9 shared interval 6-grams (20-gram floor per set unchanged). Alternative: min10. Both come from the grid in section 2.
- min9 numbers (grid, section 2): printed real pages 20 of 428 missed (up95 0.067, same as now); planted 5% copies 31 of 900 missed (Clopper-Pearson up95 0.046 as if 900 were independent; section 4 gives the cluster bootstrap, 0.046 as well); clean OLiMPiC tuning lines, same song excluded: small 56 of 642 (8.7%), large 2 of 33 (6.1%), against 84 of 642 and 2 of 33 now. Real OMR output against all entries: 175 of 1,703 (10.3%) against 326 now; against the four eval sets 6 against 8.
- min10: planted 5% 40 of 900 (cluster up95 0.058), N2 small 45 of 642, large 1 of 33, real output 148 of 1,703.
- min11: NOT chosen. Reason: Manager decision (10-13 says a dropped training page is cheap and a missed leak is not; the 0.084 was Clopper-Pearson over 900 copies that are 3 copies of 300 sources; min11 is the highest k under a bar written after the first run; 20-24 gram entries miss 19.1% at min11 against 9.1% now [audit's figures; my own seeds give 14.5% against 5.7%, section 4]).
- How the bar and grid arose (kept for the record): I first ran a version with a tier bug (all 2,472 OLiMPiC lines instead of the 1,396 tuning lines); I saw its planted 5% values before writing the bar on 5% copies, and I added min9 and min11 to the grid after seeing min10 and min12. The bar on 5% noise is my judgement, not an earlier number. The printed real-page pool cannot tell the rules apart (the same 20 of 428 for min6 to min15), so "FAR 0.07" quotes that pool and says little about short answers.
- The N2 clean lines are the ablation's tuning and test set (clean OLiMPiC tuning-dev ground truth) and min9 was selected on them: the clean false-flag numbers above are optimistic for that set and are not a held-out estimate.
- Limit to state wherever this rule is described (select.py comment, amendment): the rule catches near-clean copies of eval items. It does NOT show that no eval item leaks; heavy-noise copies (10%, 20% errors), handwritten pages (4.7% caught) and Polish pages (83.9% caught) pass in part.

Not solved: with min9, 56 of 642 clean small lines and 175 of 1,703 real predictions are still flagged. No candidate keeps the miss bound for heavy noise (10%, 20% copies), Polish or handwritten pages; these were outside the bar already. Bar (b) rests on planted copies of single printed systems with my error model. The first real short machine lines will check this rule, and k must not be tuned on them afterwards.

## 4. New measurements for the audit (ops/t178_extra.py, tmp/t178/prep.pkl; planted 5% copies of 300 source systems, 3 copies each)
Miss share of planted copies. Cluster bootstrap = resample the 300 source systems with replacement (4,000 draws), pooled miss share, 95th percentile = upper bound. The first group reuses the grid's copies (mixed substitution, deletion, stray insertion); the other two use the same sources with one error type only (5% rate). Entries with 20-24 grams: 400 of the 3,472 entries (396 OLiMPiC), 94 of the 300 sources.

| noise | rule | miss, 900 copies | cluster up95 | miss, 94 sources with 20-24 grams (up95) | miss, 206 sources with >= 25 grams |
|---|---|---|---|---|---|
| mixed | base 0.25 | 0.019 | 0.028 | 0.057 (0.085) | 0.002 |
| mixed | min9 | 0.034 | 0.046 | 0.085 (0.117) | 0.011 |
| mixed | min10 | 0.044 | 0.058 | 0.110 (0.145) | 0.015 |
| mixed | min11 | 0.064 | 0.080 | 0.145 (0.188) | 0.028 |
| deletion-only | base 0.25 | 0.107 | 0.131 | 0.333 (0.397) | 0.003 |
| deletion-only | min9 | 0.117 | 0.142 | 0.344 (0.408) | 0.013 |
| deletion-only | min10 | 0.119 | 0.144 | 0.351 (0.415) | 0.013 |
| deletion-only | min11 | 0.128 | 0.153 | 0.365 (0.429) | 0.019 |
| substitution-only | base 0.25 | 0.014 | 0.021 | 0.018 (0.032) | 0.013 |
| substitution-only | min9 | 0.044 | 0.057 | 0.096 (0.128) | 0.021 |
| substitution-only | min10 | 0.066 | 0.081 | 0.142 (0.177) | 0.031 |
| substitution-only | min11 | 0.088 | 0.104 | 0.177 (0.216) | 0.047 |

Reading: the cluster bound (min9 0.046, min10 0.058, min11 0.080) is close to the independent Clopper-Pearson bound (0.046, 0.058, 0.084) on my seeds; the audit's own 20-seed run gave 0.073 at min11 and 0.095 for its cluster bootstrap, so the bound moves with the noise draw. Deletion-only copies already miss 10.7% now (up95 0.131 > 0.10) because a deleted note breaks 6 grams each; no k fixes that. Short entries (20-24 grams) carry the cost: 5.7% missed now, 8.5% at min9, 11.0% at min10, 14.5% at min11 (mixed noise, my seeds; the audit's seeds gave 9.1% now and 19.1% at min11, so the noise draw moves these by several points). The noise mix is my choice.

## 5. Residual look (ops/t178_residual.py)
Clean lines flagged with the same-song systems removed: base 86 of 675, min11 35 of 675 (the 34 + 1 above). Same composer+title between the line and every flagging entry (olimpic_work_meta.tsv): 0 of 86 and 0 of 35, so the residual flags are not the same work under another song id. Entries flagging at min11, by set: quartets 110, musicorpus-test 38, Lieder 28, musicorpus-calib 22, Polish 11, OLiMPiC 8 (base: quartets 684, musicorpus-test 357, OLiMPiC 310, musicorpus-calib 254, Lieder 114, Polish 72).

## Could not reproduce / differences
- The 10-13 "0.7% of pages wrongly flagged" (any tool per page): I reproduce the per-prediction 8 of 1,703 (0.47%) only; I did not compute the per-page count.
- T176 reported 119 of 675 for N2 with song mates removed; I get 86 because I remove all systems of the song, not only the tuning-tier ones. The own-entry-only number (362) matches.
- No FAR number exists in the 10-13 decision; the 0.10 bar and the 200-planted-errors-x-3-seeds design come from the 10-16 checker calibration (ops/calibrate_checkers.py), and I applied the bar to the miss share here by the Manager's brief.
- P2 uses 300 sources x 3 seeds = 900 copies per rate, not 200 per type; the sources are tuning lines with >= 20 grams.

## 6. What must change in the code (not done here)
train/select.py, symbolic_clear (line 40-41): it takes max of keys.containment (a ratio) and compares with PSEUDO_LABEL_SYM_THRESHOLD. It must also know the number of shared grams for the pair that reaches the ratio: add a constant (say PSEUDO_LABEL_MIN_SHARED = 9) and flag a pair only if the ratio >= 0.25 AND len(g & eg) >= 9. The max must be taken over pairs that pass both tests (a pair with the highest ratio and 5 shared grams must not hide a pair with ratio 0.26 and 12 shared). firewall/keys.py containment() returns only the ratio, so either a sibling function returning (ratio, shared) is needed or the count is computed in symbolic_clear. Other callers of PSEUDO_LABEL_SYM_THRESHOLD were not checked.

RULE: leak flag only when containment is at least 0.25 and at least 9 interval 6-grams are shared (20-gram floor kept); FAR upper95 0.07; FALSE-FLAG small 56 of 642, large 2 of 33
VERDICT: DRAFT
