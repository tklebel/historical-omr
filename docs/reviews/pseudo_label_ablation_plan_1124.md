# Machine transcriptions of the scanned pages: does the ablation exist, and the release rule (written 2026-11-24 for the Manager; plan only, nothing run)
Ruggero 2026-11-24: "Can u release the synth transcriprs od the scanned pages if they are usuelf to train the model, like id the synth ablation worked etx". Manager's release rule: (a) gain shown with its n runs and a cold audit; (b) transcriber trained on synthetic and open-tier lines only; (c) library terms allow it; (d) quality filter measured; (e) label on each transcription.

## 1. What exists
- No finished ablation of scanned pages plus machine transcriptions against without them. grep of DECISIONS.md, STATE.md, docs/PLAN_v2.md, docs/sota_data_plan.md: only the filter threshold (D 2026-10-13: PSEUDO_LABEL_SYM_THRESHOLD = 0.25, measured on real OMR output; on handwritten MusiCorpus it rejects 59.7% of correct answers) and the plan text. Planned in the ledger as T31 (Part C: teacher pseudo-labels of the 240,378 unlabelled scans with the checker, due 2026-12-22, not started) and T32 (hero run with self-training, 2027-01-12).
- The only models we have are trained on synthetic OLiMPiC lines (8,000 lines, 40,000 steps; best output format LMX, OMR-NED 0.3376 on the tuning set, 5 random starts) — a weak teacher; a better one (256,000 steps, F3) is not trained.
- Not measured yet: transcription speed on whole pages, share accepted by the filter on our scans, error rate on a read sample. The line-reading speed is 42,090 lines per GPU-hour (docs/SPEED_20261116.md); pages need system detection first, with no measured cost here.

## 2. Design (to preregister; GitHub issue first, then A07 stamp and pick-lane before any GPU submit)
- Teacher: the best synthetic-only model at the time (8,000-line model now; F3 model if it exists). Student: same recipe as the format study, LMX target first.
- Arms, same step count, n = 3 random starts each: (0) synthetic lines only; (1) synthetic + accepted machine-transcribed scan lines; (2) synthetic + the same number of extra synthetic lines (size control). Test: OLiMPiC scanned tuning-dev (1,396 lines) and dev2, both said aloud as tuning sets; sealed sets not touched.
- Quality filter measured first: accepted share, and error rate on a read sample of 100 accepted lines (read against the image by a cold sonnet agent, labelled not human-read, unless Ruggero names a person).
- Cost: 3 arms x 3 starts x about 1.1 h (8,000-line recipe, from the 64-72 min note) is about 10 H100-h, plus transcription (not measured). No GPU on artemis (Kirill's); MUSICA idle queue or hel at its hours.

## 3. Rows (dates only from the existing ledger: T31 12-22)
- T162 prereg draft and issue (can start now, no new input): 11-28.
- T163 measure: transcription speed, accepted share and read-sample error on 200 pages: 12-03.
- T164 ablation runs and table: 12-10.
- T165 cold audit of the ablation: 12-14.
All before T31's 12-22. If T163 shows the accepted share is near zero (as on MusiCorpus), the ablation is not run and the transcriptions are not released; the row says so.

## 4. Tier of each set (rule: the stricter of the scan library's terms and the transcriber's training data)
- Scan side, from the pool rights strings: BSB 43,292 pages Public Domain Mark (A candidate), 29,302 CC BY-NC-SA 4.0 (C); Internet Archive about 62,300 pages Public Domain Mark (A candidate), 3,248 CC BY-NC (C), rest other strings; MZK 91,520 pages with "public" access and 6,318 with no licence text (E until its terms are quoted); SLUB 305 PDM (A candidate). Library terms for redistribution of the scans: being quoted in docs/reviews/scan_pages_release_1124.md (worker running); a PDM string does not remove a library's own terms page.
- Transcriber side: a model trained on synthetic OLiMPiC lines is trained on CC BY-SA data (share-alike), and PDMX scores carry mixed per-score licences; so even "synthetic-only" is not plainly open tier. Question for Fable: does a CC BY-SA training set make the transcriptions share-alike? Until answered, all machine transcriptions are tier C (research) with the label.
- Label on each transcription (rule e): "machine transcription, model <name and hash>, <date>, not checked by a person".
VERDICT: PLAN (no ablation exists; four rows added; nothing run)
