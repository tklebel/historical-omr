# Do homr's errors complement ours? (2026-11-30)

Question (Ruggero, 21:50Z): "sometimes homr is getting things wrong but differently from us, idk if that can be useful". CPU only, nothing trained, frozen scorer and its stored per-line results untouched.

## Inputs (exact paths, n = 1,396 OLiMPiC scanned tuning lines, one start each)
- Per-line scores (ed, numsyms per line) from data/eval/results/ under /data/nfs/ruggsea/historical-omr: musvit40k.ft/olimpic-scanned.tuning.s1.json (0.1752), beat2.agerender/olimpic-scanned.tuning.json (round C start 0, 0.1967), homr-0.7.1/olimpic-scanned.tuning.json (0.2016).
- Pooling is the scorer's: sum of edit distance over sum of symbols (eval/harness.py _ned). Each model reproduces to 4 decimals from the stored per-line numbers (0.1752, 0.1967, 0.2016). A picked line carries the symbol count of the model picked.
- Predictions: musvit /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s1/pred/olimpic-scanned.tuning.jsonl (LMX); round C /data/nfs/ruggsea/historical-omr/train/runs/beat2.agerender.s0/pred/olimpic-scanned.tuning.jsonl (LMX); homr 0.7.1 MusicXML /data/nfs/ruggsea/historical-omr/data/tmp_t37/out_homr/ (1,395 files; the missing line is the crash scored as 1.0), linearized to plain LMX with the lmx package by ops/complement_linearize.py (3 of 1,395 files fail to linearize, so homr has no LMX on 4 lines and is never picked there).
- Splits: tuplet = true score has a time-modification (314 lines); width = image width in pixels (98 lines <= 1,024, 1,298 wider).
- Code: ops/complement_oracle.py (step 1), ops/complement_select.py (step 2), ops/complement_union.py (step 3), ops/lmx_rewards_145.py (Alina's rules, copied from origin/exp/138-grpo, which already has the dotted-tuplet fix: duration = base x (2 - 1/2^dots) x ratio).

## 1. Oracle (best line chosen with the true score; an upper bound, not a method)
```
n lines 1396 tuplet 314 wide 1298
musvit reported 0.1752 pooled 0.1752
roundC reported 0.1967 pooled 0.1967
homr reported 0.2016 pooled 0.2016

select by min per-line ratio
| row | all | tuplet | no tuplet | width<=1024 | width>1024 |
| musvit | 0.1752 | 0.3402 | 0.1067 | 0.1064 | 0.1801 |
| roundC | 0.1967 | 0.3340 | 0.1399 | 0.1547 | 0.1996 |
| homr | 0.2016 | 0.2785 | 0.1691 | 0.1560 | 0.2047 |
| oracle(musvit,homr) | 0.1117 | 0.1885 | 0.0786 | 0.0942 | 0.1129 |
| oracle(musvit,roundC) | 0.1244 | 0.2347 | 0.0781 | 0.0883 | 0.1270 |
| oracle(roundC,homr) | 0.1210 | 0.1935 | 0.0900 | 0.1134 | 0.1215 |
| oracle(all three) | 0.0909 | 0.1505 | 0.0653 | 0.0851 | 0.0913 |

select by min per-line ed
| row | all | tuplet | no tuplet | width<=1024 | width>1024 |
| musvit | 0.1752 | 0.3402 | 0.1067 | 0.1064 | 0.1801 |
| roundC | 0.1967 | 0.3340 | 0.1399 | 0.1547 | 0.1996 |
| homr | 0.2016 | 0.2785 | 0.1691 | 0.1560 | 0.2047 |
| oracle(musvit,homr) | 0.1110 | 0.1867 | 0.0786 | 0.0942 | 0.1122 |
| oracle(musvit,roundC) | 0.1244 | 0.2347 | 0.0781 | 0.0883 | 0.1270 |
| oracle(roundC,homr) | 0.1208 | 0.1931 | 0.0900 | 0.1129 | 0.1214 |
| oracle(all three) | 0.0908 | 0.1502 | 0.0653 | 0.0851 | 0.0912 |

outright wins (min per-line NED, 3 models; ties to first): {'musvit': 766, 'roundC': 432, 'homr': 198}
musvit better than homr 1057 worse 339 tie 0 | pearson 0.408 spearman 0.375
musvit better than roundC 698 worse 511 tie 187 | pearson 0.528 spearman 0.615
roundC better than homr 970 worse 426 tie 0 | pearson 0.427 spearman 0.344
```
Reading: the models fail on different lines. musvit and homr per-line scores correlate at 0.41 (musvit and round C 0.53, a family resemblance). The best-of-two of musvit and homr is 0.1117 against 0.1752 alone. homr beats musvit on tuplet lines alone (0.2785 against 0.3402) and loses on ordinary lines (0.1691 against 0.1067); the oracle gain is largest on tuplet lines (0.3402 to 0.1885).

## 2. Selector without training
Rule (a): per line, count bar-sum violations (train/lmx_rewards.py bar_sum: each inner bar must be filled on every staff and not overfull) in the LMX of each candidate; take the candidate with fewest, ties to musvit (then round C, then homr). (a') adds tie-pitch violations. (b) as written: if round C and homr are closer to each other (token edit distance of the LMX) than either is to musvit, take the one of the two with fewer violations, else musvit; this fires on 4 lines only. (b2) medoid: the candidate with least summed distance to the other two. (a+b): fewest violations, medoid breaks ties. (c) model log-probability: not stored in the pred folders, skipped.
Violation counts on the lines: musvit 274, round C 283, homr 347 of 1,396. On musvit's own lines, those with a violation score 0.298 and those without 0.107, so the rule carries information.

Base musvit.ft.s1 (0.1752):
```
lines with a bar-sum violation: {'musvit': 274, 'roundC': 283, 'homr': 347} no LMX: {'musvit': 0, 'roundC': 0, 'homr': 4}
(b) pair-agree lines: 4

| selector | all | tuplet | no tuplet | width<=1024 | width>1024 | picks musvit/roundC/homr |
|---|---|---|---|---|---|---|
| musvit alone | 0.1752 | 0.3402 | 0.1067 | 0.1064 | 0.1801 | 1396/0/0 |
| (a) bar-sum, musvit|homr | 0.1505 | 0.2667 | 0.1015 | 0.1056 | 0.1537 | 1237/0/159 |
| (a) bar-sum, musvit|roundC | 0.1628 | 0.3153 | 0.0994 | 0.1088 | 0.1666 | 1261/135/0 |
| (a) bar-sum, all three | 0.1435 | 0.2517 | 0.0979 | 0.1084 | 0.1460 | 1200/128/68 |
| (a') bar-sum+tie, musvit|homr | 0.1567 | 0.2704 | 0.1089 | 0.1205 | 0.1592 | 1077/0/319 |
| (a') bar-sum+tie, all three | 0.1521 | 0.2598 | 0.1066 | 0.1242 | 0.1540 | 1039/176/181 |
| (b) pair agree -> fewer violations of roundC|homr | 0.1737 | 0.3358 | 0.1066 | 0.1017 | 0.1788 | 1392/4/0 |
| (b2) medoid of three | 0.1597 | 0.2839 | 0.1077 | 0.1139 | 0.1629 | 861/535/0 |
| (a+b) fewest violations, medoid breaks ties | 0.1326 | 0.2141 | 0.0978 | 0.1075 | 0.1343 | 786/542/68 |

gain over musvit alone (positive is better), 95 percent song-bootstrap interval, 100 songs:
| (a) bar-sum, musvit|homr | 0.0247 | [0.0046, 0.0562] |
| (a) bar-sum, all three | 0.0317 | [0.0118, 0.0635] |
| (b2) medoid of three | 0.0155 | [-0.0015, 0.0353] |
| (a+b) fewest violations, medoid breaks ties | 0.0427 | [0.0145, 0.0783] |
```

Robustness: same selectors with the other start of the same recipe, musvit40k.ft.s0 (0.2096 alone), stored predictions /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s0/pred/olimpic-scanned.tuning.jsonl:
```
lines with a bar-sum violation: {'musvit': 301, 'roundC': 283, 'homr': 347} no LMX: {'musvit': 0, 'roundC': 0, 'homr': 4}
(b) pair-agree lines: 2

| selector | all | tuplet | no tuplet | width<=1024 | width>1024 | picks musvit/roundC/homr |
|---|---|---|---|---|---|---|
| musvit alone | 0.2096 | 0.4567 | 0.1107 | 0.1303 | 0.2152 | 1396/0/0 |
| (a) bar-sum, musvit|homr | 0.1785 | 0.3563 | 0.1051 | 0.1303 | 0.1819 | 1248/0/148 |
| (a) bar-sum, musvit|roundC | 0.1886 | 0.3934 | 0.1054 | 0.1267 | 0.1930 | 1240/156/0 |
| (a) bar-sum, all three | 0.1710 | 0.3303 | 0.1050 | 0.1266 | 0.1741 | 1187/149/60 |
| (a') bar-sum+tie, musvit|homr | 0.1805 | 0.3433 | 0.1130 | 0.1363 | 0.1836 | 1061/0/335 |
| (a') bar-sum+tie, all three | 0.1727 | 0.3182 | 0.1122 | 0.1327 | 0.1755 | 1004/220/172 |
| (b) pair agree -> fewer violations of roundC|homr | 0.2085 | 0.4567 | 0.1090 | 0.1303 | 0.2141 | 1394/2/0 |
| (b2) medoid of three | 0.1698 | 0.3106 | 0.1113 | 0.1349 | 0.1723 | 792/604/0 |
| (a+b) fewest violations, medoid breaks ties | 0.1469 | 0.2402 | 0.1073 | 0.1286 | 0.1481 | 748/588/60 |

gain over musvit alone (positive is better), 95 percent song-bootstrap interval, 100 songs:
| (a) bar-sum, musvit|homr | 0.0311 | [0.0071, 0.0666] |
| (a) bar-sum, all three | 0.0387 | [0.0112, 0.0789] |
| (b2) medoid of three | 0.0398 | [0.0089, 0.0812] |
| (a+b) fewest violations, medoid breaks ties | 0.0628 | [0.0184, 0.1155] |
```

## 3. Measure-level union
Start from musvit; each inner bar that breaks the bar-sum rule is replaced by the same-numbered bar of the first of round C, homr (only if that candidate has the same bar count as musvit) whose bar passes; staff and voice state is written out at each bar start so the splice reads on its own. 198 lines get at least one replaced bar (283 bars), all convert to MusicXML, scored with the frozen comparison (musicdiff + harness._parse_csv, no ledger). Of the 198 spliced lines, 146 score better than musvit's own line, 49 worse, 3 equal.
| selector | all | tuplet | no tuplet | width<=1024 | width>1024 |
|---|---|---|---|---|---|
| bar union (musvit base) | 0.1610 | 0.3079 | 0.0994 | 0.1057 | 0.1649 |
It gains 0.0142 over musvit alone but is worse than choosing whole lines (0.1505 to 0.1435 with the same rule): the whole-line choice also repairs bars the rule cannot flag. Splices may add their own errors at bar joins; not examined.

## Caveats
- One start per model; musvit.ft.s1 is the better of two starts (the s0 table shows the gain is not an artefact of the lucky start, it is larger there).
- Nine selectors were tried on the tuning lines; the pre-stated one is (a). The pick of one selector must be confirmed on a fresh set (OLiMPiC confirm needs the three models' predictions there, not done; confirm looks are counted).
- The rule has a 2.7% false-alarm rate on true scores (lmx_rewards docstring, 14,390 true scores), so a correct line is occasionally swapped for a wrong one.
- homr must run per line (CPU, about minutes per page) next to our decoder, so a selector means shipping two readers.
- Tuning set, not a claim: selector scores are development numbers, not audited.

VERDICT: yes, a selector is worth building. A no-training rule (bar-sum violations, ties to musvit) lifts musvit from 0.1752 to 0.1505 with homr (gain 0.0247, song-bootstrap interval 0.005 to 0.056) and to 0.1435 with homr and round C (gain 0.0317); adding a medoid tie-break gives 0.1326 (gain 0.0427). All clear the 0.010 bar; the other start of musvit gives larger gains. Confirm on OLiMPiC confirm before any claim.


## Addendum (22:20Z): tuplet-based selectors, OLiMPiC (lead's request after Mathias's error atlas)
Mathias's atlas (docs/reviews/error_atlas_lines_1130.tsv, branch exp/error-anatomy, on main): of musvit s0's wrong true notes on OLiMPiC 79% are right in homr, 6,005 of them lost tuplets. Check: its per-line OMR-NED matches the numbers I use for musvit s1, musvit s0, round C and homr within 0.00005 on all 1,396 lines.
Rules (code ops/complement_tuplet.py; tuplet token = a ratio word such as 3in2 in the LMX): T1 take homr when its LMX has more tuplet tokens than musvit's (ties musvit); T2 take homr only when musvit has no tuplet token, homr has one, and homr's bar-sum violations are no more than musvit's; T2+bar-sum is T2, then the plain bar-sum rule on the other lines. Lines where musvit s1 has no tuplet token and homr does: 61 (60 of them true tuplet lines).
Base musvit40k.ft.s1 (0.1752):
```
lines 1396 tuplet 314 | lines where musvit has no tuplet token but homr does: 61 | of those true tuplet lines: 60
| selector | all | tuplet lines | other lines | picks musvit/roundC/homr |
|---|---|---|---|---|
| musvit | 0.1752 | 0.3402 | 0.1067 | 1396/0/0 |
| round C alone | 0.1967 | 0.3340 | 0.1399 | 0/1396/0 |
| homr alone | 0.2016 | 0.2785 | 0.1691 | 0/0/1396 |
| bar-sum, musvit|homr | 0.1505 | 0.2667 | 0.1015 | 1237/0/159 |
| bar-sum, all three | 0.1435 | 0.2517 | 0.0979 | 1200/128/68 |
| T1 more tuplet tokens wins, musvit|homr | 0.1379 | 0.2101 | 0.1067 | 1315/0/81 |
| T1 more tuplet tokens wins, all three (ties musvit) | 0.1452 | 0.2010 | 0.1210 | 1253/89/54 |
| T2 homr if musvit has no tuplet, homr has, homr bar-sum <= musvit | 0.1388 | 0.2134 | 0.1067 | 1336/0/60 |
| T2 incl. round C: first of roundC, homr with tuplet, bar-sum <= musvit | 0.1375 | 0.1982 | 0.1112 | 1319/40/37 |
| T2 then bar-sum elsewhere | 0.1327 | 0.2056 | 0.1015 | 1204/0/192 |
```
Base musvit40k.ft.s0 (0.2096):
```
lines 1396 tuplet 314 | lines where musvit has no tuplet token but homr does: 115 | of those true tuplet lines: 114
| selector | all | tuplet lines | other lines | picks musvit/roundC/homr |
|---|---|---|---|---|
| musvit | 0.2096 | 0.4567 | 0.1107 | 1396/0/0 |
| round C alone | 0.1967 | 0.3340 | 0.1399 | 0/1396/0 |
| homr alone | 0.2016 | 0.2785 | 0.1691 | 0/0/1396 |
| bar-sum, musvit|homr | 0.1785 | 0.3563 | 0.1051 | 1248/0/148 |
| bar-sum, all three | 0.1710 | 0.3303 | 0.1050 | 1187/149/60 |
| T1 more tuplet tokens wins, musvit|homr | 0.1478 | 0.2348 | 0.1107 | 1249/0/147 |
| T1 more tuplet tokens wins, all three (ties musvit) | 0.1505 | 0.2065 | 0.1266 | 1179/145/72 |
| T2 homr if musvit has no tuplet, homr has, homr bar-sum <= musvit | 0.1506 | 0.2446 | 0.1107 | 1284/0/112 |
| T2 incl. round C: first of roundC, homr with tuplet, bar-sum <= musvit | 0.1459 | 0.2161 | 0.1161 | 1262/87/47 |
| T2 then bar-sum elsewhere | 0.1452 | 0.2391 | 0.1052 | 1178/0/218 |
```
Reading: the tuplet rule beats the bar-sum rule on OLiMPiC (0.1379 against 0.1505 with homr alone as the partner) and leaves non-tuplet lines at musvit's score; adding the bar-sum rule on top gives 0.1327. The gain is concentrated on tuplet lines (0.3402 to 0.2101). It is a rule that exploits the known OLiMPiC weakness of our models, so it needs the SMB check below.
SMB dev2: NOT DONE. homr 0.7.1 predictions and its per-line result file for smb-dev2.tuning, and round C's SMB predictions, are not on any path I can read (runs/homr-0.7.1 holds only the OLiMPiC confirm part; data/eval/results/homr-0.7.1 has no smb file); asked Mathias and the lead for the paths. The same script runs on SMB once they exist: python ops/complement_tuplet.py data/eval/smb-dev2/manifest.jsonl <musvit result> <roundC result> <homr result> <musvit jsonl> <roundC jsonl> <homr LMX jsonl>.
