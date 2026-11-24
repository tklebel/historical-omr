# Amendment to the plan: beat copista (D-2026-11-24-s)

Written 2026-11-24 ~15:30Z. Adds to `docs/reviews/beat_homr_plan_1124.md`; round A (S1-S3, P2, jobs 221520-221522 on Linz) is not changed. Nothing in this amendment is run. Numbers are read from the files named; judgements are labelled. OMR-NED, lower is better.

## 1. Bar table: our best against copista on every set we could use

copista = kobimusic/copista-28m v1.3.4, code and weights unmodified, run by us on CPU (one deterministic run per set; n=1, not n=2: `data/eval/results/copista-28m-1.3.4/*.json` all say `n_seeds` 1). Same scoring code means the frozen harness; the harness hash differs by set (see column), because the page sets were scored before the 11-09 fix.

| set (tier, pages) | copista-28m (ours, n=1) | published by copista | ours today | usable under our rules? | harness hash of the copista row |
|---|---|---|---|---|---|
| OLiMPiC scanned (tuning, 1,396 lines) | 0.2841 (2m: 0.3116) | not reported | 7B LoRA 0.2436 (n=3: 0.2338 / 0.2303 / 0.2668); SMT 256k 0.2548 (n=3) | Yes. Selection set. Ours is 0.0405 below copista (about 2.7 SD of our 3 starts, SD 0.0148 of the SMT recipe). | 47ede4e5, same as ours |
| OLiMPiC scanned (confirm, 1,076 lines of 80 songs) | no number yet | not reported | no number yet | Yes, one look per checkpoint under Part G. A copista confirm look is a baseline look (like homr, row P3): not done. | |
| OpenScore Lieder camera (test, 64 pages) | 0.1844 (2m: 0.1826) | 17.7 on 55 pages (card) | no number yet | Sealed test tier: one look, at the end, for a listed final candidate, after the page pipeline floor is known (Part G rule 9). Not before M6. | a54b911a |
| OpenScore quartets camera (test, 252 pages) | 0.0900 (2m: 0.1127) | 8.7 / 8.647 | no number yet | Sealed, as above. Cannot be won with our output formats: the conversion floor with perfect reading is 0.0655 (LMX) and 0.0855 (kern) (`docs/reviews/page_pipeline_20261109.md` section 4), against copista 0.0900. A model would need a reading error of about 0.025 on 4-part string quartets, which none of our training data contains. | a54b911a |
| Polish scores (test, 112 pages, kern column) | 0.5599 (2m: 0.6166) | 34.4 / 31.5 on the MusicXML column (a different column) | no number yet | Sealed, as above. Not comparable with copista's published 34.4. Transcoda rescored on the same set: 0.5240 (n=1). | a54b911a |
| MusiCorpus test (test, 309 pages) | 0.8679 (2m: 0.8774) | not reported | no number yet | Sealed, as above. copista reads almost nothing here, so the bar is weak. | a54b911a |
| IMSLP piano 32 (hidden answers) | leaderboard 0.1643 (author hidude562) | | none | No. Scoring means sending predictions to a Hugging Face Space; Hugging Face upload is banned until Ruggero names a repo. | |

One more fact for the table: the copista page-set rows carry the old harness hash a54b911a; they should be rescored under 47ede4e5 before the final table (row T154, due 11-27, CPU only, not paused).

## 2. A route that starts from copista's design

copista is three learned parts plus rules: a symbol detector (28.7M, 270 classes), an evidence model (2.03M, re-reads symbols in the context of 1-4 systems), and a rule writer that fixes pitch and per-voice rhythm (`docs/COPISTA_NOTES.md`). Our models are line readers: image to LMX text. What transfers, by the notes' idea numbers:

| idea | what we would do | cost (H100-h, estimate unless measured) | what it fixes | honest chance of a gain over round A's best at n=1 (judgement) |
|---|---|---|---|---|
| 5 scale to a fixed staff space | Resize each line so the staff-line gap is a constant (copista: 10.6 px) instead of resizing to a fixed height; reuse the staff finder from copista's `detect.py`/`front.py` (Apache-2.0). Ours: height 256 gives a gap of about 8.5 px on the tuning set (`train/train_smt.py` line 126), but the gap changes with margins and staff count. | code about 1 day; run 6.2 (256k steps, same as S1) | scale mismatch on long dense lines; same cause as S2 (resolution) but fixes it by content, not by pixels | 20% alone; read together with S2 |
| 7 scan effects | Already S1 (our own `degrade.py`, page mode). copista's scan-effect code is not released. | 6.2 (S1) | clean-render training | read from S1 |
| 3 rhythm arithmetic | Bar lengths as a rescoring term over the beam output of P2. Caution: our own check on handwritten answers rejected 49.5% of correct lines (DECISIONS 2026-10-16), so it can only rescore, not filter. First a CPU measurement: how many measures in our tuning-dev output do not add up, and how many true measures fail the same check. | 0 GPU for the measurement | wrong rhythm and 'whole measure added or lost' errors (SMT 25,144) | 10-15% as rescoring; most pitch errors ('wrong note', 114k-121k) are not touched |
| 1 and 2 corrector with simulated reader errors; context evidence added to the base log-probability | Train a text-to-text corrector on our LMX data with errors drawn from our own models' output (we have the preds of 9 runs), applied to the N-best of P2. No images, so it cannot repair a wrong pitch that the picture alone decides. copista's own version works on glyph detections with their probabilities; we have none. | about 4 | structure errors, not pitches | under 10% |
| detector route (6, and the detector itself) | Not possible by 11-30 and probably not by 12-15. The detector training script and the renderer that writes a box per glyph are not in copista's repository (`docs/COPISTA_NOTES.md` section 4, searched 10-30 over every committed path). Fine-tuning the released 28.7M detector needs box labels: Verovio SVG output with element ids could give them (estimate only, not tried), plus our own training loop around their architecture files. | 20-60 plus about 5 days of work (estimate) | | under 5% by 12-15 |

What to do with the released weights, in order of cost:
1. As a baseline only, already done (rows above).
2. As a teacher on our unlabelled scans (no GPU needed to start; copista ran on CPU): run copista on 200 pool pages (the fresh draw of the #41 amendment, Random(1)), apply the page and line filters of that amendment plus copista's own per-symbol confidence and its bar arithmetic (its writer fills bars by rule, so its output is bar-consistent by construction, which a free check cannot tell apart from right), and read 100 lines with a sonnet agent plus 20 by me. Kill rule unchanged: if more than 50% of read lines are wrong, stop. Copista reads 19th-century prints worse than modern ones (Polish 0.56, MusiCorpus 0.87), so I expect a low yield on the BSB/IA/MZK pool; the measurement says. Cost 0 GPU. If it passes, the three arms of #41 (3 starts each, 6.2 H100-h per run, 56 H100-h) run with copista's lines instead of the SMT teacher's, after an amendment to #41.
3. Fine-tune the detector or the 2M evidence model: the evidence model's training code is in the repository (`train.py`, 70k + 25k steps, batch 24; hours on one GPU) but its input needs tokens from running the detector over rendered pages with per-element labels, and the renderer is missing. Not a route for this week.

## 3. Licences, read from the files and cards

- copista code (kobimusic/copisteria v1.3.4): Apache License 2.0 (`LICENSE`; README section License: "You may use, change and redistribute it, commercially too, as long as you keep the copyright notice and the NOTICE file ... and mark the files you changed"). NOTICE: "Credit KobiMusic and link the repository above in any work that uses or is derived from copisteria, and keep this NOTICE file with it" (`data/raw/github.com/kobimusic__copisteria@fbc5ab60d5b7`).
- copista weights (28m and 2m): Apache-2.0 per the model cards, with the same NOTICE (quote in `registry/sources/kobimusic-copista-28m.yaml`, read 2026-10-11). Use for fine-tuning and for writing pseudo-labels is allowed; obligations: keep the notice, credit and link, say what we changed. Nothing in either text restricts the outputs of the model.
- Training data of the weights: the 2M evidence model saw 31,800 pages rendered from 28,000 PDMX scores (CC0 / public domain); the 87K pages of the detector have no named source. Not measured: overlap with our test sets (the PDMX overlap with the Lieder and quartet test sets is documented in `data/eval/pdmx_overlap.json`).
- Under D-2026-11-24-h a transcription follows the page's terms, so copista-written lines of scans that are not open stay research-only.
- Other starting points (from the registry and `docs/sota_data_plan.md`, not re-read today): LEGATO weights MIT but they need Llama-3.2-11B-Vision, which Meta refuses to EU users; Legato 2 weights Apache-2.0 on the card, gated, request pending, scope research evaluation only (no training on its outputs); Transcoda weights CC-BY-4.0, code AGPL-3.0; MuSViT encoder CC BY-NC-SA 4.0 and gated (Ruggero's ruling T54 pending; a model started from it is research-only); SMT as released (PRAIG/smt-fp-grandstaff, T9) dataset MIT / CC BY-SA 4.0; rokot-omr-2b CC BY-NC 4.0 (baseline only).

## 4. Runs, costs, chances, and what each outcome means

| run | H100-h | n | outcome meanings |
|---|---|---|---|
| C0 copista on 200 pool pages, filters, read of 100+20 lines | 0 | 1 draw | at least 50% of the read lines right: copista can teach, go to C1. More than 50% wrong: stop; the teacher route is closed for this pool. |
| C1 (only if C0 passes) the three arms of #41 with copista lines, one start each first | 3 x 6.2 | 1, then 3 | beats the control mean 0.2548 by more than 0.03 at n=1: continue to n=3. Else drop. |
| C2 fixed-staff-space scaling, 256k steps | 6.2 | 1 | below 0.225 = a signal (read with S2); flat = scale is not the limit |
| C3 bar-sum rescoring of the P2 beam, CPU first | 0 then about 1 | 1 | tuning gain above 0.02 with no new wrong lines: keep |
| C4 corrector on LMX | about 4 | 1 | under 0.01 gain: drop |
| P3b copista on confirm-dev, one baseline look | 0 | 1 | gives the bar for the confirmation set |

Plan-level chance (judgement, not computed): to beat copista-28m on OLiMPiC tuning: already true (0.2436 against 0.2841, n=3 against n=1), and one confirm look settles it. On the sealed Lieder pages (in-domain: OLiMPiC is Lieder): about 40-50% if the page pipeline with the Audiveris detector works (62 of 64 Lieder layouts found), not testable before M6. Quartets: under 3% (floor above the bar). Polish: about 10%. MusiCorpus: about 15% (weak bar, our models never saw handwriting). IMSLP leaderboard: excluded by the Hugging Face rule.

The plan goes to cold audit before any run of the new route. Round A is unchanged and continues.
