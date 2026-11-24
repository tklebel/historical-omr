FINETUNE: staff-pair image plus token file; about 1 h per 8,000 lines x 15 epochs on one card, 15-20 h for 128,000 lines (INFERRED, no step timed)

Task T197, tag HOMRMAIN, 2026-11-24. Source: clone of github.com/liebharc/homr at 412ec80a (main, 2026-11-23) in data/tmp_homr_main/src. Labels: READ = read in that file, INFERRED = my estimate, not measured. I started no training.

## Data format (READ)
- Unit: one image of one staff or one grand-staff system (max 256 x 1280 px canvas, patch 16) plus one `.tokens` text file. Index file: one line `image_path,token_path` (training/transformer/data_loader.py:_add_mask_steps; homr/transformer/configs.py: max_height 256, max_width 1280, max_seq_len 608).
- Token file: one line per time position, chord members joined with `&`, each member 5-6 space separated fields. Example printed by homr itself on our image o0004: `note_8 F4 _ _ beamStart_slurStart upper`, `rest_4 _ _ _ _ lower`, `barline . . . . .`, `clef_G2 _ _ _ _ upper`, `keySignature_-4`. Fields are rhythm, pitch, accidental (lift), articulation, slur and beam marks, position (upper or lower staff). training/transformer/training_vocabulary.py:read_token_lines (lines 239-285).
- The decoder has six output branches: rhythms, positions, lifts, pitchs, articulations, slurs (data_loader.py: label_names).
- Both Lieder and PDMX tokens are made from MusicXML plus an SVG render: music_xml_file_to_tokens in training/omr_datasets/music_xml_parser.py, called by convert_lieder.py and convert_pdmx.py.

## How our OLiMPiC lines would map (INFERRED)
- Our lines are system images with LMX (and kern) text. homr needs its own token file, so an LMX-to-homr-token converter is new code (about the size of music_xml_parser's output side). Safest route: take the MusicXML behind each line, if we hold it, and run homr's music_xml_file_to_tokens; LMX is lossy for that.
- homr's symbol table (IDEAS_FOR_CONTRIBUTORS.md, linked from README.md:61) lists what homr reads and what it does not (README names octave lines, octave clefs, beams and glissandos as examples, though main already has beam and octave-shift tokens). Lines with symbols outside the vocabulary need dropping or mapping. Not counted.
- Images: homr resizes into its canvas (add_image_into_tr_omr_canvas); our full-system images are wider than one homr crop in many cases. Not measured.

## Config of the published weights (READ)
- Default weights on main: run 566 (homr/transformer/configs.py:13 `pytorch_model_566-ccd1cb31...`). Weights 588 (`pytorch_model_588-5ca56f84...`, released 2026-11-17) are NOT the default on main: commit b99098e "Use model 588, trained with the photo pages" sits on branch feature/photo-training-data (5ca56f84 is not an ancestor of main). Training.md has no entry for 588; its training settings: NOT FOUND in the repo.
- Architecture (configs.py Config): encoder ConvNeXt-style/ResNet backbone layers [3,4,6,3], dim 512, depth 8, 8 heads; decoder depth 8, dim 512, 8 heads, attn_on_attn, GLU feed-forward, dropout 0.1. Size: fp32 ONNX files are 52.9 MB (encoder) + 47.4 MB (decoder) = about 100 MB, so about 25 M parameters (INFERRED from file size).
- Training run 566 (Training.md:100-115): 30 epochs (stopped early by the author's tooling), data Lieder + GrandStaff + PDMX (PrIMuS removed), Verovio as second renderer.
- Training settings in training/transformer/train.py: 35 epochs, lr 1e-4 cosine, warmup 0.1, weight decay 0.05, AdamW fused, bf16, per-device batch 16 with gradient accumulation 2 (Training.md: batch 16 for 16 GB VRAM), 12 data workers, early stopping patience 5 on eval_accuracy, first 2 epochs backbone frozen, validation split 10 %, scheduled sampling 1.0 to 0.4 over 45,000 steps.
- Fine-tune switch in the repo (`train.py --fine`): lr 1e-5, 15 epochs, encoder and decoder frozen, only the lift (accidental) decoder trained. That is not a fine-tune for new notation. A real fine-tune needs a code edit: unfreeze, point `dataset_index` at our index, keep the same vocabulary (INFERRED).

## Memory and hours (INFERRED, nothing timed)
- Memory: author gives batch 8 for 8 GB, 16 for 16 GB (default), 32 for 24 GB (Training.md:60-66). A 25 M parameter model fits an artemis card or an H100 with room; use batch 32 or more.
- Hours: no throughput number in the repo except "model compilation takes longer but the training itself is about twice as fast" (Training.md run 566) and an old note "~17h (fast option)" for another run (Training.md:790, different setup). My guess is 25-40 samples/s on one H100 in bf16 (data loading with augmentation may limit, the repo asks for a good CPU). That gives about 1 h for 8,000 lines x 15 epochs and 15-20 h for 128,000 lines x 15 epochs. To measure: run 200 steps on 1 card and read the step time. Not done.
- Data preparation, not GPU, is the cost for the author's own sets: Lieder indexing "can take up to several hours" (convert_lieder.py:eprint).

## Licence (READ)
- README.md:114: "homr is licensed under AGPL-3.0. For commercial use and the licenses of the training data behind the model weights, see LICENSE_FAQ.md."
- LICENSE_FAQ.md, Model weights: "The weights are published under the AGPL as well. However, the AGPL can't grant more rights than the training data allows. Whether a dataset's license carries over to the weights trained on it is an open legal question."
- LICENSE_FAQ.md, Code: the AGPL "allows commercial use as long as you meet its terms, including publishing the source of your changes when you distribute homr or offer it as a network service."
- LICENSE_FAQ.md, Commercial license: "We can't offer one."
- Training data per LICENSE_FAQ.md: segnet on DeepScoresV2 (CC BY 4.0); transformer on OpenScore Lieder (CC0), OpenScore StringQuartets (CC0), GrandStaff (not stated at source, MIT on Hugging Face), PDMX no_license_conflict subset (CC BY 4.0).
- Consequence (INFERRED): a model fine-tuned from homr weights would carry AGPL-3.0 for code we copy and an AGPL-labelled starting point; a paper is fine, a release of our weights would be AGPL-labelled.

## Caveat for the record: not a held-out result on OLiMPiC
- READ: homr trains on `Lieder-main` from `https://github.com/OpenScore/Lieder/archive/refs/heads/main.zip` plus StringQuartets (training/omr_datasets/convert_lieder.py:884-902), index of all rendered scores, `dataset_weights = [1.0, 1.0, 1.0]` for Lieder, GrandStaff, PDMX (train.py). Only a 10 % random validation split is held out inside that mix, taken from the mixed index; it is not our OLiMPiC split.
- READ (docs/EVAL_ORIGINS.md section 1, G6E 2026-11-03, not re-checked by me): OLiMPiC scanned is drawn from OpenScore Lieder snapshot 2023-10-30; our OLiMPiC page/song id is the MuseScore id and the repo names each score `lc<same id>`. So the 180 tuning and confirm songs are inside the repository homr converts. Also 79 of the 180 songs have a PDMX score with the same MuseScore id (EVAL_ORIGINS.md section 2), and PDMX is also in homr training.
- NOT CHECKED: whether each of the 180 songs survived homr's own file filter (Training.md:48 says some files are skipped, "Processed 1460/1467 files, skipped 350 files"), and the 10 % validation draw. The whole Lieder set is used apart from skipped files, so I treat all 180 as seen (INFERRED, upper bound on exposure; true exposure is somewhat lower).
- Meaning for us: the homr score on OLiMPiC scanned (T192) is measured on songs it very probably trained on (as music rendered by MuseScore/Verovio, not as these scans). A model started from homr is not a held-out result on OLiMPiC. Both facts go into LIMITATIONS if homr is used as a bar or a start point.
