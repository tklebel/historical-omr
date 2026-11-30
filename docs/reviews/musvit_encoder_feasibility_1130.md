# MuSViT encoder under the SMT decoder: feasibility note (2026-11-30)

Question: does a pretrained vision encoder (MuSViT, PRAIG, ECCV 2026: ViT-B/16 trained as a masked autoencoder without labels on 9.7M IMSLP page images) beat our 2M-parameter ConvNeXt trained from scratch, on the 1,396 scanned tuning lines? This note covers only what was built and whether it runs; no score was measured.

## What was built (additive; the convnext path is unchanged, 24 existing tests pass)

- `train/encoder_musvit.py`: `MuSViTEncoder` wraps `transformers.ViTMAEModel` loaded from `data/external/musvit` (config: vit_mae, hidden 768, 12 layers, patch 16, image_size 1024, mask_ratio 0.7 in the file, set to 0 here). `noise = arange` keeps the patches in picture order (ViTMAE shuffles by argsort of the noise; checked: `ids_restore` is the identity). Grey input: the three RGB kernels of the patch embedding are summed into one 1-channel kernel; for a grey picture repeated to RGB that is the same convolution (checked on GPU: max difference 0.0015, TF32 noise). Pixels stay in [0, 1] because the weights were pretrained with `ToTensor()` and no mean/std (its README). Positions: the stock `interpolate_pos_encoding=True` (bicubic from the 64x64 page grid to 16 rows x W/16 columns). The CLS token is dropped, a linear layer maps 768 to d_model 256, and the output is reshaped to (B, 256, H/16, W/16): the same shape and layout as the ConvNeXt `last_hidden_state`, so `forward_decoder` (pos2D, then flatten rows x columns) and `train/fast_decode.greedy` run unchanged (checked: the patch at grid row 3, column 10 lights up cell (3, 10); greedy and the slow loop give the same tokens). Right padding: white padding patches are encoded and offered to cross-attention, as in the stock path (no memory mask). Difference to know: ViT attention is global, so padding patches also feed into the real patches of the same picture.
- `train/train_smt.py`: `--encoder {convnext,musvit}` (default convnext), `--encoder-lr` (default 2e-5, second parameter group for the ViT; `0` freezes the ViT: requires_grad off, no optimizer group, the 768->256 projection still trains), `--init-decoder <.pt>` (loads `decoder.*` tensors by name, shapes must match, missing and unexpected names are printed, a different vocabulary size is refused; issue #136), `--log-every` (default 100, unchanged behaviour). `model_for(w2i, encoder=..., pretrained=...)` swaps the encoder through `encoder_musvit.swap_in_musvit`. Manifest fields: `encoder`, `encoder_lr`, `encoder_frozen`, `init_decoder` {path, sha256, loaded, missing, unexpected}. `train/encoder_musvit.py` is in `CODE_FILES` (code_md5). The checkpoint print line now carries peak GPU memory.
- `train/predict_smt.py` and `ops/decode_cpu.py`: `run_encoder(run)` reads the manifest field and rebuilds the matching model with random ViT weights (`pretrained=False`) before `last.pt` is loaded, so a decode machine needs no weight file.
- Parameters: 93,967,544 in all (ViT 88,400,640; decoder 5,370,040; projection 768->256: 196,864). The ConvNeXt model has 10,913,528.
- `data/external/musvit-light` (25M) is not on disk; nothing was downloaded.

## Smoke test (artemis card 2, an L40S-class 46 GB card shared with the owner's jobs at 80-100% use; numbers are lower bounds)

Commands (from the repo root, `.venv-gpu/bin/python`, `CUDA_VISIBLE_DEVICES=2`):
```
COMMON="--recipe olimpic-synthetic-lmx:1 --target lmx --lines 200 --seed 0 --age olimpic --age-share 1.0 --no-wandb --log-every 1 --group smoke-musvit --issue 0"
python train/train_smt.py $COMMON --encoder musvit   --steps 60 --batch 4  --ckpt-every 60 --out train/runs/smoke_musvit_b4
python train/train_smt.py $COMMON --encoder convnext --steps 60 --batch 4  --ckpt-every 60 --out train/runs/smoke_convnext_b4
python train/train_smt.py $COMMON --encoder musvit   --steps 20 --batch 16 --ckpt-every 20 --out train/runs/smoke_musvit_b16
python train/train_smt.py $COMMON --encoder convnext --steps 20 --batch 16 --ckpt-every 20 --out train/runs/smoke_convnext_b16
python train/train_smt.py $COMMON --encoder musvit --encoder-lr 0 --steps 20 --batch 16 --ckpt-every 20 --out train/runs/smoke_musvit_frozen_b16
python train/train_smt.py $COMMON --encoder musvit --init-decoder train/runs/smoke_musvit_b4/last.pt --steps 5 --batch 4 --ckpt-every 5 --out train/runs/smoke_musvit_initdec
```
Speed from the `t` field of `metrics.jsonl` (steps 20-60 at batch 4; steps 10-20 at batch 16, which are still inside the 20 FLOP-counted steps, so slower than steady state):

| run | batch | loss step 1 | step 30 | step 60 | steps/s | peak GPU |
|---|---|---|---|---|---|---|
| musvit, encoder lr 2e-5 | 4 | 5.402 | 3.954 | 3.380 | 9.56 (105 ms) | 4.06 GB |
| convnext | 4 | 5.285 | 3.934 | 3.296 | 18.37 (54 ms) | 1.68 GB |
| musvit | 16 | 5.357 | step 20: 4.033 | - | 2.53 (395 ms) | 11.58 GB |
| convnext | 16 | 5.257 | step 20: 4.024 | - | 3.69 (271 ms) | 6.31 GB |
| musvit frozen (encoder lr 0) | 16 | 5.357 | step 20: 4.041 | - | 6.47 (155 ms) | not printed separately |

Init-decoder test: 211 decoder tensors loaded from `smoke_musvit_b4/last.pt`, missing [], unexpected []; the loss at its step 5 is 3.379, where the source run had stopped (3.380), so the load is real. Frozen run: manifest `encoder_frozen true`, optimizer has 1 group of 213 tensors (no ViT tensor).

Decode path: `train/predict_smt.decode` unchanged, fed a 5-row manifest of training lines from a scratch folder (never `data/eval`), run `smoke_musvit_b4`: 5 of 5 lines decoded, each 1,511 tokens at the length limit (expected after 60 steps; the content is `measure staff:1 ...` repeated). Script: scratchpad `decode5.py`, `CUDA_VISIBLE_DEVICES=3`.

## Cost estimate for one H100

Measured ratio at batch 16 on the shared card: MuSViT 395 ms against ConvNeXt 271 ms per step = 1.46x. The ConvNeXt recipe measured 8.42 H100-hours for 256,000 steps (run beat2.agerender.s0, 118 ms/step). Scaling by the ratio: about 0.17 s/step, so 40,000 steps = about 1.9 H100-hours and 256,000 steps = about 12 H100-hours. Second route, assuming an H100 runs bf16 training about 2x faster than this L40S-class card: 0.2 s/step, 2.2 and 14 H100-hours. Frozen encoder: about 0.6x of the full MuSViT run. Call it 2 to 2.5 H100-hours per 40k run and 12 to 15 per 256k run; the first Linz run gives the true number in its manifest `gpu_hours`.

## Linz

- Linz venv (`$MUSICA_VENV` = /data/fs201045/rl41113/venvs/vllm-0.25.1): transformers 5.14.1, torch 2.11.0+cu130. `ViTMAEModel.forward` there accepts `noise` and `interpolate_pos_encoding`, sdpa attention is available, and a 2-layer random model gives the right shape with `ids_restore` = identity (CPU check, read-only). Nothing installed. The weights were saved with transformers 4.56.2; loading in 5.14 should work (same `vit.` prefix), but this was not tried on Linz because the weights are not there.
- Code to sync (`ops/sync_linz.sh <commit>` takes train/, eval/, ir/, jobs/musica/): `train/encoder_musvit.py` (new), `train/train_smt.py`, `train/predict_smt.py`, `ops/decode_cpu.py` (not in the sync set; copy by hand if a CPU decode is wanted there), `jobs/musica/queue_musvit40k_s0.txt`, `_s1.txt`, `queue_musvit40k_frozen_s0.txt`, `_s1.txt`.
- Weights to copy (467,638,680 bytes model.safetensors + config.json + README.md): to `/scratch/fs201276/rl41113/omr-runs/musvit/` (the fileset /data/fs201045 is full), then `ln -s /scratch/fs201276/rl41113/omr-runs/musvit /data/fs201045/rl41113/historical-omr/data/external/musvit` (the folder `data/external/` does not exist there yet). The code reads `data/external/musvit` relative to the repo root.
- Queue files use the round-B recipe (olimpic-synthetic-lmx:1,rendered-128k-lmx:1, 16,000 lines, --age olimpic) at 40,000 steps; `jobs/musica/queue_tup40k_ctrl_s0.txt` named in the brief does not exist in this tree, so `queue_beat2_agerender.txt` was the format model. Runs are named musvit40k.ft.s0/s1 and musvit40k.frozen.s0/s1, `--issue 136`; the branch exp/136-eyes-mind sits on exp/131-lmxplus so one Linz code tree carries both experiments.

## Caveats

- Licence: MuSViT is CC BY-NC-SA 4.0 (LIMITATIONS L-2026-11-10-g); parked until the end of the hackathon by Ruggero's word of 2026-11-30. Any model started from it is non-commercial and share-alike.
- Exposure: the 9.7M pretraining pages very likely include, as unlabelled images, the IMSLP scans behind our tuning and test lines. A LIMITATIONS entry is needed before any score from this encoder is read (DECISIONS D-2026-11-10-h: use it, write the overlap in LIMITATIONS and the paper, two final models if it wins).
- The position table is interpolated from a 64x64 page grid to a 16-row line grid; the pretraining never saw a line at this scale (a system in a 1024x1024 page is about 8 patch rows high). Fine-tuning is expected to absorb this; a frozen encoder may not.
- Batch-16 speeds were measured under FLOP counting on a shared card; the H100 numbers above are estimates, not measurements.
- `last.pt` grows to about 1.1 GB (94M parameters with AdamW state) against 130 MB for ConvNeXt.
- The two-channel question (repeat to RGB against summed kernels) is settled by the equivalence check; summed kernels were chosen so the input is not copied three times.
