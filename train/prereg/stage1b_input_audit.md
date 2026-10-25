# Stage 1b input audit (issue #32), written 2026-10-25T07:37:05Z

Rule: manager relay of Ruggero 2026-10-25, "Before the first GPU job" (input audit). Done before any stage 1b rerun.
Why now: the three seed-0..2 8k runs (Linz jobs 167979-81) died after 10 min on "wandb is not installed" (see Amendment), so no stage 1b number exists yet.

## 1. Fate of every field
| field | fate |
|---|---|
| image (PNG, Verovio render of one PDMX piano line, about 280 px high) | grey, resized to height 256 keeping aspect (INTER_AREA), width clamped to [32, 4096]; training adds the SMT augmentation (contrast fade, blur, perspective, noise); dev gets none |
| ekern text | header line `**ekern_1.0` dropped (rewritten at decode); bar numbers dropped; records, spines, chord notes and the parts of a note become tokens; 219-token vocabulary built once from the full train sets (train/vocab_bekern.json) |
| kept inside the target | clef, key signature, meter, bar lines and repeats, duration, pitch, accidental, beam marks, ties |
| not in the target (not trained, so never scored) | lyrics, dynamics, slurs, articulations, pedal, text, fingering, tempo words |
| id | selection and the G6 leak and work exclusion only; never given to the model |
| source (recipe name) | selection only |
Dev line (OLiMPiC scanned tuning, 1,396 lines, 100 songs): image goes through the same load_image; reference is MusicXML; the decoded ekern is converted to MusicXML by train/kern_target.py and scored by the frozen eval/harness.py.

## 2. Inputs looked at, as the model gets them
24 training examples (8,000-line selection, shuffled with seed 7, image after load_image + augment, tokens after tokens()) and 24 dev lines (seed 11), as montages: tmp/audit_1b/m0..m2.png and d0..d2.png (regenerate: tmp/audit_1b/dump.py). Targets compared by eye on 3 training lines. What I saw:
- Training lines are clean, white, no text, no vocal staff. Some are strongly faded by the contrast augmentation (3 of 24 below 128 grey level; one almost invisible), some blurred or warped. Rest looked right: clefs, keys, meters, repeats and chords on the image match the first tokens.
- Dev lines are real scans with lyrics, tempo words, dynamics, pedal marks, a cut-off vocal staff above and ink from neighbouring systems; some lines have no meter because the system is mid-piece. None of that exists in the training lines. This gap is the question of the experiment, not a defect, and is what stage 1c (scan-style degradation) addresses.
- Nothing blank, nothing cropped mid-staff in either set.

## 3. Same preprocessing on every lane
train_smt.load_image is the one function used by training, by train/predict_smt.py decode and by the dev read; padding is white (1.0) in both. The lanes (hel, Linz) run the same file, so a rerun at Linz must show frozen-file md5s equal to artemis (done at each sync).

## 4. Window with cut counts (32,000-line selection, the largest arm; the 8k and 16k arms are nested inside it)
0 of 32,000 lines longer than the 1,512-token window (longest 1,399 including bos/eos); 0 of 32,000 images wider than 4,096 px at height 256 (widest 4,010); 0 lines with a token outside the vocabulary. Dev: 0 of 1,396 lines wider than 4,096 px (widest 1,497). Decoding stops at 1,512 tokens; lines that hit it are counted by predict_smt (hit_max_len) and reported with the result.

## 5. Smoke test shown failing
train/input_check.py (per example: height, width cap, blank image, empty target, over-length target, unknown token, token round-trip) with tests/test_input_check.py: each bad shape (blank image, 4,096-wide image, unknown token, 1,600-token target, empty target) makes the matching test assert on that problem, and the good example gives none. Run over the 32,000-line selection: {"lines": 32000, "problems": {}}. Not covered: an image that does not match its target (a shuffled pairing would pass); that was checked only by eye on 3 pairs.
Found on the way: select() re-read the exclusion list once per row (80,000 reads), about 9 minutes before the first step; fixed to once per source (test added, 30 s now). The 10 minutes of the failed jobs was mostly that.

## 6. Outside reader
Pending: an opus-auditor read of this file, the montages and the code, brief without my conclusions. Result is appended below.

## Amendment 2026-10-25T07:37:05Z: tracking
Linz has no wandb package and no key; WANDB_MODE=disabled is set in queue.slurm. Stage 1b runs at Linz pass --no-wandb, which train_smt records in each manifest as "wandb": "off". Local manifest.json and metrics.jsonl stay the record (rules/research-process.md: local files are canonical). The prereg line "W&B logging" is therefore not met on this lane; no result is affected.
