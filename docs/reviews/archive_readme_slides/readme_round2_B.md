# README round 2, reviewer B (adversarial, 2026-11-29)

Read: README.md (112 lines, 1,790 words by `wc -w`, markup included). Criteria: docs/reviews/readme_criteria.md. Verdict by the criteria's own rule (25 of 26 and no failed item 1-6): **FAIL**, because items 1, 4 and 6 fail. Total FAILs: **8** (items 1, 4, 6, 9, 14, 17, 25, 26).

## Step 2: 26 items

| # | Result | Evidence |
|---|---|---|
| 1 | FAIL | Section 1 paragraph 1 has three sentences: "Optical music recognition (OMR): a program gets a picture ... (MusiCXML)." / "Old scans are hard." / "The paper is yellow, the ink is uneven ...". Limit is two. Input, output, format and the old-scan problem are all present. |
| 2 | PASS | "Goal, set on 2026-11-24: the best published result on old scans ... homr 0.7.1 ... We want to beat it." |
| 3 | PASS | Numbered list 1-5 in section 3, then "Steps 1 to 4 are done for several recipes. Open: more rendered data, more training steps, other models." |
| 4 | FAIL | Only step 3: "SMT (Sheet Music Transformer, 10.9 million parameters, trained from scratch) ... turn a picture into LMX". Input and output, size, from scratch and the link to docs/ARCHITECTURE.md are there. Encoder and decoder are never named. No paragraph or picture of the architecture. |
| 5 | PASS (weak) | One table, all rows OLiMPiC scanned tuning, 1,396 lines, with n, maker and audit column. It has 9 rows ("about 8"). Zeus row is the lenient re-score (0.2494) but the text says nothing of "lenient". |
| 6 | FAIL | Quartets bar line: "0.0900, copista-28m. Our rerun of the copista README number (0.0865) agrees ..." has no audit mark ("Not audited" is given on every other bar except this one and CollabScore). Quartets is "reproduced" in baselines.jsonl, which is not an audit, so the mark is missing, not implied. The scorer hash for sealed sets (a54b911a, rescored to 47ede4e5 for five) is not stated. Other bars have set, size, holder, n (header), direction (header). |
| 7 | PASS | "A win: the mean of 3 random starts is 0.1816 or lower ... every start is below 0.2016 ... interval excludes zero. One run never counts." Stated once (line 53; rule repeated in "Rules" as a pointer only). |
| 8 | PASS | Status line "No model of ours has shown it beats that"; every row has n and an audit mark; "The two homr rows are our own claims until someone else audits them." |
| 9 | FAIL | Each dataset has size, role, licence, one place (group path in the section intro). Missing: the rendered set (156,290 lines) has no licence stated and no picture and is not in a "no picture" line; the line naming datasets without picture covers only Polish, MusiCorpus and CollabScore. |
| 10 | PASS (weak) | "Start on day one" has setup, a scoring command, how to pick up an experiment, how to start one, GPU route. Weak points: `ln -s /data/nfs/datasets/historical-omr data` makes a dangling link for a person without a lab account, and the text does not say it is skipped; `RUN`, `MODEL_NAME` are placeholders (explained). |
| 11 | PASS | "Rules" section: no edit of eval/harness.py, confirm and sealed once, no HF upload, no weights or logs, lab GPUs ask first. |
| 12 | PASS | Order is task, doing, how, results, data; headings present (day-one and Rules unnumbered). |
| 13 | PASS | Lines 5 (bar 0.2016), 9 (task), 19 (goal) all within the first 25 lines. |
| 14 | FAIL | 112 lines (ok) but 1,790 words (limit about 1,500; markup inflates `wc`, but even at -10% it is above). Links are labelled and all targets exist. |
| 15 | PASS | Live state goes to HANDOFF.md and STATE.md; no job or queue text in the README. |
| 16 | PASS (weak) | Mostly short. Lines 51 and 53 each hold one sentence over 40 words. |
| 17 | FAIL | Used without explanation: "OMR-NED" (never spelled out, only described), "LMX" (described, not spelled out), "fingerprint 47ede4e5", "epoch 12", "p-value", "Welch", "permutation", "AGPL-3.0", "transformer" is explained, "seed" is explained. |
| 18 | PASS | No ticket numbers. `beat2.agerender` appears only as an example path in a folder that can be looked up. |
| 19 | PASS | "0 is perfect, lower is better; 0.20 means about 20 edits per 100 symbols." |
| 20 | PASS (weak) | No banned filler words, no emoji or badges. One run-in bold label ("Status in four lines."). I cannot see whether a declauding pass was run. |
| 21 | PASS | Metric, set and n are in the section header and column for every table number. Eight numbers verified (below). The status line gives n but not the metric name. `0.1344` on 20 lines (line 94) not verified by running; RESULTS_AND_RUNBOOK.md line 102 gives the same figure. |
| 22 | PASS | No generated block. |
| 23 | PASS | "checked, with reservations" names docs/reviews/tuning_table_audit_20261111.md, whose verdict is QUALIFIED. No row says "audited" without that file. |
| 24 | PASS | Six images in git, alt text on each, largest 162,880 bytes (quartets_page.jpg); see step 4. Captions give source and licence; the example line caption says what the model must write. |
| 25 | FAIL | Several topics have more than one link: docs/EXPERIMENTS.md (lines 51, 99), docs/RECIPE.md (53, 100), docs/HACKATHON.md (23, 99). No slides or demo link (docs/DEMO.md exists). |
| 26 | FAIL | Judged from a cold read. Q1 task: right (picture of printed music in, MusicXML out). Q2 first three steps: right (install, link data, score the sample; or find the issue row). Q3 best number: right but muddled; the status line lists five numbers (0.2016, 0.2344, 0.1967, 0.1737, 0.3520) and a reader has to work out which count. Q4 data and pictures: right. Q5 architecture, experiments, rules: right. Q6 not proven: right. Terms I would have to look up: OMR-NED, LMX, epoch, Welch/permutation p-value, AGPL, fingerprint. That is more than 2. I would ask the author: what do encoder and decoder look like; why is the "SMT, no damage" row the redecode run and not the tupfix runs; is 0.1737 "ours" if the staff nets are released ones. |

## Step 3: numbers

Ledger = data/eval/tuning_ledger.jsonl (101 lines, all olimpic-scanned tuning rows n_pages 1396, hash 47ede4e5 unless noted).

| README number | Source row found | Value found | n_pages | Match |
|---|---|---|---|---|
| 0.2016 homr 0.7.1 | ledger `homr-0.7.1` | 0.2016 | 1396 | yes |
| 0.1967 SMT damage plus 8,000 rendered | ledger `beat2.agerender` | 0.1967 | 1396 | yes. docs/EXPERIMENTS.md line 29 for #112 says "open", "queued as Linz job", but still gives 0.1967: stale row, not a README fault |
| 0.1737 homr epoch 12, released nets | ledger `homr-clean-s1-e12-full` | 0.1737 | 1396 | yes |
| 0.3520 homr, own clean nets | ledger `homr-clean-s1-e12-cleannets-full` | 0.352 | 1396 | yes |
| 0.2344 damage mean | ledger `beat1.agepaper` s0, s1, s2 = 0.2249, 0.2405, 0.2379; mean 0.23443 | 0.2344 | 1396 | yes; range 0.2249 to 0.2405 matches |
| 0.2566 no-damage mean | ledger `smt.matched.lmx.256k.redecode` s0, s1, s2 = 0.2617, 0.2523, 0.2559; mean 0.25663 | 0.2566 | 1396 | yes; range 0.2523 to 0.2617 matches |
| 0.2494 Zeus | ledger `zeus-olimpic-1.0.lenient` (hash 47ede4e5); plain `zeus-olimpic-1.0` is 0.2503 under old hash 6150e6e2 | 0.2494 | 1396 | yes, but it is the lenient re-score and the README does not say so |
| 0.2436 VLM mean, range 0.2303 to 0.2668 | ledger `vlm.a3.lmx.bs4` (also `.lenient`) 0.2338, 0.2303, 0.2668; mean 0.24363 | 0.2436 | 1396 | yes (range matches). The later rows `vlm.a3.lmx.bs4.tupfix` (mean 0.2394) and `.tupfix3` (0.2388) are lower; README uses the older one without saying so |
| 0.2841 copista-28m | ledger `copista-28m-1.3.4` | 0.2841 | 1396 | yes |
| 0.2249 to 0.2405 | see 0.2344 row | | | yes |
| 0.2303 to 0.2668 | see VLM row | | | yes |
| 0.2523 to 0.2617 | see 0.2566 row | | | yes |
| Confirm bar 0.2049 homr | data/eval/results/homr-0.7.1/olimpic-scanned.confirm.json | 0.20493 | 1076 | yes |
| Lieder 0.1826 copista-2m (non-OLiMPiC) | data/eval/results/copista-2m-1.3.4/openscore-lieder-camera.test.json | 0.18259 | 64 | yes |
| Quartets 0.0900 copista-28m | .../copista-28m-1.3.4/openscore-quartets-camera.test.json | 0.09002 | 252 | yes; baselines.jsonl published 0.08647 (README says 0.0865) |
| Polish 0.5240 | data/eval/rescored_current_hash.jsonl `transcoda-59M-greedy` | 0.52398 | 112 | yes (the row says no ledger row and no result file; it is a rescore by script) |
| MusiCorpus 0.8679 copista-28m | .../copista-28m-1.3.4/musicorpus-test.test.json | 0.86787 | 309 | yes |
| homr-main 0.1248 and 0.1274 | ledger `homr-main588`, `homr-main` | 0.1248, 0.1274 | 1396 | yes |

Lines 1,396 / 1,076 / 64 / 252 / 112 / 309 all match the files. Params 10.9 M matches docs/ARCHITECTURE.md line 57. 156,290 lines matches docs/DATA.md. Not verified: 128,571 left after leak check, 41,598 GrandStaff, 14,390 (DATA.md line 11 agrees), `OMR-NED 0.1344` (needs running).

No number mismatches found.

## Step 4: links and images

All 14 relative links exist in git: DECISIONS.md, docs/ARCHITECTURE.md, docs/DATA.md, docs/EXPERIMENTS.md, docs/HACKATHON.md, docs/OPPONENTS_AND_FORMATS.md, docs/PROTOCOL.md, docs/RECIPE.md, docs/RESULTS_AND_RUNBOOK.md, docs/reviews/readme_bars_facts.md, docs/reviews/tuning_table_audit_20261111.md, HANDOFF.md, LICENSE, LIMITATIONS.md, STATE.md. Also in git: ops/score_sample.py, samples/olimpic_scanned_20, train/predict_smt.py, requirements.txt, .github/ISSUE_TEMPLATE/experiment-issue.md. Missing: none.

Images, all in git under docs/img, all under 300 KB: quartets_page.jpg 162,880; lieder_page.jpg 129,819; bsb_pool_page.jpg 69,871; olimpic_scanned_line.png 67,207; grandstaff_line.png 34,603; olimpic_synthetic_line.png 17,344.

## Step 5: sentences that claim more than their evidence

1. Line 53: margin "chosen to be larger than the 0.015 to 0.02 range between our own starts". The ledger ranges: damage 0.0156, no-damage 0.0094, VLM 0.0365 (0.2303 to 0.2668), which is larger than the 0.020 margin. The range figure comes from "the plan" (audit file line 29), not from all measured runs.
2. Line 5 and 39: "All numbers come from our own scoring with the same scoring code (fingerprint 47ede4e5)". The Zeus row is the lenient re-score, and the sealed-set bars (Lieder, MusiCorpus, Polish before rescore) were first scored under a54b911a. Polish and quartets were rescored equal; Lieder, MusiCorpus and confirm Zeus are not in the five rescored.
3. Line 49: "the only fully clean homr number". The ledger also has `homr-clean-s1-e6-full` (0.2159, 1396 lines); its cleanliness is not stated in the README. The claim comes from docs/reviews/homr_clean_full_number.md and is the project's own verdict, not an audit.
4. Line 5: "best clean models score 0.2344". The no-VLM, no-tupfix selection is a choice: tupfix rows give VLM 0.2394 and 0.2388, and the 7B VLM was not called a best. Fine as worded, but "best" holds only among the rows listed.
5. Line 51: "homr's main branch ... trained on our test songs". Taken from the fact sheet; the README gives no source for it. It is also the reason the bar excludes them, so it matters.
6. Line 47: "damage plus 8,000 rendered lines ... not audited; no claim" is correct. But docs/EXPERIMENTS.md still lists the issue as open and queued with a result of 0.1967; a reader following the link finds contradiction.
7. Line 61: "copista was probably trained on 45 of these 64 works". "Probably" is honest; the 45 comes from a PDMX overlap count, not from copista's training list (the fact sheet says copista's PDMX data overlaps).
8. Line 94: "prints OMR-NED 0.1344 on 20 lines" is stated as fact; I did not run it.
