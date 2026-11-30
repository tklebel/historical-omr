# Our model: how it is built

Summary:
- The model reads a picture of one line of piano music and writes the music as text.
- It is the Sheet Music Transformer (SMT) from the PRAIG group in Alicante, trained by us from scratch.
- It has 10.9 million parameters (numbers the training adjusts). That is small.
- The text format is LMX, a flat text version of MusicXML. A converter turns it back into a score.
- Our changes are the target format, the training data, the picture damage and the decoding code.

All paths are under the repo root. Facts are followed by their source file in brackets. Where a number is a score, it is OMR-NED on the OLiMPiC scanned tuning-dev set: 1,396 single piano lines, lower is better [docs/RECIPE.md]. OMR-NED is a distance between the score we predict and the true score, from 0 (identical) to 1 (nothing in common). n is the number of runs, each with its own random start.

## The picture of the model

```
picture of one piano line (grey, height 256)
        |
        v
ConvNeXt encoder (3 stages, 15 blocks)      turns the picture into a grid of feature vectors
        |
        v
2D position code added                      each feature vector knows its row and column
        |
        v
8-layer decoder (self-attention, then cross-attention to the picture, then feed-forward)
        |   writes one token at a time
        v
LMX tokens   "measure key:fifths:-1 clef:G2 ..."
        |
        v
converter (lmx package) -> MusicXML -> score
```

## Input

- Input: a picture of one piano system, which is one line of music with two staves. We call it a line [train/train_smt.py docstring; docs/RECIPE.md].
- Output: a text of tokens in the LMX format, one token at a time, up to 1,512 tokens including the start and end tokens [train/train_smt.py: MAX_LEN 1512; docs/RECIPE.md].
- A token is one word of the output text, for example `quarter` or `D4`.
- The model is the same in every run. Only the data, the target format and the picture damage change [train/train_smt.py docstring "Same recipe in every arm"].

## Encoder

- The encoder is the part that turns the picture into numbers the decoder can read.
- It is a ConvNeXt (a convolutional image network) from the Hugging Face `transformers` library. It has 3 stages with widths 64, 128, 256 and 3, 3, 9 blocks, so 15 blocks in all. It takes 1 input channel (a grey picture) [data/raw/git/smt/smt_model/modeling_smt.py, class SMTModelForCausalLM.__init__].
- The code declares that the picture is reduced by 16 in height and in width. So a picture 256 pixels high gives a feature grid 16 rows high. This is inferred from the declaration. We did not measure it [same file, `width_reduction`, `height_reduction`].
- A 2D position code is added to the encoder output, so each grid cell carries its row and column. The decoder reads the grid as a flat list of positions [same file, `pos2D`, `forward_decoder`].

## Decoder

- The decoder is a transformer. A transformer is a network that uses attention: each step looks at the other positions and weighs how much each one matters.
- Ours has 8 layers, 4 attention heads, width (d_model) 256, feed-forward width 256, and flash attention on [train/train_smt.py: `model_for`; num_dec_layers 8, attn_heads 4, d_model 256, dim_ff 256, use_flash_attn True].
- Each layer has masked self-attention (the token looks at earlier tokens), then cross-attention to the picture (the token looks at the feature grid), then a feed-forward block. Each has layer norm and a residual link. Dropout is 0.1 and the activation is ReLU by default [data/raw/git/smt/smt_model/modeling_smt.py, DecoderLayer].
- In cross-attention, the keys carry the 2D position code and the values do not [train/fast_decode.py docstring and `_cross_kv`].
- Token positions use a 1D position code, with a maximum length of 1,512 [modeling_smt.py, Decoder; train/train_smt.py].

## Size

- 10,913,528 parameters (10.9 million) in the round-B run `beat2.agerender.s0` [data/models/linz_runs/beat2.agerender.s0/manifest.json, field `params`]. RECIPE says 10.9 M [docs/RECIPE.md].
- The split between encoder and decoder: not read. No count per part was made for our model.

## Picture size

- Every picture is turned to grey, then resized to height 256. The width scales in proportion, with a minimum of 32 and a maximum of 4,096 [train/train_smt.py: `load_image`, HEIGHT 256, MAX_W 4096].
- Inside a batch, pictures are padded on the right with white to the widest picture [train/train_smt.py: `batch`].
- The height changes only through the variable `OMR_SMT_HEIGHT`. The run records it in its manifest, and decoding refuses a height that differs from training [train/height_guard.py; train/train_smt.py; docs/RECIPE.md].
- A run at height 384 scored 0.2665 (n=1). That is worse than the height-256 control [README.md main numbers].

## Vocabulary and the LMX target

- The vocabulary has 184 entries in `train/vocab_lmx.json`: 4 special tokens (`<pad>`, `<bos>`, `<eos>`, `<unk>`) and 180 LMX tokens (counted by us from the file).
- The tokens are:
  - note names with octave (C1 to C7 and so on)
  - durations (`quarter`, `eighth`, `half`, up to `1024th`)
  - tuplet ratios (`3in2` and so on)
  - structure words: `measure`, `chord`, `backup`, `forward`, `rest`, `dot`
  - beams, stems, staves and voices: `beam:begin`, `beam:end`, `stem:up`, `stem:down`, `staff:1`, `staff:2`, `voice:1` to `voice:8`
  - clefs (`clef:G2`, `clef:F4`), key (`key:fifths:-7` to `7`), time (`beats:4`, `beat-type:4`)
  - accidentals, ties, slurs, articulations, `tremolo:*`, `grace`
  [train/vocab_lmx.json]
- MusicXML is the standard XML file format for scores. LMX means "linearised MusicXML": the MusicXML score written as one flat line of space-separated words. The OLiMPiC authors made it (Mayer et al., ICDAR 2024) [train/lmx_target.py docstring].
- The authors' own LMX file sits next to every OLiMPiC sample. We use those files and the authors' `lmx` package (its Delinearizer) to turn model output back into MusicXML [train/lmx_target.py docstring].

An example, the first tokens of the first line of `data/datasets/olimpic-synthetic-lmx/train.jsonl` (id `samples/6583477/p3-s4`, read by us):

```
measure key:fifths:-1 clef:G2 staff:1 clef:F4 staff:2 D4 voice:1 quarter stem:up staff:1 chord G4 quarter F4 eighth beam:begin chord A4 eighth E4 eighth ...
```

How to read it:
- `measure`: a new bar starts.
- `key:fifths:-1`: the key has one flat.
- `clef:G2 staff:1`: treble clef on staff 1. `clef:F4 staff:2`: bass clef on staff 2.
- `D4 voice:1 quarter stem:up`: the note D4, a quarter note, stem up.
- `chord G4 quarter`: a chord that adds G4, a quarter. Then more notes, some joined by beams.

Going back to MusicXML is "lenient": unknown or misplaced tokens are skipped, as in the authors' default. A line that does not start with `measure`, or has no note or rest, fails and scores OMR-NED 1 [train/lmx_target.py: `LMX_STRICT = False`, `lmx_to_musicxml`; DECISIONS.md D-2026-11-09-f as quoted in docs/PLAN_v2.md line 251].

## Training

- Steps: 256,000 steps for the recipe, 16 lines per step (the batch). The round-B run saw 4,096,000 pictures [docs/RECIPE.md; manifest.json fields `steps`, `batch`, `images`].
- Optimizer: AdamW, learning rate 1e-4 (constant, no warm-up, no decay), weight decay 0.01, gradient clip 1.0, bf16 autocast (half-size numbers for speed) [train/train_smt.py main; docs/RECIPE.md].
- No learning-rate sweep was run. It is listed as an open gap [docs/RECIPE.md "Open gaps"].
- A saved model is written every 2,000 steps, to a temp file and then renamed. Data order is a permutation fixed by (random start, epoch). Augmentation is fixed by (random start, step). So a resumed run repeats the same batches [train/train_smt.py docstring and `StepBatches`].
- Cost: the round-B run took 8.42 GPU-hours on one NVIDIA H100 [manifest.json `gpu_hours`, `hardware`]. README gives about 11.5 H100-hours as the plan estimate. The manifest value is the measured one.
- The standard augmentation from the SMT repo is always on in training (`data_augmentation.augment`, each effect with 20% chance): random perspective, elastic distortion, random transform, dilation or erosion, brightness, contrast [data/raw/git/smt/data_augmentation/data_augmentation.py lines 8-33].

## Damage operations

Damage ("age") makes a clean rendered picture look like a scan. It changes the picture only, never the target text [train/degrade.py docstring]. Our mode `--age olimpic` has 8 operations. Each fires with 50% chance and a random size, in the order of the OLiMPiC paper. This is our own implementation. We did not read the authors' code [train/degrade.py, `degrade_olimpic`].

1. horizontal shift, at most 8 px
2. rotation, at most 1 degree
3. vertical shift, at most 4 px
4. dilation or erosion of the ink (3x1 kernel)
5. "local negation": pixels on ink edges flip with probability up to 20%
6. "global negation": single pixels flip with probability up to 1%
7. contrast change by 2^u, u in [-1, 1]
8. brightness shift in [-0.5, 0.2]

Then a real paper texture is multiplied in, using patches from `data/paper_bg` [train/degrade.py, `paper_texture`]. In `--age olimpic` every picture gets this (`--age-share 1.0`) [manifest.json `age`, `age_share`].

Two older looks exist in the same file. `page` adds paper tone, stains, uneven ink, ink bleed, blur, JPEG, rotation, and ink from the neighbour system at top and bottom. `page+text` adds printed words above and below as well [train/degrade.py docstring, `AGE_RANGES`].

## Decoding

- Decoding is greedy: at each step take the most likely token. Stop at `<eos>` or at 1,512 tokens [train/predict_smt.py, `decode_slow`; train/fast_decode.py; docs/RECIPE.md].
- The fast version uses a KV cache. It stores the self-attention keys and values for each layer, computes the cross-attention keys and values once from the picture, and drops finished rows from the batch. It gives the same tokens as the slow loop (test `tests/test_decode_kv.py`). RECIPE says the older loop differs by about 0.003 [train/fast_decode.py docstring; docs/RECIPE.md].
- A batch is 48 pictures, sorted by width to cut padding [train/predict_smt.py: BATCH 48].
- Beam search exists (`OMR_DECODE_BEAM=<n>`, train/beam_decode.py). It is not part of the recipe, only a named row [train/predict_smt.py `decoder_and_suffix`; docs/RECIPE.md].

## Training data

- `olimpic-synthetic-lmx`: 14,390 lines. Each is a rendered piano system from OLiMPiC synthetic, with its LMX [data/datasets/olimpic-synthetic-lmx/train.jsonl, counted by us; DECISIONS.md D-2026-11-03]. We use the first 8,000, after a leak list removes lines that match test answers. The selection is shuffled with random start 0, so all runs see the same lines [train/train_smt.py `select`; docs/RECIPE.md]. 122 of those 8,000 match a test answer [README.md main numbers; LIMITATIONS.md L-2026-11-11-b].
- `rendered-128k-lmx`: lines that we rendered from PDMX, OpenScore and GrandStaff systems with MuseScore and Verovio, with sung text. The folder holds 156,290 lines, of which 128,571 are usable after the leak list. Round B used 8,000 of them [docs/DATA.md line 86; DECISIONS.md D-2026-11-29-ai].
- Round-B recipe (our best model, run `beat2.agerender.s0`): `olimpic-synthetic-lmx:1,rendered-128k-lmx:1`, 16,000 lines in all (8,000 + 8,000), damage `olimpic`, 256,000 steps, random start 0. Score 0.1967 (n=1); with two more starts (round C: 0.1998, 0.2164) the mean is 0.2043 (n=3, not a win) [manifest.json; README.md main numbers].
- Control (8,000 OLiMPiC lines only, no damage): 0.2548 mean over n=3, range 0.2419 to 0.2708 [README.md; docs/RECIPE.md].
- The bar to beat: homr 0.7.1 at 0.2016 (n=1). A win needs a mean of n=3 at 0.1816 or lower [docs/RECIPE.md].

## What comes from the SMT paper and what is ours

From the SMT authors (Rios-Vila et al., PRAIG Alicante). Their official repo is vendored at `data/raw/git/smt`, commit recorded as `smt_commit 20d8240` [train/train_smt.py manifest; data/raw/git/smt/README.md]:
- the model: ConvNeXt encoder and 8-layer decoder with 2D cross-attention positions, class `SMTModelForCausalLM` [data/raw/git/smt/smt_model/modeling_smt.py]
- the size choices d_model 256, 8 layers, 4 heads, which are the defaults of its config [data/raw/git/smt/smt_model/configuration_smt.py]
- the picture augmentation `augment` [data/raw/git/smt/data_augmentation/data_augmentation.py]
- the vendored model file is not edited by us [train/fast_decode.py docstring]

Ours, in this repo:
- the training script, with fixed steps, resumable batches, and a manifest with compute and code hashes [train/train_smt.py]
- LMX as the target. The SMT paper used text from the kern family ("ekern/bekern"). We add our vocabulary `vocab_lmx.json` and the converter back to MusicXML [train/lmx_target.py; docs/eval_landscape.md row "SMT / SMT++"]
- the damage code [train/degrade.py] and the leak lists that remove test-matching lines [train/train_smt.py `excluded`]
- the KV-cache greedy decoder and the beam decoder [train/fast_decode.py, train/beam_decode.py]
- the height guard, the scoring path and the frozen scorer [train/height_guard.py, train/predict_smt.py, eval/harness.py]
- the data recipes (rendered-128k, PDMX lines) and the experiments [docs/DATA.md, docs/EXPERIMENTS.md]
