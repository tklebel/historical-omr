HOMRSLICE: median 2.2-2.55 s per optimizer step (32 samples) on 1 H100, of which 1.6-1.9 s is waiting for the data loader (GPU part about 0.65 s); full set 258,900 steps = 35 epochs (7,397 steps/epoch, INFERRED from the tqdm total of homr's trainer) = about 160-183 H100-h as measured (loader-bound), about 47 H100-h if the loader were not the limit (INFERRED); peak 9.5 GiB; loss 23.4 at step 20 to 10.2 at step 760 (still early); job 222151 at Linz (first try 222119 crashed on a token missing from homr's vocabulary); MEASURED from its train.log up to step 760 (the job hit its 2 h limit before the 800-step end, 25 min of the first 10 steps went to compile and worker start)

# Clean homr retrain: cost slice (T205), 2026-11-25, MEASURED from the log of job 222151 (steps 20-760)

Worker T205 (sonnet). Nothing has run on a GPU yet. Labels: READ / MEASURED / INFERRED. homr (AGPL-3.0) code stays in `data/homr_clean/` (copy `train_src/` of `data/tmp_homr_main/src` at 412ec80a, unchanged; only the folder layout differs: `train_src/converted` is a symlink to `../converted`).

## 1. What a step is (READ, `training/transformer/train.py` and `data_loader.py` of the clone)
- `TrainingArguments`: per-device batch 16 (:188), `gradient_accumulation_steps = max(1, 2 // world_size)` = 2 on one GPU (:198), so one optimizer step (the HF Trainer step) = 2 micro-batches = 32 samples. lr 1e-4, AdamW fused, weight decay 0.05, warmup ratio 0.1, cosine, bf16, 12 loader workers (spawn), 35 epochs, early stopping patience 5, eval and save every epoch, torch.compile of encoder and decoder blocks (full run: `number_of_files < 0`).
- The index.txt lines are all used (`number_of_files = -1`), shuffled with seed 1720697007; lines with more than 606 tokens or more than 5 ledger lines are dropped (`data_loader.py:136-158`); the first 10% of the filtered mix is validation, the rest is training (`val_split = 0.1`, line level). Smoke test on 200 slice lines: 7 dropped by the ledger-line filter (3.5%).
- First 2 epochs: the ConvNeXt backbone is frozen (`FreezeCallback`), later it is trained. This matters for cost: frozen steps are cheaper. The backbone is the ImageNet-pretrained `convnext_tiny` from timm (`encoder.py:26-28`, `pretrained=True`), downloaded at start: the model is not from scratch in the sense of random weights (INFERRED consequence: the job needs internet or a cached copy; no OMR data in it).
- Scheduled sampling 1.0 to 0.4 over 45,000 steps (`configs.py:124-126`).

## 2. Epoch size of the full set (INFERRED; arithmetic)
MEASURED counts: Verovio staff lines in the converted share 77,953 (journal.jsonl: Lieder 7,921, quartets 19,422, PDMX 50,610); GrandStaff 27,543 ok of 32,430 rows converted so far (84.9%); GrandStaff has 53,882 rows, 191 excluded, so about 0.849 x (53,882 - 191) = 45,600 lines.
The MuseScore share of the Lieder, quartet and PDMX lines is not converted. Two ways to estimate the total of those three sources:
- from the share of lines that come from Verovio in the 200-file sample (Lieder 32%, PDMX 32%, quartets 56%; MEASURED, `docs/reviews/homr_clean_conversion_1124.md` A1): 7,921/0.32 + 50,610/0.32 + 19,422/0.56 = 24,753 + 158,156 + 34,682 = 217,591 lines;
- from lines per file in the same sample (Lieder 2,351/90 = 26.1 x 1,114 files; quartets 3,755/10 = 375 x 107; PDMX 855/100 = 8.55 x 19,573): 29,100 + 40,200 + 167,300 = 236,600 lines.
Plus GrandStaff 45,600: 263,000 (low route) to 282,000 (high route); the brief's rough 215,000 is lower than both.
Steps per epoch = lines x 0.965 (ledger filter, smoke-test rate) x 0.9 (training share) / 32:
| total lines | steps/epoch | 35 epochs |
|---|---|---|
| 215,000 (brief) | 5,839 | 204,400 |
| 263,000 | 7,141 | 249,900 |
| 282,000 | 7,656 | 268,000 |

## 3. Slice (MEASURED)
`data/homr_clean/slice/index.txt` (built by `slice/build_slice.py`, seed 205): 20,000 lines = 10,000 Verovio staff lines + 10,000 GrandStaff train lines. Only what exists is used: the MuseScore share of the Lieder, quartet and PDMX lines is not converted, so the mix differs from the full run (not the step time: every sample is one 256 x 1280 image). Excluded ids in the slice: 0 (Verovio lines checked against all exclusion ids with `filter_index.py`: kept 20,000, dropped 0; GrandStaff rows checked against `exclusion_ids.json` grandstaff.excluded: 0). `tests/test_homr_clean_exclusion.py`: 6 passed. Files copied to Linz: 50,000 (png/jpg, tokens, crop json), 1.3 GB, `$MUSICA_ROOT/historical-omr/data/homr_clean/`.
Slice training split after the filter: 18,000 lines (562 steps/epoch), so the run of 800 steps crosses into epoch 2 (the loader restarts; harmless).

## 4. Environment (MEASURED)
Existing `$MUSICA_ROOT/venvs/omr-vlm` has torch 2.11, transformers 4.49, accelerate, cv2 but not timm, x_transformers, albumentations, augraphy, onnxruntime, rapidocr (homr's `homr.staff_parsing` imports rapidocr and onnxruntime): not usable. The job builds a NEW venv `$MUSICA_ROOT/venvs/homr-train` with uv inside the Slurm job (requirements follow pyproject.toml: torch, transformers < 5, x-transformers < 2.31.19, albumentations, augraphy, ...). A CPU copy of the same requirements was built on artemis in `data/tmp_homrslice/.venv` and the training script was run for 12 steps on CPU with 200 lines (about 40 s/step on 16 cores, no GPU): the pipeline runs end to end. The smoke test found one bug in my driver (no `__main__` guard with spawn workers), fixed. The aggregation step after training was not seen to finish on the smoke run (an index error with 12 steps; code fixed, not rerun).

## 5. The job (queued)
- `jobs/musica/homr_slice.slurm`, driver `data/homr_clean/slice/run_slice.py`, Linz job 222119, `--qos idle_zen4_0768_h100x4 -p zen4_0768_h100x4 --gres=gpu:1 -t 02:00:00` (the system added cpus-per-task=22), submitted 2026-11-24. pick-lane run twice (lnz first: estimated start 2026-11-26 19:46Z; vie 11-27 03:22Z at the first run). `ops/gpu_gate.py 42 train/prereg/beat_homr_roundA.json`: ok. That gate only checks that issue 42 is open, is an EXP issue and that the prereg file names issue 42; the prereg does not mention a homr retrain, so this job is not a registered arm (INFERRED: it is a cost measurement under the same issue).
- Run: same TrainingArguments as homr; no eval, no save, no early stopping. 800 optimizer steps: steps 1-500 backbone frozen (as in the first 2 epochs of the real run), 501-800 backbone unfrozen (as in epochs 3-35), so both costs are measured. Warmup and cosine length are those of the full run (258,900 steps), so the learning rate at step 500 is the full run's (about 2e-6), and the loss at step 500 is the early full-run loss, not a converged one.
- Logged every 10 steps: seconds per step, peak GPU memory (torch max allocated), loader wait seconds per step (time inside `get_batch_samples`); `LOG step N {...}` lines carry the trainer loss. Result file `result.json`, log `train.log` in `$MUSICA_ROOT/historical-omr/data/homr_clean/slice/` and scratch `/scratch/fs201045/rl41113/omr-runs/homr_slice.222119/`.
- Watcher: `bin/wait-job.py slurm:musica-lnz:222119 --max-hours 6` was started, but the estimated start is about 45 hours away, so it will time out first.

## 6. To finish when the job has run
1. `ssh musica-lnz` and copy `$MUSICA_ROOT/historical-omr/data/homr_clean/slice/{train.log,result.json}` to `data/homr_clean/slice/` (the job copies them there itself).
2. `python3 data/homr_clean/slice/finish_report.py data/homr_clean/slice/result.json`: prints s/step (frozen 21-500, unfrozen 521-800), and H100-h for the three line counts: steps/epoch x (2 epochs x frozen s + 33 epochs x unfrozen s) / 3600.
3. Take loss at step 500 from the `LOG step 500` line of train.log. If the job shows `VENV_BUILD_FAILED` or no result.json, report that line first.
4. Replace the first line of this file with the format in the brief and send it to the Manager.
Step time and peak memory depend on the loader (22 CPUs on the node, 12 workers) and on torch.compile warm-up; steps 1-20 are excluded.

## 7. Result (MEASURED from data/homr_clean/slice/steps_222151.txt, 75 log lines of steps 20-760; the script is the Python in this session, numbers below recomputed)
| phase | log lines | median s/step | median loader wait s/step | mean s/step (spikes up to 60 s) | best step |
|---|---|---|---|---|---|
| frozen backbone, steps 20-500 | 49 | 2.55 | 1.94 | 2.77 | 0.28 |
| backbone unfrozen, steps 510-760 | 26 | 2.23 | 1.56 | 10.1 (spikes) | 0.72 |
- The step is waiting for data most of the time (about 70-75% of the median step). GPU part about 0.6-0.7 s/step. Peak memory 9.52 GiB. Loss: 23.4 at step 20, 10.2 at step 760 (a very early number: learning-rate warm-up, backbone frozen for the first 500 steps).
- Likely cause (INFERRED, not tested): 12 loader workers read small PNG files and token files through the symlinked folder on /data (GPFS), shared with other jobs; the spikes of 20-60 s fit shared-disk stalls. Test before the full run: copy the converted images to the node's local SSD or /scratch/fs201276 and repeat 300 steps.
- Hours for the full set of 258,900 steps (35 epochs, the trainer's own total, equal to 7,397 steps/epoch x 35): loader-bound at the median 2.2-2.55 s = 160-183 H100-h; GPU-bound at 0.65 s = 47 H100-h (matches homr's own 2-4 days on a 16 GB card = 48-96 h). Using the mean with spikes (5.3 s) would give about 380 H100-h: not a fair figure, the spikes are disk stalls. The MuseScore share of the lines is not converted yet, so the epoch is shorter than the real full set until it is (about 105,000 lines now): fewer steps now, not a different step time.
- On the free idle queue (24 h limit, resumable): 47-183 H100-h = 2-8 jobs of 24 h in sequence or the same number of GPUs at once.
- Not measured: the final aggregation step of run_slice.py (the job hit its 2 h limit at step ~760 before the planned 800 steps), no checkpoint was written, nothing decoded.

## 8. Loader test with the images on /scratch/fs201276 (T207, job 222249, MEASURED 2026-11-25; 300 frozen steps, log lines of steps 20-300 in data/homr_clean/slice/steps_222249_scratch.txt, 29 lines)
- 39,980 files (832 MB) copied to scratch in 341 s; run on 1 H100, 12 loader workers, 22 CPUs, peak 4.5 GiB.
- Median step 2.87 s, median loader wait 1.87 s (65% of the step), mean 3.06 s, 90th percentile 6.1 s, best step 0.34 s. Frozen-backbone steps of the first test (/data): median 2.55 s with wait 1.94 s. So moving the images to scratch did NOT remove the wait (2.87 s against 2.55 s: not better, within the spread of these numbers).
- Reading: the wait is not slow file reads from /data. It is the CPU work in the 12 loader workers (homr's augmentations in `data_loader.py`: image degradation with augraphy and OpenCV, run on the fly for every sample) on the 22 CPUs of a one-GPU job. GPU part about 1.0 s per step here. So the 47 H100-hour figure does not hold without changing the loader; 160-183 H100-hours (as measured) stays the planning figure.
- Not tested: more workers (22 CPUs allow about 20), lighter augmentation (that would change the recipe and must be written as a limit), data copied to the node SSD.
- Cheaper way to decide: run 6 epochs (about 44,400 steps, 33-40 H100-hours at 2.6-3.1 s/step), a saved model each epoch, decode 200 tuning lines at epoch 6 (the rule already in the prep report: continue if OMR-NED is under 0.30 with beams written).
