# T0: does cutting long lines at a barline help? Preregistration, written before any image is cut

Written 2026-11-24T14:55:12Z (date -u). Cleared by the Manager 2026-11-24 with the audit fixes (docs: omr-hackathon-memo-audit-20261124). T0 tests the LENGTH / decoder limit only. It is not a density test: a half line keeps height 256 and about 3 px per symbol. The density tests are S2 (SMT height 384) and S4 (7B height 512).

## Lines and arms
Lines: the 464 long-third tuning lines (true symbol count gt_numsyms above 266, from data/eval/results/homr-0.7.1/olimpic-scanned.tuning.json; the id list is written to data/t0/work/lines464.txt before anything else).
Arms, all on those 464 lines, decoded greedily with the saved SMT LMX weights of matched.s0, s1, s2 (artemis copies, md5 verified; 7B later, only if a GPU slot exists):
- P plain: the existing predictions of the three runs (no new decode).
- C control: the uncut line with the header strip pasted at its left edge (so the header appears twice).
- K cut: the line cut at one barline, the strip pasted at the left of the second half, both halves decoded, texts joined.

## Definitions (fixed now; constants may be tuned only on 20 short-third tuning lines outside the 464, and are committed in data/t0/work/constants.json BEFORE the 464 are processed)
- Image: the tuning image after train_smt.load_image (height 256).
- Barline: in every detected staff band (rows between the first and last staff line, found by the horizontal ink projection) a column run of at most 4 px width whose dark pixels cover at least 90% of the band height, at the same x in all bands of the system. Cut position: among such columns with x between 30% and 70% of the width, the one nearest the middle. If none exists the line is left uncut in arm K (reported as 'no cut', scored as arm C's line).
- Strip: the leftmost 160 px (about 19 staff gaps at height 256: system bracket, clefs, key signature, time signature), taken from the original line. Pasted to the left of the second half (the barline column itself is removed) and, in arm C, to the left of the whole line. The strip width is checked by eye on the 20 other lines.
- Join: first half text as decoded; second half text with its leading header removed: after its first 'measure' token drop every directly following token that is key:*, time:*, clef:* or staff:<n>; then half1 + ' ' + half2. A half that hits the length limit or a text that does not start with 'measure' makes the line a failure (counted as no output); nothing is repaired.
- Scoring: the other 932 tuning lines keep their plain predictions; the 464 come from arm P, C or K; the full tuning set is scored by the frozen harness (lenient conversion, hash 47ede4e5) for each of the three starts and each arm. Also, per line, edits / gt_numsyms over the 464 lines (same per-line metric as ops/gap_by_length.py; not the headline). Each scoring adds a candidate row to the tuning ledger (the k of the selection effect grows by the number of scorings).

## What each outcome means (decided now)
- K below P by more than 0.03 in the mean headline over the three starts (0.03 = two SD of the SMT starts) AND long-third per-line error falls by at least 0.05: length is a cause. Next: reading in pieces and random barline cuts in training.
- K within 0.015 of P (one SD) and C within 0.015 of P: length is not the limit; weight goes to resolution (S2, S4) and data.
- K worse than P by more than 0.015: cutting and joining costs more than it gives; drop.
- C worse than P by more than 0.015: the pasted strip harms by itself; K is then not interpretable and only reported.
- Anything in between: no conclusion at n=3 starts of one recipe.

## Limits (stated now)
The models were never trained on half lines, so a small gain understates the effect; the cut is made from the image, not from the answer, so cut errors are part of the result; the strip width and barline constants were chosen by me on 20 other lines; one recipe (SMT 8,000 lines, 256k steps), three starts; 7B not included; the 464 lines are chosen by true length, not by error.
