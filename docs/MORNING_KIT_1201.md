# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000

## 1. RL stage on the pick: tested, tuned, not applied   [filled by worker grporeview]
**Verdict: tested, tuned, not applied. No cell beats the equal-time control by 0.005, so the window 09:05Z-12:00Z goes to continued training of the hero checkpoint plus the beam-8 / bar-sum rerank decode (section 2).** The numbers below are musvit40k.ft.s1 (the MuSViT start of the pilot), OLiMPiC scanned tuning, n=1 per row, greedy decode, SMB dev2 beside it where scored. Control A is the same model trained on with the supervised recipe for the same GPU time (1.3 H100-hours). Every RL row is arm C (reward = -NED to the true score, minus 0.05 x share of broken bars, minus 0.05 x tie rule) unless it says otherwise; "stopped" means Alina's drift guard ended it (a held-out count of notes, rests or ties moved more than 5% from the start model; the last saved weights were decoded). `cwd_*` means a rerun of a cell that the 5% guard ended in its first 200 steps, with the guard relaxed to 15%.

| row | lr | steps done | bar / tie weight | temp | scanned | SMB dev2 |
|---|---|---|---|---|---|---|
| start (greedy) | | 40,000 supervised | | | 0.1753 | 0.1236 |
| A, equal-time continued training (control) | 1e-4 | +28,000 | | | 0.1680 | 0.1219 |
| beam 8 + bar-sum rerank of the start (colleagues) | | | | | 0.1470 | |
| B, truth reward only | 3e-6 | 2,000 | 0 / 0 | 1.0 | 0.1735 | 0.1090 |
| C pilot | 3e-6 | 2,000 | 0.05 / 0.05 | 1.0 | 0.1678 | 0.1082 |
| cw_lr3e-6_6k (stopped, rests +5.6%) | 3e-6 | 2,500 of 6,000 | 0.05 / 0.05 | 1.0 | 0.1717 | 0.1142 |
| cw_bar0.1 (stopped, ties -5%) | 1e-5 | 2,300 of 4,000 | 0.10 / 0.05 | 1.0 | 0.1702 | 0.1180 |
| cw_lr1e-5 (stopped, rests +10%) | 1e-5 | 600 of 4,000 | 0.05 / 0.05 | 1.0 | 0.1821 | 0.1181 |
| cw_bar0.025_tie0.1 (stopped, rests +5%) | 1e-5 | 200 of 4,000 | 0.025 / 0.10 | 1.0 | 0.1960 | |
| cwd_bar0.025_tie0.1 (guard 15%, rests +117%) | 1e-5 | 3,300 of 4,000 | 0.025 / 0.10 | 1.0 | 0.1953 | |
| cw_lr3e-5 (stopped, rests +16%) | 3e-5 | 200 of 4,000 | 0.05 / 0.05 | 1.0 | 0.2353 | 0.1709 |
| cwd_lr3e-5 (guard 15%, rests +133%) | 3e-5 | 500 of 4,000 | 0.05 / 0.05 | 1.0 | 0.2769 | 0.1569 |
| cw_t1.2 (stopped, rests +6%) | 1e-5 | 100 of 4,000 | 0.05 / 0.05 | 1.2 | 0.2063 | |
| cwd_t1.2 (stopped by KL 2.96) | 1e-5 | 196 of 4,000 | 0.05 / 0.05 | 1.2 | 0.1970 | 0.1250 |

Every row is compared with the one equal-time control A of its start (0.1680 here); the nine sweep rows are the nine rows from cw_lr3e-6_6k down to cwd_t1.2. **RL not applied to the hero, decision 03:10Z, sweep closed 9/9.** The pilot rows on both starts, scanned / SMB dev2 / drawn, are in #138 (comment 7297039919).
Round C start beat2.agerender.s0, same pilot: start 0.1967, control A 0.2065 (worse: a converged run drifting), B 0.1940, C 0.1923.
Sample-reward reading: the policy barely moved at lr 3e-6 (KL to the start 0.013 to 0.018, and 35 to 43% of the groups of 8 sampled answers had all 8 rewards equal, so they gave no signal). At higher lr it moved the wrong way: rests and ties drift, the greedy answer gets worse within a few hundred steps, and at temperature 1.2 the update breaks (KL 2.96) because it assumes temperature-1 log-probabilities.
Exception, not run: only if an lr 3e-6 / 6,000-step cell with the guard relaxed beat 0.1680 by more than 0.005 on tuning without losing on SMB dev2 would the stage run, with an equal-time continued-training control beside it. The command below is kept for that case.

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
