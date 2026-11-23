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

## 2. Standard project text (ask 320 CT, 40 CT first)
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
