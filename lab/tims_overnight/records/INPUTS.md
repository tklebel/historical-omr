# Inputs and evidence (all read-only)

## Repo and code
- Repo clone (main, may be old): /data/nfs/tims/historical-omr-errors/repo. `git -C <repo> fetch` is fine; export branches with `git archive` into your project, never check out in place. Branch `origin/hack/integration`: MuSViT encoder (train/encoder_musvit.py), LMX-plus target (train/lmxplus_target.py), damage v2. Branch `origin/exp/53-barsum`: bar-sum rerank scripts (results/hack53_barsum/).
- Round C training code: commit 9fdb9144 (code_md5 list in shared/roundc_run_manifest.json). Recipe in that manifest: olimpic-synthetic-lmx:1 + rendered-128k-lmx:1, 16,000 lines, batch 16, lr 1e-4, height 256, 256k steps.
- Training speed fix found by project #153: pad images to fixed width/height buckets (cuDNN re-tunes on every new shape; 7x speedup). Its working setup (code, marker labels, sbatch files, hydra env) is in /data/nfs/tims/historical-omr-errors/ceil_h153/ and on hydra in /cl_tmp/booker/historical-omr-h153/ (read-only; copy what you need).

## Environments
- Scorer (music21 10.5.0, converter21 4.0.2, efficient-musicdiff 646bef94, verovio, cv2, scipy): /data/nfs/tims/historical-omr-errors/.venv (python 3.12).
- LMX delinearizer: `LMX_PYTHON=/data/nfs/tims/historical-omr-errors/lmx313/bin/python` (used by the repo's train/lmx_target.lmx_to_musicxml).
- GPU torch cu128 (Blackwell and Hopper) with SMT deps: /data/nfs/tims/historical-omr-errors/ceil_beam/env/venv. MuSViT deps: /data/nfs/tims/historical-omr-errors/ceil_h53_musvit/env/venv.
- New installs: your own venv with uv (UV_CACHE_DIR=/data/nfs/tims/.cache/uv, UV_HTTP_TIMEOUT=300, HF_HOME=/data/nfs/tims/.cache/huggingface).

## Checkpoints
- Round C: /data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/ (beat2.agerender.s0 md5 04e5de65..., beat3.agerender.s1 5bd42a60..., beat3.agerender.s2 52b52371...).
- MuSViT 40k fine-tuned s0/s1: /data/nfs/tims/historical-omr-errors/ceil_h53_musvit/ckpt/.
- Hero 1 (#140) checkpoints are on Linz and handled by the lead; do not fetch them.

## Data
- Test manifest: /data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl. Use tier "tuning" ONLY. Song id field: "song".
- SMB dev2 (909 systems, all usable): shared/smb.manifest.jsonl (paths remapped to the shared copies).
- Training sets: /data/nfs/datasets/historical-omr/datasets/ (olimpic-synthetic-lmx, rendered-128k-lmx, olimpic-synthetic-lmxplus, ...). Image paths inside are relative to the owner's checkout ("data/..."): remap to /data/nfs/datasets/historical-omr/.
- Old scans without true scores (for self-supervised or reward-based training): /data/nfs/datasets/historical-omr/scans/ and pools/scans.jsonl (about 330k rows listed; check what is actually downloaded). Paper textures: /data/nfs/datasets/historical-omr/paper_bg.
- Stored per-line results of scored models: /data/nfs/datasets/historical-omr/eval/results/<model>/olimpic-scanned.tuning*.json (tuning files only).

## Our outputs to reuse (shared/inputs/; extract archives to /dev/shm/<project>/, not NFS)
- Round C beam-8 n-best, scored, tuning: shared/inputs/roundc_s0_beam8/ (s0) and shared/inputs/hack53_roundc_raw_out.tgz (s1, s2).
- Round C n-best on SMB dev2: shared/inputs/hack53_smb_out.tgz. MuSViT 40k n-best, tuning and SMB: shared/inputs/hack53_musvit_out.tgz.
- Residual error after the rerank: shared/inputs/residual/ (results.md, modes.json, picks.json).
- Ceilings analysis: shared/inputs/CEILINGS.md, shared/inputs/ceilings_bars/ (bar classes per line).
- Scripts: shared/scripts/ (ops.py, repair.py, causes.py, select.py, sel_common.py, score_hyps.py, decode_nbest.py, consensus_pairs.py, render2.py, gen_smt_page.py, bartrack.py from #148, tf_attn.py from #149).

## Evidence so far (tuning unless said; manifest scoring, not ledger results)
- Ceilings (fix one cause with the truth): rhythm 0.079 (bars of wrong length 0.069, tuplet bars 0.059), pitch and timing both wrong 0.056, missing/extra notes 0.023, markings 0.020 (LMX cannot write them; LMX-plus can), wrong bar count 0.008, pitch only 0.0065. Perfect LMX floor 0.032; LMX-plus floor 0.0167.
- #53 bar-sum rerank of beam 8: -0.024 (n=3); SMB -0.013; MuSViT 40k -0.016 / -0.010. Best-of-8 oracle 0.154. Confirm (one look): 0.1747 vs homr 0.2049.
- After the rerank: rhythm is still 39% of the error; tuplet lines (22% of lines) hold about half of the remaining edits; 76-85% of the remaining wrongly timed notes sit in bars of the wrong length where no beam-8 candidate is valid (better candidates are needed); 15-23% are in bars of the right length (the bar check cannot see them).
- Failed: bar penalty inside the beam (#148), attention ruler rerank (#149; attention x is monotone but coarser than one encoder column), homr x-alignment repair (#150), combinations (#151). Crew: hiding tuplet numbers in training and a tuplet-heavy mix both failed (#133).
- The scan costs about 0.06 (clean renders of the same music score 0.14 vs 0.20 scanned). Scan-quality measures do not predict line error. The MuSViT pretrained encoder is a big gain (40k steps: 0.2096 / 0.1752 greedy).
- MBR inside one model's beam (#160) failed: +0.0007 vs the #53 rerank (a model's candidates share its errors); the cross-model medoid (#156) works because systems differ.
- Running elsewhere (do not duplicate): #153 beat markers (hydra, 4 runs), #157 hero checkpoint rerank, #161 wider beam 16/32.
