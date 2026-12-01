# Hackathon demo rehearsal, 2026-12-01 08:17Z (date -u), model hero1.mix50.s0 step 96,000, beam 8 + bar-sum rerank

Run once, top to bottom, from docs/DEMO.md, by the demo worker. Outputs below are pasted from the terminal, not typed.

Weights: train/runs/hero1.mix50.s0/step_96000.pt, md5 f2d997b6b00e0d05f9d744ca96b68309 (identical to the file on Linz, checked).

## Step 1 (0:00): the failure-class table
```
$ python ops/failure_classes.py   (rows 5 to 14 of the output)
| model | n | mean OMR-NED | errors counted | wrong note | entire measure insert/delete | wrong direction | wrong flag/beam | wrong tuplet | wrong slur | all other |
|---|---|---|---|---|---|---|---|---|---|---|
| homr 0.7.1 (public program) (`homr-0.7.1`) | 1 | 0.2016 | 132,705 | 34.2% | 1.3% | 7.0% | 38.1% | 2.1% | 2.0% | 15.3% |
| copista-28m 1.3.4 (`copista-28m-1.3.4`) | 1 | 0.2841 | 188,418 | 50.9% | 17.2% | 4.5% | 2.9% | 2.3% | 1.7% | 20.4% |
| our SMT control, current decoder path (`smt.matched.lmx.256k.redecode`) | 3 | 0.2566 | 507,666 | 67.5% | 15.9% | 5.3% | 1.7% | 2.1% | 1.8% | 5.7% |
| our SMT with scan damage (`beat1.agepaper`) | 3 | 0.2344 | 457,688 | 70.9% | 10.8% | 5.9% | 1.7% | 2.2% | 2.0% | 6.4% |
| our 7B (batch 4) (`vlm.a3.lmx.bs4`) | 3 | 0.2436 | 476,633 | 76.0% | 6.5% | 5.7% | 1.7% | 2.4% | 2.1% | 5.6% |
| our 50%-mix model, step 96,000, greedy, three starts (`hero1.mix50.s0.step96000` and 2 more starts) | 3 | 0.1525 | 302,289 | 71.0% | 6.9% | 7.8% | 1.5% | 3.1% | 2.3% | 7.3% |
| our 50%-mix model, step 96,000, beam 8 + bar-sum rerank, three starts (`hero1.mix50.s0.step96000.beam8rerank` and 2 more starts) | 3 | 0.1316 | 261,375 | 68.6% | 7.0% | 9.0% | 1.6% | 3.1% | 2.4% | 8.3% |

```

## Step 2 (1:00): the demo page, rebuilt from a fresh decode
```
$ docs/demo_1201/REBUILD.sh <run dir> <new work dir>    (fresh GPU decode of the 15 pictures)
o0930 178 tokens beam 8 + bar-sum rerank pick 0
o0930.twin 178 tokens beam 8 + bar-sum rerank pick 0
o0474 425 tokens beam 8 + bar-sum rerank pick 0
o0474.twin 437 tokens beam 8 + bar-sum rerank pick 0
o0625 349 tokens beam 8 + bar-sum rerank pick 3
o0625.twin 343 tokens beam 8 + bar-sum rerank pick 0
o0255 310 tokens beam 8 + bar-sum rerank pick 6
o0255.twin 316 tokens beam 8 + bar-sum rerank pick 1
o0300 211 tokens beam 8 + bar-sum rerank pick 0
o0300.twin 211 tokens beam 8 + bar-sum rerank pick 0
o1135 356 tokens beam 8 + bar-sum rerank pick 1
o1135.twin 350 tokens beam 8 + bar-sum rerank pick 0
smb__scarlatti__L334K122__L334K122_1-s1 243 tokens beam 8 + bar-sum rerank pick 1
smb__scarlatti__L400K360__L400K360_4-s0 158 tokens beam 8 + bar-sum rerank pick 0
smb__beethoven__sonata05_1__sonata05_1_4-s3 378 tokens beam 8 + bar-sum rerank pick 0
crop00 266 tokens beam 8 + bar-sum rerank pick 0
crop05 256 tokens beam 8 + bar-sum rerank pick 0
crop10 80 tokens beam 8 + bar-sum rerank pick 0
built from /data/nfs/datasets/historical-omr/shared/demo_1201/runs/hero1.mix50.s0.step96000: /data/nfs/ruggsea/historical-omr/docs/demo_1201/page/page.html  /data/nfs/ruggsea/historical-omr/docs/demo_
real	0m36.476s
$ cmp decoded.jsonl of the fresh decode and of the earlier one
DECODE_IDENTICAL (byte for byte)
$ git status docs/demo_1201
(no change: page, fallback and results file are reproduced exactly)
```

Cards on the page, one model start, decode beam 8 + bar-sum rerank, one line at a time (from docs/demo_1201/results_public.json):
```
o0930        olimpic  OMR-NED 0.000 (0 edits / 336 symbols)  tokens 178  conversion ok  at length limit False
o0930.twin   twin     OMR-NED 0.000 (0 edits / 336 symbols)  tokens 178  conversion ok  at length limit False
o0474        olimpic  OMR-NED 0.023 (18 edits / 786 symbols)  tokens 425  conversion ok  at length limit False
o0474.twin   twin     OMR-NED 0.009 (7 edits / 793 symbols)  tokens 437  conversion ok  at length limit False
o0625        olimpic  OMR-NED 0.339 (260 edits / 768 symbols)  tokens 349  conversion ok  at length limit False
o0625.twin   twin     OMR-NED 0.008 (6 edits / 764 symbols)  tokens 343  conversion ok  at length limit False
o0255        olimpic  OMR-NED 0.072 (41 edits / 571 symbols)  tokens 310  conversion ok  at length limit False
o0255.twin   twin     OMR-NED 0.026 (15 edits / 576 symbols)  tokens 316  conversion ok  at length limit False
o0300        olimpic  OMR-NED 0.063 (24 edits / 378 symbols)  tokens 211  conversion ok  at length limit False
o0300.twin   twin     OMR-NED 0.063 (24 edits / 378 symbols)  tokens 211  conversion ok  at length limit False
o1135        olimpic  OMR-NED 0.098 (59 edits / 599 symbols)  tokens 356  conversion ok  at length limit False
o1135.twin   twin     OMR-NED 0.005 (3 edits / 591 symbols)  tokens 350  conversion ok  at length limit False
crop00       pool     no true score  tokens 266  conversion ok  at length limit False
crop05       pool     no true score  tokens 256  conversion ok  at length limit False
crop10       pool     no true score  tokens 80  conversion ok  at length limit False
```
Pooled over the 6 OLiMPiC lines with a true score: 0.117; over their 6 clean drawn twins: 0.016 (printed on the page, labelled a sample, 6 hand-picked lines).
Checks: the fallback file printable.html has 15 pictures inside and no external link (0 http src or href). The words win, beats, SOTA appear in neither the page nor DEMO.md. The page carries the audited sentence and the four notes verbatim.

## Step 3 (2:00): the test beside the demo
```
$ python ops/score_sample.py samples/olimpic_scanned_20_mix50
OMR-NED 0.0997 on 20 lines (sample scorer: no ledger row, not a result)
```
Wall time 1.3 s. Expected line from DEMO.md: OMR-NED 0.0997 on 20 lines. Matches.

## Step 4 (2:30): the trust check
The table of step 1 was regenerated from the result files by the same command (ops/failure_classes.py); the two 50%-mix rows read 0.1525 (greedy) and 0.1316 (rerank), n=3 each, the same as the pick entry of DECISIONS.md (0.1566 / 0.1390 / 0.1618 and 0.1337 / 0.1186 / 0.1424).

## Step 5 (3:00): what it does not show
Read from docs/DEMO.md: homr 0.7.1 0.2016 (one run), development lines, the sealed test set untouched. No new number is needed on this step.

## Open points, none blocks the run
- The six OLiMPiC cards were picked by hand on 11-30 from the results of another model (the 40k quick-test). The page says so; the pooled 0.117 is not a result.
- Card o0625 (0.339): the engraved model output looks right to the eye in the earlier note, but the reason for the large score was written for the 40k model and is not re-checked for this model. DEMO.md tells the speaker to check it by eye before saying why.
- No screen recording exists; the fallback is the printable page plus fallback_run.txt.
- SMB cards are only in the private bundle (CC-BY-NC).
- The 20-line test sample is a development sample: the model and the rerank rule were chosen on the 1,396 lines it comes from.

VERDICT: READY
