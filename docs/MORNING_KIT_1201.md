# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000

## 1. RL stage on the pick: default OFF   [filled by worker grporeview, 06:00Z]
**Default: RL stage off. The 3 hours go to continued training of the hero checkpoint plus the beam-8 / bar-sum rerank decode (section 2).** Reason (musvit40k.ft.s1, scanned tuning, n=1 per cell, greedy; start 0.1753, equal-time continued training A 0.1680, RL arm C at lr 3e-6 / 2,000 steps 0.1678, beam 8 + bar-sum rerank 0.1470): every sweep cell with lr 1e-5 or more is worse than the start, and the lr 3e-6 / 6,000-step cell (stopped by the drift guard at 2,500 steps) scored 0.1717, not below 0.1680. Cell names: `cw_*` runs use the drift stop at 5%; `cwd_*` is a rerun of a cell that the 5% stop ended in the first 200 steps, with the stop relaxed to 15%. Sample-reward reading: the policy barely moved at lr 3e-6 (KL to the start 0.01 to 0.02; 35 to 48% of the groups of 8 sampled answers had all 8 rewards equal, so no signal), and at higher lr it moved the wrong way (rests and ties drift, KL up to 2.96 at temperature 1.2).
**Only exception:** if a cell at lr 3e-6 / 6,000 steps with the stop relaxed (not run tonight) beat 0.1680 by more than 0.005 on tuning without losing on SMB dev2, then run arm C at lr 3e-6 for 6,000 steps on the hero checkpoint with an equal-time continued-training control beside it. Tonight's evidence says this will not happen; the command below is for that case or for a number on the slide.
All cells, scanned tuning (SMB dev2 and drawn in #138): lr 3e-6 2,000 steps 0.1678; lr 3e-6 6k planned, stopped at 2,500: 0.1717; lr 1e-5 + bar 0.10 stopped at 2,300: 0.1702; lr 1e-5 stopped at 600: 0.1821; lr 3e-5 stopped at 200: 0.2353 (cwd, 500 steps: 0.2769); temperature 1.2 stopped by KL at 196: 0.1970.

Code: branch exp/138-grpo-pilot2 (Alina's PR #145 head plus `--fresh`, `--weights`, the two Linz job scripts; merged with main). Sync it to Linz once (the hero tree is not touched):
    git archive exp/138-grpo-pilot2 | ssh musica-lnz 'mkdir -p /scratch/fs201276/rl41113/grpo-tree2 && cd /scratch/fs201276/rl41113/grpo-tree2 && tar xf - && ln -sfn /data/fs201045/rl41113/historical-omr/data data'
    (already there since 01:00Z; repeat only if the branch changed)

One command per start (run in /scratch/fs201276/rl41113/grpo-tree2 on musica-lnz; PICK_RUN = run folder in omr-runs, CKPT = the picked weights file; seeds 0 and 1 are the two starts):
    cd /scratch/fs201276/rl41113/grpo-tree2
    LR=3e-6 GPU_H=1.3 /opt/slurm/rocky-10.2/25-11-8-1/bin/sbatch -t 04:00:00 --export=ALL jobs/musica/grpo_stage.slurm PICK_RUN CKPT 2000 0
    LR=3e-6 GPU_H=1.3 /opt/slurm/rocky-10.2/25-11-8-1/bin/sbatch -t 04:00:00 --export=ALL jobs/musica/grpo_stage.slurm PICK_RUN CKPT 2000 1
    e.g. PICK_RUN=hero1.musvitplus.s1 CKPT=step_288000.pt
Output: /scratch/fs201276/rl41113/omr-runs/<PICK_RUN>.<CKPT stem>.grpo.s<seed>/ (last.pt + manifest.json, train_smt-style). The job ends with the greedy decode of olimpic-scanned tuning (decode.log, pred/). Score it with section 3 (model name <PICK>.grpo.s<seed>), pull last.pt for smb-dev2 and drawn (ops/grpo_sets_arm.sh shows the decode + score pair).
Settings: arm C reward (truth-match -NED_tok, bar-sum penalty 0.05, tie penalty 0.05), 8 pictures x 8 samples, temperature 1.0, beta 0.02, alpha 0.5, stops by itself at 1.3 GPU-hours, at KL 0.5, or when a held-out count (notes, rests, ties) moves more than 5% from the start (a stop is not a failure: the last saved weights are decoded). No GPU other than one H100 of the idle queue. The job resumes from last.pt if preempted: resubmit the same line.
Cost: about 1.9 s per step on one H100 (measured on the 94M MuSViT start, LMX-plus hero step_32000 smoke: 1.6 to 2.0 s), so 2,000 steps is about 1.1 GPU-hours, well inside the 3-hour window (more steps did worse tonight, so the spare time buys nothing; the time can instead go to a third start); memory: fits an H100 (the supervised run of the same model peaks at 27 GB; the RL job holds the model twice, plus 64 sampled answers; peak not logged). Training lines are the hero's own (its recipe takes every line of its sources, so there are no unseen lines; the script then trains on its own lines, about 13 epochs seen by 112k steps).
Rules read LMX-plus: tested (tests/test_lmx_rewards.py, direction marks and their staff tokens are removed before the rules); the 21 appended ids do not break the bar-sum rule; checked on a hero checkpoint (40 steps, no error).
Equal-time control: the hero's own next kept checkpoint at the same GPU time (python train/grpo_arm_a.py --start <run> --start-ckpt CKPT --grpo <the grpo folder> --hero prints which step_<N>.pt that is). RL goes on the slide only if its tuning score beats that control by more than 0.005 and it does not lose on SMB dev2.

## 2. Decode path on the pick, in parallel with 1 (09:05Z-10:30Z), Tim's rule   [filled by worker beamrerank, section 2]
    (one command: beam 8 + bar-sum rerank [+ key check if it won tonight], writes pred/ for olimpic-scanned, smb-dev2, olimpic-drawn; decode time per set from tonight's measurement)
    Optional homr selector [filled by worker complement, section 2b]: only if tonight's verdict is yes; one command that takes our pred/ and homr's and writes a selected pred/.

## 3. Score (10:30Z-12:30Z)
Frozen scorer, model names: <PICK> (greedy, already on the board), <PICK>.beam (decode path), <PICK>.grpo.s0/s1 (RL), <PICK>.grpo.beam (RL + decode path), <PICK>.sel (selector) on olimpic-scanned tuning, smb-dev2, olimpic-drawn:
    systemd-run --user --scope -q -p MemoryMax=10G /data/nfs/ruggsea/historical-omr/.venv/bin/python train/predict_smt.py score train/runs/<folder> <set> tuning <model> <seed>
Page level (homr cutter): docs/... [filled by worker pagereader, section 3b]: one command per model on smb-dev2-pages, musicorpus-val, Lieder dev, Quartets dev, results under <model>.pr.
Cold audit: opus-auditor on the numbers that go on the slide (12:30Z-13:00Z); the auditor reads the result files, not this kit.

## 4. Slide table (13:00Z), by hand from the result files, n beside every number
homr 0.7.1 0.2016 (n=1) | round C 0.2043 (n=3) | hero pick greedy | + decode path | + RL | SMB dev2 column (copista-28m 0.1518, round C 0.1641) | drawn twins | scope line: "scanned piano music, one system at a time; multi-part format measured, next".

## 5. Demo (13:00Z)   [filled by worker demo, section 5]
    docs/demo_1201/REBUILD.sh <run_dir>   (regenerates page + offline fallback for the pick in under 10 minutes)

## 6. Hussam's decoder (not applicable to a trained checkpoint)
The three-arm test on #142 (his cards, tonight) decides whether the final run after the talk starts from his LMX-plus text-pretrained decoder; the morning report carries the verdict. Nothing to run here.

## 7. If something is down: docs/HERO1_RESTART.md.
