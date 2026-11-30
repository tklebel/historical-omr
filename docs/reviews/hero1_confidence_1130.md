# Confidence note before submit: hero 1 (issue #140; 2026-11-30, written before any long job is submitted)

Code: hack/integration 9bd83692 (synced to Linz, .synced_commit equal). Queue files: jobs/musica/queue_hero1_*.txt (9). Submission: sbatch -t 16:00:00 --export=ALL,OMR_SMT_HEIGHT=256 jobs/musica/queue3.slurm <queue>, Linz idle queue; pick-lane run before. Dev-slice numbers (Lieder/Quartets dev thirds, MusiCorpus val, Polish val) are appended below as they land; the decision rule is D-2026-11-30-hack-g.

# EXP: hero run 1: MuSViT eyes fine-tuned with our decoder, every line we have, LMX-plus, 3 counted starts x up to 1M steps (+ plain-LMX safety start, + Kirill's damage start)

## Hypothesis
Training the MuSViT encoder (fine-tuned at 2e-5 from step 0) with our 8-layer decoder on every usable rendered and OLiMPiC line (136,749 lines after the leak lists, 8.5x round C) with the LMX-plus output format and the old scan damage lowers OMR-NED on OLiMPiC scanned tuning to at most 0.1816 (win rule: mean of 3 starts <= 0.1816, every start < 0.2016; homr 0.7.1 = 0.2016). Round C (ConvNeXt from scratch) mean 0.2043.

## Metric and win margin
OMR-NED (eval/harness.py, hash 47ede4e5), greedy decode, 1,396 tuning lines; also reported split tuplet (314) / other (1,082), width <= 1,024 px / > 1,024 px, on the perfectly drawn twins (data/eval/olimpic-drawn, 1,392 lines) and on the system-level development half of the PRAIG Sheet Music Benchmark (data/eval/smb-dev2, 909 systems, never trained on; D-2026-11-24-ak/al). Every saved checkpoint (every 32,000 steps) is decoded and scored on these while the run continues (score curve on the run board); the reported model is the last saved point unless the tuning curve turns up (then the pick is on the first 200 tuning lines, reported on the other 1,196). M = 0.020 (docs/RECIPE.md). LMX-plus rows are converted by train/lmxplus_target.py, outside the frozen hash: label "converter outside hash".

## Matched baseline and the evidence for each change (all measured today at 40k steps, two starts, 1,396 lines; controls 0.3643 / 0.3897)
| setting | round C | hero 1 counted starts | 40k evidence |
|---|---|---|---|
| picture encoder | ConvNeXt 2M from scratch | MuSViT ViT-B/16 85M, fine-tuned at 2e-5, decoder at 1e-4 | 0.2096 / 0.1752 vs 0.3643 / 0.3897 (#136); frozen 0.4444 / 0.4776 (out) |
| lines | 16,000 | 136,749 (8,219 OLiMPiC + 64,090 + 64,440 rendered, LMX-plus labels) | 8k -> 128k rendered: about -0.02 (round A/B); not re-measured today |
| output format | LMX | LMX-plus | 0.3502 / 0.3514 vs 0.3637 / 0.3595 (#131), -0.011 |
| scan damage | --age olimpic | same | Kirill's v2 0.3368 / 0.4153: a coin flip (#134), gets its own start |
| tuplets | as is | as is | hidden numbers 0.5486 / 0.4887 (out, #133); tuplet-heavy mix: PENDING |
| steps, batch, lr, height | 256k, 16, 1e-4, 256 | up to 1M steps (stopped when the tuning curve is flat for 128k), same batch, lr, height | more lines: 60 views per line at 512k against 1,000 at the old 8k recipe (D-2026-11-30-hack-c steps addendum) |
| checkpoints | last only | step_32000.pt ... kept (--keep-every 32000) | new flag, CPU-tested |
Extra starts, one change each from the counted ones: hero1.musvitlmx.s0 (plain LMX: the exact measured combination, the safety), hero1.musvitwide.s0 (decoder width 512, about 110M parameters; Ruggero: "just bigger also").

**Pending cells that set two settings of the counted starts before submission (scores about 21:00Z):** combo40k (MuSViT + LMX-plus + Kirill's damage, 2 starts) against musvit40k.ft: not worse -> the counted starts use `--age v2`, else `--age olimpic`. both40k (MuSViT + Hussam's text-trained decoder as the start, 2 starts; Hussam runs the same pair on callisto) against musvit40k.ft: better by 0.020 in both starts -> the counted starts use `--init-decoder` (partial vocabulary copy, 9bd83692), else fresh decoder. The issue is amended with the choice and the numbers before the sbatch.

## Can the effect be seen?
Needed: 0.2043 -> 0.1816. At 40k with a tenth of the data one start is already at 0.1752. Seed SD of the family 0.011-0.015; three counted starts; the win rule is the decision.

## What "really tested" means
Manifest records encoder musvit, encoder_lr 2e-5, encoder_frozen false, target lmxplus, data_ids_sha, age; the encoder weights differ from the released ones (checked on the 40k model: see #136); direction tokens appear in the test output (count reported); the LMX safety start isolates the format.

## Known limits
L-2026-11-30-musvit-contamination: MuSViT was pretrained on 9.7 M IMSLP pages (no page list); the scanned tuning lines are IMSLP scans; no label of ours was seen. Control: the drawn twins (result on #136). Licence CC BY-NC-SA parked until the end of the hackathon (D-2026-11-30-hack-a).

## Cost and kill criteria
Measured: 6.8 steps/s (musvit40k.ft on a Linz H100) -> about 10.5 h per 256k start; 5 starts about 53 H100-h plus decodes; budget left about 55 H100-h after the quick tests (about 22 used today). sbatch -t 16:00:00 on the idle queue (QoS max 24 h). Kill: a start whose training loss at step 64k is above the 40k run's loss at 40k by more than 0.1; stalls are killed by queue3 and resubmitted (resume from last.pt). Intermediate checkpoints every 32k steps can be decoded on artemis while the run continues.

## Parents
#114 (round C), #136 (MuSViT quick test, passed), #131 (LMX-plus, passed), #133 / #134 (quick tests), #129 (anatomy). All under the current recipe.

## Model size
Measured on musvit40k.ft.s1/last.pt: 94.0M parameters (encoder 88.6M, decoder 5.4M); the wide start about 110M.

## Run ids
hero1.musvitplus.s0, .s1, .s2 (counted), hero1.musvitlmx.s0 (plain LMX safety), hero1.musvitwide.s0 (width 512). Five Linz idle-queue jobs, sbatch -t 16:00:00, resumed from last.pt when a job ends (about 41 h per start at 6.8 steps/s if the curve never flattens). Group hero1. Code hack/integration <commit>.

## After the weights (tomorrow, not part of this verdict)
Alina's GRPO stage (#138) on the three counted starts; beam 8 + bar-sum rerank as the free comparison; the win rule met is not a stop (D-2026-11-30-hack-b).

## Verdict
(filled by the auditor at close)
