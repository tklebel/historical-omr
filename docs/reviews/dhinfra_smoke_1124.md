# DHinfra smoke test (L40S, at most 2 h) and Standard project text, written 2026-11-24 for the Manager
Nothing here was submitted or run by this session. Console figures are the Manager's relay. Paths: /mnt/nfs/projects/<slug> (the slug is shown in the console after approval; not /tank).

## 1. Smoke test: what it must prove
(a) the environment starts on a compute node, (b) our data path reads, (c) training steps run and a saved model is written and reloaded, (d) decoding writes predictions, (e) the files copy back to artemis. It is not a result and no score from it goes in any table.

Budget: L40S is 1 CT/GPU-h and the Test project has 2 CT, checked against --time. Ask --time=01:30:00 (1.5 CT), never more.

### Environment (decision needed after one measurement)
- Our GPU venv is .venv-gpu: Python 3.12.3, torch 2.11.0+cu130, transformers 4.49.0. Measured size 5.1 GB. The Test workspace is 10 GiB and home 10 GiB. So: the venv fits only if built on project storage and the data stays small. Option A: build with `uv venv --python 3.12 /mnt/nfs/projects/<slug>/venv` then `uv pip install` from a trimmed list (torch, torchvision if used, opencv-python-headless, numpy, pyarrow, pillow, transformers, wandb off); this list is not written yet and needs a dry run on artemis (about 30 minutes, CPU). Option B: Apptainer container pulled from the cluster's own images in /mnt/nfs/models or a docs-named registry: unknown, needs console docs (ssh-access, efficiency). Compute-node internet (for pip, PyPI): unknown; if none, wheels must be downloaded on artemis and copied in (uv pip download not used; use `uv pip install --no-index --find-links wheels/`).
- I have not tested either option on the cluster. The trimmed requirements list is the one open piece of work for this session (can be done on artemis now, no GPU).

### Data (tiny, about 1 GB at most)
- Train: train/train_smt.py reads data/datasets/<source>/train.jsonl rows {"id","image","ekern"}. Use the 8,000-line synthetic set scratch-v1c-train8000 (train.jsonl 24 MB) and only the image files its rows name (copy those; the whole olimpic-synthetic folder is 2.1 GB). The five open-licence real sources are not needed to prove the path; add the 3,434-line MIT Brazil Gregorian Chants only if the licence question is answered, otherwise leave them out of the first run. Image bytes for 8,000 lines: not measured; check with du on artemis before copying.
- Eval: 50 lines of the OLiMPiC scanned tuning-dev (images only, a few MB). Scoring needs musicdiff and our converters, so decode on the cluster and score on artemis (CPU) after copying the prediction file back; the frozen scorer is never edited or copied.
- Code: git archive of this repo without data (small) plus data/raw/git/smt (2.9 MB).

### Job script (sketch; submit only after approval and SSH access)
```
#!/bin/bash
#SBATCH --job-name=omr-smoke
#SBATCH --partition=inference          # L40S; confirm name in the console
#SBATCH --gres=gpu:1
#SBATCH --time=01:30:00
#SBATCH --output=/mnt/nfs/projects/<slug>/logs/smoke-%j.out
set -e
cd /mnt/nfs/projects/<slug>/historical-omr
source /mnt/nfs/projects/<slug>/venv/bin/activate     # or: apptainer exec ... 
nvidia-smi -L; python -c "import torch;print(torch.__version__, torch.cuda.get_device_name(0))"
python train/train_smt.py --recipe scratch-v1c-train8000:1 --lines 8000 --seed 0 --steps 3000 --ckpt-every 500 --batch 16 --target lmx --no-wandb --out train/runs/smoke-l40s
python train/predict_smt.py decode train/runs/smoke-l40s olimpic-scanned tuning     # only the 50-line subset; set by a one-line env or list file, to be written
```
- Steps: 3,000 (about 4 min on the H100 at 0.09 s/step; the L40S is slower, maybe 3 times, so about 15 min plus start-up). The saved-model reload check is the decode step. If it is killed at 1.5 h, the 500-step saved models are still there.
- No W&B (--no-wandb; W&B entity rule stays: ruggero, explicit, not used here). No Hugging Face. Resumable.
- Copy back right after: `rsync -a <cluster>:/mnt/nfs/projects/<slug>/historical-omr/train/runs/smoke-l40s/ artemis:/data/nfs/ruggsea/historical-omr/train/runs/dhinfra-smoke-l40s/`; the manifest.json in it records GPU-hours and FLOPs, which gives the CT actually used and a steps-per-second number for L40S (the first speed number for DHinfra).
- Output credit: the manifest note carries "Digital Humanities Infrastructure Austria (DHinfra.at)".

## 2. Standard project text (ask 320 CT, 40 CT first) -- NOT TO FILE (Ruggero via the Manager, 2026-11-24: only Test DH-2026-0048 stays; kept here as an unused draft)
"Project historical-omr: we train small image-to-text models that read one line of a music score image and write the notes as text (optical music recognition, historical printed scores). Model: SMT-style transformer, about 100 M parameters, trained from scratch (no pretrained weights, no language model). Data: 8,000 synthetic OLiMPiC lines, then 32,000 lines from 19 public sources; scored on 1,396 OLiMPiC scanned test images with one frozen scoring script. Plan: 4 output formats x 3 random starts, first at 40,000 steps, then 256,000 steps, about 13 runs. First step: 40 Compute-Tokens for a card check (one 8,000-line run of about 1 hour on an H200 and on an RTX-6000 Pro, to measure speed and memory). Then 320 Compute-Tokens in total (about 80 H200-hours, or about 160 RTX-6000 Pro hours). Needs: one GPU per job, jobs of 1 to 7 hours, resumable, 100 GiB project storage, 2 members, project length 6 weeks. Data licences: the 32,000-line set mixes sources; 5 have an open licence (MIT, CC BY, BSD), 4 are non-commercial, 2 have custom terms, 2 are unread, 9 state no licence (our table: docs/reviews/hackathon_licences_1120.md). No personal data. We will not publish or redistribute the data; only scores and code leave the cluster. Please tell us whether the non-commercial and no-licence sources may be processed here (service policy sections 7 and 8); if not, we use only the 5 open sources plus synthetic lines (about 7,100 real lines). We will credit Digital Humanities Infrastructure Austria (DHinfra.at) and cite Atzenhofer-Baumgartner et al. 2026."

## 3. What Ruggero must click (SSH needs his phone authenticator; I cannot do it and the laptop session must not)
1. Sign in at https://www.dhinfra.at/login (eduID.at; password plus phone authenticator).
2. Console: open the Test project once approved (DH-2026-0048) and note the project slug and the partition names.
3. Dashboard: click "Request access" for SSH (the Manager says this is separate and not yet done); add his SSH public key there (the key file from the laptop; never paste a private key anywhere).
4. Console: file a Standard project with the text in section 2 (CT 320, storage 100 GiB, end date about 6 weeks); read the policy box and accept.
5. Open the docs pages ssh-access, faq, efficiency, using-the-api and send the Manager the text, or paste the answers to: job-time limit, internet from compute nodes, container support, partition names, whether a shared pip cache exists.
6. First SSH login: approve the second factor on the phone when asked. Nobody else enters a code.
The Manager and the laptop session do not sign in and do not use his credentials.

## Open items (unknown, needs console docs)
Partition names; compute-node internet; container versus venv; where /mnt/nfs/projects/<slug> is writable and its quota counting (workspace 10 GiB includes the venv?); speed of L40S; whether --time over 2 h is refused on Test; the trimmed requirements list (mine, to write).

## UPDATE 2026-11-24 after the console docs (relayed by the Manager; sections 1 "Environment" and "Job script" above are superseded by this)
Facts used: Pyxis/enroot containers (not Apptainer); image /mnt/nfs/software/containers/images/dhinfra-pytorch-26.04.sqsh (PyTorch 2.12, CUDA 13.2; large, slow first start per node); data at /mnt/nfs/projects/<slug> on compute nodes; L40S = partition inference, --gres=gpu:l40s:1; CT per hour = GPU (L40S 1, RTX 2, H200 4) + cores/60 + GB RAM/600; Slurm starts a job only if --time fits the remaining CT; jobs under 5 min are not scored; node python is bare, uv is not on the node.
- Environment: use the PyTorch image, with a venv made inside it by `uv venv --system-site-packages` on project storage and ops/dhinfra/requirements-overlay.txt (transformers 4.49.0, tokenizers, opencv, skimage, loguru, wandb). Size about 300 MB (expected, not measured), so the 5.1 GB venv is not needed. Torch is 2.12 from the image, not our 2.11: acceptable for a smoke test, not for a scored result (the card-check and later runs record the version, and the F-runs should use one fixed image).
- CT for my job: 1 L40S, 4 cores, 32 GB RAM. Per hour: 1 + 4/60 + 32/600 = 1.12 CT. With --time=01:15:00: 1.40 CT of 2. (The Manager's 1.5 h example gives 1.68.) Time budget: first container start on a node (slow, unmeasured, assume 10-15 min), 3,000 steps (about 15 min on L40S, a guess from H100 0.09 s/step times 3), decode 50 lines (a few minutes), copy-out. 75 min is the honest ask; the 500-step saved models survive a kill.
- Job (to be submitted by Ruggero or the laptop session after approval and SSH; the venv is called by path, not srun'd into the container, per the console note; exact srun flags to be checked against the docs `slurm` page):
```
#!/bin/bash
#SBATCH --job-name=omr-smoke
#SBATCH --partition=inference
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:15:00
#SBATCH --output=/mnt/nfs/projects/<slug>/logs/smoke-%j.out
set -e
curl -sI https://huggingface.co | head -1 || echo "NO INTERNET from compute node"     # first line: answers the internet question
nvidia-smi -L
srun --container-image=/mnt/nfs/software/containers/images/dhinfra-pytorch-26.04.sqsh --container-mounts=/mnt/nfs/projects/<slug>:/work \
  bash -c 'cd /work/historical-omr && python -c "import torch;print(torch.__version__, torch.cuda.get_device_name(0))" && \
  python train/train_smt.py --recipe scratch-v1c-train8000:1 --lines 8000 --seed 0 --steps 3000 --ckpt-every 500 --batch 16 --target lmx --no-wandb --out train/runs/smoke-l40s && \
  python train/predict_smt.py decode train/runs/smoke-l40s olimpic-scanned tuning'
```
The venv is created once in a short setup job or in the same job before training (uv comes from the base image dhinfra-base-24.04.sqsh, or `pip install uv` in the PyTorch image); the overlay install needs internet and is the first thing to fail if the curl line says no. No real-source lines; no upload anywhere.
- Which route needs fewer clicks from Ruggero:
  - JupyterHub: sign in, click start session (L40S or RTX-6000, 1 GPU), open a terminal, paste the commands. About 3 clicks, no SSH request, no public key, no phone SSH prompt. Costs: the session spends CT from the moment it starts until stopped or cancelled after 2 h idle, which could burn the 2 CT if he forgets it; only Ruggero can work in it (neither the laptop session nor I can use his browser), and no job script, so nothing is repeatable.
  - SSH + SLURM: the 6 clicks in dhinfra_clicks_paste.md (sign in, note slug, request SSH access, add key, file Standard project, phone prompt), but then the laptop session can submit this and all later jobs by script, and the phone prompt is needed again only per login.
  - Recommendation: SSH. The smoke test is not the point; the 13 real runs need SSH anyway, so the clicks are paid once. Use JupyterHub only if SSH access is delayed and Ruggero wants a quick check; then run only the three lines (curl, import torch, a 200-step train) and stop the session at once.

## UPDATE 2 (2026-11-24, docs lines relayed by the Manager): the job script is now a file
ops/dhinfra/smoke.sbatch (the docs' "Your first job" lines, with every ADAPTED line marked; no --container-mounts, --container-workdir set, venv at /mnt/nfs/projects/<slug>/envs/shared built inside the image with --system-site-packages and called by full path) and ops/dhinfra/first_check.sh (srun hostname, the sinfo line for the real gres string, squeue, sacct without -X, dashboard Efficiency for CT).
Untested: gres string gpu:l40s:1; partition name inference for L40S (from the Manager); the uv venv build and overlay install; whether train_smt.py runs on torch 2.12 and transformers 4.49.0 together; the speed on L40S; the 50-line decode subset (predict_smt.py decode takes a whole tier; a one-line subset option or a list file is still to be written and tested on artemis CPU before the job). The smoke test is therefore a test of the script as well.

## UPDATE 3 (2026-11-24, Ruggero via the Manager): NO Standard project
Only the Test project DH-2026-0048 stays: smoke test only (one L40S, about 1.5 h at most, 2 CT; smoke.sbatch asks 1:15 = 1.40 CT). The 75 GPU-h plan stays on MUSICA unless the admins raise the Test budget (asked in the Test request text). Section 2 above and the Standard text in dhinfra_plan_1124.md are unused drafts: NOT TO FILE. The licence question for the admins (policy s7/8) stays out of any new request; the smoke test uses only synthetic lines, so it does not arise. The 100 GiB and 320 CT figures no longer apply.
