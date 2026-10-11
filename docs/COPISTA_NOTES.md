# copista (kobimusic/copista-28m, -2m): what it is, what transfers, what it reports

Read 2026-10-11 through `ops/probe.py`. Code refs are to https://github.com/kobimusic/copisteria @main (v1.3.4), saved copies in the session scratchpad.
Nothing was run and no weights were downloaded: parameter counts and numbers are the authors' claims, not ours.

## 1. Architecture: three learned parts plus hand-made geometry (not one network)
Pipeline (ARCHITECTURE.md top diagram; `pipeline.py:105-112` `transcribe`): page image -> detector -> front end (rules) -> tokens -> evidence model -> writer (rules + Viterbi) -> MusicXML.

| Part | Does | In / out | Params | Trained on |
|---|---|---|---|---|
| Symbol detector `obj-recall-30m` (28m) or `obj-recall` (2m) | finds every symbol; notes/rests also staff position, stem, dots, grace, voice | grey page scaled so staff space = 10.6 px (`detect.py:16`, `imgsz_for` 21-24, range 640-4096) -> boxes, 270 classes, confidence, attribute distributions (`detect.py:100-119`) | 28.7M / 1.94M (cards) | "87K pages" (28m card), source unnamed. Val split by source score (`export.py` docstring), so it is a score-based rendered corpus; the detector-search docstrings also score on "real handwritten scans" (`arch9.py:3-9`) |
| Front end `front.py`, `links.py`, `revise.py` | geometry only: merge overlapping boxes (IoU 0.5), staves from ink lines, systems, bars, assign symbols to staff+bar | detections -> tokens | `links` is a small logistic model; rest hand-written | `links` fitted on rendered pages |
| Evidence model `EvidenceNet` (`model.py:105`) | re-reads each symbol in the context of 1-4 neighbouring systems | token (top-3 classes + probs, P(real), attribute probs, geometry in staff spaces, system/staff/bar indices; `features.py`) -> per-symbol heads | 2,026,222: d=160, 6 layers, 8 heads, ff 640 (ARCHITECTURE.md s4) | 31,800 pages rendered from 28,000 PDMX scores |
| Writer `write.py` (1490 lines) | pitch from staff position + clef + alteration, accidentals carried to bar end, rhythm by Viterbi over 48ths of a quarter per voice, beams/slurs/ties, text from optional OCR | readings -> MusicXML | none | none |

**How the detector's reading and the context are combined** (`model.py:1-13`, `:226-235`): for the heads that have a detector reading (real, class, dots, staff position, voice, grace) `logits = prior_scale * log P_detector + head(context)`; the head output is the "evidence" in nats, and with zero evidence the detector stands. Heads with no detector reading (sounding alteration, chord, tie, tuplet, onset in the bar as whole quarters 16 + 48ths 48, per-bar clef/key/meter) come from context alone (`model.py:31-34, 149-151`). Attention bias is a learned weight per head over 13 fixed relation maps (same staff or not x bar distance 0/1/2/3/4-8, farther, later bar, same system; `model.py:207-219`). A symbol is written if P(real) >= 0.5 (ARCHITECTURE.md s5). Optional refinement pass (second read with sums fed back, `model.py:128-148, 238-327`) and image-feature inputs exist but "the released model has none" / does not use them (ARCHITECTURE.md s4).

**Detector internals** (`arch2.py:104-118`, `arch9.py:191-207, 338-350`): conv trunk -> FPN at stride 4 -> class-agnostic objectness heatmap proposes up to 4000 centres -> RoI features -> small transformer lets candidates attend to each other -> 266 classes + background, box refinement, attributes. 30M variant: widths (64,128,256,512,768), depths (2,4,8,4), 3-layer 256-wide decoder. It was picked from a 2M-parameter architecture search (`arch2`-`arch10`, ~50 variants in `detector/small/`).
**No detector training script is in the repo** (only architectures, `export.py`, `data.py`); the schedule below is the evidence model's only.

**Evidence-model training** (`train.py`):
- Data: pages rendered with per-element labels (box + `src` meaning: pitch, alteration, onset, tie, tuplet, voice...; ARCHITECTURE.md s6). The renderer is not in the repo. Tokens come from running the 28m detector over those pages (`training/tokenize.py:1-9`); symbol is "real" if a label of its family overlaps at IoU >= 0.3 (`match.py:1-12`).
- Window = 1-4 consecutive systems, <= 1024 tokens (`train.py:47, 103-106`). Held out: 2% of scores by `crc32(source) % 50` (`:67-68`).
- On-the-fly corruption of the detector's reading (`:142-236`), strength drawn from [0,0,0.5,1,1.5] per window (`:287`): confidence calibration shift, class masked (<=15%) or swapped for a sibling (<=8%), attributes masked/nudged, staff position wrong but confident, filled-in bars, dropped tokens (<=5%), ghost tokens (<=5%, targets "not real"), tuplet marks removed. Targets never change.
- Losses: cross-entropy/BCE per head, weights `LOSS_W` (`:57-58`: real/cls/dots/alter/key/time/clef 1.0, pos/voice/chord/tie/tup 0.5, grace/onset 0.3).
- Recipe (`train.py:9-16`): stage 1 `--steps 70000 --batch 24`, lr 1e-3, `TUP_UNMARK=0 TUP_WEIGHT=1`; stage 2 `--steps 25000 --batch 24 --lr 3e-4 --warmup 200 --init base` with defaults `TUP_UNMARK=0.5` (half the windows keep only the first tuplet mark per staff row) and `TUP_WEIGHT=3.0` (tuplet pages drawn 3x). AdamW wd 0.01, betas (0.9,0.98), 1000-step warmup then cosine (`:409, 431`), grad clip 1.0, bf16. This matches the card's claim (70k from scratch, +25k on tuplets).

## 2. Ideas that could transfer to an end-to-end image-to-notation model for historical scans
1. **Train a corrector on symbolic data with simulated reader errors** (`corrupt`, `train.py:142`). Cost: low. No images needed after the first stage; one 2M-parameter transformer, hours on one GPU. Replace their hand-made noise with the error statistics of our own baseline on our sealed-set-free dev pages. Limit: tokens are glyph detections, so it needs a detector or a seq-model N-best to correct.
2. **Output = context correction added to the base model's log-prob (residual in nats)** (`model.py:226-235`). Cost: medium; needs calibrated per-symbol probabilities from the base. An end-to-end decoder gives sequence probabilities only; the analogue is rescoring its N-best with a symbolic language/bar-arithmetic model.
3. **Semantic targets and rhythm arithmetic** (onset in bar, sounding alteration, per-voice Viterbi over 48ths with bar-length penalties, `write.py`; ARCHITECTURE.md s5). Cost: low-medium as constrained decoding or a rescoring term. Does not transfer to mensural/neume sources (no fixed bar length, no key signatures in the same sense); would need per-notation rules.
4. **Structural attention bias** (staff, system, bar distance, `model.py:207-219`). Cost: low if segmentation exists. On historical scans it does not: authors state "Structure is the front end's hand-made rules... structure models learned from renders did not transfer to other engravings" (ARCHITECTURE.md s7).
5. **Scale normalisation to a fixed staff space** (10.6 px, ink lines checked against measure-box height, cleaned copy for tinted paper; `detect.py:16-39`, `front.py` `clean_page`/`_ink_staves`). Cost: low; directly reusable, and the authors found the line finder can lock onto half or twice the spacing on scans.
6. **Recall-first detector + background-class verifier** (`arch9.py` ObjRecall). Cost: high; needs box labels, which come free only from a renderer that emits glyph boxes. Their own search found one-stage detectors plateau on real handwritten scans (`arch9.py:3-9`).
7. **Hash-based split by source score; unmarked-tuplet augmentation; scan effects (ink bleed, warp, rotation, noise, show-through)** (ARCHITECTURE.md s6). Cost: low; scan-effect code is not released.
Not transferable: 270 modern-notation classes, 4/4-style meter decode, lyrics unwritten, trained only on PDMX-style engraved scores (no historical typography).

## 3. What copista reports (HF cards, GitHub README, `docs/images/make_charts.py:25-45`)
Metric: OMR-NED = musicdiff edits summed over a set / symbols of both scores ("pooled"), efficient-musicdiff commit 646bef943f58aba093d467900908a3a455e1beed (the same commit as the leaderboard). A page with no output counts as 100%. `omrned.py` only writes MusicXML; the scoring call itself is not in the repo. Error rates in %, lower is better.

| Set (pages) | 28m card / v1.3.4 | 2m card / v1.3.4 | Comparable with our harness? |
|---|---|---|---|
| OpenScore String Quartets, scans (252) | 8.7 / 8.647 | 11.2 / 11.083 | Yes in principle: same name, 252 pages, MusicXML GT, same musicdiff. Not verified that pages and pooling are identical to our `openscore-quartets-camera` |
| OpenScore String Quartets, renders (252) | 5.8 / 5.795 | 8.8 / 8.699 | No: we have no rendered set |
| OpenScore Lieder, scans (55 = 64 minus 9 "broken": 0032-0035, 0048-0052) | 17.7 / 16.883 | 17.8 / 16.973 | Only on the same 55; our set has 64 pages, id mapping to their numbers unchecked |
| OpenScore Lieder, renders (64) | 14.6 / 14.514 | 15.9 / 15.803 | No (no renders) |
| Polish piano scans (112), vs MusicXML GT | 34.4 / 31.536 (notes+rests only 28.2 / 24.7) | 38.7 / 34.324 (33.4 / 28.5) | No: our Polish set is scored on the kern column (MusicXML column dropped, no slurs) |
| IMSLP piano 32 (hidden GT) | not in the README; leaderboard 0.1643 (28m), 0.2200 (2m), submitted by hidude562 | | Only through the leaderboard |

Overall claim: 88.3% right over the 735 pages (card) / 88.7% (README); 735 = 252+252+55+64+112. The cards and the README disagree on every number (card older). Competitors on the same sets, from the README: Legato (published, 64-page Lieder not given), Legato 2 (unreleased, paper figures), homr 0.7, Audiveris 5.11, Transcoda (run by KobiMusic; Audiveris gave no output on 54 of 252 quartet scans and was upscaled; Transcoda scored from kern converted to MusicXML). Internal held-out head accuracies (`train.py:339-377`) are logged by the code but no numbers are published.
Caution: copista trains on PDMX and these sets' ground truth are CC0 MuseScore scores (see registry yaml `leak_check`); the authors report no overlap check.

## Sources read
Full: both HF model cards (28m, 2m) and NOTICE; GitHub README, ARCHITECTURE.md, models/README.md, pyproject, CITATION.cff; `model.py`, `train.py`, `detect.py`, `pipeline.py`, `omrned.py`, `make_charts.py`; docstrings and class definitions of `detector/small/{models,arch2,arch7,arch9,export,data}.py`; `read.py` (first 80 lines), `training/tokenize.py` (first 60), `match.py` (first 50).
Skimmed by grep only: `front.py`, `write.py` (read via ARCHITECTURE.md s2/s5), `features.py`, `links.py`, `vocab.py`, `view.py`, `instruments.py`, `vision/page/*`, `arch3/4/5/6/8/10`.
Not read: model weights (not downloaded), the renderer and detector training script (not in the repo), `kobi.music` beyond its landing page, any paper (none exists for copista; the two arXiv tags are Legato's).

Checked by the main session 2026-10-11 against the cloned code (data/raw/github.com/kobimusic__copisteria@fbc5ab60d5b7): `model.py:226-235` adds prior_scale x the detector log-prob to the context head; `train.py:9-16` gives the 70k + 25k recipe as stated.
