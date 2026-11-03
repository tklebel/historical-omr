#!/bin/bash
# CPU job on GSC1: download the two bf16 VLM checkpoints into /cl_tmp/lazzaron/hf-cache (downloads only), then check every file size against the HF repo listing.
# usage (on gsc1): sbatch jobs/gsc1/download_vlm_models.sbatch      (needs vlm-venv, see build_vlm_venv.sbatch)
#SBATCH -p idealab_cs2 -A idealab_cs2 -t 04:00:00 -J omr_vlm_dl --cpus-per-task=4 --mem=16G
#SBATCH -o /cl_tmp/lazzaron/historical-omr/jobs/vlm_dl.%j.log
source /cl_tmp/lazzaron/vlm-venv/bin/activate
export HF_HOME=/cl_tmp/lazzaron/hf-cache TMPDIR=/cl_tmp/lazzaron/tmp
python - <<'P'
from huggingface_hub import HfApi, snapshot_download
import os
api = HfApi()
for repo in ["Qwen/Qwen2.5-VL-7B-Instruct", "allenai/olmOCR-2-7B-1025"]:
    info = api.model_info(repo, files_metadata=True)
    want = {s.rfilename: s.size for s in info.siblings}
    path = snapshot_download(repo, revision=info.sha, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja", "*.model"])
    bad = []
    for f, sz in want.items():
        if f.endswith((".json", ".safetensors", ".txt", ".jinja", ".model")):
            p = os.path.join(path, f)
            real = os.path.getsize(os.path.realpath(p)) if os.path.exists(p) else None
            if real != sz: bad.append((f, sz, real))
    tot = sum(sz for f, sz in want.items() if f.endswith(".safetensors"))
    print(f"REPO {repo} revision {info.sha} path {path} safetensors_bytes {tot} size_mismatches {bad}", flush=True)
    assert not bad
print("DL_OK")
P
