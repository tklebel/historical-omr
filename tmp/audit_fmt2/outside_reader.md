# Outside reader: input audit for the stage 2 format table (kern, LMX, both, kern-lmx)

Read-only check, 2026-11-01 ~08:20Z, by an Opus auditor. Everything below was recomputed by importing the real
`train/train_smt.py` (with `.venv-gpu`, CPU only) and the datasets, not by reading `samples.jsonl` alone.
Scratch scripts: /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/check1.py, check2.py.

## 1. The 20 samples: are the targets faithful to the raw fields and to the image?

### Mechanical faithfulness (code -> token strings): no defect found
For all 20 ids I rebuilt each row's sequence the way `batch()` does (train_smt.py:146, `<bos>` + `w2i.get(t, <unk>)` + `<eos>`)
and compared with samples.jsonl. All 8 checks pass on all 20: ekern and lmx fields equal the dataset rows, `kern_tokens ==
tokens(ekern)`, `both_target_as_decoded`, `kern_lmx_step_0` (= kern) and `kern_lmx_step_30000` (= LMX) are byte-identical to
my rebuild, and n_kern/n_lmx/n_both match.
- `<sep>` sits exactly once, between the last kern token (`*-`) and the first LMX token (`measure`); it is id 399 in
  vocab_both.json and never occurs inside any ekern or lmx field (0 of 8,000).
- `<unk>`: 0 tokens over all 8,000 selected lines for kern (vocab_bekern), LMX (vocab_lmx) and both/kern-lmx (vocab_both).
  vocab_both = 219 bekern + 184 LMX - 4 shared specials + `<sep>` = 400; no non-special token string is shared between the two
  vocabularies, so no kern token and LMX token collapse onto one id.
- The lmx field equals the authors' `.lmx` file next to the image (whitespace-normalised) for all 14,390 rows
  (lmx_target.sample_lmx). The ekern of olimpic-synthetic-lmx equals olimpic-synthetic-norm for all 14,390 ids.
- No `!` comment records, no foreign `**` spines, no LMX line that does not start with `measure`, `lmx_tokens` field matches.
- The kern and LMX parts describe the same music in every sample I compared by hand (pitches, durations, chords, beams, ties,
  clefs, key): 5988382/p2-s1, 6582062/p6-s3, 4986023/p1-s4, 5991473/p7-s2, 6260168/p3-s2, 5855622/p1-s2.

### Against the image (6 images viewed next to both fields)
Both formats match the notes drawn. But the kern target carries LESS of what the image shows than the LMX target, and in one
respect MORE than the image shows. This is a difference in information between rows, not only in format:

| What the image shows | LMX target | kern target (olimpic-synthetic-norm) | lines affected (of 8,000 selected) |
|---|---|---|---|
| slurs | `slur:start/stop` | absent (no `(` `)` in bekern vocab) | 5,847 lines |
| printed naturals / courtesy accidentals | `natural`, `sharp`, `flat` as printed | absent: raw ekern has `X` display markers (63,728 in 14,390 lines), norm strips all of them; `n` never occurs | 4,926 lines with a printed natural |
| staccato, accent, tenuto, fermata, arpeggio | yes | absent (`:` arpeggio survives in some lines) | 1,337 / 1,212 / 333 / 700 / 957 lines |
| tuplet brackets/numbers | `tuplet:start/stop`, `3in2` | only as durations (`12`, `20`) | 1,223 lines |
| tremolo strokes | `tremolo:*` | written out as 64th notes | 6582062/p6-s3: 2,066 kern tokens vs 256 LMX |
| hidden rests (not drawn) | `print-object:no rest` | plain `r`, no `y` invisibility marker anywhere (0 lines) | 1,728 lines: kern asks the model to write rests that are not in the image |
| final barline style | absent | `==`, `=:|!` etc. | LMX roundtrip shows `wrong barline` 58 |

Concrete examples I looked at:
- 5988382/p2-s1: image bar 2 bass has a natural sign on A2, bar 3/4 several naturals, slurs over each bar. LMX has
  `half dot natural` and `slur:start`; kern has `2·.·AA` with nothing for the natural and no slurs.
- 5991473/p7-s2: two fermatas over the final rests. LMX `rest quarter fermata` twice; kern `4·r` twice.
- 5855622/p1-s2: bar 2 accent on B3 (LMX `accent`, kern none); bar 3 first upper rest and the bass rests after the first
  eighth are not drawn (LMX `print-object:no rest`), kern writes `8·r`, `4·r`, `8·r`, `2·r` as ordinary rests.
- 6582062/p6-s3: bass half-note tremolos drawn with 3 strokes; kern spells them out as 64ths (`64·BBB·-·LLLL`, ...), which is
  why this line is 2,066 kern tokens and is dropped from kern, both and kern-lmx but kept in LMX.

How much this moves the score (measured from the existing per-page results in data/eval/results/format.olimpic8k.*):
edits classed slur/articulation/ornament/tuplet/fermata/arpeggio/tremolo are 13,115-14,402 per seed for kern vs
11,507-11,976 for LMX and 11,028-12,280 for both, i.e. 4-5% of all edits in every row. Removing them from the NED moves kern
0.4836 -> 0.4634 and LMX 0.3600 -> 0.3422 (seed 0), so this information gap explains only a small part of the kern-LMX gap.
The kern roundtrip ceiling (data/reports/kern_roundtrip_olimpic-dev.json, 300 dev lines) is 0.066 vs LMX 0.034
(lmx_target_roundtrip.json, 200 train lines; different line sets, so not a like-for-like comparison).

Not an input defect, but seen while checking: kern predictions carry 20,824 `wrong keysig` edits (seed 0) against 369 for LMX
and 520 for both. That is about 6-7% of the kern edits and is absent from the gold kern roundtrip, so it comes from model
output or the kern->MusicXML converter (hum2xml/converter21), not from the targets. It makes kern's NED partly a property of
the kern conversion path. kern-lmx avoids it because it is scored through LMX.

## 2. Code paths for kern-lmx and both

- Switch point. `switch_step = round(steps * switch_frac)` (train_smt.py:239; manifest copy at :220) = round(26,666.67) =
  26,667. `target_for` (:163-165) gives kern for step < 26,667, LMX from 26,667. Steps are 0-indexed global steps
  (sampler `range(step, a.steps)`, :240), so 26,667 kern steps (0..26,666) then 13,333 LMX steps. Built batches confirm:
  step 26,666 targets start `*clefF4 <t> *clefG2`, step 26,667 start `measure key:fifths:4 ...`, step 39,999 LMX, no `<sep>`
  anywhere. The switch falls mid-epoch (per_epoch 499; epoch 53, position 220).
- Same images and order in both phases: yes. Order depends only on (seed, epoch) (:169), augmentation on (seed, step)
  (:170-171), neither on target. I built step 26,672 with target kern-lmx and with target kern on the same rows: image tensors
  identical. The kern-lmx images also equal the kern ROW's images at steps 5 and 26,672 (same 7,986 ids, same order,
  STAFF_PAD 1.0 for both sources). They do NOT equal the LMX row's images at the same step: the LMX row has 8,000 lines
  (per_epoch 500), so its permutation and every batch differ. So kern-lmx vs LMX is not "same images, same order"; it is
  the same 7,986 of 8,000 lines in a different order.
- Resume. A rebuilt step is bit-identical (images and targets) when built twice, and the target is a pure function of the
  global step, so a resume from last.pt (saved every 2,000 steps, :261) replays the same targets. Caveats: (a) on resume the
  switch comes from the command line (`a.steps`, `a.switch_frac`, :239), not from the saved manifest, and nothing asserts that
  the manifest's target, switch_step or data_ids_sha equal the current run's; queue_c lines pass no --switch-frac, so a change
  to the default in train_smt.py between nights would move the switch silently. (b) Dropout/other main-process randomness is
  seeded once (:216) and not restored, so a resumed run is not bit-identical in its updates (targets and images are).
- Dropped lines (MAX_LEN 1,512 incl. bos/eos, :211-213), recomputed over the 8,000 selected:
  kern 14 dropped (7,986 kept, sha beb2d2b5...), LMX 0 (8,000, sha 54fd243f...), both 37 (7,963, sha 9b0b5052...),
  kern-lmx 14 (7,986, sha beb2d2b5..., the same id set as kern). These shas equal the manifests of the existing kern, LMX
  and both runs. The 14 kern drops are inside the 37 both drops; 23 more lines are dropped from both only. So the rows do
  not train on the same lines: LMX sees the 14 longest-kern lines (tremolo-heavy, e.g. 6582062/p6-s3) that all other rows drop.
- The output layer has 400 rows from step 0 (prereg says so). The prereg phrase "the LMX rows of it are untrained until the
  switch" is not exact: through the softmax and AdamW weight decay those rows get gradient during the kern phase (pushed down).
- No LR schedule; one constant LR across the switch; Adam state carries over. Stated as "same optimizer" in the prereg; fine.

## 3. Decode and score read the right part

- kern-lmx: `run_target` maps it to `lmx` (predict_smt.py:29). Decode writes the whole output as LMX (:79), score sends it to
  `lmx_to_musicxml(strict=True)` (:103). A kern-lmx model that still writes kern tokens fails strict conversion and scores
  NED 1 via the harness placeholder, counted in n_failed_lines. Correct.
- both: decode splits at the first `<sep>` (:32-35, :76); kern part detokenized into `ekern`, LMX part into `lmx`. Score
  takes the `else` branch (:102-103) and reads `preds[p]["lmx"]`, so only the LMX part is scored. No `<sep>` -> empty LMX ->
  "empty" -> NED 1. Correct as stated. The cap (MAX_LEN-1 = 1,511 generated tokens, :65) is shared by kern+LMX, so long eval
  lines are more likely to lose their LMX part in this row (37 decoded lines at the cap per STATE.md:25).
- kern: unchanged path through ekern_to_musicxml (:100-101).
- No scoring script for kern-lmx exists yet (jobs/score_both.sh loops `for fmt in both`; its header comment still calls those
  runs "kern-then-LMX", a leftover of the mislabel the prereg corrects). The model name used for kern-lmx scoring must differ
  from `format.olimpic8k.both` or it lands in the same data/eval/results directory.

## 4. Could NOT check
- The kern-lmx runs themselves: none exists yet (train/runs has no format.olimpic8k.kernlmx.*). Everything above is about code
  and data, not a trained model or its manifest.
- Whether musicdiff counts hidden rests (print-object:no) in the gold, i.e. whether kern's visible-rest targets cost score.
- Whether the `wrong keysig` edits for kern come from the model or from the converter (would need converting gold-kern for the
  1,396 scanned dev lines).
- The eval-side images and gold (olimpic-scanned tuning) beyond the result files; eval/harness.py was not exercised.
- Augmentation (`augment`) internals and degrade.py; I only checked that its output is deterministic per step.
- I viewed 6 images of 20; the other 14 were checked only field-to-target, not against the picture.
- GPU behaviour (bf16, flash-attn), DataLoader worker ordering on hel.

## PROBLEMS FOUND
1. Information differs between rows, not only format: the kern target (norm ekern) has no slurs (5,847/8,000 lines), no printed
   accidentals (X stripped, 4,926 lines with printed naturals), no articulations/fermatas, no tuplet marks, and writes 1,728
   lines' hidden rests as ordinary rests. Evidence: vocab_bekern.json has no `(`, `)`, `'`, `;`, `y`, `X`, `n`; counts above;
   images 5988382/p2-s1, 5991473/p7-s2, 5855622/p1-s2. Measured cost is small (slur/artic-class edits 4-5% of edits in every
   row), but the table should say kern = "kern without slurs, articulations and printed accidentals".
2. Dropped lines differ by row: kern 14, kern-lmx 14 (same ids), both 37 (includes the 14), LMX 0. The LMX row alone trains on
   the 14 longest-kern lines.
3. kern-lmx vs LMX do not share image order: kern-lmx batches equal the kern row's at every step, not the LMX row's (different
   line count -> different permutation). Prereg text "same 8,000 lines" is 7,986.
4. Resume takes the switch step from CLI arguments and does not check them against the saved manifest (train_smt.py:229-239);
   safe only while the queue line and the code default stay unchanged between nights.
5. Minor wording: LMX output rows are not untrained before the switch (softmax and weight decay touch them);
   jobs/score_both.sh header mislabels the both runs as kern-then-LMX.

## NONE FOUND IN
Token construction for all four rows (20/20 samples rebuilt byte-identical); `<sep>` placement; `<unk>` (0 over 8,000 lines,
all vocabularies); vocab_both composition and id overlap; lmx field vs authors' .lmx files (14,390/14,390); ekern equality
between -lmx and -norm datasets (14,390/14,390); switch at step 26,667 exactly; target independence of images and order;
replay of a step; selected-id shas vs existing manifests; decode/score routing for kern, both and kern-lmx.

## NOT CHECKED
Trained kern-lmx runs (none exist); musicdiff treatment of hidden rests; source of kern `wrong keysig` edits; 14 of 20 images
against the picture; harness internals; GPU-side determinism.
