# Symbol ratio band [0.97, 1.03]: omission or encoding loss? (2026-11-10, round 2: full 1,396 lines)

Ratio = predicted symbols / ground-truth symbols = (sum numsyms - sum gt_numsyms) / sum gt_numsyms over the 1,396 tuning-dev lines of olimpic-scanned (numsyms in the result JSON is GT plus predicted symbols). Harness 47ede4e5f495926e for every model below.
Scripts (committed copies, run from the repo root): ops/band/{lin_worker,oracle,classes,full,run_all.sh,report}.py; partb.py is the round-1 20-line sample and is superseded. Working files in tmp/band/. Models: oracle.lmx-roundtrip; zeus-olimpic-1.0.lenient; smt.matched.lmx.256k seeds 0-2 (data/runs/lenient/matched.s*); vlm.a3.lmx.lenient seeds 0-2 (data/runs/lenient/vlm.s*; the 7B is LMX, lenient rule). Zeus here emits LMX, not ekern.
Method of the full tables: ops/band/full.py builds the same musicdiff AnnScore for ground truth and prediction as the scorer (DetailLevel.Default), counts symbols by class (note parts split with the formula of AnnNote.notation_size, extras by kind; asserted to add up to AnnScore.notation_size), and takes the alignment (Comparison.annotated_scores_diff, prediction vs ground truth): operations named ins... mean the prediction lacks something (MISSING), del... mean it has something extra (EXTRA), the rest are edits. For all 8 prediction sets the script reproduced ed, numsyms and gt_numsyms of the result JSON on every one of the 1,396 lines (0 differing), and missing + extra + edit equals ED exactly.

## Reading (full set)
1. The oracle is outside the band: a perfect LMX reader scores ratio 0.9607 (LMX) and 0.9008 (kern; 0.9346 on the 1,339 lines that convert). 11 classes with 13,123 of 340,112 ground-truth symbols (3.86% by net class totals over the whole set; the F1 table docs/reviews/format_ceilings_1114.md gives 3.96% per class and per line, the number to quote) are not written at all by the LMX route (directions, pedal marks, dynamics, crescendo, diminuendo, barlines, repeats, ottava, endings, one lyric, tempo); counting every class the oracle loses 3.93%.
2. The raw ratio does not measure omission. SMT seed 0 reaches 0.9811 only because it writes 1.053 times the ground-truth notes and 9.9% (of GT symbols) extra measure content; seeds 1 and 2 sit at 0.9066 and 0.9147, Zeus at 0.9208, the 7B at 0.9086-0.9233. The real shortfalls are tuplets (Zeus 0.536, SMT 0.425, 7B 0.462 of GT), expressions, articulations and grace notes, and notes themselves (Zeus 0.993, 7B 0.989 of GT noteheads).
3. The band measures encoding loss at its lower edge and lets over-production cancel omission inside it. Of the three rules in the table at the end, only the raw band and the ratio divided by the oracle ratio let any model pass, and only one seed of one model (SMT s0, which writes too many notes); the missing/extra proposal is failed by every model because musicdiff counts a wrong note as one missing plus one extra note.

## A. Oracle round trip (no model), tool output
Linearizer: authors' lmx.linearization.Linearizer (data/tools/lmxenv), 1,396 of 1,396 linearised (66 with warnings); delinearized with train/lmx_target.lmx_to_musicxml (lenient); scored with eval/harness.score, names oracle.lmx-roundtrip and oracle.kern-roundtrip, seed s0.
```
{"model": "oracle.lmx-roundtrip", "omr_ned": 0.03183983660958899, "ci95": [0.024161205955781397, 0.04086870872735918], "placeholders": 0, "sum_numsyms": 666869, "sum_gt": 340112, "ratio": 0.9607335230747518, "conversion": {"ok": 1396}, "failed_lines": 0}
{"model": "oracle.kern-roundtrip", "omr_ned": 0.10618679173485708, "ci95": [0.08736829827767194, 0.1260332245933009], "placeholders": 57, "sum_numsyms": 646474, "sum_gt": 340112, "ratio": 0.9007679823117091, "conversion": {"hum2xml": 1324, "to-ekern failed: 1 kern spines": 39, "to-ekern failed: musicxml2hum failed": 18, "converter21": 15}, "failed_lines": 57}
```

## B. Full-set tables (tool output of ops/band/report.py, pasted unchanged)
```
GT symbols 340112; classes with GT>0 and oracle 0: 11; their GT symbols: 13123 = 3.8584%
   extra: direction                4980
   extra: pedalmark                4444
   extra: dynamic                  1780
   extra: crescendo                 569
   extra: diminuendo                532
   extra: barline                   498
   extra: repeat                    160
   extra: ottava                     98
   extra: ending                     54
   lyric                              6
   extra: tempo                       2
oracle classes total 326757; GT minus oracle (all classes) 13355 = 3.9266%

## Per-class symbols (full 1,396 lines); SMT and 7B = mean of seeds 0,1,2; ratio = model / GT
class                                 GT  oracle   O/GT    Zeus   Z/GT      SMT   S/GT       7B  7B/GT
note: pitches (+accidental)        97677   97677  1.000   96584  0.989    99000  1.014    96491  0.988
note: notehead/duration            87525   87525  1.000   86949  0.993    88706  1.013    86586  0.989
note: beams/flags                  75739   75739  1.000   75325  0.995    78463  1.036    75676  0.999
note: tuplets                      22924   22924  1.000   12278  0.536     9744  0.425    10582  0.462
staff groups                       12564   12564  1.000   12564  1.000    12564  1.000    12564  1.000
extra: keysig                       7968    7968  1.000    7820  0.981     7875  0.988     7935  0.996
note: dots                          5589    5575  0.997    5613  1.004     5263  0.942     5631  1.008
note: articulations                 5391    5104  0.947    4537  0.842     4095  0.760     5449  1.011
extra: direction                    4980       0  0.000       0  0.000        0  0.000        0  0.000
extra: slur                         4700    4700  1.000    5285  1.124     4945  1.052     4974  1.058
extra: pedalmark                    4444       0  0.000       0  0.000        0  0.000        0  0.000
extra: clef                         3240    3238  0.999    3234  0.998     3195  0.986     3223  0.995
extra: dynamic                      1780       0  0.000       0  0.000        0  0.000        0  0.000
note: expressions                   1388    1359  0.979    1006  0.725     1085  0.782     1136  0.818
note: grace                         1362    1362  1.000    1032  0.758     1830  1.344     1022  0.750
extra: timesig                       620     720  1.161     692  1.116      676  1.090      748  1.206
extra: crescendo                     569       0  0.000       0  0.000        0  0.000        0  0.000
extra: diminuendo                    532       0  0.000       0  0.000        0  0.000        0  0.000
extra: barline                       498       0  0.000       0  0.000        0  0.000        0  0.000
extra: tremolo                       302     302  1.000     260  0.861      261  0.865      223  0.737
extra: repeat                        160       0  0.000       0  0.000        0  0.000        0  0.000
extra: ottava                         98       0  0.000       0  0.000        0  0.000        0  0.000
extra: ending                         54       0  0.000       0  0.000        0  0.000        0  0.000
lyric                                  6       0  0.000       0  0.000        0  0.000        0  0.000
extra: tempo                           2       0  0.000       0  0.000        0  0.000        0  0.000
note: stem/shape/fill/paren/gap/style       0       0    nan       0    nan        0    nan        0    nan
metadata                               0       0    nan       0    nan        0    nan        0    nan
TOTAL                             340112  326757  0.961  313179  0.921   317702  0.934   312240  0.918

## Per model and seed: ratio = predicted/GT symbols, and alignment ops as share of GT symbols (missing = pred lacks it, extra = pred has too much, edit = substitution)
model            ratio  missing   extra    edit   ED/GT     NED
oracle.lmx      0.9607  5.0310%   1.07%   0.14%   6.24%  0.0318
zeus.lenient    0.9208 27.2172%  19.31%   1.38%  47.91%  0.2494
smt.s0          0.9811 27.2122%  25.31%   1.13%  53.65%  0.2708
smt.s1          0.9066 28.0925%  18.75%   1.17%  48.02%  0.2518
smt.s2          0.9147 26.8985%  18.38%   1.04%  46.31%  0.2419
vlm7b.s0        0.9223 25.8671%  18.07%   0.99%  44.93%  0.2338
vlm7b.s1        0.9233 25.5316%  17.85%   0.91%  44.29%  0.2303
vlm7b.s2        0.9086 29.4653%  20.30%   1.15%  50.92%  0.2668
smt pooled       0.9341   27.40%   20.81%    1.11%
vlm7b pooled     0.9181   26.95%   18.74%    1.02%

## Missing and extra by operation (share of GT symbols), models side by side; SMT and 7B pooled over seeds; top 12 per kind
-- missing
op                           oracle     zeus      smt       7b
noteins                      0.537%  19.803%  19.320%  19.599%
directionins                 1.436%   1.427%   1.417%   1.419%
insbar                       0.557%   1.541%   1.954%   1.548%
pedalmarkins                 1.298%   1.264%   1.235%   1.267%
instuplet                    0.001%   0.780%   0.926%   0.927%
dynamicins                   0.512%   0.509%   0.508%   0.511%
insarticulation              0.086%   0.327%   0.370%   0.218%
slurins                      0.028%   0.329%   0.364%   0.361%
crescendoins                 0.167%   0.166%   0.165%   0.166%
diminuendoins                0.155%   0.156%   0.155%   0.155%
barlineins                   0.145%   0.140%   0.139%   0.139%
tieins                       0.000%   0.224%   0.189%   0.179%
(all ops of kind)            5.031%  27.217%  27.401%  26.955%
-- extra
op                           oracle     zeus      smt       7b
notedel                      0.529%  16.759%  14.343%  15.925%
delbar                       0.503%   1.302%   5.439%   1.483%
slurdel                      0.028%   0.494%   0.377%   0.437%
delbeam                      0.000%   0.229%   0.235%   0.217%
tiedel                       0.000%   0.099%   0.101%   0.134%
delarticulation              0.008%   0.096%   0.071%   0.225%
accidentdel                  0.000%   0.096%   0.068%   0.082%
deltuplet                    0.000%   0.081%   0.061%   0.111%
delexpression                0.004%   0.046%   0.043%   0.053%
dotdel                       0.000%   0.056%   0.035%   0.045%
clefdel                      0.003%   0.022%   0.017%   0.015%
tremolodel                   0.000%   0.020%   0.012%   0.005%
(all ops of kind)            1.075%  19.307%  20.812%  18.744%

## Pass/fail. Oracle LMX ratio 0.9607, oracle missing 5.03%, oracle extra 1.07%; inexpressible 3.86%
(1) ratio in [0.97,1.03]; (2) ratio/0.9607 in [0.97,1.03]; (3) PROPOSAL missing <= 6.86% (inexpressible + 3 points) and extra <= 3%
model            ratio   (1) ratio/orc   (2)  missing   extra   (3)
oracle.lmx      0.9607  FAIL    1.0000  pass    5.03%   1.07%  pass
zeus.lenient    0.9208  FAIL    0.9584  FAIL   27.22%  19.31%  FAIL
smt.s0          0.9811  pass    1.0212  pass   27.21%  25.31%  FAIL
smt.s1          0.9066  FAIL    0.9436  FAIL   28.09%  18.75%  FAIL
smt.s2          0.9147  FAIL    0.9521  FAIL   26.90%  18.38%  FAIL
vlm7b.s0        0.9223  FAIL    0.9600  FAIL   25.87%  18.07%  FAIL
vlm7b.s1        0.9233  FAIL    0.9610  FAIL   25.53%  17.85%  FAIL
vlm7b.s2        0.9086  FAIL    0.9457  FAIL   29.47%  20.30%  FAIL
smt (all 3 seeds)  option 1 FAIL, option 2 FAIL, option 3 FAIL
vlm7b (all 3 seeds)  option 1 FAIL, option 2 FAIL, option 3 FAIL

## Notes per seed: notehead/duration symbols (one per note or rest) over GT, and the note-level and measure-level ops, as share of GT symbols
model          notehead/GT  pitch/GT  noteins  notedel  insbar  delbar
oracle.lmx          1.0000    1.0000    0.54%    0.53%   0.56%   0.50%
zeus.lenient        0.9934    0.9888   19.80%   16.76%   1.54%   1.30%
smt.s0              1.0533    1.0546   19.15%   14.36%   1.82%   9.92%
smt.s1              0.9853    0.9847   20.03%   14.91%   2.06%   2.71%
smt.s2              1.0019    1.0013   18.78%   13.75%   1.97%   3.69%
vlm7b.s0            0.9962    0.9950   18.52%   15.28%   1.52%   1.57%
vlm7b.s1            0.9962    0.9934   18.17%   15.01%   1.55%   1.53%
vlm7b.s2            0.9754    0.9752   22.11%   17.48%   1.58%   1.34%
```

## Notes on the tables
- Inexpressible share: 13,123 of 340,112 = 3.8584% (the 11 classes listed; the auditor's figure, reproduced). The 5.0% of round 1 came from a 20-line sample and is withdrawn; the sentence that SMT's remaining gap is omission is withdrawn too (the sample ratio 0.893 for seed 0 does not hold on the full set, 0.981).
- Auditor's "SMT writes about 2.1% too many notes": not reproduced as stated. Noteheads over GT are 1.053 (s0), 0.985 (s1), 1.002 (s2); mean 1.013 (pitches 1.014 pooled). The over-production is one seed (s0), +5.3% notes and +9.9% extra-measure content (delbar); a pooled 2.1% would need another definition, which I could not identify.
- Missing and extra are huge for every model (25-29% and 18-25% of GT symbols) because musicdiff has no note substitution: a wrong note is one noteins plus one notedel (noteins 18-22%, notedel 14-17% of GT symbols). Missing minus extra is the net shortfall; neither alone is omission. Oracle: missing 5.03% (3.86 inexpressible plus 1.17 from dropped dots/articulations/expressions and the timesig/bar differences), extra 1.07%.
- Option 3 as the coordinator proposed it (missing <= inexpressible + 3 points = 6.86%, extra <= 3%) is a proposal, and it fails every model by a wide margin (the best missing share is 25.5%), so as written it separates nothing. A bound on the net (missing minus extra) or on notehead count instead of on alignment ops would be needed; not computed here.
- Pass/fail per model is in the last table of B; a model "passes" a rule only if all three seeds do (SMT and 7B lines at the bottom). Each seed is one decode; Zeus and the oracle are single runs.
