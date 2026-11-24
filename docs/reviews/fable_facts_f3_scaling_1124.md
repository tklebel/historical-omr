# Facts on training scalability (F3), 2026-11-24

Labels: READ = read in code or a file at the path:line given. MEASURED = a number a run or script produced, from a file at the path given (I ran only a CPU script over the manifests). COMPUTED = my arithmetic on MEASURED numbers. INFERRED = my reading, not shown by a run. "Not found" = absent. No GPU used, nothing submitted, no network.

Scope: `train/train_smt.py` (SMT, 10.9M parameters) is the model behind almost all runs. `train/train_vlm.py` (Qwen2.5-VL-7B, LoRA) has one local manifest. `train/train_smt_init.py` is a copy of the SMT loop with init options and a Transcoda branch.

## 1. Parallelism

- READ: no multi-GPU code in either trainer. grep for torch.distributed, DistributedDataParallel, FSDP, accelerate, DataParallel, local_rank, world_size, torchrun, deepspeed in `train/train_smt.py`, `train/train_vlm.py`, `train/train_smt_init.py`, `train/degrade.py`, `train/fast_decode.py`, `train/predict_smt.py` finds none. The only `device_map` hits: none. One process, one card: `train_smt.py:218` `model_for(w2i).cuda()`, `train_vlm.py:178` `.to(device)` with `--device cuda` (`train_vlm.py:397`).
- READ: effective batch is 16 lines per optimizer step, on one GPU, so it is the global batch and the per-GPU batch at once. `train_smt.py:196` `--batch` default 16 (every manifest in `train/runs` has batch 16, MEASURED). VLM: `--batch` 16 lines per optimizer step, `--micro-batch` 4 per forward/backward on the same card (`train_vlm.py:386-387`; gradient accumulation by `(loss * w).backward()` at `train_vlm.py:277`).
- READ: "same recipe in every arm", fixed steps at fixed batch (`train_smt.py:3-4`). Changing batch changes the experiment, not only the speed.
- Code points to change for 8 or 64 GPUs (all READ, what must be touched):
  1. Process group init, device from local rank: absent. `.cuda()` at `train_smt.py:218`, `.cuda(non_blocking=True)` at `:246`, `map_location="cuda"` at `:231`.
  2. Model wrapper (DDP or FSDP) around `model` at `train_smt.py:218-219` and `train_vlm.py:217-219`. The VLM optimizer is a hand-written AdamW class over `p.grad` (`train_vlm.py:121-161`), with an fp32 master copy for bf16 weights and a loop over parameters; it has no sharding, so FSDP/ZeRO would need a rewrite of it.
  3. Data order: `StepBatches.__getitem__` (`train_smt.py:168-173`) returns the whole global batch for step k from `order[pos*bs:(pos+1)*bs]`, seeded by (seed, epoch) for the order and (seed, step) for augmentation (`:170-172`). For data parallel each rank must take a slice of those 16 lines (rank r takes `order[pos*bs + r*bs/W : ...]`), and the augmentation seed must include the line or the rank, or the slices share draws. With 16 lines and 8 ranks it is 2 lines per GPU; with 64 ranks the batch must grow (not divisible) and the recipe changes.
  4. Loader: `DataLoader(..., sampler=range(step, a.steps), batch_size=None)` at `train_smt.py:242-244` is a single stream of step ids. Each rank would need its own loader over the same ids, or a shared one. `WORKERS = 12` is hard-coded (`train_smt.py:46`; `train_smt_init.py:51` reads env `OMR_WORKERS`), so 8 ranks on one host would start 96 worker processes.
  5. Checkpoint: one `last.pt` written by one process through temp + `os.replace` (`train_smt.py:184-187`, `:270`). Under DDP only rank 0 should write; FSDP needs sharded state-dict code. Not found: any rank check.
  6. Logging: `tracking.start(...)` (`train/tracking.py:21-32`) opens one W&B run with fixed id = output folder name; every rank would open it. Also `man`, `metrics.jsonl` (append mode, `train_smt.py:238`), `manifest.json` are written by the same process; `gpu_hours` = wall time (`train_smt.py:265`, docstring `:11-12` says "wall time x GPUs" but the code adds wall time only, one GPU assumed).
  7. FLOP sampling with `FlopCounterMode` (`train_smt.py:247-257`) counts one process's work; under data parallel it would count a shard.
  8. `torch.nn.utils.clip_grad_norm_` (`:253`) is local; correct only after gradient all-reduce (automatic with DDP, not with a hand-rolled one).
  9. Resume (see section 2): the optimizer state and step are saved, but nothing about world size.
- INFERRED, from the numbers below: data parallel is the wrong first lever for the SMT. The model is 10.9M parameters, 16 lines per step, 4.5e12 FLOP per step (COMPUTED in section 5). The scalable axis that the code already supports is one run per GPU: the queue files `jobs/musica/queue_*.txt` and `jobs/musica/queue.slurm:21-27` run one `train_smt.py` per card, seeds and arms as separate jobs. The VLM is the case where one card is not enough to hold full fine-tuning (section 5) and FSDP/ZeRO would matter.

## 2. Resume

SMT (`train/train_smt.py`):
- READ `:184-187` `save()`: writes `.<name>.tmp` then `os.replace`, so a crash leaves the old file whole (atomic on the same filesystem).
- READ `:264-272`: every `--ckpt-every` steps (default 2000, `:198`) and at the last step: `last.pt` = {"model", "opt", "w2i", "step"}; `manifest.json` is saved at the same time. Metrics every 100 steps (`:260-263`). A kill between checkpoints loses up to 2000 steps (about 3-4 minutes at 10 steps/s, COMPUTED). Not found: SIGTERM handler in `train_smt.py` (the VLM trainer has one, see below).
- READ `:230-237`: resume loads model and optimizer state from `last.pt`, reads `man["step"]` from the manifest and restarts the loader at `range(step, a.steps)` (`:243`). Because item k depends only on (seed, k) (`:168-173`), the images and augmentation of step k are the same as in an uninterrupted run. It refuses on a changed `switch_step` (`:235-236`). Not restored: RNG state of the main process. `torch.manual_seed(a.seed)` runs at `:217`, so after a resume the dropout masks (the model has dropout 0.1 in `data/raw/git/smt/smt_model/modeling_smt.py:78`, `:133`) restart from the seed and differ from an uninterrupted run (INFERRED from code; not tested). The manifest and `last.pt` are two files saved one after the other (`:270-271`), not one atomic pair (READ).
- MEASURED/known by code: no learning-rate schedule in the SMT trainer (`opt = AdamW(lr=a.lr)` at `:219`, no scheduler found), so resume has no schedule state to lose.

VLM (`train/train_vlm.py`):
- READ `:250-262` `commit()`: `opt.<step>.pt` (the hand-written AdamW state: step t and per-parameter m, v, optional fp32 master w) and `last.pt` = {"model": trainable state, "step", "mode", "base"}; in LoRA mode only the adapters (`:191-193`), in full mode all weights. Older `opt.*.pt` are deleted after the new one is written (`:259-261`). Every `--ckpt-every` steps, default 500 (`:394`), at the end, and on SIGTERM (`:244`, `:308`, `:312-315`, exit 143).
- READ `:232-240`: resume refuses if `opt.<step>.pt` is missing; loads model (`strict` only in full mode) and optimizer; data replays by step like the SMT (`train_vlm.py:96-110`, `:247-248`). Learning rate is a pure function of the step (`:164-168`, `:269`), so the schedule resumes exactly. RNG of the main process: not restored (LoRA dropout 0.05 at `:182`) (INFERRED, same as SMT).
- Order of saves in `commit()`: `opt` first, then `last.pt`, then manifest, each atomic alone, not together (READ).

## 3. Data loading and throughput

READ:
- Loader: `train_smt.py:242-244` `num_workers=WORKERS` (12, `:46`), `prefetch_factor=4`, `pin_memory=True`, `persistent_workers=False`. VLM: `num_workers=a.workers` (default 8, `train_vlm.py:396`), `prefetch_factor=2` (`:247-248`).
- Per item (one step = 16 lines): `cv2.imread` of each PNG as grayscale, optional white padding, optional degradation, `cv2.resize` to height 256 (`INTER_AREA`), then `augment()` from the vendored SMT code (torchvision-based, runs on the CPU in the worker), then padding to the widest image in the batch (`train_smt.py:132-154`). Nothing is cached: grep "cache" finds only the VLM `use_cache` switches. Each line is decoded from the PNG at every presentation; 40,000 steps x 16 = 640,000 decodes (manifest `images` 640000), so 80 presentations per line for an 8,000-line run (COMPUTED).
- Images are read from NFS in the repo paths: `data/datasets/olimpic-synthetic-norm/train.jsonl` rows carry `/data/nfs/ruggsea/historical-omr/data/datasets/...png` (READ, first row). The NFS here is `10.18.74.10:/data/nfs` (nfs4, `df -T`). MEASURED only indirectly (below). For MUSICA, `jobs/musica_pack.py:64,70` copies exactly the images `select()` will pick into a tar with the path prefix rewritten, so the job reads node-local or scratch files, not NFS (READ).
- Degradation (`train/degrade.py`): numpy/PIL on the CPU per image: Gaussian blur twice (`:91`, `:99`), rotation with bicubic resample (`:96`), JPEG encode/decode (`:100-102`), two smooth-noise fields resized bicubic (`:30-32`, `:82`, `:93`), optional text drawing (`:58-64`). Cost per image: no timing found in the repo for it. It is on only when `--age` is not `none` (`train_smt.py:137`, `:202`).
- `select()` (`train_smt.py:111-124`) reads and sorts the whole `train.jsonl` of every source at each start (pdmx-piano-norm has 80,002 rows, olimpic-synthetic-norm 14,390, MEASURED by `wc -l`); a startup cost on the CPU, once per run.

MEASURED (`train/runs/*/manifest.json`, 82 files, all status done; per-run rate = steps / (gpu_hours x 3600), gpu_hours is wall time of the loop including loader start-up and checkpoint writes, `train_smt.py:265`). SMT, batch 16, 40,000-step runs unless noted:

| Hardware (host) | steps/s | images/s | n runs | Note |
|---|---|---|---|---|
| H100 (MUSICA, n30xx) | 9.3 to 11.0 | 148 to 176 | 35 runs (20 of 40,000 steps, the rest shorter) | stage1b, stage1n, format2 runs; 2,000-step runs show 6.4 to 6.9 steps/s (start-up counted) |
| RTX PRO 6000 Blackwell (hel) | 14.1 to 16.6 in the quiet runs (about 30 runs) | 225 to 266 | 43 SMT runs | slower in some runs: 3.8 (two runs, 2.9 h), 7.6, 8.0, 9.2 for the same 40,000 steps (stage1-data-recipe.olimpic-syn.n8000.s1 and .s2; hwcheck.olimpic8k.lmx.s0; stage1n-data-recipe-seeds.mix.n8000.s2) |
| L40S (artemis) | 3.74 each with two runs at once (bench-seedshare.pair0/1, 1,000 steps) | 60 | 3 | `docs/SPEED_20261116.md:10`: one run alone 8.3 steps/s (108.4 s for steps 100-1000), two at once 7.6 in total = 0.92x. Shared host, load average about 100 of 384 cores (`:3`) |
| H200 | no measurement in the local manifests | | 0 | `jobs/gsc1/vlm_train.sbatch:9` requests an H200; no manifest from it is in `train/runs` |

- MEASURED, the same code and recipe run faster on the Blackwell card (14 to 16.6 steps/s) than on the H100 (9.3 to 11.0), and the same hel card gave 3.8 to 14 steps/s in different runs. COMPUTED: 4.5e12 FLOP per step is a fraction of a percent of what any of these cards can do in 0.07 to 0.1 s. INFERRED, not shown by a profile: the step is bound by the CPU side (12 workers decoding, augmenting, degrading) or the host, not by the GPU. `docs/SPEED_20261116.md:15-16` says the same and says that no profile of a training step was taken ("the 5%-of-peak figure and the loader guess are still the review's estimate"). I found no py-spy or GPU-utilisation log.
- `docs/reviews/dhinfra_smoke_1124.md:33`: "0.09 s/step on the H100" (a plan estimate); it matches the H100 manifests (1/9.3 to 1/11 = 0.09 to 0.11 s, COMPUTED).
- 7B VLM, LoRA r=64 with the vision blocks, micro-batch 4, gradient checkpointing, batch 16, one RTX PRO 6000 Blackwell 96 GB (hel): `train/runs/memtime3.hel.lora.mb4`, 200 steps, 0.768 GPU-h = 13.8 s per step on average, median 14.0 s per step in `metrics.jsonl` (`sec_per_step`), 13,720 tokens per step (train_tokens/step), peak memory 33.9 GiB. That is 16 lines per 14 s = 1.14 lines/s, against 225 lines/s for the SMT on the same card (COMPUTED). One run only (n=1); other memtime runs have no manifest here (the full fine-tune without master copy ran out of memory, `DECISIONS.md:283`). H100 and L40S VLM training: no measurement in the local manifests. VLM decode: batch 4 (`train_vlm.py:321`).
- SMT decode, L40S, 480 tuning lines, batch 48: KV-cache greedy 22.2 s in bf16 (77,884 lines/GPU-h) and 17.1 s in fp32 (101,168 lines/GPU-h) against the old loop 55.3 s and 141.5 s (`docs/bench/decode_speed.json`, `decode_speed_fp32.json`, MEASURED, one checkpoint, one run each). On 1,396 lines: 119.4 s fp32, 146.9 s bf16 (`docs/SPEED_20261116.md:7`). Scoring: 245 s per run, 8 processes, on CPU (`:9`; `predict_smt.py:27` `WORKERS = 8`).

## 4. Precision and kernels

- READ SMT training: bf16 autocast (`train_smt.py:249`); weights and optimizer in fp32 (plain `torch.optim.AdamW`, no `fused=True`, `:219`; grep "fused" finds nothing in `train/`). `use_flash_attn=True` in the config (`:180`); the vendored model picks flash when available (`modeling_smt.py:184-186`), and `fast_decode.py` uses `F.scaled_dot_product_attention` (`:19`). No `torch.compile`: grep finds none in `train/` or the vendored model. No gradient checkpointing in the SMT. Gradient clipping at 1.0 (`:253`). `loss.item()` is called every 100 steps only (`:260-261`), but `int((y != pad).sum())` at `:255` is a host sync each step (READ; the speed note lists "host sync and fused AdamW" as not done, `docs/SPEED_20261116.md:16`).
- READ SMT decode: bf16 autocast only if env `DECODE_BF16` is set (`predict_smt.py:101`); default fp32. Scored decodes use fp32 since D-2026-11-18-b (`docs/SPEED_20261116.md:13`).
- READ VLM: weights loaded in bf16 (`train_vlm.py:178`), attention `sdpa` by default, env `OMR_ATTN` (`:178`); the 7B cells run with `OMR_ATTN=eager` because sdpa gave NaN gradients (`jobs/musica/vlm_cell.slurm:2,9`; `DECISIONS.md:385-387`). Eager attention is the slow path (INFERRED; no timing of sdpa against eager found). bf16 autocast (`:274`); LoRA adapters in fp32; gradient checkpointing on by default (`:185`, `:393` `--grad-ckpt` default True); hand-written AdamW with per-parameter Python loop, fp32 master copy or stochastic rounding (`:114-161`), no fused kernel; a per-parameter `isfinite` check on every micro-batch (`:279`), which is a loop over all parameters with a host sync (READ).

## 5. Model size and where the compute goes

- MEASURED SMT: 10,931,483 parameters (kern target; 10,913,528 lmx; 11,024,336 both) (`manifest.json` `params`; config d_model 256, 8 decoder layers, 4 heads, `train_smt.py:176-181`). Peak GPU memory of the SMT is not recorded (not found in the SMT manifest keys).
- MEASURED FLOPs per run, SMT, 40,000 steps: `train/runs/stage1n-data-recipe.olimpic-syn.n8000/manifest.json`: 1.81e17 FLOP (FlopCounterMode on the first 20 steps, forward+backward, scaled by target tokens, method string in the manifest; `train_smt.py:267-269`), 213.1 million target tokens, 640,000 images, 1.07 GPU-h on an H100. COMPUTED: 4.5e12 FLOP per step, 5,328 target tokens per step. At 10 steps/s that is 4.5e13 FLOP/s, which is about 4.6% of an H100's dense bf16 peak if one takes about 990 TFLOP/s (the peak figure is from my memory of the spec sheet, INFERRED, not in the repo). This is the "about 5%" figure; the repo has it only as the review's estimate (`docs/SPEED_20261116.md:16`), my arithmetic from the manifest agrees. Sum over all local SMT manifests: 1.1e19 FLOP (COMPUTED, below).
- MEASURED 7B: `memtime3.hel.lora.mb4/manifest.json`: parameters 8,498,252,800 (Qwen2.5-VL-7B with the vision tower), trainable 206,086,144 (LoRA r=64 on language and vision linears, `train_vlm.py:53`), peak 33.9 GiB, `flops_formula` 6 x N x train_tokens = 1.40e17 for 200 steps (flops sampling was off: `flops` 0.0 because `--flop-steps 0`), COMPUTED 7.0e14 per step and, with 14 s per step, 5e13 FLOP/s: again about 5% of a modern card's peak by the same arithmetic, and the formula leaves out the recompute of gradient checkpointing and the frozen-weight savings (INFERRED, not a measurement of utilisation). Full fine-tune with an fp32 master copy needs about 112 GB (`train_vlm.py:381` help text), more than the 96 GB card; with bf16 stochastic rounding about 56 GB (same help text).
- Not found: GPU utilisation log (nvidia-smi samples or W&B system metrics) for any run in the repo.

## 6. Compute accounting (script over `train/runs/*/manifest.json`, 82 runs, all done)

Script: `/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/acct.py` (CPU, reads manifests only). Grouped by hardware and host. These are local manifests only; runs whose outputs stayed on MUSICA /scratch (`jobs/musica/queue.slurm:23`) have a manifest here only if it was copied back, so the table is a lower bound on what was used (INFERRED).

| Model | Hardware | Host | Runs | GPU-h | Steps | Images | FLOP (manifest) |
|---|---|---|---|---|---|---|---|
| SMT | H100 | n3020-025 | 1 | 1.20 | 40,000 | 640,000 | 1.6e17 |
| SMT | H100 | n3020-033 | 6 | 3.89 | 140,000 | 2,240,000 | 6.4e17 |
| SMT | H100 | n3021-001 | 3 | 1.96 | 70,000 | 1,120,000 | 3.0e17 |
| SMT | H100 | n3021-007 | 16 | 8.06 | 298,000 | 4,768,000 | 1.2e18 |
| SMT | H100 | n3021-008 | 9 | 9.41 | 360,000 | 5,760,000 | 1.3e18 |
| SMT | H100 total | | 35 | 24.52 | 908,000 | 14,528,000 | 3.7e18 |
| SMT | L40S | artemis | 3 | 0.18 | 3,000 | 48,000 | 1.3e16 |
| SMT | RTX PRO 6000 Blackwell | hel | 43 | 38.09 | 1,650,000 | 26,400,000 | 7.1e18 |
| VLM 7B LoRA | RTX PRO 6000 Blackwell | hel | 1 | 0.77 | 200 | 3,200 | 1.4e17 (formula) |
| All | | | 82 | 63.56 | | | |

(H100 total row is the sum of the five H100 rows; the all-runs row sums every hardware row.) Two of the 43 hel SMT runs are named INVALID-maincode (same manifest, 0.78 GPU-h each) and are counted. No H200 manifest in `train/runs`.

## 7. What breaks or is untested at 8 to 64 GPUs (READ unless marked)

1. Nothing was ever run on more than one card per process. No distributed code exists (section 1). Untested: all of it.
2. Global batch is 16 lines (`train_smt.py:196`) and the data order slices exactly 16 lines per step (`:173`): at 8 GPUs 2 lines each, at 64 GPUs not divisible. Scaling the batch changes the recipe the preregistrations fix ("same recipe in every arm", `:3`) and the lr (1e-4 fixed, `:197`; no schedule).
3. Data order and augmentation are seeded by the global step (`:170-172`): good for replay, but any per-rank slicing must keep the per-line draws independent of the world size, or runs at different GPU counts are not the same experiment. Not implemented.
4. A single `last.pt` and `manifest.json` per run, written by one process (`:184-187`, `:270-271`). No rank guard, no sharded checkpoint, no world-size field in the manifest. `gpu_hours` counts wall time of one process (`:265`) although the docstring says wall time x GPUs (`:11-12`).
5. Image decode, resize, augment and degrade are done per line per step on CPU workers with no cache (section 3). 12 workers per process are hard-coded in `train_smt.py:46`. Eight GPUs on one host would need 96 workers or more per host; the CPU is already the suspected limit at 1 GPU (INFERRED, section 3; throughput varies 3.8 to 16.6 steps/s on one card with the host load).
6. Image paths are absolute NFS paths in `train.jsonl` (READ); at many nodes every worker would read PNGs from NFS. The MUSICA path avoids this by packing the images (`jobs/musica_pack.py:64,70`); the packing is per queue, not per run.
7. `select()` reads and sorts all rows of each source in every process at start (`train_smt.py:111-124`): 80,002 rows for pdmx-piano-norm, repeated by every rank or every run.
8. W&B: one run with a fixed id per output folder (`tracking.py:32`) and the entity is hard-set to ruggero (`:5`); every rank would attach to the same run. `jobs/musica/queue.slurm:10` runs with `WANDB_MODE=disabled`.
9. Decode: `BATCH = 48` (`predict_smt.py:26`) per card, one process, one GPU (`:88-92` `.cuda()`); scoring is 8 CPU processes on one host (`:27`, 245 s per 1,396 lines, `docs/SPEED_20261116.md:9`). `eval/harness.py` hashes `DECODE_BATCH` for the VLM (`train_vlm.py:321`), so changing decode batch changes the harness hash (frozen harness, not touched). More GPUs would only help decode by splitting the eval lines over independent processes; no code does that (not found).
10. VLM: the training step has a per-parameter Python loop for AdamW and a per-parameter `isfinite` check each micro-batch (`train_vlm.py:131-151`, `:279`); with many more trainable parameters in a full fine-tune this loop and the unsharded optimizer state (112 GB with fp32 master) would be the first things to break under FSDP. Eager attention (`vlm_cell.slurm:9`) is forced by the NaN finding for 7B.
11. The fleet scripts cap one job per card with an idle-queue QoS and 4 h or 8 h limits (`jobs/musica/queue.slurm:6`, `vlm_cell.slurm:4`); preemption relies on resume from `last.pt` (`queue.slurm:2-3`) and a 15-minute stall killer (`:11-20`). A multi-node job would need the same on every rank. Not tested.

## What I could not establish

- GPU utilisation or a profile of the training step (no log found; the "5%" is my arithmetic from FLOPs and an assumed peak, and the review's estimate).
- Step time on H200 and on any card for the 7B except one hel run; no L40S or H100 VLM manifest in `train/runs`.
- Whether runs kept on MUSICA /scratch or GSC1 are all copied back into `train/runs` (so the table in section 6 is a lower bound).
- The CPU cost of `degrade.py` per image (no timing in the repo); and why one hel card gave 3.8 versus 14 steps/s in different runs (other load on `hel`; not recorded in the manifests).
- Number of CPU cores per task on MUSICA (`queue.slurm` has no `--cpus-per-task`; the default is not in the repo).
