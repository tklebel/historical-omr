BAR: homr-main OMR-NED 0.1274 (CI 0.1055-0.1487), n=1 run, hash 47ede4e5f495926e, 1,396 images, 1 crashed/empty

Task T192, tag HOMRMAIN, 2026-11-24. Labels: READ, MEASURED, INFERRED.

## What was run (MEASURED)
- homr main, commit 412ec80a (2026-11-23 "Faster staff detection"), installed from a GitHub clone into data/tmp_homr_main/venv (data/tmp_t37 untouched). Default weights: transformer run 566 (`pytorch_model_566-ccd1cb31...`, homr/transformer/configs.py:13), segnet 308, staff relation models pdmx2 and h1. Downloaded by `homr --init` from github.com/liebharc/homr/releases/download/onnx_checkpoints/ (homr's own downloader, homr/main.py:399).
- Licence (READ, README.md:114): "homr is licensed under AGPL-3.0." LICENSE_FAQ.md: "The weights are published under the AGPL as well. However, the AGPL can't grant more rights than the training data allows."
- Runner: ops/run_homr.py unchanged (it already takes exe and out dir); `CPU0=200 TIER=tuning`, 8 workers x 4 cores (200-231), ORT_THREADS=4, OMP_NUM_THREADS=4, timeout 900 s, resumable, systemd MemoryMax 32G; `--no-title` as for 0.7.1. Smoke test on 5 images first: 5 ok, beams visible in homr's token log (`beamStart`, `beamContinue`, `beamStop`).
- Output: data/runs/homr-main/olimpic-scanned.tuning (1,395 MusicXML files). Crashed or empty: 1 (o0765, "No staffs found", rc 1, log in that dir). 0 timeouts.
- Scored with ops/score_tuning_musicxml.py homr-main <dir>, same as homr-0.7.1 (frozen harness, hash 47ede4e5f495926e, 1 placeholder page): data/eval/results/homr-main/olimpic-scanned.tuning.json: OMR-NED 0.12742, CI95 0.10551-0.14874 (unit: song), n_pages 1396. This appended one row to data/eval/tuning_ledger.jsonl (k grows, D-2026-11-11-k). Compare homr-0.7.1: 0.2016 on the same set.
- Single run: homr is deterministic given weights, but I ran it once (n=1).

## Weights and options
- Beam options: none. homr has no beam flag; beams are tokens of the vocabulary (Changelog.md "Beams in the transformer vocabulary and the MusicXML output").
- Weights 566 = default on main (run first). Weights 588 (released 2026-11-17) are not the main default: they belong to branch feature/photo-training-data, commit b99098e "Use model 588, trained with the photo pages" (not an ancestor of main). Helper's "main publishes 588" is therefore only half right: published yes, default on main no.
- Weights 588 WERE run (second run, own venv data/tmp_homr_main/venv588 on that branch, same runner and cores, output data/runs/homr-main588/olimpic-scanned.tuning): OMR-NED 0.1248 (CI 0.1036-0.1468), 1 empty (same o0765), n=1; result data/eval/results/homr-main588/olimpic-scanned.tuning.json. Difference to 566 is 0.0026, far inside the CI width: no real difference measured. This added a second ledger row (k grows). The headline BAR stays the published default 566.

## Edit classes (MEASURED; script ops/edit_classes.py)
The harness already labels every edit: each page row in the result json has an `errors` dict whose sum equals `ed`. ops/edit_classes.py sums them per class (several seed files are averaged; asserts class sum = total edits). Command: `.venv/bin/python ops/edit_classes.py homr-0.7.1=<json> homr-main=<json> smt256k-lmx=<3 jsons> 7B-lmx-bs4=<3 jsons>`. SMT 256k = data/eval/results/smt.matched.lmx.256k (3 seeds), 7B = data/eval/results/vlm.a3.lmx.bs4 (3 seeds). Counts in the SMT and 7B columns are means over 3 seeds. The percentage is of that column's total edits.

| class | homr-0.7.1 (n=1) | homr-main (n=1) | smt256k-lmx (n=3) | 7B-lmx-bs4 (n=3) |
|---|---|---|---|---|
| wrong flag/beam | 50,526 (38.1%) | 1,598 (1.9%) | 2,812 (1.7%) | 2,668 (1.7%) |
| wrong note | 45,347 (34.2%) | 45,836 (54.5%) | 114,492 (68.2%) | 120,821 (76.0%) |
| wrong direction | 9,328 (7.0%) | 9,336 (11.1%) | 9,021 (5.4%) | 9,134 (5.7%) |
| wrong accidental | 6,409 (4.8%) | 6,386 (7.6%) | 787 (0.5%) | 695 (0.4%) |
| wrong timesig | 5,461 (4.1%) | 5,477 (6.5%) | 415 (0.2%) | 386 (0.2%) |
| wrong tuplet | 2,831 (2.1%) | 2,848 (3.4%) | 3,531 (2.1%) | 3,771 (2.4%) |
| wrong slur | 2,605 (2.0%) | 2,448 (2.9%) | 3,069 (1.8%) | 3,287 (2.1%) |
| wrong tie | 1,896 (1.4%) | 1,036 (1.2%) | 985 (0.6%) | 1,065 (0.7%) |
| entire measure insert/delete | 1,750 (1.3%) | 2,821 (3.4%) | 25,144 (15.0%) | 10,310 (6.5%) |
| wrong articulation | 1,148 (0.9%) | 1,060 (1.3%) | 1,674 (1.0%) | 1,625 (1.0%) |
| wrong dynamic | 933 (0.7%) | 900 (1.1%) | 1,726 (1.0%) | 1,738 (1.1%) |
| entire staff insert/delete | 777 (0.6%) | 777 (0.9%) | 0 (0.0%) | 0 (0.0%) |
| wrong ornament | 703 (0.5%) | 713 (0.8%) | 558 (0.3%) | 533 (0.3%) |
| wrong barline | 576 (0.4%) | 483 (0.6%) | 625 (0.4%) | 627 (0.4%) |
| wrong crescendo | 566 (0.4%) | 565 (0.7%) | 563 (0.3%) | 565 (0.4%) |
| wrong diminuendo | 532 (0.4%) | 530 (0.6%) | 526 (0.3%) | 529 (0.3%) |
| wrong fingered tremolo | 345 (0.3%) | 360 (0.4%) | 129 (0.1%) | 117 (0.1%) |
| wrong note head | 306 (0.2%) | 322 (0.4%) | 425 (0.3%) | 304 (0.2%) |
| wrong keysig | 199 (0.1%) | 122 (0.1%) | 266 (0.2%) | 114 (0.1%) |
| wrong clef | 142 (0.1%) | 103 (0.1%) | 210 (0.1%) | 152 (0.1%) |
| wrong dot | 129 (0.1%) | 105 (0.1%) | 652 (0.4%) | 282 (0.2%) |
| wrong ottava | 98 (0.1%) | 112 (0.1%) | 93 (0.1%) | 95 (0.1%) |
| wrong ending | 54 (0.0%) | 54 (0.1%) | 53 (0.0%) | 53 (0.0%) |
| wrong staff group | 36 (0.0%) | 45 (0.1%) | 0 (0.0%) | 0 (0.0%) |
| wrong lyric | 6 (0.0%) | 6 (0.0%) | 6 (0.0%) | 6 (0.0%) |
| wrong tempo | 2 (0.0%) | 2 (0.0%) | 2 (0.0%) | 2 (0.0%) |
| TOTAL edits | 132,705 | 84,045 | 167,765 | 158,878 |
| GT symbols | 340,112 | 340,112 | 340,112 | 340,112 |
| placeholders (mean) | 1.0 | 1.0 | 0.0 | 0.0 |

## The helper's claim
- VERIFIED (MEASURED): homr 0.7.1 has 132,705 edits and 50,526 are "wrong flag/beam" (38.1%), exactly the helper's numbers, from data/eval/results/homr-0.7.1/olimpic-scanned.tuning.json.
- VERIFIED: homr main writes beams: wrong flag/beam falls from 50,526 to 1,598 (-48,928 edits); total edits 132,705 to 84,045.
- VERIFIED, number in range-ish: helper guessed OMR-NED 0.12-0.14; measured 0.1274 (CI 0.1055-0.1487, n=1 run) with the published default weights 566. Edits other than flag/beam are within a few hundred of 0.7.1 (wrong note 45,347 to 45,836), so almost the whole gain is the beam class, plus some measure insert/delete rise (1,750 to 2,821).
- NOT VERIFIED: that 0.7.1 "writes no beams": I did not read the 0.7.1 code. The Changelog lists beams under main's unreleased changes, and the 0.7.1 class count is consistent with it. The 0.7.1 vocabulary was not opened.
- Reading for us (INFERRED): the flag/beam class in our SMT and 7B is 1.7% of edits (about 2,700 edits each), so beams are not the reason we lose. Our losses are "wrong note" (68-76% of edits) and measure insert/delete (SMT 15%). homr main (0.1274) is ahead of both on this set, and it very probably saw these songs in training (see docs/reviews/homr_finetune_needs_1124.md), so it is not a clean bar.

## Not done
- No second run of default weights (n=1). No audit by opus-auditor. The ledger row was appended by the scorer as for every candidate.
