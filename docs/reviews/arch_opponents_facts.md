# Facts for the README and the intro slides: our model, the opponents, the formats

Written 2026-11-29 from files in this repo only. Every claim is followed by its source file in brackets. "not read" means the repo does not say. All paths are under `/data/nfs/ruggsea/historical-omr`. Score = OMR-NED on OLiMPiC scanned tuning-dev, 1,396 single piano lines, lower is better [docs/RECIPE.md].

## A. Our model (SMT, "Sheet Music Transformer", trained from scratch)

### A1. What goes in and what comes out
- Input: a picture of one piano system (one line of music, two staves). We call it a "line" [train/train_smt.py docstring; docs/RECIPE.md].
- Output: a text of tokens in the LMX format (see C), one token at a time, up to 1,512 tokens including start and end [train/train_smt.py: MAX_LEN 1512; docs/RECIPE.md].
- The same model is used for every run. Only the data, the target format and the picture damage change [train/train_smt.py docstring "Same recipe in every arm"].

### A2. Image encoder
- Type: ConvNeXt (from the Hugging Face `transformers` library), 3 stages, widths 64, 128, 256, blocks per stage 3, 3, 9 (15 blocks in total), 1 input channel (grey picture) [data/raw/git/smt/smt_model/modeling_smt.py, class SMTModelForCausalLM.__init__].
- The code declares a reduction of 16 in height and in width (2 to the power 4) [same file, `width_reduction`, `height_reduction`]. So a picture 256 pixels high gives a feature map 16 rows high (INFERRED from that declaration, not measured by us).
- A 2D position code is added to the encoder output; the decoder reads the encoder output as a flat list of positions [same file, `pos2D`, `forward_decoder`].

### A3. Text decoder
- Type: a Transformer decoder with 8 layers, 4 attention heads, width (d_model) 256, feed-forward width 256, flash attention on [train/train_smt.py: `model_for`, dims d_model 256, dim_ff 256, num_dec_layers 8, attn_heads 4, use_flash_attn True].
- Each layer has masked self-attention, then cross-attention to the picture, then a feed-forward block, each with layer norm and residual; dropout 0.1, ReLU by default [data/raw/git/smt/smt_model/modeling_smt.py, DecoderLayer].
- Cross-attention keys carry the 2D position code, values do not [train/fast_decode.py docstring and `_cross_kv`].
- Token positions use a 1D position code, max length 1,512 [modeling_smt.py, Decoder; train/train_smt.py].

### A4. Size
- 10,913,528 parameters (10.9 million) in the round-B run `beat2.agerender.s0` [data/models/linz_runs/beat2.agerender.s0/manifest.json, field `params`]. RECIPE says "10.9 M" [docs/RECIPE.md].
- Split between encoder and decoder: not read; no per-part count was made for our model.

### A5. Picture size
- Every picture is turned to grey, then resized to height 256, width scaled in proportion, minimum width 32, maximum width 4,096 [train/train_smt.py: `load_image`, HEIGHT 256, MAX_W 4096].
- Within a batch, pictures are padded on the right with white to the widest picture [train/train_smt.py: `batch`].
- Height can be changed only by the variable `OMR_SMT_HEIGHT`; the run records it in its manifest and decoding refuses a height that differs from training (`train/height_guard.py`) [train/train_smt.py; docs/RECIPE.md]. A run at height 384 scored 0.2665 (n=1), worse than the 256 control [README.md main numbers].

### A6. Output vocabulary
- 184 entries in `train/vocab_lmx.json`: 4 special (`<pad>`, `<bos>`, `<eos>`, `<unk>`) plus 180 LMX tokens (counted by us from the file).
- The tokens are: note names with octave (C1 to C7, etc.), durations (`quarter`, `eighth`, `half`, ... `1024th`), tuplet ratios (`3in2`, ...), `measure`, `chord`, `backup`, `forward`, `rest`, `dot`, `beam:begin`/`beam:end`, `stem:up`/`stem:down`, `staff:1`/`staff:2`, `voice:1` to `voice:8`, clefs (`clef:G2`, `clef:F4`, ...), key (`key:fifths:-7` to `7`), time (`beats:4`, `beat-type:4`), accidentals, ties, slurs, articulations, `tremolo:*`, `grace` [train/vocab_lmx.json].

### A7. The LMX target: what it is, with an example
- LMX = "linearised MusicXML": the MusicXML score written as one flat line of space-separated words, made by the OLiMPiC authors (Mayer et al., ICDAR 2024) [train/lmx_target.py docstring].
- The authors' own LMX file sits next to every OLiMPiC sample (`samples/<song>/<page>-s<k>.lmx`); we use those files and the authors' `lmx` package (Delinearizer) to turn model output back into MusicXML [train/lmx_target.py docstring].
- Example, first tokens of the first line of `data/datasets/olimpic-synthetic-lmx/train.jsonl` (id `samples/6583477/p3-s4`, read by us):
  `measure key:fifths:-1 clef:G2 staff:1 clef:F4 staff:2 D4 voice:1 quarter stem:up staff:1 chord G4 quarter F4 eighth beam:begin chord A4 eighth E4 eighth ...`
  Reading: a new bar, key of one flat, treble clef on staff 1, bass clef on staff 2, the note D4 as a quarter, stem up, then a chord G4 plus the next notes, with beams.
- Conversion back to MusicXML is "lenient" (unknown or misplaced tokens are skipped, as in the authors' default); a line that does not start with `measure` or has no note or rest fails and scores NED 1 [train/lmx_target.py: `LMX_STRICT = False`, `lmx_to_musicxml`; DECISIONS.md D-2026-11-09-f as quoted in docs/PLAN_v2.md line 251].

### A8. Training
- Steps: 256,000 steps for the recipe; batch 16 lines per step; 4,096,000 pictures seen in the round-B run [docs/RECIPE.md; manifest.json fields `steps`, `batch`, `images`].
- Optimizer: AdamW, learning rate 1e-4 (constant, no warm-up, no decay), weight decay 0.01, gradient clip 1.0, bf16 autocast [train/train_smt.py main; docs/RECIPE.md].
- No learning-rate sweep was run (listed as an open gap) [docs/RECIPE.md "Open gaps"].
- Checkpoint every 2,000 steps, written to a temp file then renamed; data order is a permutation seeded by (seed, epoch) and augmentation by (seed, step), so a resumed run repeats the same batches [train/train_smt.py docstring and `StepBatches`].
- Cost: round-B run 8.42 GPU-hours on one NVIDIA H100 [manifest.json `gpu_hours`, `hardware`]. (README says about 11.5 H100-h was the plan estimate; the manifest value is the measured one.)
- Standard augmentation from the SMT repo is always on in training (`data_augmentation.augment`, applied with 20% chance each): random perspective, elastic distortion, random transform, dilation/erosion, brightness, contrast [data/raw/git/smt/data_augmentation/data_augmentation.py lines 8-33].

### A9. Damage ("age") operations, our `--age olimpic` mode
Image only, never the target [train/degrade.py docstring]. Each of the 8 operations fires with 50% chance and a random size, in the OLiMPiC paper's order (our implementation; the authors' code was not read) [train/degrade.py, `degrade_olimpic`]:
1. horizontal shift, at most 8 px
2. rotation, at most 1 degree
3. vertical shift, at most 4 px
4. dilation or erosion of the ink (3x1 kernel)
5. "local negation": pixels on ink edges flip with probability up to 20%
6. "global negation": single pixels flip, probability up to 1%
7. contrast change by 2^u, u in [-1, 1]
8. brightness shift in [-0.5, 0.2]
Then a real paper texture is multiplied in (patches from `data/paper_bg`) [train/degrade.py, `paper_texture`]. In `--age olimpic` every picture gets this (`--age-share 1.0`) [manifest.json `age`, `age_share`].
Two older looks also exist in the same file: `page` (paper tone, stains, uneven ink, ink bleed, blur, JPEG, rotation, neighbour-system ink at top and bottom) and `page+text` (the same plus printed words above and below) [train/degrade.py docstring, `AGE_RANGES`].

### A10. Decoding
- Greedy: take the most likely token each step; stop at `<eos>` or 1,512 tokens [train/predict_smt.py, `decode_slow`; train/fast_decode.py; docs/RECIPE.md].
- Fast version with a KV cache (self-attention keys and values stored per layer, cross-attention keys and values computed once from the picture, finished rows dropped from the batch). It gives the same tokens as the slow loop (test `tests/test_decode_kv.py`); RECIPE says the older loop differs by about 0.003 [train/fast_decode.py docstring; docs/RECIPE.md].
- Batch of 48 pictures, sorted by width to cut padding [train/predict_smt.py: BATCH 48].
- Beam search exists (`OMR_DECODE_BEAM=<n>`, train/beam_decode.py) but is not part of the recipe, only a named row [train/predict_smt.py `decoder_and_suffix`; docs/RECIPE.md].

### A11. Training data
- `olimpic-synthetic-lmx`: 14,390 lines, each a rendered piano system from OLiMPiC synthetic with its LMX [data/datasets/olimpic-synthetic-lmx/train.jsonl, 14,390 rows counted by us; DECISIONS.md D-2026-11-03 entry "482 of 14,390"]. The first 8,000 are used (after a leak list removes lines that match test answers; selection shuffled with seed 0 so all runs see the same lines) [train/train_smt.py `select`; docs/RECIPE.md]. 122 of those 8,000 match a test answer [README.md main numbers; LIMITATIONS.md L-2026-11-11-b].
- `rendered-128k-lmx`: lines that we rendered from PDMX, OpenScore and GrandStaff systems with MuseScore and Verovio, with sung text; the folder holds 156,290 lines, 128,571 usable after the leak list; round B used 8,000 of them [docs/DATA.md line 86; DECISIONS.md D-2026-11-29-ai].
- Round-B recipe (best own model, run `beat2.agerender.s0`): `olimpic-synthetic-lmx:1,rendered-128k-lmx:1`, 16,000 lines in all (8,000 + 8,000), damage `olimpic`, 256,000 steps, seed 0, score 0.1967 (one start, n=1) [manifest.json; README.md main numbers]. Two more starts are running (round C) [README.md].
- Control (8,000 OLiMPiC lines only, no damage): 0.2548 mean over 3 starts, range 0.2419 to 0.2708 [README.md; docs/RECIPE.md].
- The bar: homr 0.7.1 at 0.2016 (n=1); a win needs the mean of 3 starts at 0.1816 or lower [docs/RECIPE.md].

### A12. What came from the SMT paper and what is ours
From the SMT authors (Rios-Vila et al., PRAIG Alicante; official repo vendored at `data/raw/git/smt`, commit recorded as `smt_commit 20d8240`) [train/train_smt.py manifest; data/raw/git/smt/README.md]:
- the model: ConvNeXt encoder, 8-layer decoder with 2D cross-attention positions, class `SMTModelForCausalLM` [data/raw/git/smt/smt_model/modeling_smt.py]
- the size choices d_model 256, 8 layers, 4 heads are the defaults of its config [data/raw/git/smt/smt_model/configuration_smt.py]
- the picture augmentation `augment` [data/raw/git/smt/data_augmentation/data_augmentation.py]
- the vendored model file is not edited by us [train/fast_decode.py docstring]
Ours (this repo):
- the training script with fixed steps, resumable batches, manifest with compute and code hashes [train/train_smt.py]
- LMX as target (the SMT paper used kern-family text, "ekern/bekern") with our vocabulary `vocab_lmx.json` and the converter back to MusicXML [train/lmx_target.py; docs/eval_landscape.md row "SMT / SMT++"]
- the damage code [train/degrade.py]; the leak lists that remove test-matching lines [train/train_smt.py `excluded`]
- the KV-cache greedy decoder and the beam decoder [train/fast_decode.py, train/beam_decode.py]
- the height guard, the scoring path and the frozen scorer [train/height_guard.py, train/predict_smt.py, eval/harness.py]
- the data recipes (rendered-128k, PDMX lines) and the experiments [docs/DATA.md, docs/EXPERIMENTS.md]

## B. The opponents

Scores here are ours on tuning-dev unless said. Scores in other groups' papers use other test sets and other metrics and are not comparable [docs/eval_landscape.md section 0 and 6].

### B1. homr (liebharc/homr)
- What it is: a program that reads a photo or PDF page and writes MusicXML. README says it focuses on pitch and rhythm on bass or treble clef and neglects dynamics and articulation [docs/eval_landscape.md table row homr].
- Architecture: a chain of parts. (1) a segmentation net (`segnet_308`, ONNX), (2) two staff-relation nets (vertical `staff_relations_pdmx2`, horizontal `staff_pieces_h1`, ONNX), (3) a transformer called TrOMR that reads one staff or grand-staff image and writes a token text. TrOMR: image canvas 256 x 1280, patch 16, ConvNeXt/ResNet-style encoder with layers [3,4,6,3], dimension 512, depth 8; decoder depth 8, dimension 512, 8 heads; maximum 608 tokens [data/homr_clean/PIPELINE.md section 1; WORKER_STATE_HOMRNETS.md line 5; docs/reviews/homr_main_beams_1124.md line 6].
- Token text: one line per time position, e.g. `note_8 F4 _ _ beamStart_slurStart upper`, `barline`, `clef_G2`, `keySignature_-4`. Beams are tokens; there is no beam search flag [docs/reviews/homr_finetune_needs_1124.md line 7; docs/reviews/homr_main_beams_1124.md line 14].
- Training data (released nets): segmentation net on DeepScoresV2 (CC BY 4.0); transformer on OpenScore Lieder (CC0), OpenScore StringQuartets (CC0), GrandStaff, and PDMX no_license_conflict subset (CC BY 4.0) [docs/reviews/homr_finetune_needs_1124.md line 33]. Staff-relation nets: Lieder pages and PDMX renders, with degradation [data/homr_clean/PIPELINE.md; docs/reviews/homr_clean_prep_1124.md line 36]. Sizes in homr's recipe: Lieder 1,352 and quartets 122 MuseScore files in our copies; GrandStaff `PRAIG/grandstaff` 41,598 train rows; PDMX 20,000 files; 35 epochs [data/homr_clean/PIPELINE.md sections 1-2]. "Only 12GB big" per homr's Training.md [same file].
- Licence: AGPL-3.0 code and weights [data/homr_clean/PIPELINE.md header; docs/eval_landscape.md].
- Score: homr 0.7.1 released = 0.2016 (n=1; confirm part 0.2049). Our retrain of its transformer: 0.2159 at epoch 6, 0.1737 at epoch 12 with released staff nets (n=1, not fully clean), 0.3520 with our clean staff nets (n=1, the only fully clean number; cause of the gap not found) [docs/RECIPE.md; README.md; docs/reviews/homr_clean_full_number.md].
- Never use the 200-line number 0.1438 against 0.2016 (easy subset) [README.md note 2].

### B2. copista (kobimusic, `copista-28m` and `copista-2m`)
- What it is: a page reader called `copisteria` (code, Apache-2.0): picture of a page in, MusicXML (plus `.reading.json` and an HTML viewer) out. Lyrics are not written; page text only if an OCR file sits beside the image [registry/sources/kobimusic-copista-28m.yaml `inputs_outputs`].
- Architecture, in two steps: (1) a symbol detector that finds every notation symbol on the page (270 classes) and, for notes, their staff position, stem direction, dots and voice; 28.7M parameters in `copista-28m`, 1.94M in `copista-2m`. (2) an "evidence model", a small Transformer (2,026,222 parameters; width 160, 6 layers, 8 heads) that decides what each symbol means in the score; the same file for both versions. A MusicXML writer follows [registry/sources/kobimusic-copista-28m.yaml, kobimusic-copista-2m.yaml; docs/reviews/fable_facts_f1_copista_1124.md section B]. The detector in the 28m file has an encoder, an FPN, and a second stage over candidate boxes (attributes heads 71 logits) [docs/reviews/fable_facts_f1_copista_1124.md section B].
- Training data: evidence model 31,800 pages rendered from 28,000 PDMX scores in random engraving styles with scan effects; detector "trained on 87K pages", whose source is not stated anywhere we could read [registry/sources/kobimusic-copista-28m.yaml `training_data`]. The detector training loop, renderer and scan-effect code are not in the released repo [docs/reviews/fable_facts_f1_copista_1124.md section A].
- Licence: Apache-2.0 for code and weights, credit and NOTICE file required [registry/sources/kobimusic-copista-28m.yaml `terms`].
- Paper: none found [same file].
- Our score on OLiMPiC tuning-dev: not stated in the files read here; LIMITATIONS says "copista has never been scored on that set by us" (as of the entry date) [LIMITATIONS.md line 213]. Later copista work is in docs/reviews/copista_teacher_measure_1124.md (not read for this file).

### B3. Zeus (OLiMPiC authors, UFAL, Charles University Prague)
- What it is: the model published with the OLiMPiC data set (Mayer, Straka, Hajic, Pecina, arXiv 2403.13763, ICDAR 2024). Input: one system (grand staff) picture, image height 192 px. Output: LMX [docs/eval_landscape.md table row Zeus].
- Architecture: not read in the repo files (the paper text was fetched for numbers, not the model section). The OSSQ-OMR paper names Zeus and SMT as two systems and runs both with LMX tokens [docs/eval_landscape.md 4.4].
- Training data: OLiMPiC synthetic, 15,014 training systems from 1,095 OpenScore Lieder scores rendered with MuseScore 3.6.2 (17,945 with dev and test); eight simple image operations each on half the images; one 40 GB A100, 500 epochs [docs/sota_data_plan.md line 20]. Scanned dev and test: IMSLP scans of 200 scores [same line]. Our copy of the training set has 14,390 lines [DECISIONS.md; LIMITATIONS.md line 207].
- Licence: code MIT; "the trained Zeus model is available under CC BY-SA" [docs/DATA.md line 35; docs/reviews/reader_weights_licence_note_1124.md].
- Score: released model on our tuning-dev 0.2494 to 0.2503 (n=2 scoring runs of one released model) [docs/EXPERIMENTS.md #36; docs/reviews/beat_homr_plan_1124.md line 15]. Paper's own numbers use SER and TEDn, not OMR-NED: scanned with augmentation SER 17.72, TEDn 18.40 [docs/eval_landscape.md 4.5].

### B4. oemer (BreezeWhite/oemer)
- Architecture: not read (only the GitHub README facts below were recorded) [docs/eval_landscape.md].
- Does: whole page photo or scan in, MusicXML out; about 3 to 5 minutes per page on GPU; release v0.1.8 (2024-11-16) [docs/eval_landscape.md table row oemer].
- Training data: not read.
- Licence: MIT [same row].
- Score in the SMT++ paper on the Polish set: CER 85.1 / SER 90.3 / LER 100.0 for one split, 68.0 / 75.2 / 100.0 for the other; the paper's table repeats identical values for oemer and another model, an inconsistency noted there [docs/eval_landscape.md 4.6]. Our own score: see docs/reviews/m1_baseline_table.md (not read).

### B5. Audiveris
- Architecture: described in our files only as "open-source rule-based OMR" (a program with hand-written rules, not a trained network); docs not read [registry/sources/audiveris-tool.yaml `name`; docs/eval_landscape.md "I did not read its docs"].
- Does: page in, MusicXML (MXL) out. Release 5.11.0 (2026-07-11) [docs/eval_landscape.md table row Audiveris].
- Training data: none recorded (a rule-based program) [registry/sources/audiveris-tool.yaml `firewall`: "not a data source"].
- Licence: AGPL-3.0; we run the released binary only, no changes, no redistribution [registry/sources/audiveris-tool.yaml `terms`].
- Seen elsewhere: SMT++ paper Polish table Audiveris CER 86.8 / SER 94.6 / LER 100.0 and 93.7 / 94.9 / 100.0 [docs/eval_landscape.md 4.6]. Our run on Lieder: docs/reviews/audiveris_lieder_20261109.md (not read here).

### B6. Legato (LEGATO and legato-small) and Legato 2
- Legato (Yang et al., arXiv 2506.19065): a vision-language model. The image is cut into overlapping segments of aspect at most 1:4, each resized to 448x448; the frozen vision encoder is Llama-3.2-11B-Vision (per the paper); output is ABC text, converted to MusicXML with MuseScore plus abc2xml for scoring. Decoding in the paper: beam 10, repetition penalty 1.1, max length 2,048 [docs/eval_landscape.md table row LEGATO and 4.1]. Weights file 429,478,304 bytes, so inference needs the Meta encoder too (our inference) [same row]. Training data: not read in the repo files.
- Licence: weights MIT (HF tag); access gated; Llama 3.2 vision is withheld from EU users, so the Llama gate was dropped and we do not have it [registry/sources/legato-model.yaml]. Use here is research evaluation only, no training on its outputs [same file, decision by Ruggero 2026-10-10].
- Legato 2 (arXiv 2607.05769): YOLOv8-m system segmentation (800 px), then a vision-language model per system, ABC out; architecture is Llama-3.2-11B-Vision's (paper App. A); Apache-2.0 on the model card, weights 1.9 GB, access request pending; the paper says code and data will be released upon publication [docs/eval_landscape.md "Quote-only"; registry/sources/legato2-model.yaml]. Its training data: not read.
- Leaderboard rows quoted (IMSLP Piano, 32 pages): Legato 0.4419; homr 0.9050; transcoda 0.5008 (submitted by a third party) [docs/eval_landscape.md leaderboard section].

### B7. SMT++ (Rios-Vila et al., "End-to-End Full-Page OMR for Pianoform Sheet Music", arXiv 2405.12105)
- What it is: the full-page successor of SMT: whole page in, `**kern` (ekern/bekern internally) out. Page size averages 2970x2100 (FP-GrandStaff), 1229x900 (Mozarteum), 2100x1484 (Polish); the input resolution used by the model is not stated [docs/eval_landscape.md table row SMT/SMT++].
- Architecture: same family as the SMT we use (our vendored repo is the "official repository for the papers" SMT and SMT++ [data/raw/git/smt/README.md]). Details beyond that not read in this pass.
- Training data: FP-GrandStaff (synthetic, rendered), Mozarteum and Polish scores for the fine-tuned checkpoints; FP-GrandStaff 688 pairs in the real set [docs/eval_landscape.md table row; docs/COMPETITORS.md omr_pairs table]. Sizes of each checkpoint's training set: not read.
- Licence: code MIT; `PRAIG/smt-fp-grandstaff` weights MIT, not gated, 43,689,404 bytes; `antoniorv6/smtpp_mozarteum` and `smtpp_polish_scores` gated manual, non-commercial use only (checkbox agreed), access requests pending [docs/eval_landscape.md; registry/sources/smtpp-polish-model.yaml, smtpp-mozarteum-model.yaml].
- Seen elsewhere: Polish SER about 25.8 to 25.9 after fine-tuning in its own paper [docs/eval_landscape.md 4.6]; in the Transcoda paper SMT++ gets OMR-NED 80.16 on Polish scans and 92.23 on synthetic Verovio pages (with `smt-fp-grandstaff`, greedy) [docs/eval_landscape.md 4.3]. Not scored by us on tuning-dev in files read here.

### B8. Transcoda (btrkeks/transcoda, arXiv 2605.10835)
- What it is: a full-page model: page resized to 1485 x 1050, output `**kern` up to 2,048 tokens. The model `transcoda-59M-zeroshot-v1` (model.safetensors 235,254,320 bytes). An ablation in the paper uses an FCMAE-pretrained ConvNeXt-V2-Base encoder [docs/eval_landscape.md table row Transcoda 59M and 4.3].
- Architecture beyond that: not read in the repo files.
- Training data: the paper's Table 2 lists OpenScore Lieder (1,008 examples) and OpenScore Quartets (38); a synthetic Verovio-rendered held-out set is used for testing; the full training recipe size is not read [docs/eval_landscape.md line 72 and 4.3].
- Licence: weights CC-BY-4.0 (HF tag); code AGPL-3.0 (GitHub API) [docs/eval_landscape.md].
- Seen elsewhere: OMR-NED 18.46 on its synthetic held-out set, 63.97 on Polish scans (102 scores) with beam, 65.76 greedy [docs/eval_landscape.md 4.3]. Not scored by us on tuning-dev in files read here; a third party's `transcoda` submission on the IMSLP leaderboard is 0.5008 [docs/eval_landscape.md leaderboard].

## C. The formats

Plain one-liners. The lines marked "general" are common knowledge, not from a repo file.
- MusicXML: a text (XML) file that describes a score note by note; the exchange format of most notation programs; it is what the scoring code compares (we convert every output to MusicXML and score with `eval/harness.py`) [general; train/predict_smt.py].
- MEI: another XML score format, widely used for old music and editions [general; no MEI converter is part of our target path].
- kern / ekern: Humdrum `**kern` is a text format with one column ("spine") per staff and one row per time step; ekern is an extended kern with the note parts split by a dot; the SMT paper and Transcoda write it, and we convert kern to MusicXML with `musicxml2hum` plus our `train/kern_target.py` [general; docs/eval_landscape.md; train/train_smt.py `tokens`; docs/reviews/format_ceilings_1114.md].
- LMX: MusicXML flattened into one line of words (see A7); written by the OLiMPiC authors, who trained Zeus on it [train/lmx_target.py; docs/eval_landscape.md].
- ABC: a short text notation for single melodies, written with letters; Legato and rokot write it [general; docs/eval_landscape.md].
- MIDI: a file of note-on and note-off events with no score layout (no clefs, beams, voices); a list of MIDI datasets is in docs/COMPETITORS.md [general; docs/COMPETITORS.md].

### Which one we settled on: LMX, and why
- Decision: LMX is the target (`--target lmx`) of every recipe run from 2026-11-28. Entry: D-2026-11-28-m (the recipe is fixed from that day, LMX target with the F2 evidence) [DECISIONS.md D-2026-11-28-m; docs/RECIPE.md "target" row]. The format comparison itself ran under D-2026-11-11-j (F2) and F3, after Ruggero ruled on 2026-11-11 that the hackathon question is "which target output format works best" (D-2026-11-11-i) [DECISIONS.md].
  Note: there is no single entry that says "LMX chosen"; the choice is the sum of D-2026-11-11-i, D-2026-11-11-j and D-2026-11-28-m (checked by grep of DECISIONS.md on 2026-11-29).
- Reason 1, the floor: write the true answers in a format, convert back and score. LMX costs 0.0318 OMR-NED, kern 0.1062 (tuning-dev, 1,396 lines); calibration set 0.0308 vs 0.1087. In kern 57 of 1,396 lines fail to convert at all; in LMX 0. Share of notation the format cannot express: LMX 0.0396, kern 0.1109 (including failed lines) [README.md line 70; docs/reviews/format_ceilings_1114.md].
- Reason 2, the model scores: with the same 8,000 lines and the same model, 40,000 steps, n=5 starts each: LMX 0.3396, kern then LMX 0.3702, kern+sep+LMX 0.3951, kern 0.4442 [docs/reviews/format_like_with_like_1119.md (F2); RECIPE says LMX 0.3396 against kern 0.4442].
- At 256,000 steps (n=3 each) the picture is: LMX 0.2548, kern then LMX 0.2601, kern+sep+LMX 0.2518, kern 0.3462. The three LMX-ending formats are within noise; kern alone is worse [docs/reviews/format_256k_1124.md (F3)]. So the evidence for LMX over the other LMX-ending formats is weak at the long length; the evidence against kern alone holds at both lengths.
- Limits of LMX: defined for piano only (needs a piano part; a cappella choral scores enter the kern pool only); no microtones, no lyrics, no mensural meters; paper sentence "Our target format covers western notation without microtones, lyrics or mensural meters" [LIMITATIONS.md entries 2026-11-02 (jaCappella; kern and LMX cannot spell microtonal accidentals) with D-2026-11-03-d and D-2026-11-03-e in DECISIONS.md].
- Format comparison was run at a single small data size and one model family; this is an accepted limit [LIMITATIONS.md "2026-11-02: format comparison is one data size, one model, tuning-dev only"].
