# Symbol ratio band [0.97, 1.03]: omission or encoding loss? (2026-11-10)

Ratio = (sum numsyms - sum gt_numsyms) / sum gt_numsyms over the 1,396 tuning-dev lines of olimpic-scanned (numsyms in the result JSON is GT plus predicted symbols, so this equals predicted/GT).
Scripts: tmp/band/{lin_worker,oracle,classes,partb}.py (untracked). Note: Zeus here emits LMX (key `lmx` in its pred file), not ekern; the kern oracle is the route of our kern arms, not Zeus's.

## Reading
1. The oracle itself is outside the band: LMX round trip of the ground truth scores ratio 0.9607 (OMR-NED 0.0318, 0 of 1,396 lines fail); kern round trip 0.9008 (NED 0.1062, 57 lines fail; 0.9346 on the 1,339 that convert).
2. Missing classes in LMX output, from the 20-line table: direction, pedalmark, dynamic, crescendo, diminuendo, barline, repeat, ottava, all 0.000 even in the oracle (245 of 4,910 GT symbols, 5.0%); the Linearizer/Delinearizer cannot express them. The rest of the model gap (Zeus 0.946, SMT s0 0.893 vs oracle 0.949 on the 20 lines) is real omission: tuplets for SMT s0 (0.340), expressions, slurs, grace notes.
3. The band measures mostly encoding loss at its lower edge: a perfect LMX reader scores 0.961, so a model at 0.92 omits about 0.045 of GT symbols, not 0.08; the band as written cannot be passed by an LMX model that reads everything. Fixed band would need to be centred on the oracle (about 0.96), or the ratio computed on classes LMX can express.

## A. Oracle round trip (no model), tool output
Linearizer: authors' lmx.linearization.Linearizer (data/tools/lmxenv), 1,396 of 1,396 linearised (66 with warnings); delinearized with train/lmx_target.lmx_to_musicxml (lenient); scored with eval/harness.score, names oracle.lmx-roundtrip and oracle.kern-roundtrip, seed s0.
```
{"model": "oracle.lmx-roundtrip", "omr_ned": 0.03183983660958899, "ci95": [0.024161205955781397, 0.04086870872735918], "placeholders": 0, "sum_numsyms": 666869, "sum_gt": 340112, "ratio": 0.9607335230747518, "conversion": {"ok": 1396}, "failed_lines": 0}
{"model": "oracle.kern-roundtrip", "omr_ned": 0.10618679173485708, "ci95": [0.08736829827767194, 0.1260332245933009], "placeholders": 57, "sum_numsyms": 646474, "sum_gt": 340112, "ratio": 0.9007679823117091, "conversion": {"hum2xml": 1324, "to-ekern failed: 1 kern spines": 39, "to-ekern failed: musicxml2hum failed": 18, "converter21": 15}, "failed_lines": 57}
```
Reference, same ratio formula from the result JSONs (script output of the sum over pages): Zeus strict 0.9157 (7 placeholders), SMT-256k seeds 0.9811 / 0.9066 / 0.9147. The brief's 0.921 for Zeus is not what the JSON gives; 0.9157 is.

## B. Symbols by class, 20 lines (every 70th tuning page in manifest order)
Counts from musicdiff's own AnnScore (DetailLevel.Default, as the scorer); the note component parts are split with the formula of AnnNote.notation_size and asserted to add up to AnnScore.notation_size for every file. Zeus re-converted with the lenient rule; SMT-256k s0 from data/runs/lenient/matched.s0 XML; no prediction missing.
```
pages: ['o0000', 'o0071', 'o0142', 'o0212', 'o0287', 'o0357', 'o0429', 'o0502', 'o0573', 'o0647', 'o0726', 'o0799', 'o0871', 'o0950', 'o1020', 'o1090', 'o1160', 'o1232', 'o1302', 'o1372'] missing predictions: {}
class                                          GT  Oracle   O/GT   Zeus   Z/GT  SMT s0   S/GT
note: pitches (+accidental)                  1402    1402  1.000   1394  0.994    1411  1.006
note: notehead/duration                      1242    1242  1.000   1236  0.995    1252  1.008
note: beams/flags                            1058    1058  1.000   1056  0.998    1028  0.972
note: tuplets                                 382     382  1.000    404  1.058     130  0.340
staff groups                                  180     180  1.000    180  1.000     180  1.000
extra: keysig                                 120     120  1.000    116  0.967     120  1.000
extra: direction                               97       0  0.000      0  0.000       0  0.000
extra: pedalmark                               88       0  0.000      0  0.000       0  0.000
extra: slur                                    81      81  1.000     74  0.914      76  0.938
note: dots                                     60      58  0.967     58  0.967      60  1.000
note: articulations                            51      51  1.000     54  1.059      48  0.941
extra: clef                                    50      50  1.000     50  1.000      50  1.000
extra: dynamic                                 27       0  0.000      0  0.000       0  0.000
note: expressions                              21      19  0.905      8  0.381      18  0.857
extra: crescendo                               13       0  0.000      0  0.000       0  0.000
extra: diminuendo                              10       0  0.000      0  0.000       0  0.000
extra: timesig                                  8      12  1.500     12  1.500       8  1.000
note: grace                                     6       6  1.000      2  0.333       4  0.667
extra: barline                                  6       0  0.000      0  0.000       0  0.000
extra: ottava                                   4       0  0.000      0  0.000       0  0.000
extra: repeat                                   4       0  0.000      0  0.000       0  0.000
metadata                                        0       0    nan      0    nan       0    nan
note: stem/shape/fill/paren/gap/style           0       0    nan      0    nan       0    nan
TOTAL                                        4910    4661  0.949   4644  0.946    4385  0.893
```
Caveats: 20 lines (4,910 GT symbols), one seed per model; direction/pedal are zero for every model including the oracle, so those classes say nothing about reading, only about the format. timesig 12 vs 8 appears in the oracle too (cause not investigated).

Correction by the project session (2026-11-10): the worker's Zeus 0.9157 is the old-hash result (data/eval/results/zeus-olimpic-1.0, harness 6150e6e2, strict, 7 placeholders). Under the current harness 47ede4e5f495926e (data/eval/results/zeus-olimpic-1.0.lenient) the pooled ratio is 0.9208, the number used in the Part G table. Oracle LMX 0.9607 relative to which: Zeus 0.958, SMT-256k pooled 0.934/0.9607 = 0.972, 7B 0.918/0.9607 = 0.956 (ratio of ratios; proposal only, not in the rule).
