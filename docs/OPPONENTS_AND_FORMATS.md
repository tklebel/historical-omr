# The opponents and the score formats

This page lists the other systems that read sheet music (OMR, optical music recognition) and the text formats a model can write. Facts are followed by their source file in brackets. "Not read" means the repo does not say. All paths are under the repo root.

Our score is OMR-NED on OLiMPiC scanned tuning-dev: 1,396 single piano lines, lower is better [docs/RECIPE.md]. OMR-NED is a distance between the predicted score and the true score, from 0 (identical) to 1. n is the number of runs.

Warning: scores in other groups' papers use other test sets and other metrics. They are not comparable with ours or with each other [docs/eval_landscape.md sections 0 and 6]. Scores below are ours on tuning-dev unless said.

## The opponents

### homr (liebharc/homr)

- What it does: it reads a photo or PDF page and writes MusicXML. Its README says it focuses on pitch and rhythm for bass or treble clef and neglects dynamics and articulation [docs/eval_landscape.md table row homr].
- Architecture: a chain of parts. (1) A segmentation net (`segnet_308`, ONNX) finds the music on the page. (2) Two staff-relation nets (vertical `staff_relations_pdmx2`, horizontal `staff_pieces_h1`, ONNX) link staves. (3) A transformer called TrOMR reads one staff or grand-staff image and writes a token text. TrOMR has an image canvas of 256 x 1280, patch size 16, a ConvNeXt/ResNet-style encoder with layers [3,4,6,3], dimension 512 and depth 8. Its decoder has depth 8, dimension 512 and 8 heads. The maximum is 608 tokens [data/homr_clean/PIPELINE.md section 1; WORKER_STATE_HOMRNETS.md line 5; docs/reviews/homr_main_beams_1124.md line 6].
- Its token text has one line per time position, for example `note_8 F4 _ _ beamStart_slurStart upper`, `barline`, `clef_G2`, `keySignature_-4`. Beams are tokens. There is no beam search flag [docs/reviews/homr_finetune_needs_1124.md line 7; docs/reviews/homr_main_beams_1124.md line 14].
- Training data of the released nets: the segmentation net on DeepScoresV2 (CC BY 4.0). The transformer on OpenScore Lieder (CC0), OpenScore StringQuartets (CC0), GrandStaff, and the PDMX no_license_conflict subset (CC BY 4.0) [docs/reviews/homr_finetune_needs_1124.md line 33]. The staff-relation nets use Lieder pages and PDMX renders, with damage [data/homr_clean/PIPELINE.md; docs/reviews/homr_clean_prep_1124.md line 36].
- Sizes in its recipe: Lieder 1,352 and quartets 122 MuseScore files in our copies. GrandStaff `PRAIG/grandstaff` has 41,598 train rows. PDMX has 20,000 files. Training runs 35 epochs. Its Training.md says "Only 12GB big" [data/homr_clean/PIPELINE.md sections 1-2].
- Licence: AGPL-3.0 for code and weights [data/homr_clean/PIPELINE.md header; docs/eval_landscape.md].
- Our score: homr 0.7.1 released = 0.2016 (n=1; confirm part 0.2049). Our retrain of its transformer scored 0.2159 at epoch 6. At epoch 12 it scored 0.1737 with the released staff nets (n=1, not fully clean). With our clean staff nets it scored 0.3520 (n=1). That is the only fully clean number, and we have not found the cause of the gap [docs/RECIPE.md; README.md; docs/reviews/homr_clean_full_number.md].
- Do not compare the 200-line number 0.1438 with 0.2016. The 200 lines are an easy subset [README.md note 2].

### copista (kobimusic, `copista-28m` and `copista-2m`)

- What it does: the code is called `copisteria`. A picture of a page goes in. MusicXML (plus a `.reading.json` and an HTML viewer) comes out. Lyrics are not written. Page text is read only if an OCR file sits beside the image [registry/sources/kobimusic-copista-28m.yaml `inputs_outputs`].
- Architecture, in two steps. (1) A symbol detector finds every notation symbol on the page (270 classes). For notes it also gives staff position, stem direction, dots and voice. It has 28.7M parameters in `copista-28m` and 1.94M in `copista-2m`. (2) An "evidence model", a small transformer (2,026,222 parameters; width 160, 6 layers, 8 heads), decides what each symbol means in the score. It is the same file for both versions. A MusicXML writer follows [registry/sources/kobimusic-copista-28m.yaml, kobimusic-copista-2m.yaml; docs/reviews/fable_facts_f1_copista_1124.md section B].
- The detector in the 28m file has an encoder, an FPN (feature pyramid network), and a second stage over candidate boxes (attribute heads with 71 logits) [docs/reviews/fable_facts_f1_copista_1124.md section B].
- Training data: the evidence model used 31,800 pages rendered from 28,000 PDMX scores in random engraving styles with scan effects. The detector was "trained on 87K pages", and the source of those pages is not stated anywhere we could read [registry/sources/kobimusic-copista-28m.yaml `training_data`]. The detector training loop, the renderer and the scan-effect code are not in the released repo [docs/reviews/fable_facts_f1_copista_1124.md section A].
- Licence: Apache-2.0 for code and weights. Credit and a NOTICE file are required [registry/sources/kobimusic-copista-28m.yaml `terms`].
- Paper: none found [same file].
- Our score on OLiMPiC tuning-dev: not stated in the files read. LIMITATIONS says "copista has never been scored on that set by us" (as of the entry date) [LIMITATIONS.md line 213]. Later copista work is in docs/reviews/copista_teacher_measure_1124.md (not read).

### Zeus (OLiMPiC authors, UFAL, Charles University Prague)

- What it does: it is the model published with the OLiMPiC data set (Mayer, Straka, Hajic, Pecina, arXiv 2403.13763, ICDAR 2024). Input is one system (grand staff) picture at image height 192 px. Output is LMX [docs/eval_landscape.md table row Zeus].
- Architecture: not read in the repo files. The paper text was fetched for numbers, not the model section. The OSSQ-OMR paper names Zeus and SMT as two systems and runs both with LMX tokens [docs/eval_landscape.md 4.4].
- Training data: OLiMPiC synthetic, 15,014 training systems from 1,095 OpenScore Lieder scores rendered with MuseScore 3.6.2 (17,945 with dev and test). Eight simple image operations are applied, each on half the images. Training took one 40 GB A100 and 500 epochs. The scanned dev and test sets are IMSLP scans of 200 scores [docs/sota_data_plan.md line 20]. Our copy of the training set has 14,390 lines [DECISIONS.md; LIMITATIONS.md line 207].
- Licence: code MIT. "The trained Zeus model is available under CC BY-SA" [docs/DATA.md line 35; docs/reviews/reader_weights_licence_note_1124.md].
- Our score: the released model scores 0.2494 to 0.2503 on our tuning-dev (n=2 scoring runs of one released model) [docs/EXPERIMENTS.md #36; docs/reviews/beat_homr_plan_1124.md line 15]. The paper's own numbers use SER and TEDn, not OMR-NED. Scanned with augmentation: SER 17.72, TEDn 18.40 [docs/eval_landscape.md 4.5].

### oemer (BreezeWhite/oemer)

- What it does: a photo or scan of a whole page goes in. MusicXML comes out. It takes about 3 to 5 minutes per page on GPU. Release v0.1.8 (2024-11-16) [docs/eval_landscape.md table row oemer].
- Architecture: not read. Only the GitHub README facts were recorded [docs/eval_landscape.md].
- Training data: not read.
- Licence: MIT [same row].
- Score in the SMT++ paper on the Polish set: CER 85.1 / SER 90.3 / LER 100.0 for one split, and 68.0 / 75.2 / 100.0 for the other. The paper's table repeats identical values for oemer and another model, an inconsistency noted there [docs/eval_landscape.md 4.6]. Our own score: see docs/reviews/m1_baseline_table.md (not read).

### Audiveris

- What it does: a page goes in, MusicXML (MXL) comes out. Release 5.11.0 (2026-07-11) [docs/eval_landscape.md table row Audiveris].
- Architecture: our files describe it only as "open-source rule-based OMR". That is a program with hand-written rules, not a trained network. Its docs are not read [registry/sources/audiveris-tool.yaml `name`; docs/eval_landscape.md "I did not read its docs"].
- Training data: none recorded, because it is rule-based [registry/sources/audiveris-tool.yaml `firewall`: "not a data source"].
- Licence: AGPL-3.0. We run the released binary only, with no changes and no redistribution [registry/sources/audiveris-tool.yaml `terms`].
- Seen elsewhere: the SMT++ paper's Polish table gives CER 86.8 / SER 94.6 / LER 100.0 and 93.7 / 94.9 / 100.0 [docs/eval_landscape.md 4.6]. Our run on Lieder: docs/reviews/audiveris_lieder_20261109.md (not read).

### Legato (LEGATO and legato-small) and Legato 2

- Legato (Yang et al., arXiv 2506.19065) is a vision-language model, a network that reads a picture and writes text. The image is cut into overlapping segments of aspect at most 1:4, each resized to 448x448. The frozen vision encoder is Llama-3.2-11B-Vision (per the paper). The output is ABC text, converted to MusicXML with MuseScore plus abc2xml for scoring. Decoding in the paper: beam 10, repetition penalty 1.1, maximum length 2,048 [docs/eval_landscape.md table row LEGATO and 4.1].
- The weights file is 429,478,304 bytes, so inference needs the Meta encoder too (our inference) [same row]. Training data: not read in the repo files.
- Licence: weights MIT (HF tag), access gated. Llama 3.2 vision is withheld from EU users, so the Llama gate was dropped and we do not have it [registry/sources/legato-model.yaml]. Use here is research evaluation only, with no training on its outputs [same file, decision by Ruggero 2026-10-10].
- Legato 2 (arXiv 2607.05769): a YOLOv8-m system segmentation (800 px), then a vision-language model per system, with ABC out. The architecture is Llama-3.2-11B-Vision's (paper App. A). The model card says Apache-2.0, weights are 1.9 GB, and our access request is pending. The paper says code and data will be released upon publication [docs/eval_landscape.md "Quote-only"; registry/sources/legato2-model.yaml]. Its training data: not read.
- Leaderboard rows quoted (IMSLP Piano, 32 pages): Legato 0.4419; homr 0.9050; transcoda 0.5008 (submitted by a third party) [docs/eval_landscape.md leaderboard section]. These are not our test set.

### SMT++ (Rios-Vila et al., "End-to-End Full-Page OMR for Pianoform Sheet Music", arXiv 2405.12105)

- What it does: it is the full-page successor of SMT. A whole page goes in and `**kern` text comes out (ekern/bekern internally). Page size averages 2970x2100 (FP-GrandStaff), 1229x900 (Mozarteum), 2100x1484 (Polish). The input resolution the model uses is not stated [docs/eval_landscape.md table row SMT/SMT++].
- Architecture: the same family as the SMT we use. Our vendored repo is the "official repository for the papers" SMT and SMT++ [data/raw/git/smt/README.md]. Details beyond that are not read.
- Training data: FP-GrandStaff (synthetic, rendered), Mozarteum and Polish scores for the fine-tuned models. FP-GrandStaff has 688 pairs in the real set [docs/eval_landscape.md table row; docs/COMPETITORS.md omr_pairs table]. The training-set size of each model: not read.
- Licence: code MIT. The `PRAIG/smt-fp-grandstaff` weights are MIT, not gated, 43,689,404 bytes. `antoniorv6/smtpp_mozarteum` and `smtpp_polish_scores` are gated manually, for non-commercial use only (checkbox agreed), with access requests pending [docs/eval_landscape.md; registry/sources/smtpp-polish-model.yaml, smtpp-mozarteum-model.yaml].
- Seen elsewhere: Polish SER about 25.8 to 25.9 after fine-tuning, in its own paper [docs/eval_landscape.md 4.6]. In the Transcoda paper, SMT++ gets OMR-NED 80.16 on Polish scans and 92.23 on synthetic Verovio pages (with `smt-fp-grandstaff`, greedy) [docs/eval_landscape.md 4.3]. Not scored by us on tuning-dev in the files read.

### Transcoda (btrkeks/transcoda, arXiv 2605.10835)

- What it does: a full-page model. The page is resized to 1485 x 1050 and the output is `**kern` up to 2,048 tokens. The model is `transcoda-59M-zeroshot-v1` (model.safetensors 235,254,320 bytes). An ablation in the paper uses an FCMAE-pretrained ConvNeXt-V2-Base encoder [docs/eval_landscape.md table row Transcoda 59M and 4.3].
- Architecture beyond that: not read in the repo files.
- Training data: the paper's Table 2 lists OpenScore Lieder (1,008 examples) and OpenScore Quartets (38). A synthetic Verovio-rendered held-out set is used for testing. The full training recipe size is not read [docs/eval_landscape.md line 72 and 4.3].
- Licence: weights CC-BY-4.0 (HF tag), code AGPL-3.0 (GitHub API) [docs/eval_landscape.md].
- Seen elsewhere: OMR-NED 18.46 on its synthetic held-out set. On Polish scans (102 scores) it gets 63.97 with beam and 65.76 greedy [docs/eval_landscape.md 4.3]. Not scored by us on tuning-dev in the files read. A third party's `transcoda` submission on the IMSLP leaderboard is 0.5008 [docs/eval_landscape.md leaderboard].

## The formats

These are one-line descriptions. Lines marked "general" are common knowledge, not from a repo file.

- MusicXML: a text (XML) file that describes a score note by note. It is the exchange format of most notation programs. It is what the scoring code compares: we convert every output to MusicXML and score it with `eval/harness.py` [general; train/predict_smt.py].
- MEI: another XML score format, widely used for old music and editions. No MEI converter is part of our target path [general].
- kern / ekern: Humdrum `**kern` is a text format with one column (a "spine") per staff and one row per time step. ekern is an extended kern with the note parts split by a dot. The SMT paper and Transcoda write it. We convert kern to MusicXML with `musicxml2hum` plus our `train/kern_target.py` [general; docs/eval_landscape.md; train/train_smt.py `tokens`; docs/reviews/format_ceilings_1114.md].
- LMX: MusicXML flattened into one line of words. The OLiMPiC authors wrote it and trained Zeus on it [train/lmx_target.py; docs/eval_landscape.md]. An example is in docs/ARCHITECTURE.md.
- ABC: a short text notation for single melodies, written with letters. Legato and rokot write it [general; docs/eval_landscape.md].
- MIDI: a file of note-on and note-off events with no score layout (no clefs, beams or voices). A list of MIDI data sets is in docs/COMPETITORS.md [general; docs/COMPETITORS.md].

## Which one we settled on: LMX, and why

- Decision: LMX is the target (`--target lmx`) of every recipe run from 2026-11-28. The entry is D-2026-11-28-m: the recipe is fixed from that day, with the LMX target and the F2 evidence [DECISIONS.md D-2026-11-28-m; docs/RECIPE.md "target" row].
- The format comparison itself ran under D-2026-11-11-j (F2) and F3. Before that, Ruggero ruled on 2026-11-11 that the hackathon question is "which target output format works best" (D-2026-11-11-i) [DECISIONS.md].
- No single entry says "LMX chosen". The choice is the sum of D-2026-11-11-i, D-2026-11-11-j and D-2026-11-28-m (checked by grep of DECISIONS.md on 2026-11-29).

Reason 1, the floor. Take the true answers, write them in a format, convert back and score. The loss from the format alone is the floor.
- LMX costs 0.0318 OMR-NED. Kern costs 0.1062 (tuning-dev, 1,396 lines). On the calibration set it is 0.0308 against 0.1087.
- In kern, 57 of 1,396 lines fail to convert at all. In LMX, 0 fail.
- The share of notation the format cannot express: LMX 0.0396, kern 0.1109 (including failed lines).
[README.md line 70; docs/reviews/format_ceilings_1114.md]

Reason 2, the model scores. We used the same 8,000 lines and the same model, 40,000 steps, n=5 each. LMX 0.3396, kern then LMX 0.3702, kern+sep+LMX 0.3951, kern 0.4442 [docs/reviews/format_like_with_like_1119.md (F2); RECIPE says LMX 0.3396 against kern 0.4442].

The honest limit. At 256,000 steps (n=3 each) the scores are: LMX 0.2548, kern then LMX 0.2601, kern+sep+LMX 0.2518, kern 0.3462. The three formats that end in LMX are within noise. Kern alone is worse [docs/reviews/format_256k_1124.md (F3)]. So the evidence for LMX over the other LMX-ending formats is weak at the long length. The evidence against kern alone holds at both lengths.

Limits of LMX itself:
- It is defined for piano only. It needs a piano part, so a cappella choral scores enter the kern pool only.
- It has no microtones, no lyrics and no mensural meters. The paper sentence: "Our target format covers western notation without microtones, lyrics or mensural meters" [LIMITATIONS.md entries 2026-11-02 (jaCappella; kern and LMX cannot spell microtonal accidentals) with D-2026-11-03-d and D-2026-11-03-e in DECISIONS.md].
- The format comparison ran at a single small data size, on one model family, on tuning-dev only. This is an accepted limit [LIMITATIONS.md "2026-11-02: format comparison is one data size, one model, tuning-dev only"].
