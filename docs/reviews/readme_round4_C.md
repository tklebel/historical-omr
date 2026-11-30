# README round 4, reviewer C (adversarial, fresh read), 2026-11-29

Verified by command: links, image sizes, ledger numbers, note text, word and line counts. Judged by reading: criteria, over-claims. Item 26 is my own cold-read self-assessment, not three sonnet readers.

Result: 5 FAIL (items 3, 5, 9, 17, 26). Items 1-6: two fail (3, 5), so the "no failed item 1-6" rule is not met.

## Scores (26 items)

| # | Result | Reason |
|---|---|---|
| 1 | PASS | Two sentences give input, output (MusicXML), and what goes wrong on old scans. |
| 2 | PASS | Goal, date 2026-11-24, opponent homr 0.7.1. |
| 3 | FAIL | Numbered list covers data, damage, training, decoding, scoring, but never says which steps are done and which open. Open questions sit in section 2 only. |
| 4 | PASS | Step 3: SMT, 10.9 M parameters, from scratch, image encoder, 8-layer decoder, LMX example, link to ARCHITECTURE. Encoder size not given; acceptable. |
| 5 | FAIL | Table has 10 rows (limit "about 8"). Same numbers (0.2016, 0.2344, 0.1967, 0.2344) are repeated in the Status paragraph. |
| 6 | PASS | Five bars with part, item count, number, holder. n and audit mark are given once in the lead line ("n=1, not audited, unless marked"), not per row. Lieder hash (a54b911a, older) is only in N5, not in the line. CollabScore says "no number yet". |
| 7 | PASS | One win rule: 0.1816, every start below 0.2016, 95% interval excludes zero; "one run never counts". 0.1816 = 0.2016 - 0.020, correct. |
| 8 | PASS | Status paragraph and the sentence under the table: homr-retrained rows are own claims, n=1, unaudited. |
| 9 | FAIL | Sizes and roles are given, but licences are not per dataset in the section (deferred to DATA.md and N8). The no-picture line ("Polish, MusiCorpus and CollabScore have no picture here") gives no reason. Roles of Polish/MusiCorpus/CollabScore are not stated in this section. |
| 10 | PASS | Setup, score command (`ops/score_sample.py`, exists, sample README confirms 0.1344), pick-up path, new-experiment path (template exists), GPU rule. Placeholders RUN/MODEL_NAME are explained. Gap: a reader without cs2 is not told what to do about data. |
| 11 | PASS | "Rules" section near the end: harness frozen, confirm/sealed once, no Hugging Face upload, no weights/logs. GPU rule is in the Start section. |
| 12 | PASS | Order task, doing, how, results, data; findable headings. |
| 13 | PASS | Lines 5-25 hold the bar (0.2016), the task and the goal. The bar term "homr 0.7.1" is explained only at line 17. |
| 14 | PASS (note) | 105 lines. 1,609 raw words, 1,190 words of prose after removing table, code block and image tags. Within "about 1,500". Every link target is in git (see below). |
| 15 | PASS | One pointer to HANDOFF.md and STATE.md. |
| 16 | PASS (note) | Most sentences are short. The metric sentence on line 35 is about 50 words, and the table intro and the audit sentence are long. |
| 17 | FAIL | Not spelled out or explained: LMX (used in the example and step 3), NED in OMR-NED, "epoch" (two table rows), "scoring-code fingerprint", "tuning", "confirm", "sealed" (only half explained), "OLiMPiC", "homr" as a name, "staff finder". The banned list itself is clean: seed is explained in the same sentence, no checkpoint, harness, pipeline, arm, lane. |
| 18 | PASS | Only `o0097` (explained, in N7) and `beat2.agerender` (a path example in the pick-up bullet). Both can be looked up. |
| 19 | PASS | Metric defined with an example, "0.20 is about 20 edits per 100 symbols of both scores together". Long but complete. |
| 20 | PASS | No filler words found, no badges, no emoji. I cannot see that a declauding pass was run after the last edit. |
| 21 | PASS | All 6 requested numbers re-checked (below). Every table number carries n. |
| 22 | PASS | No generated block. |
| 23 | PASS | No row says "audited". "checked, with reservations" points to `docs/reviews/tuning_table_audit_20261111.md`, which exists. Its header is a 2026-11-28 re-check of damage vs control. It does not cover the 7B or homr rows, and those say "not audited". |
| 24 | PASS | 8 images, all in git, largest 226,696 bytes, all with alt text. Captions give source and what it shows. Licences of the GrandStaff, Lieder and Quartets images are only in N8, not in the caption. |
| 25 | PASS (note) | Every topic has a link. RESULTS_AND_RUNBOOK, EXPERIMENTS, RECIPE, HACKATHON are each linked 2 to 3 times; not "exactly one". The slides link is a private Claude artifact that "Ruggero shares", so a stranger cannot open it. |
| 26 | FAIL | Self-test: Q1 to Q6 answerable (Q2 steps are clear, Q6 is clear). I had to look up more than 2 words: LMX, NED, epoch, fingerprint, tuning/confirm/sealed. Questions I would ask: what does "not clean" mean for the SMT rows (the word is defined as "no part of the model saw our test songs", but the 122 matching lines are only in N2)? Who is the "someone other" auditor? What do I do without the cs2 account? |

## Footnotes N1 to N9

All nine exist in `docs/RESULTS_AND_RUNBOOK.md` (lines 9-17). Each says what the README says it says.

- N1 metric: OK. o0097 is 36 edits, 102 symbols in the true score, 208 in both; 36/208 = 0.1731 matches the caption.
- N2 clean: OK. It covers the 122 of 8,000 SMT/7B lines, the homr main branch trained on our test songs (not a bar), and the epoch-6 and epoch-12 rows.
- N3 audit: OK. The audit file exists. Welch p = 0.025, permutation p = 0.10.
- N4 7B: OK. Start 0 is a mixed decode (624 lines at batch 16, 772 at batch 4).
- N5 fingerprints: OK. Per test set: 47ede4e5 and a54b911a, Zeus, the homr crash. Gap: the README cites N5 after "other papers' numbers (other metrics)", but the Polish scale warning (0.5240 vs 65.76) is only in the README line and in `readme_bars_facts.md`, not in N5. N5 does name that file.
- N6 Lieder: OK. 45 of 64 works, copista-2m inferred.
- N7 o0097: OK. 33 wrong-note and 3 wrong-flag edits, explanation, 0.173 vs 0.1967.
- N8 licences: OK. OLiMPiC CC BY-SA, Lieder/Quartets CC BY 4.0, GrandStaff dual (MIT card / CC BY-SA 4.0 paper), BSB item bsb00001229 page index 8, paper-texture source.
- N9 pool: OK. 332,788 pages (README says 332,788), 128,571 of 156,290.

## Caveat list: none lost

| Caveat | Where |
|---|---|
| Metric counts symbols of both scores together | README line 35 (in words) and N1 |
| SMT/7B: 122 of 8,000 lines match a test answer | N2 only. The README's definition of "Clean" points to N2, but no SMT row says anything. |
| 7B start 0 mixed decode | N4 (README row has the [N4] mark) |
| Fingerprints per test set | N5 (README says "All rows use 47ede4e5" and cites N5 for the bars) |
| Lieder overlap, inference | N6 (README mark) |
| GrandStaff dual licence | N8 only (README says "Licences: N8") |
| BSB page id | N8 |
| o0097 explanation | N7, plus README caption "do not read 0.17 as three errors" |
| Epoch-6 row | README row and N2 |
| homr crash | README row and N5 |

## Links and images

- Every relative link target is in `git ls-files`: 13 files (DECISIONS, ARCHITECTURE, DATA, EXPERIMENTS, HACKATHON, OPPONENTS_AND_FORMATS, PROTOCOL, RECIPE, RESULTS_AND_RUNBOOK, HANDOFF, LICENSE, LIMITATIONS, STATE). All 8 `src` images are tracked.
- Image sizes in bytes: 67,207; 69,871; 226,696; 130,016; 17,344; 34,603; 129,819; 162,880. All under 300 KB.
- Command paths exist: `.github/ISSUE_TEMPLATE/experiment-issue.md`, `ops/score_sample.py`, `samples/olimpic_scanned_20` (tracked), `requirements.txt`, `train/predict_smt.py`. `data/models/linz_runs/beat1.agepaper.s0` exists.
- I did not run the setup commands and did not open the Claude artifact link.

## Six numbers against `data/eval/tuning_ledger.jsonl` (all under fingerprint 47ede4e5)

- 0.1737: `homr-clean-s1-e12-full`, 0.1737. Matches.
- 0.2159: `homr-clean-s1-e6-full`, 0.2159. Matches.
- 0.2344: mean of `beat1.agepaper` s0/s1/s2 = 0.2249, 0.2405, 0.2379 = 0.2344. Matches. The range 0.2249 to 0.2405 is also right.
- 0.2436: mean of `vlm.a3.lmx.bs4`/`.lenient` s0/s1/s2 = 0.2338, 0.2303, 0.2668 = 0.2436. Matches. The range 0.2303 to 0.2668 is also right.
- 0.3520: `homr-clean-s1-e12-cleannets-full`, 0.3520. Matches.
- 0.2016: `homr-0.7.1`, 0.2016. Matches.
- Also checked: no-damage mean 0.2566 = (0.2617 + 0.2523 + 0.2559)/3, range correct; 0.1967 = `beat2.agerender`; Zeus 0.2494; copista-28m 0.2841.

Side note: the ledger holds later re-decodes of the SMT control and of the 7B run (`.tupfix`, `.tupfix3`) with different values (SMT tupfix3 mean 0.2457; 7B tupfix3 mean 0.2388). The README rows use the older decode path, which the audit also used. The README does not say why. Not a README error, but a reader grepping the ledger will meet a second set of numbers.

## Sentences that claim more than their evidence

1. "Our best repeated result is 0.2344 (mean of 3 runs)." Supported by the ledger, but the row beside it is checked "with reservations": damage beats no damage at Welch p = 0.025 and permutation p = 0.10 (N3). The README does not give the reservation in the row.
2. "the only fully clean homr number" (0.3520 row). N2 says "our own verdict, not an audit". The table row says "not audited", which carries this, but "fully clean" in a table reads stronger than the evidence.
3. "Clean: no part of the model saw our test songs [N2]." The definition makes the SMT and 7B rows look as if they would pass; N2 says all of them fail it (122 of 8,000 lines match). Only readers who open N2 see this, so the README alone suggests SMT/7B are clean.
4. "ours: homr transformer retrained ... 0.1737 ... not audited; not clean". The row is the best number in the table, and it is not clean, n=1, and unaudited. The row text says so, but the Status line ("No model of ours has shown it beats that") is the careful reading and the table order puts it first. Not an over-claim, but it is easy to misread.
5. "the best published result on old scans" (goal). It is a goal, not a claim. Fine, but the next sentence "We want to beat it" and the Status line say we have no old-scan test with true scores, so the goal cannot be measured today.
6. "Zeus (OLiMPiC authors), lenient re-score 0.2494" lies beside our rows as if comparable. N5 says it is the lenient re-score under the same fingerprint, so this holds. "Lenient" is not explained in the README.
7. "A score near 0.2: test page o0097 ... = 0.173". The line scores 0.173 but the run averages 0.1967. The caption is accurate, and N7 says "we did not check why" the scorer counts 33 note errors. The caption still says "Three rests differ", which is true of the engraving only.
8. "our run matches its README (0.0865)" for Quartets: 0.0900 vs 0.0865 is within the audit tolerance 0.03 (baselines "reproduced"). "Matches" is a little strong but supported.
9. "Polish ... Transcoda 59M on our scorer" is flagged not comparable to its paper. Fine.
10. Slides: "link on request (a private Claude artifact that Ruggero shares)" next to a URL. Self-contradictory: a reader cannot tell whether the URL opens.

## Recommended fixes (not applied)

1. Items 3 and 17: add "done / open" to each step and spell out LMX, NED, epoch, fingerprint.
2. Item 5: drop to 8 rows (for example, remove the epoch-6 and copista-28m rows into EXPERIMENTS, or merge Zeus).
3. Item 9: add licence in a few words per dataset, and one clause for why three sets have no picture.
4. Add "all SMT and 7B rows have 122 of 8,000 training lines that match a test answer" to the "Clean" definition or to the two rows.
