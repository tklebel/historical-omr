# Plan: beat homr on the OLiMPiC scanned set by 2026-11-30

Written 2026-11-24 ~15:00Z for the Manager (D-2026-11-24-r, Ruggero: "why is it not grinding to reach sota in omr? It should by this week"). Every number below is read from a file named beside it. Estimates are marked "estimate". Nothing here has been run yet except the CPU diagnosis in section 2.
Scores are OMR-NED on the tuning-dev set (OLiMPiC scanned, 1,396 lines, 100 songs; lower is better), harness hash 47ede4e5 unless stated. n = number of random starts.

## 1. Correction to the numbers in the Manager's note

The 0.3376 figure is the SMT model trained for 40,000 steps (LMX, n=5). It is not our best. Our best, from `data/eval/results/*/olimpic-scanned.tuning*.json`:

| model | data | steps | n | mean | each start | hash |
|---|---|---|---|---|---|---|
| Qwen2.5-VL-7B, LoRA, LMX (`vlm.a3.lmx.bs4`) | 8,000 OLiMPiC lines | 2,000 (6.4 H100-h) | 3 | 0.2436 | 0.2338 / 0.2303 / 0.2668 | 47ede4e5 |
| SMT both formats (`f3.256k.both`) | 8,000 | 256,000 (6.4 H100-h) | 3 | 0.2517 | 0.2562 / 0.2536 / 0.2454 | 47ede4e5 |
| SMT LMX (`smt.matched.lmx.256k`) | 8,000 | 256,000 (6.2 H100-h) | 3 | 0.2548 | 0.2708 / 0.2518 / 0.2419 | 47ede4e5 |
| Zeus as released (`zeus-olimpic-1.0.lenient`) | their 15,014 | their 500 epochs | 1 | 0.2494 | | 47ede4e5 |
| SMT LMX 40k steps (`format.olimpic8k.lmx`) | 8,000 | 40,000 | 5 | 0.3376 | | a54b911a |
| homr 0.7.1 | none (as released) | | 1 (deterministic) | 0.2016 (CI 0.182-0.221) | | 47ede4e5 |

So the gap to beat is 0.042 (7B) to 0.053 (SMT), not 0.14. Start-to-start spread of one recipe is 0.015-0.02, so one run cannot show a gain under 0.04. homr has no score on the confirmation set yet (`data/eval/confirm_access.jsonl` has no homr line): that look is a baseline look and is row P3.

What moved the score so far: 40,000 to 256,000 steps (0.338 to 0.255, SMT LMX). What did not: format after 256k steps (0.25-0.26 for all three), model family at 8,000 lines (7B 0.244, SMT 0.252-0.255, Zeus 0.249), PDMX piano lines (0.78-0.82).

## 2. Cause of the gap, measured on CPU today (`ops/gap_by_length.py`, output `docs/reviews/gap_by_length_1124.txt`)

Per line, errors divided by symbols in the true answer (not the headline measure, so only compare rows inside this table). Lines split in thirds by symbol count (cut 182 and 266; 474, 458, 464 lines):

| model | short third | middle | long third |
|---|---|---|---|
| homr (1 run) | 0.282 | 0.353 | 0.432 |
| 7B LoRA (3 starts) | 0.255 | 0.357 | 0.557 |
| SMT LMX 256k (3 starts) | 0.315 | 0.379 | 0.569 |

Metric of this table: the per-line value in `ops/gap_by_length.py` is edits divided by the number of symbols in the true answer (`ed / gt_numsyms`), averaged over the lines of a third; it is not the headline OMR-NED (pooled), so only compare rows inside the table. For the 7B the whole gap sits in the longest third; for SMT it does not: SMT also loses in the short third (0.3154 against homr 0.2819) and the middle third (0.3788 against 0.3531); its gap splits 70% long, 17% short, 13% middle. On short lines the 7B is already better than homr. Averaged over the three thirds, the 7B is 0.034 worse than homr in this measure; the long third adds 0.042 to that, the middle adds 0.001, and the short third takes 0.009 away. Error classes (summed over the 1,396 lines, mean over starts): SMT writes 25,144 "entire measure inserted or deleted" errors, 7B 10,310, homr none in its top 8; "wrong note" is 114k (SMT), 121k (7B), 45k (homr). Also 31% (SMT) and 28% (7B) of lines have more than half their symbols wrong, against 16% for homr.

Candidate causes, ordered by what the files say. None is proven; the runs below test them one at a time.
1. Long dense lines are read at too low resolution: tuning images have a median size of 2,857.5 x 822 px (all 1,396 images; the 3,456 x 1,012 of the first draft of this plan came from the first 200 images only and is wrong); at height 256 the median width is 982 px (10th to 90th percentile 859-1,165), and in the longest third of lines (more than 266 symbols) about 3 px per symbol (median 2.96, measured with ops/s4_token_count.py's sibling check on the manifests); both models shrink to 256 px high, which makes the staff-line gap about 8.5 px (comment in `train/train_smt.py` line 126). Correction after the cold audit (11-24): the 7B does NOT read at full size. `train/train_vlm.py` line 45 imports `load_image` from `train_smt`, so it also uses HEIGHT 256, and its manifests say height 256 (13 manifests checked). Resolution is therefore not excluded as a cause for either model. The two models failing the same way is what one would expect if both are limited by the same 256 px input.
2. Too few steps for dense lines: SMT 40k to 256k gave 0.085. The 7B has had only 2,000 LoRA steps. No run has gone past 256k.
3. Clean renders only: every run in the table has `age: none` (manifests). The one aged run (stage 1c, PDMX piano lines) did not move because the content was wrong, so scan damage on the right content has not been tested.
4. Lines drift: "entire measure inserted or deleted" is a decoding failure of long outputs. Beam search, a repetition guard or a length check at decode time costs no training. Not tried (T107 is dated 2027-01).

## 3. Runs (rows), GPU-hours, queues

Common to every run: SMT 10.9M parameters, LMX target, batch 16, learning rate 1e-4, height 256 unless the row changes it, the 8,000 OLiMPiC lines of `olimpic-synthetic-lmx` unless the row changes it. Control for all SMT runs: the n=3 mean of `smt.matched.lmx.256k`, 0.2548 (SD 0.0148; starts 0.2708 / 0.2518 / 0.2419). Start 0 (0.2708) is the worst of the three, so it is not used as the bar. Rule (changed after the audit): a single-start result counts as a signal only if it is below about 0.225 (the mean minus 0.03, about two SD); between 0.225 and 0.26 it is noise at n=1; round B takes forward only signals. For the 7B the control is 0.2436 (range 0.2303-0.2668); signal below about 0.21. H100-hours per run from manifests: 6.2 for 256k steps. Before any submit: pick-lane, fresh A07 stamp (T17), experiment issue filed (research-process rule), manifest per run, model copied out with md5, confidence note.

Queues from `pick-lane.sh --gpus 1` at 2026-11-24 14:10Z, asked with the real limits (8 h, 14 h, 20 h and 24 h all gave the same answer): Linz H100 earliest 2026-11-25T00:24Z, Vienna H100 2026-11-26T01:35Z, GSC1 idealab H200 (suspendable, 24 h) 2026-11-30T09:22Z, GSC1 idealab_cs2 not before 2048. The idle QoS allows 24 h per job (sacctmgr at Linz). Innsbruck and Leonardo down (not retried). These are estimates for one 8-hour single-card job; longer or multi-card jobs may start later. Artemis cards 0 and 1 hold two vLLM workers of user ruggsea running 14 days (not ours to touch without knowing whose); cards 2 and 3 show 0 MiB and no `luna` process holds a card, so by the ownership file they are ours; they are L40S 46 GB and I have no speed number for them (T143).

Screen (round A, submit tonight to Linz; one start each, start 0 so each pairs with the control):

| row | run | tests | GPU-h (H100) | expected change and why |
|---|---|---|---|---|
| P2 | decode only, no training: beam 4 / repetition guard on the saved `matched.s0..s2` weights (on artemis, md5 checked) | cause 4 | about 1 total (scoring 245 s per set) | 0 to 0.02 (estimate). If measure-skip errors fall, the SMT long-line failure is partly decoding. |
| P3 | homr on confirmation-dev (CPU, one look) | the bar | 0 | gives the number to beat on the sealed protocol |
| S1 | scan damage on all lines (`train/degrade.py` mode `page`, `--age page --age-share 1.0`; one recipe, no fallback), 256k steps | cause 3 | 6.2 | 0.01 to 0.04 (estimate). Zeus paper: SER 59.9 to 17.7 with damage, but Zeus-as-released with damage scores 0.249, the same as our clean runs, so I do not count on the upper end. |
| S2 | height 384 (2.25 times the pixels), 256k steps | cause 1 | about 14 (estimate; speed not measured) | 0.01 to 0.03 (estimate) if the long-line loss is detail. |
| S3 | resume the saved `matched.s0` model (optimizer state is in last.pt: keys model, opt, w2i, step; learning rate is constant, so the resumed run is the same run continued) from step 256,000 to 512,000, in a copy of the folder | cause 2 | 6.2 (the 256k part is already paid) | 0.01 to 0.03 (estimate); the 40k-to-256k step gave 0.085, so the curve is not flat at 256k as far as two points show. |
| S4 (RELEASED; first try 221593 ran out of memory at step ~60; rerun with micro-batch 1 and accumulation to the same 16 lines, the only change, 11-24) | 7B LoRA at height 512 (`OMR_SMT_HEIGHT=512`, the 7B imports the same constant), 2,000 steps, start 0, compared with the 7B control (mean 0.2436, range 0.2303-0.2668, n=3) | cause 1 on the best family | **about 30 H100-h measured, not 6.4**: the 6.4 was scaled from the height-256 run and missed the 4x image tokens (1,260 per tuning line at 512 against 315). Measured in the failed try: 52-60 s per step at micro-batch 2 and a peak of 82 GiB, so 2,000 steps need about 30 h over two 24 h windows (the second window resumes from the saved model and optimizer state). Early stop written first: mean step time over steps 21-60 above 70 s or a peak above 88 GiB = stop and report | A decision it can change: if the 7B at 512 is below about 0.21, resolution is a cause for both models and round B uses a higher height for SMT too; if flat, resolution is dropped as a cause and S2 is read the same way. The earlier idea (7B 6,000 steps) is dropped for now: it cannot change round B, because the SMT step answer (S3) already decides the step question. |
| S5 | SMT initialised from PRAIG/smt-fp-grandstaff (T29; T9 scores it as released), 256k steps | start point | 6.2 | unknown; no number of ours yet. |

Round A total (planned, 11-24 morning; the measured S1 and S2 speeds and the S4 cost are in the note below): about 27 H100-h for the cleared rows (S1 6.2 + S2 about 14 + S3 6.2 + decode test about 1); the earlier 58 counted the old S3 (12.4), the old S4 (19) and S5 (6.2), and is withdrawn. Results readable about 11-25 evening to 11-26.

Round B (submit 11-26, Vienna/Linz): combine every knob that gave a signal (SMT below about 0.225, see the rule above) in round A, and add the rendered set (`rendered-128k-lmx`, 156,290 lines, input audit T65/T169 first, PDMX content mismatch is the known risk: stage 1b scored 0.77-0.81). Two single-start runs: combined knobs on 8,000 lines, and combined knobs on 8,000 plus rendered lines. 12-20 H100-h each, about 30.

Round C (submit 11-28): the winner of B, 3 random starts, about 37-60 H100-h. Then the tuning-dev score with n=3, and (Part G) one confirmation look only if the n=3 mean is below 0.2016 and the gap meets the rule, expected gap written first. Model files copied out with md5. Cold audit by the Manager before any number goes to Ruggero.

Budget: S1 6.2 + S2 about 14 + S3 6.2 + decode test about 1 = about 27 H100-h in round A (S4 +about 30 measured, not 6.4), round B about 30, round C 37-60: about 100-120 H100-h in total. Recount (audit fix 6): the local manifests hold 288.0 GPU-h of training in 158 runs (H100 249.0, Blackwell 38.9, L40S 0.2; decode and scoring not included, Linz runs without a copied manifest not included). The cap was raised to about 520 H100-h on 11-10 (DECISIONS.md line 530, T53, for the seven steps of docs/sota_data_plan.md). Remaining about 230 H100-h on those two numbers. The old '175 left' (320 minus 145) was stale. Fits if every submit starts near the estimated day.

### What each outcome means (confidence note, one line per run)

- S1 (scan damage, page mode): below 0.225: clean renders are a cause; keep damage in all later runs. 0.225-0.26: no effect shown at n=1 (the one earlier aged run used PDMX piano lines, so it says nothing here); damage stays an open question, not a result. Above 0.26: damage hurts at this data size; drop.
- S2 (height 384): below 0.225: resolution is a cause (read with S4); round B uses 384 or higher. Flat: resolution at 384 is not the limit for SMT. Worse: the input is cut or padded wrongly; check width cap (MAX_W 4096, not reached at 384) before concluding.
- S3 (256k to 512k, same run continued): below 0.225: steps are still a cause, the curve is not flat; round B uses 512k or more. Flat: steps are used up at 256k.
- P2 (beam 4, repetition guard, decode only): fall in 'entire measure inserted or deleted' errors and score gain above 0.02: part of the long-line failure is decoding, and every later score is decoded with beam. No change: it is the image or the data.
- S4 (held): see its row.
- Selection effect: the tuning set picks the winner among several screens, which inflates the best score by about 0.034-0.036 at k=5 (audit figure). A winner counts only after one confirmation-dev look under Part G. The plan never claims a win from tuning-dev alone.
- Timing: S1/S3 go to Linz on its first free slot (estimate 11-25T00:24Z), S2 (about 14 h) with them if the queue takes three single-card jobs, else on Vienna (11-26T01:35Z). The first run gives a measured H100 speed per step for each change (S2, S4); the plan's hours for S2 and S4 are estimates until then.

Real scans (the lever with the strongest outside evidence: in every paper I read, adding real scans of the target kind gave the largest drop; SMT++ 65.4 to 25.8, OSSQ 10.6 against 66.3): T46 (fetch the scans of the OLiMPiC training songs from the holding libraries through the polite client; not from imslp.org, whose robots.txt disallows /images/: D-2026-11-10-a, L-2026-11-10-b; no IMSLP tier exists; the licence of each scan source is recorded per source), T47 (matcher), T48 (7,000-10,000 real lines expected, estimate), T49 (run). T46/T48/T49 are blocked on the Manager (D-2026-11-14-r, T58b). This cannot finish by 11-30 (fetch, match and leak check before any run). I ask to unblock T46 now so it can feed a second plan.

## 4. Chance of beating homr (my judgement, not a computed probability)

- By 11-30, n=3 mean on tuning-dev below 0.2016: about 20-25% (judgement, not computed). Need a gain of 0.042 to 0.053 from one or two of knobs that each gave 0.01 to 0.04 in the best case, with a start-to-start spread of 0.015-0.02. The 40k-to-256k step shows large gains exist, but three model families land together at 0.24-0.25, which says the data (8,000 clean lines) is the limit, and round B is the only data change that fits in the week.
- By 11-30 also on confirmation-dev (one look, rule: a confirm gap under half the tuning gap retracts the win): about 15%.
- If not, by about 2026-12-10: about 45% (estimate), if T46 is unblocked today and the real-scan lines reach the model by 12-03. Reason: real scans of the target kind are the only lever with outside evidence of a gain larger than 0.05. This also needs the leak check to pass on them.
- Where homr is likely to stay ahead: the long third of lines. Where we are ahead: short lines (7B 0.255 against 0.282).

## 5. Rows paused (not feeding training or the 11-30 data release)

Crawl and catalogue counts: T5, T6, T7, T8, T22, T100, T109, T110, T120, T123, T127, T130, T134, T135, T136, T150, T152, T153, T167, T168, T171, T175. Walled hosts: T150, T152, T153, T168 (also listed above). Licence and release polish: T160, T161, T166. Eval-set ingest and second dev set: T12, T40, T42, T73, T74, T76, T119, T129. Competitor reproductions: T38, T39, T43, T44, T115. Format study and sealed prep: T26, T27, T86, T87, T88, T90, T92. Not feeding the recipe: T52, T56, T57, T66, T67, T68, T31, T75. Kept: T9, T17, T29, T30 and T114 (later, same family), T46-T49 (blocked on the Manager), T50, T51, T65, T169, T147, T80, T84, T85, T117, T128, T112 and the two release rows. T105 stays the Manager's decision (its check needs his signature; two baselines unreproduced).


## Measured speeds and costs of round A (added 2026-11-24 16:30Z, honest note)
The H100-h figures in the plan were scaled from earlier runs on a quiet card (SMT 9-11 steps/s) and did not carry over:
- S4 (7B, height 512): 52-60 s per step at micro-batch 2 (job 221593), 82 GiB peak, out of memory at step ~60. 2,000 steps = about 30 h = about 30 H100-h, not 6.4 (the plan scaled from 14 s per step at height 256 and missed the 4x image tokens). Rerun: micro-batch 1 with accumulation, two windows.
- S2 (SMT height 384), job 221521: 38,200 steps in about 1 h 55 min = about 5.5 steps/s on a node shared by three of our jobs: about 12.5 h of wall for 256,000 steps (planned 14 h). S1 (scan damage, 221520): about 4.7 steps/s = about 15 h (planned 6.2 h); S3 (resume to 512k, 221522): about 6.3 steps/s = about 9 h more. The three share one node and its CPUs; the loader is the limit, not the card. Costs for round B and C must use these measured speeds, not 9-11 steps/s.
