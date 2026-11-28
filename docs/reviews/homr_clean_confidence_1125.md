# Clean homr retrain: confidence note (T205), 2026-11-25

All numbers are from docs/reviews/homr_clean_prep_1124.md, homr_clean_conversion_1124.md and the result files; none audited.

## What the run does
homr (AGPL-3.0, commit 412ec80a, code kept in data/homr_clean, apart from our Apache repo) is retrained the way its own `train.py transformer` does it: 35 epochs, batch 16 with accumulation 2, learning rate 1e-4, on staff-line images from OpenScore Lieder, string quartets, 20,000 PDMX scores and GrandStaff. We remove from its sources every song that is in or near our test sets (233 Lieder, 7 quartets, 427 PDMX, 191 GrandStaff lines; 0 test ids left in the 20,800-entry source list; planted-id test passes). Then we score the new transformer on OLiMPiC scanned tuning (1,396 lines) with the same scorer as every other system.

Wording rule (Manager, 11-25): homr's image backbone is the ImageNet-pretrained timm convnext_tiny, so never write 'from scratch'. Write: 'backbone pretrained on ImageNet; all music-reading parts retrained on data without our test works'.

## What the number means
It answers one question: how well does homr's reader do when it never saw our test music. Today's bar, homr main, scores 0.1274 on tuning, but it trained on 179 of our 180 test songs (about 175 after its own file drops), so 0.1274 is not a held-out number. The clean score is the honest comparison with our 7B (0.2436, 3 random starts) and with copista.

## Outcomes and what we do after each (tuning, beams written, n=1 run)
- Clean score under about 0.17: homr's gain over the older homr is real and does not come from seeing our songs. We then build on homr as a starting point, train it further on our own lines, and the claim can read "state of the art without test music in training" for the transformer.
- Between about 0.17 and 0.21: part of homr main's 0.1274 came from seeing our songs. The clean model is still better than homr 0.7.1 (0.2016, not held out either). We report both numbers and compare against the clean one only.
- Above about 0.21 (not better than homr 0.7.1): the leak explained most of the gap. We drop homr as the starting point, keep the Apache 7B line, and say so.
(The thresholds are the bars we already have: 0.1274 main, 0.2016 homr 0.7.1. One run has noise of about 0.02 for our own models; for homr it is unknown, so a result within 0.02 of a threshold is read as "on the line".)

## Why the comparison is defensible
Same images, same scorer (harness hash 47ede4e5), same exclusion list used for every other model, planted-id test, and the number is reported next to the not-held-out one with its n. Limits stated up front: MuseScore 3.6.2 images instead of MuseScore 4 (about two thirds of Lieder and PDMX lines), GrandStaff rebuilt from our Hugging Face copy, tokens not compared with a MuseScore 4 run.

## What the claim must say if only the transformer is clean
The scorer runs the whole homr chain on every line image (ops/run_homr.py). So the claim must read: "transformer trained without test music; the two staff-grouping nets were trained on all Lieder pages and PDMX pages and the segmentation net on DeepScoresV2 (overlap with our test sets unchecked, low risk: pixel labels)". It must not say "no test music in training" for the whole system. To make the grouping nets clean: apply the same exclusion list to their dataset scripts, rebuild their data, retrain 5 + 12 epochs: 2-5 H100-hours (inferred, nothing timed) plus a few CPU-days of rendering.

## Hours and cost
- Transformer (MEASURED, docs/reviews/homr_slice_cost_1124.md, steps 20-760 of job 222151 on 1 H100): median 2.2-2.55 s per step of 32 samples, of which 1.6-1.9 s is waiting for the data loader; GPU part about 0.65 s. The trainer's own total is 258,900 steps (35 epochs). As measured (loader-bound) that is 160-183 H100-hours; if the loader is fixed (copy the images to a local or scratch disk, untested) about 47 H100-hours (INFERRED); homr's own text gives 2-4 days on a 16 GB card, which agrees with the lower figure. The plan's 30-50 was a guess and sits inside this range only if the loader is fixed. One run only, no repeat; step times spike (20-60 s) when the disk stalls.
- Relation nets: 2-5 H100-hours (inferred).
- Conversion left to do: MuseScore share about 8.9 CPU-hours (inferred), no GPU.
- Free idle queue only, resumable, one H100 per job (24 h limit: 2-8 jobs in sequence); pick-lane first and the 1 GiB space check at the start; run directory on /scratch/fs201276.
- Before the full run: copy the converted images to scratch or local disk and repeat 300 steps (about 1 H100-hour) to see whether the loader wait goes away; filter the converted lines with data/homr_clean/slice/scan_vocab.py (147 of 105,496 lines have a symbol missing from homr's vocabulary; the first slice crashed on one).

## Confidence (my reading)
That the run answers its question: high. That it ends under 0.17: low to medium (nobody has trained homr without these songs; the Lieder part is only one of four sources). That the hours are right: medium for the range 47-183 H100-hours (one measured slice, the loader fix untested); the epoch count rests on line counts for the part not yet converted.

## Addendum 2026-11-25 (T207, loader test on scratch)
The images on /scratch/fs201276 did not remove the data wait: median step 2.87 s, median wait 1.87 s (65%) over steps 20-300, one H100. The wait is CPU work in homr's on-the-fly image augmentation, not disk. So the planning figure stays 160-183 H100-hours; the 47 H100-hour figure needs a faster loader (more workers or lighter augmentation, which changes the recipe). A cheaper first decision: 6 epochs (about 33-40 H100-hours) with a decode of 200 tuning lines at epoch 6. Details: docs/reviews/homr_slice_cost_1124.md section 8.

## Addendum 2026-11-25, stage 1 (approved by the Manager): 6 epochs, then one decode
Plan: 6 epochs only (about 44,400 steps, 33-40 H100-hours), model saved each epoch, decode 200 OLiMPiC tuning lines at epoch 6; continue only if OMR-NED is under 0.30 with beams written and the Manager has read the number. No change of augmentation; up to 20 loader workers allowed (speed only). Outputs on /scratch/fs201276 with the 1 GiB space check, 24 h windows with resume, pick-lane and gate first.
Expected epoch-6 score (my guess before the run, confidence low): about 0.25-0.40. Reasons: after 6 of 35 epochs with a cosine learning rate still high the model is far from its final state; homr 0.7.1 (0.2016) and main (0.1274) are fully trained; our own small models reach 0.25 only after their full runs.
What each range means (and the next step): under 0.20 = already better than the older homr after 17% of the run, so the clean transformer is strong: continue to the full run if hours allow. 0.20-0.30 = on the way, a direction only: continue (this is the rule's 'under 0.30'). 0.30-0.45 = too early to judge, not a failure: the rule stops here, the Manager decides whether to spend more. Above 0.45 or no beam tokens = something is wrong with data or decode: look for the cause before any more GPU. In every case the epoch-6 score is a direction, not the clean number: only the full 35-epoch score is the 'no test music in training' number.

## Addendum 2026-11-27: stage 1 continued to epoch 12 (Manager decision (a), D-2026-11-27-b)
- Question: does the clean transformer keep improving between epoch 6 and epoch 12 on the same 200 first tuning lines (same lines, same released staff-relation and segmentation nets, same decode path)? Epoch 6: OMR-NED 0.1438 (CI 0.0765-0.1978, n=1, 200 of 1,396 lines).
- Gain of 0.02 or more (epoch 12 at 0.1238 or lower): more epochs are worth the hours at the hackathon. Flat (within 0.02, either direction): stop adding epochs. Worse by 0.02 or more: look at the loss and the schedule before anything else.
- Limits of this reading: one run, 200 lines, CI half-width about 0.06, so a gain of 0.02 is inside the interval; it is a decision rule for hours, not a claim. The clean number needs all 1,396 lines and the clean staff-relation and segmentation nets.
- Cost: about 37 H100-h (6 epochs at the measured mean 2.8 s/step), two 24 h windows.

## Addendum 2026-11-28: relation nets (STAGE=relations), before the submit
What runs: homr's two small relation nets (vertical staff_relations, 5 epochs; horizontal staff_pieces) trained on the six pair sets built from our clean segnet (60,363 pair files, 4,320 to 5,786 pages per set; no OLiMPiC test pages: sets come from the clean index). One GPU, free idle queue, estimated 3 H100-h (a guess from the minutes-long earlier runs, not measured on this data). Inputs on /scratch/fs201276/rl41113/omr-runs/rel_pairs (the Linz fileset fs201045 is at its quota, so nothing is written there); output /scratch/fs201276/rl41113/omr-runs/homr_nets_clean; Slurm log, caches and temp files set to scratch at submit.
What I expect, honestly: the job should run and finish (about 85 percent: the segnet and transformer stages did); the nets are small and their effect on the final number is not known: the fully clean homr number comes only from the full decode after them, and only then is it written as 'clean'; the epoch-6 number (0.2159, n=1) is never presented as the clean number. Chance that the fully clean number beats homr 0.7.1 (0.2016): unknown, I do not estimate it.
What would change the plan: a copy count under 60,363 on Linz, a quota error in any log, a loss that does not fall in the first epoch.

### What "it runs" and "it works" mean here (added 2026-11-29, Manager's ask)
- It runs (about 85 percent): job 232138 starts, trains the vertical net for 5 epochs and the horizontal net, writes both .pth and .onnx files under /scratch/fs201276/rl41113/omr-runs/homr_nets_clean, ends with exit code 0 in both logs, and no log line shows a write error or 'Disk quota exceeded'. If any of these is missing it did not run, and the result is 'not run', never a negative result.
- It works (my success test, written before the result): the training loss falls over the 5 epochs and the validation figure the trainer prints is finite and clearly better than the first epoch; then, after the full decode of the 1,396 tuning lines with these nets and the epoch-12 transformer, every line has a prediction (no crash, no empty output count above the other homr rows). A number for the relation nets alone: no expectation. I have no measured value for these nets on our pairs, and the released homr nets are a different training set, so I give no range and I will not guess one.
- What counts as the clean homr number: only the full decode after both stages; its meaning is written after it exists, beside the 0.2016 of homr 0.7.1 with its own count, and never next to the epoch-6 0.2159 (n=1) as if they were the same thing.
