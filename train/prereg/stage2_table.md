*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 2 comparison table: which start point, which data mix (DRAFT, issue #34)

Status: draft. No GPU job runs before the input audit, the degradation code with tests shown failing once, and the issue. Requested by Ruggero 2026-10-30 ~15:00Z via the manager: "leverage all of the cluster compute to get the ablation done asap to go towards a hero run with all the data when we get all of the data"; his questions: "also compare different ratios no?", "the ones without transcriptions, how are we leveraging those?", "have we thought about posttraining/cpt their models? like copista?", "also instead repurposing/retraining transcription models like surya qwen ocr olmo ocr".

## Hypothesis
One backbone and one data mix beat the others on OLiMPiC scanned tuning-dev (n=1,396 lines), NED, by more than the seed spread (sd 0.015 at n=3 for SMT 8k).

## Fixed for every row
Same training lines (same ids), same number of steps and batch, 3 seeds (0,1,2), frozen eval/harness.py (hash a54b911a7e2d358b), tuning-dev to choose, the confirm tier read once at the end. Same decode rule. Train tokens, GPU-h, FLOPs per run logged by the job.

## Part A: start point (data fixed: PDMX piano lines, scan-aged as chosen by stage 1c)
| Row | Start point | How trained | Licence | Note |
|---|---|---|---|---|
| A1 | SMT from scratch | as stage 1b/1c | ours | baseline, already running |
| A2 | copista-28m, 2M context model only | retrain `evidence-2m` on our data (train.py recipe, public); detector kept as released. Plus copista as released as a reference row on the same lines | Apache-2.0 | demo base for Thomas and HaiLina. Detector continuation is a written estimate only (docs/COPISTA_NOTES.md section 4) |
| A3 | Qwen2.5-VL-7B-Instruct | fine-tuned on image -> text lines (bf16, no quantizing) | Apache-2.0 | base vision-language model |
| A3b | olmOCR-2-7B-1025 (allenai, newest bf16 checkpoint; the FP8 files are quantized and are not used) | same lines, targets, steps, seeds as A3 | Apache-2.0, 7B, base Qwen2.5-VL-7B-Instruct | Ruggero 2026-10-30: "add olmo ocr to things to finetune". A3 vs A3b measures whether OCR pretraining helps over the base model |
| A4 | SMT pretrained, PRAIG/smt-fp-grandstaff | continue training with our recipe | MIT, 43.7M | same architecture as A1, so the difference is pretraining only; fits any card |
| A5 | Transcoda 59M, btrkeks/transcoda-59M-zeroshot-v1 | continue training | weights CC-BY-4.0; code AGPL-3.0 (research use, we do not ship the code) | writes kern like us; trained on full pages while our lines are single systems, so a zero-shot run on tuning-dev lines comes first; if it fails on systems, A5 moves to page crops |

Considered and not picked: Legato (MIT, 0.94B, but the frozen vision encoder is Meta's gated Llama-3.2-11B-Vision, writes ABC, leaderboard 0.4419); rokot-omr-2b (cc-by-nc-4.0 would bind the hero model, writes ABC, system level; optional only if a non-commercial hero is accepted); Legato 2, NSOMR, clefscan, singkumodel (no weights); Zeus (one system, LMX output, 2024; not tested here); Audiveris, homr, oemer (rule systems, not trainable).

### Copista problem (found reading docs/COPISTA_NOTES.md and the model card)
copista is not an image-to-text network. It is a symbol detector (28.7M, 270 classes, boxes) plus a 2M context model plus hand-written rules that write MusicXML. The released files are the detector weights and the context model; the detector training script and the renderer are not released. Continued training on our (image, kern) lines is therefore not possible as is: our lines have no symbol boxes. Options for A2:
1. Train only the 2M context model on our data with simulated reader errors (the recipe in train.py is public). Cheap (hours), but it corrects detector output and does nothing for the detector on aged scans.
2. Continue the detector: needs box labels, which come only from a renderer that emits glyph boxes. We would have to build that (Verovio can emit SVG positions). Weeks, not days.
3. Treat copista as a fixed competitor and as the demo engine, not a training start point.
Recommendation: A2 = option 1 plus running copista as is on the same tuning-dev lines as a reference row; decide option 2 only after the manager and Ruggero have seen this. This changes what "continued training of copista" means for the 24 h demo, so it goes to the manager now.

### A3 notes
Both A3 and A3b are 7B, so they fit one H200 for full fine-tuning or LoRA in bf16; the choice (full or LoRA) is made once by a 200-step memory and timing run and then used for both. Surya: licence not checked here, not a candidate until read. Before running I check Artifacts Hub for a newer open vision model.

## Part F: target format, crossed with the start points (Ruggero 2026-10-30: "is kern to musicxml perfect? or does that carry risks of degradation", "or can we just train for musicxml? why not?", "can we do pretraining in kern and postrain in musicxml? or lmx?", "try to ablate that too across the differnt models")
Formats: (a) kern throughout; (b) LMX (linearised MusicXML, Mayer et al. 2024, the OLiMPiC authors; arXiv 2403.13763) throughout; (c) kern, then LMX for the last third of the steps (same images, new targets; the output layer is extended for the small models, same total steps). Plain MusicXML only if LMX turns out lossy or unavailable, with the reason written.
Conversion floor, first and on CPU, before any format run: the correct answers of every eval set go through kern -> MusicXML and LMX -> MusicXML and are scored against themselves with the frozen scorer. Known so far: 0.066 on 300 OLiMPiC dev lines and 211 of 399 identical on the music21 corpus (kern -> MusicXML). I have not yet read the Mayer et al. paper or run their converter; that is the first task. The floor is printed beside every result.
Which start point gets which format arms: SMT scratch a/b/c; SMT pretrained and Transcoda a and c (a = continue in kern, c = continue in LMX); Qwen2.5-VL and olmOCR a and b (text models, no switch); copista none (its writer produces MusicXML by rules).
Budget rule written now (G10): seed 0 for every format cell first (11 cells); then seeds 1 and 2 only for the cells of the two start points that are closest at the top, and for the format arms inside them. Part B is crossed on the best start point and format only.
*2026-11-01 (manager's plan-fidelity review; Ruggero's wording at :33 is unchanged):* first results, SMT scratch, 8,000 OLiMPiC synthetic lines, 40,000 x 16, tuning-dev 1,396 lines, 3 seeds each (OMR-NED, lower is better): (a) kern 0.4606, (b) LMX 0.3440; extra row kern + `<sep>` + LMX in one sequence 0.3785 (my earlier misreading of (c), kept as an extra). The plan's (c) (kern for steps 0-26,666, LMX for 26,667-39,999) is queued as train/prereg/stage2_format_c.md. Seed 0 first then 1 and 2 (rule above) was not followed for SMT scratch: 3 seeds at once because a run costs 0.8 GPU-h on hel. The input audit that :58 requires was written after the nine runs (train/prereg/stage2_input_audit.md). Constants: docs/CONSTANTS.md `stage2`, checked by ops/check_plan_constants.py.

## Part B: data ratio, crossed with A on the best two start points from Part A (A2 is excluded from the crossing: its detector does not see our lines)
- B1 aging: 0 / 50 / 100 percent scan-aged synthetic at a fixed total of lines (more points if cheap).
- B2 repertoire: PDMX piano versus the mixed repertoires (the 22 converted sources, data/converted), fixed total lines.
Cells: 3 aging x 2 repertoire = 6 per backbone, 2 backbones, 3 seeds = 36 runs, minus those already run in Part A.

## Part C: the 240,378 unlabelled scans (written now, run after A and B)
Three ways in, in this order: (1) teacher pseudo-labels: best A x B model decodes the pages, the checker (guarantees G1-G12) keeps lines it accepts, retrain on kept lines plus synthetic; (2) encoder pretraining on the page images (masked reconstruction) before fine-tuning; (3) render reward: render the predicted kern with Verovio and compare with the image. Selected by a small pilot on 5,000 pages with tuning-dev as the measure. The hero run uses the winner.

## Hero run
Winner of A x B, all data after acquisition is done, plus self-training on the unlabelled pool. Not started by this issue.

## Compute estimate (to be replaced by measured values from the timing runs)
Measured: SMT 1.0 GPU-h per run (#28, #30). Not measured, planning figures: Transcoda 2 per run, copista evidence model 1.5, 7B models 9. Seed-0 pass over all format cells: SMT scratch 3 + SMT pretrained 2 + Transcoda 4 + Qwen 18 + olmOCR 18 = 45, plus copista 1.5, about 47 GPU-h. Seeds 1 and 2 on the two closest start points: worst case both 7B, 2 x (18 + 18) = 72. Part B, 36 runs on the best start point and format: worst case 7B, 180. Timing and smoke about 10. Worst case about 310, expected about 150 if a small model wins. Cap 320 GPU-h (raised from 250 by the format factor and olmOCR). Estimate, not a measurement.
Date: conversion floor (CPU) and aging code first. Jobs by 11-03 if lanes are free; seed-0 pass about 11-06; table about 11-10 to 11-13.

## Kill criteria
Stop a row if both seed-0 NED are above 0.9 after 10k steps, or if more than 5 percent of decoded lines fail to convert. Stop the whole table if the input audit finds a field or tokenization difference between rows.

## Before the first job
Input audit with the six parts (field fates, 20+ rendered inputs per row, same preprocessing on every row, window cuts, a smoke test shown failing, an outside reader), written as train/prereg/stage2_input_audit.md.
