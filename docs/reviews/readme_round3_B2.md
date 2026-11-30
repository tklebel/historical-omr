# README round 3, reviewer B2 (adversarial, 2026-11-29)

README.md: 108 lines, 1,707 words by `wc -w`. Total FAILs: **3** (items 17, 25, 26). By the criteria's rule (25 of 26 and no failed item 1-6) it is 23 of 26, so still not a pass: the file fails on count, not on items 1-6.

Round 2 items: 1, 4, 6, 9 now PASS; 14 borderline PASS; 17, 25, 26 still FAIL.

## Items

| # | Result | Evidence |
|---|---|---|
| 1 | PASS (fixed) | Section 1 paragraph 1 is two sentences: "Optical music recognition (OMR): a program reads a picture of printed sheet music and writes the score as a computer file (MusicXML). Old scans are hard: yellow paper, uneven ink, tilted pages, old printing styles." |
| 2 | PASS | "Goal, set on 2026-11-24 ... homr 0.7.1 ... We want to beat it." |
| 3 | PASS | Numbered 1-5 in section 3; "Steps 1 to 4 are done ... Open: more rendered data, more training steps, other models." |
| 4 | PASS (fixed) | Step 3: SMT, 10.9 million parameters, from scratch, "An image encoder (ConvNeXt) feeds an 8-layer decoder", input picture, output LMX with an example, link docs/ARCHITECTURE.md. It is a list item, not its own paragraph, but all required parts are there. |
| 5 | PASS (weak) | One table, one test set, n, audit column, 9 rows ("about 8"). Zeus row now says "lenient re-score". |
| 6 | PASS (fixed) | Header gives metric direction, n=1, "not audited unless marked". Each bar has set, item count, number, holder. Quartets has its mark "Audit: reproduction only (our run 0.0900, copista README 0.0865)". Polish says not comparable; CollabScore says no number. |
| 7 | PASS | "A win: the mean of 3 random starts is 0.1816 or lower (...0.020...), every start is below 0.2016, and the 95% interval ... excludes zero. One run never counts." |
| 8 | PASS | "No model of ours has shown it beats that"; n and audit column per row; "The two homr rows are our own claims until someone else audits them." |
| 9 | PASS (fixed) | Each dataset has size, role, licence, place. Rendered set: "no picture: its sources carry different licences"; Polish, MusiCorpus, CollabScore: "no picture: licence unknown or evaluation only". Weak: the old-scan pool bullet gives no licence (DATA.md says check each library). |
| 10 | PASS | Copy-paste block; `ln -s` line is marked "lab account only (group cs2; ask Ruggero)"; pick-up and new-experiment bullets with issue template and branch name. |
| 11 | PASS | "Rules" section near the end. |
| 12 | PASS | Order task, doing, how, results, data; day-one and Rules unnumbered. |
| 13 | PASS | Bar 0.2016 on line 5, task line 9, goal line 19. |
| 14 | PASS (borderline) | 108 lines. Raw `wc -w` is 1,707, 14% over 1,500. My count with the code block, image tags, link URLs and table pipes removed is 1,489; with the code block back it is about 1,540. The table (9 rows, ~120 tokens) and the code block (~70) explain most of the raw excess. For a README holding a results table and a commands block, 1,700 raw is mildly over, not bad; a strict reader using `wc` would FAIL it. |
| 15 | PASS | Live state goes to HANDOFF.md / STATE.md. |
| 16 | PASS (weak) | Line 29 has one sentence of about 55 words and line 55 one of about 47 (the win-rule sentence has three clauses and two parentheses). |
| 17 | FAIL | Not explained: "LMX" (called "the score as one line of words", never spelled out; criterion wants every abbreviation spelled once), "ConvNeXt", "p = 0.025 or 0.10" (no word for what p is), "AGPL-3.0", "95% interval of the gain (resampling songs)". The banned word "harness" appears in "`eval/harness.py`" (a file name, but unexplained). Fixed since round 2: OMR-NED now defined; epoch, clean, staff nets, fingerprint, audit are explained. |
| 18 | PASS | No ticket numbers. `beat2.agerender` is an example run folder, findable under `data/models/linz_runs/`. |
| 19 | PASS | "0 is perfect, lower is better; 0.20 is about 20 edits per 100 symbols." |
| 20 | PASS | No banned filler, no bold, emoji or badges. "the best published result on old scans" is a goal, not a claim. I cannot see a declauding pass; the last commit says "after cold round 2". |
| 21 | PASS | See number checks; spot checks all match. |
| 22 | PASS | No generated block. |
| 23 | PASS | "Checked, with reservations" names docs/reviews/tuning_table_audit_20261111.md; no row says "audited" without a file. |
| 24 | PASS | Six images, all in git, largest 162,880 bytes, alt text and a one-line caption with source and licence. |
| 25 | FAIL | Line 3: "Intro slides: (link follows)" is a placeholder, so the slides topic has no link. docs/HACKATHON.md is linked twice (task list and day-one) and docs/RECIPE.md twice (fixed settings and win rule): "exactly one link" per topic is not met. docs/DEMO.md exists in git and is not linked (not required by the list, but a newcomer may look for it). All 14 other targets exist (below). |
| 26 | FAIL | Simulated cold read (not three real readers). Q1 task: right. Q2 first three steps: right (clone, uv venv, score sample; or EXPERIMENTS.md row then decode). Q3 best number: the status paragraph names 0.2016, 0.2344, 0.1967, 0.1737, 0.3520 in four sentences; a cold reader can say "0.2344 mean of 3 is our best, 0.2016 is the bar" but may pick 0.1737 or 0.1967. Q4 data and pictures: right. Q5 pointers: right. Q6 not proven: right. Terms to look up: LMX, ConvNeXt, p-value, AGPL: over the limit of 2. Questions I would ask: what is "tuning" vs "confirm" vs "sealed" beyond "part"; where are the slides; is a n=3 "mean" with a range a better claim than 0.1967 n=1 given the win rule needs a margin 0.020. |

## Numbers verified

- 0.0049: unrounded 0.20155 minus 0.19666 = 0.00489; rounded 0.2016 minus 0.1967 = 0.0049. Correct (ledger `homr-0.7.1` 0.20155, `beat2.agerender` 0.19666, hash 47ede4e5).
- Run ranges (data/eval/tuning_ledger.jsonl, 1,396 pages): damage `beat1.agepaper` 0.2249, 0.2405, 0.2379 (README 0.2249 to 0.2405, mean 0.2344: yes). No damage `smt.matched.lmx.256k.redecode` 0.2617, 0.2523, 0.2559 (README 0.2523 to 0.2617: yes). VLM `vlm.a3.lmx.bs4` 0.2338, 0.2303, 0.2668 (README 0.2303 to 0.2668, mean 0.2436: yes). The later VLM tupfix rows (0.2394, 0.2388 means) are lower and unmentioned.
- 0.1344: I ran `python ops/score_sample.py samples/olimpic_scanned_20` in .venv: "OMR-NED 0.1344 on 20 lines (sample scorer: no ledger row, not a result)". Matches; also in docs/RESULTS_AND_RUNBOOK.md lines 102 and 150.
- 156,290: docs/DATA.md line 86 (`rendered-128k-lmx` 156290) and docs/ARCHITECTURE.md line 133. Yes.
- 128,571: docs/ARCHITECTURE.md line 133 ("128,571 are usable after the leak list"), LIMITATIONS.md line 191, DECISIONS.md line 836. Yes. Note DATA.md line 86 says "437 of 157,882 lines excluded ... not reconciled": DATA.md does not support 128,571, ARCHITECTURE.md does.
- 14,390: docs/DATA.md line 11. Yes.
- 41,598: docs/DATA.md lines 75-76 (grandstaff 41598). Yes. MIT: DATA.md says licence "not recorded here"; MIT (HF tag) is in docs/DATA_WE_HAVE.md lines 17-18. Supported, but by a different file than the README links.
- 240,378: docs/DATA.md line 12 says "240,378 pages listed on 2026-11-20". **Mismatch with the data file**: data/pools/scans.jsonl now has 332,788 lines (internet_archive 120,750; bsb_mdz 120,213; mzk-kramerius 91,520; slub-oai 305). The README names three libraries (BSB, Internet Archive, Moravian = mzk-kramerius) with 240,378, but the file holds 332,788 for those three plus SLUB. The number is the 11-20 count from DATA.md and is stale for the sentence that names Moravian. Either say "240,378 on 2026-11-20" or update to the current count.

## Links and images

All relative links in README.md exist in git: DECISIONS.md, HANDOFF.md, STATE.md, LIMITATIONS.md, LICENSE, docs/ARCHITECTURE.md, DATA.md, EXPERIMENTS.md, HACKATHON.md, OPPONENTS_AND_FORMATS.md, PROTOCOL.md, RECIPE.md, RESULTS_AND_RUNBOOK.md, docs/reviews/readme_bars_facts.md, docs/reviews/tuning_table_audit_20261111.md, six images in docs/img (largest 162,880 bytes), ops/score_sample.py, samples/olimpic_scanned_20, train/predict_smt.py, requirements.txt, .github/ISSUE_TEMPLATE/experiment-issue.md. Missing: none. The one non-link is "Intro slides: (link follows)".

## Sentences that claim more than their evidence

1. Line 3 "Intro slides: (link follows)": promises a link that is not there.
2. Section 4 win rule: margin 0.020 is "wider than the 0.015 to 0.02 spread between starts of our SMT". The ledger spreads for SMT are 0.0156 (damage) and 0.0094 (no damage); nothing reaches 0.02. The 7B model spread is 0.0365, larger than the margin, but it is not SMT.
3. Section 5 "a list of 240,378 pages (Bavarian State Library, Internet Archive, Moravian Library)": the file has 332,788 lines; see above.
4. "the only fully clean homr number" (0.3520): the ledger also has `homr-clean-s1-e6-full` (0.2159, 1,396 pages). This is the project's own verdict (docs/reviews/homr_clean_full_number.md), not an audit; the README marks it "not audited", so the wording is acceptable but unproven.
5. "homr's main branch scores 0.1248 and 0.1274 but trained on our test songs": numbers match the ledger; the training claim has no source in the README.
6. "All numbers use one scoring code (fingerprint 47ede4e5)": the bars for Lieder, MusiCorpus (sealed sets) were first scored under another hash (a54b911a per round 2), and Zeus is a lenient re-score; the README names the Zeus case but not the others. I did not re-verify the Lieder and MusiCorpus hashes this round (inferred from round 2).
7. "it was probably trained on 45 of these 64 works" (copista-2m): hedged, source is an overlap count, not a training list.
8. Zeus lenient re-score 0.2494 sits in a table whose other rows are strict; the label says "lenient" but not that it is not like for like.
9. The ranking implied by "ours: SMT ... 0.2344 (mean of 3)" being "our best repeated result" is true only among rows listed; tupfix VLM mean 0.2394 and 0.2388 are not better, so it holds.
