# LMX-plus: feasibility note (2026-11-30)

Written by a cold-context session from measurements run on this day, CPU only. No ledger row, no scored result; nothing here is a model number.

## What LMX-plus is

LMX (the OLiMPiC authors' linearised MusicXML) drops every `<direction>` element on purpose (`IGNORED_MEASURE_ELEMENTS` in the stock Linearizer). The scorer (musicdiff, detail level `AllObjects`) counts dynamics, hairpins and pedal marks, so an LMX model can never write them and pays for each one. LMX-plus is LMX plus tokens for those three kinds of direction. Free text (`<words>`, `<other-dynamics>`) stays out: the scorer charges one edit per character of text, and the token count would explode.

Code: `train/lmxplus_target.py` (new file; `train/lmx_target.py` is untouched). `LinearizerPlus` is the stock Linearizer with one extra branch in `process_measure` for `<direction>`. `DelinearizerPlus` accepts the new tokens in `lex`, pulls them out of each measure in `process_measure`, hands the rest to the stock tree builder and inserts a `<direction>` element before the measure item (note, backup, forward or attributes) that followed it in token order, which is the MusicXML position it came from. A measure without new tokens goes through `super().process_measure` unchanged.

Entry points, same as `train/lmx_target.py`: `python train/lmxplus_target.py build` writes `data/datasets/olimpic-synthetic-lmxplus/train.jsonl` (field `lmxplus`) and `train/vocab_lmxplus.json`; `lmxplus_to_musicxml(text, out_path)` runs the lmx venv by subprocess, lenient by default (`LMXPLUS_STRICT = False`: unknown or misplaced tokens are skipped, as the LMX rule).

## Tokens

| token | MusicXML | values |
|---|---|---|
| `dynamics:<m>` | `<direction-type><dynamics><m/></dynamics>` | p pp ppp pppp ppppp pppppp f ff fff ffff fffff ffffff mp mf sf sfp sfpp fp rf rfz sfz sffz fz n pf sfzp (the MusicXML 4 list; `other-dynamics` is skipped) |
| `wedge:<t>` | `<direction-type><wedge type="t"/>` | crescendo diminuendo stop continue |
| `pedal:<t>` | `<direction-type><pedal type="t" line="yes"/>` | start stop change continue discontinue resume sostenuto |

Each direction token is followed by `staff:1` / `staff:2` when the direction has a `<staff>` and the part has 2 or more staves. Unlike notes, the staff is written every time, so the direction never changes the staff state of the notes around it (a `staff:N` right after a direction token belongs to the direction). Placement (above/below) and the wedge `number` are not written: the scorer ignores style at its default detail level (`DetailLevel.Default = AllObjects`, no `Style` bit).

Vocabulary: `train/vocab_lmxplus.json` has 205 entries = the 184 of `train/vocab_lmx.json` with the same ids (0-3 the same special tokens) plus the 21 new tokens seen in the synthetic set (16 dynamics, 3 wedge, 2 pedal; `pedal:change` and the rarer dynamics never occur there).

## Proof that LMX is unchanged inside LMX-plus

- `python train/lmxplus_target.py same50`: the first 50 LMX strings of `data/datasets/olimpic-synthetic-lmx/train.jsonl` through the stock Delinearizer and through `DelinearizerPlus`: 50 of 50 byte-equal `<part>` elements.
- The file-level entry points on the same 50 strings (`lmx_to_musicxml` vs `lmxplus_to_musicxml`): 50 of 50 byte-equal files.
- On all 14,390 synthetic training lines, `strip_plus(lmxplus)` (drop the new tokens and their staff token) equals the authors' own `.lmx` file: 14,390 of 14,390 (`build_report.json`, field `stripped_equals_authors_lmx`).

## Format floor on the 1,396 tuning lines

Method, the same as the LMX oracle row (`ops/format_floor.lmx_worker`: piano part of the true MusicXML, linearize, delinearize, `part_to_score`, score against the truth), run for both formats on the same lines with the manifest scorer:

```
.venv/bin/python train/lmxplus_target.py floor            # writes data/reports/lmxplus_floor/{lmx,lmxplus}/<page_id>.musicxml and stats.json
.venv/bin/python ops/score_manifest.py data/eval/olimpic-scanned/manifest.jsonl data/reports/lmxplus_floor/lmx
.venv/bin/python ops/score_manifest.py data/eval/olimpic-scanned/manifest.jsonl data/reports/lmxplus_floor/lmxplus
```

| format | pooled OMR-NED, 1,396 lines | converted | lines with no delinearizer error | tokens written | direction tokens |
|---|---|---|---|---|---|
| LMX (control, this run) | 0.0318398366 | 1,396 of 1,396 | 1,396 | 364,929 | 0 |
| LMX-plus | 0.0166604857 | 1,396 of 1,396 | 1,396 | 377,613 | 6,342 on 1,191 lines |

The LMX control reproduces the known floor 0.0318 (ledger oracle row) to four decimals, so the method is the same. LMX-plus takes the floor from 0.0318 to 0.0167: about half of what the format alone costs on this set is dynamics, hairpins and pedal. Sequence length grows by 3.5 percent (12,684 tokens = 6,342 direction tokens + their staff tokens).

Direction tokens written on the 1,396 lines: wedge:stop 1,176, pedal:start 1,147, pedal:stop 1,147, wedge:crescendo 618, wedge:diminuendo 558, dynamics:p 542, dynamics:f 410, dynamics:pp 217, dynamics:mf 186, dynamics:ff 105, dynamics:mp 92, dynamics:sf 78, dynamics:fz 25, dynamics:ppp 19, dynamics:fp 8, dynamics:fff 6, dynamics:sfz 4, dynamics:rf 3, dynamics:sfp 1.

Round trip: 1,396 of 1,396 lines convert with zero delinearizer errors in both formats. The linearizer prints a note on 72 lines (84 `<other-dynamics>` text marks, skipped by design); the stock linearizer prints its own notes on 66 lines (unrelated, present in the LMX control too).

What remains in the 0.0167 is not measured here (text `<words>` 1,835 in the set, `<dashes>` 846, `<octave-shift>` 254, barlines, and the known LMX losses).

## CPU smoke training with the real model

Command (about 26 minutes on CPU, 32 threads):

```
CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python train/smoke_lmxplus_cpu.py --lines 400 --steps 300 --batch 4 --lr 2e-4 --decode 5 --decode-max 500 --overfit-steps 400 --out data/reports/lmxplus_smoke
```

The real model (`train_smt.model_for`, 10,924,301 parameters, height 256, vocab 205), the real batch builder (`train_smt.StepBatches`, augmentation on), target `lmxplus`.

Phase 1: 400 synthetic lines that contain at least one direction token (the first 400 in id order of `olimpic-synthetic-lmxplus/train.jsonl`), 300 steps of batch 4 (3 epochs). Loss first / middle / last: 5.425 / 2.499 / 2.154 (about 2.4 s per step). Greedy decode after phase 1: all 5 lines ran to the 500-token limit with no direction token; 3 epochs on 400 lines is far too short, as expected.

Phase 2 (overfit, plumbing proof): 400 more steps on the 5 decode lines only. Loss first / middle / last: 2.530 / 0.045 / 0.017. Greedy decode of the 5 training lines (`data/reports/lmxplus_smoke/decode_phase2.txt`):

| line | truth tokens | predicted tokens | direction tokens truth / predicted / in place | token match |
|---|---|---|---|---|
| samples/4904021/p1-s2 | 196 | 196 | 2 / 2 / 2 | 1.000 (exact) |
| samples/4904021/p1-s4 | 315 | 315 | 5 / 5 / 5 | 1.000 (exact) |
| samples/4904021/p2-s2 | 176 | 176 | 1 / 1 / 1 | 1.000 (exact) |
| samples/4904021/p1-s1 | 144 | 315 | 1 / 5 / 0 | 0.322 |
| samples/4904021/p1-s3 | 247 | 315 | 4 / 5 / 1 | 0.424 |

"In place" = the direction token of the truth lies inside a matching block of the difflib token alignment with the prediction. Three of five lines come back exactly, with `dynamics:p staff:1`, `wedge:crescendo staff:1` and `wedge:stop staff:1` at their positions. The other two lines (p1-s1 and p1-s3) are decoded as the 315-token line p1-s4: five images of the same song, memorised as one after 400 steps on 5 lines; that is a limit of the 5-line overfit, not of the format. All 5 predictions convert with `lmxplus_to_musicxml` (status `ok`, 5 / 2 / 5 / 5 / 1 `<direction>` elements written, files in `data/reports/lmxplus_smoke/pred_musicxml/`). Loss curve: `data/reports/lmxplus_smoke/losses.jsonl` (one row per step, both phases).

## Effort left for a real run

- Dataset rebuild, 16k (olimpic-synthetic): done by `build` (14,390 rows, 11,448 with at least one direction token, 62,173 direction tokens, longest line 998 tokens, none over 1,512). `train_smt.select` reads the leak and work exclusions from `data/datasets/<source>/leak_check.json` and `work_exclusion.json` after stripping `-lmx`; for the `-lmxplus` source the two files are copied next to it (see below).
- Dataset rebuild, 128k (rendered-128k-lmx): the per-line MusicXML is NOT on disk. `ops/render_lines.py` cuts each system into `work/system.musicxml` inside a `tempfile.TemporaryDirectory` and keeps only the PNG and the labels; the extracted whole-score `.mxl` files lived in `RENDER_RAW=/tmp/rendered-lines-raw`, which is gone. The sources are still in the PDMX tarball `data/raw/zenodo.org/15571083@r4/mxl.tar.gz` (1.9 GB), so an LMX-plus 128k set means re-running the render and cut for the 42,409 selected scores with `LinearizerPlus` in place of the stock Linearizer in `cm.LmxClient` (the full render job again; its duration is in that build's journal, not measured here), or a cheaper path: keep the images and re-derive only the labels by rendering to `.mxl` again without the PNG step, which still needs MuseScore/Verovio per score.
- Cost of LMX-plus labels for the 128k set (estimate, not run): the labels come from `system.musicxml`, which is cut from the renderer's own re-exported MusicXML, so the renderer (MuseScore layout is 292 of 360 s per 200 scores) cannot be skipped; only the PNG step (about 15 percent) can. docs/reviews/render_builder_timing_1110.md measured 1.80 s per MuseScore score and 0.43 s per Verovio score at cap 8 (0.370 / 0.098 s per processed system), 4 workers on a busy artemis. The lines in `train.jsonl` come from 32,993 scores (156,290 lines, cap 36, about 265,000 processed systems, half per renderer): about 132,000 x 0.370 s + 132,000 x 0.098 s = 62,000 CPU-s, about 17 CPU-hours (the timing note's own scaling, 0.435 s per kept line x 156,290, gives 19 CPU-hours). The production builds ran `--workers 8` (one Xvfb display per worker; no other stated concurrency limit), so about 2.2 to 2.4 hours wall at 8 workers by that rate. A second anchor from the real build log (`data/logs/render128k.log`): the cap-22 build took 2 h 13 min wall at 8 workers (10:52 to 13:05 on 2026-11-10) for only the 7,806 scores with more than 8 systems (the rest was copied from the 32k set), about 63,000 CPU-s for roughly 100,000 systems, 0.6 s per system, long scores being slower in MuseScore. At that rate the full re-render is about 265,000 x 0.5 s = 37 CPU-hours: 4.6 hours wall at 8 workers, 2.3 hours at 16 workers, 1.2 at 32 (384 cores, so 16 to 32 workers are available if the machine is otherwise idle). So: it fits in 4 hours only with 16 or more workers, not at the production setting of 8. Then the leak chain (v1, v2, v1b, v1c) must run again on the new ids, since the line ids would be the same only if the render is deterministic (nested, seeded: it should be), and the label change needs `LinearizerPlus` inside `ops/convert_multipart.LmxClient` (not done).
- Training: `train/train_smt.py --target lmxplus` exists (additive change, see below). Decode and scoring: `train/predict_smt.py` keeps the `lmx` key for every non-kern target; `_convert_one` routes target `lmxplus` to `lmxplus_to_musicxml` and `_converter_hash` adds `train/lmxplus_target.py` for it; `ops/decode_cpu.py` accepts target `lmxplus` (all additive, done on branch exp/131-lmxplus). `data/datasets/olimpic-synthetic-lmxplus/` holds copies of `leak_check.json` and `work_exclusion.json` of olimpic-synthetic, so `train_smt.select` finds them: `select("olimpic-synthetic-lmxplus:1", 8000)` returns the same 8,000 ids in the same order as the `-lmx` source (data_ids_sha 9e34c9dc8e15ed13 for both). Queue files for the 40k-step quick test: `jobs/musica/queue_lmxp40k_{plus,ctrl}_s{0,1}.txt` (issue 131, group lmxp40k).

## Fingerprint consequence (stated, not done)

`eval/harness.py` hashes `CONVERTER_FILES = ("train/kern_target.py", "train/lmx_target.py", "eval/convert_kern.py")` into `harness_hash`. An honest LMX-plus result needs `train/lmxplus_target.py` in that tuple, which changes the hash of every future scoring run for everyone and makes new rows incomparable with the current `47ede4e5...` rows unless the old ones are rescored. This note does not touch `eval/harness.py`. Until that decision, LMX-plus rows can only be scored with `ops/score_manifest.py` (no ledger).

## Changes to existing files

`train/train_smt.py`, additive only: a constant `VOCAB_LMXPLUS`, a new first branch in `row_tokens` (`target == "lmxplus"` returns `row["lmxplus"].split()`), the choice `lmxplus` in `--target` and in the vocab map. No existing path changed. `train/train_smt.py` is in the training manifest's `code_md5` list, so manifests of future runs record the new md5; it is not in `CONVERTER_FILES`, so `harness_hash` is unchanged.

New files: `train/lmxplus_target.py`, `train/vocab_lmxplus.json`, `train/smoke_lmxplus_cpu.py`, this note. New data: `data/datasets/olimpic-synthetic-lmxplus/` (train.jsonl, build_report.json), `data/reports/lmxplus_floor/` (2 x 1,396 MusicXML files, stats.json), `data/reports/lmxplus_smoke/` (losses.jsonl, decode_phase1.txt, decode_phase2.txt, summary.json).
