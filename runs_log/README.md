# runs_log: training curves and eval logs of every run

Snapshot taken 2026-12-01 about 09:30Z (date -u). Runs that were still training then (the hero runs and the long RL runs, issue #163) are cut at that moment; a later snapshot has more rows.

One folder per run, named like the run folder it came from. Inside:

- `metrics.jsonl`: the training curve, one JSON object per line. For supervised runs the keys are `step` (optimizer step, one step = one batch of 16 lines unless the manifest says another batch), `loss` (training loss of that batch, cross-entropy per target token) and `t` (unix time in seconds when the row was written). Rows come every 100 steps; some runs also carry `grad_norm`, `lr`, `sec_per_step`, `peak_mem_gb`. Not a score: the score of a saved model is in `results_curves/`.
- RL runs (`grpo.*`, issue #138 and #163) have two kinds of row, told apart by `kind`. `train` rows (one per RL step, `step` = RL step) hold `reward`, `pg`, `kl`, `ce`, `finished`, `zero_adv_groups` and the sampled-answer statistics (`rate_bar_sum`, `rate_key_natural`, `rate_tie_pitch`, `ned_tok`, `notes_ratio` and so on); these are the sample-reward metrics. `heldout` rows hold the same statistics measured on held-out lines (`heldout_*`). The control arm A is plain supervised training and its rows have no `kind`; its `step` continues from the start model's step count. Arm S rows carry only `step`, `t`, `sec_step`, `ce`.
- `manifest.json`: what the run was (recipe, target, encoder, seed, steps, batch, learning rates, data line counts, code commit and md5 of the training files, job id, GPU hours).
- `decode*.log`, `score.log`: decode and score logs of the saved model where they exist. `curve_decode_logs/step_N/`: the same for each kept weight of the hero runs.

No weights, no raw `train.log`, nothing over 20 MB. No file was thinned (largest metrics file is far below the limit). A line with only NUL bytes in `beat1.vlm512.s0` was dropped; no data line was lost.

Sources: artemis `train/runs/<run>/` and Linz `/scratch/fs201276/rl41113/omr-runs/<run>/`. Where both exist the longer file is used (column "from"). The Linz GRPO runs carry the suffix `.s0` twice (`grpo.A.beat2.agerender.s0.s0`): the run is arm A on start model `beat2.agerender.s0`, run start 0.

Groups of run names (the first part of the name):

- `stage1*`, `redecode.stage1b*`, `format*`, `short.*`, `rerun.*`, `hwcheck.*`: the first small-model studies in October and November 2026 (data size and source, target format).
- `beat1.*`, `beat2.*`, `beat3.*`, `diag.*`: attempts to beat the small model's control (issue #42); beat2 is round B (#112), beat3 round C (#114).
- `*40k.*`: hackathon quick tests of 40,000 steps (issues #131 to #136).
- `hero1.*`: hero run 1 (issue #140), 1,000,000 planned steps, weights kept every 32,000.
- `grpo.*`: reinforcement-learning pilot (#138) and the long RL runs (#163).

How to read a curve:

```python
import pandas as pd
df = pd.read_json("runs_log/hero1.mix50.s0/metrics.jsonl", lines=True)
df.plot(x="step", y="loss")
```

Scores per kept weight: `results_curves/curves.json` and `results_curves/curves_flat.csv`. Every scored result: `results_curves/eval_results.csv`. Predictions: `results_curves/predictions_index.csv`.

## Table: run, what it is, issue

"issue" is the GitHub issue number (from the run board or the manifest). "rows" is the number of rows in `metrics.jsonl`, "last step" the largest `step` in it.

| run | what it is | issue | rows | last step | from |
|---|---|---|---|---|---|
| INVALID-maincode.stage1-data-recipe.olimpic-syn.n8000.s1 | INVALID: stage-1 data-recipe run trained with the wrong code tree; kept for transparency, do not use | #28 | 400 | 40000 | artemis |
| INVALID-maincode.stage1-data-recipe.olimpic-syn.n8000.s2 | INVALID: stage-1 data-recipe run trained with the wrong code tree; kept for transparency, do not use | #28 | 400 | 40000 | artemis |
| beat1.age.s0 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, scan damage (manifest setting `page`) | #42 | 2585 | 256000 | linz |
| beat1.agepaper.s0 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, scan damage (manifest setting `olimpic`) | #42 | 2575 | 256000 | linz |
| beat1.agepaper.s1 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, scan damage (manifest setting `olimpic`) | #42 | 2560 | 256000 | linz |
| beat1.agepaper.s2 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, scan damage (manifest setting `olimpic`) | #42 | 2560 | 256000 | linz |
| beat1.h384.s0 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, input height 384 (h384d: damage off, rerun) | #42 | 2573 | 256000 | linz |
| beat1.h384c.s0 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, input height 384 (h384d: damage off, rerun) | #42 | 2560 | 256000 | linz |
| beat1.h384d.s0 | SMT 256k steps, LMX, 8,000 OLiMPiC lines, input height 384 (h384d: damage off, rerun) | #42 | 2560 | 256000 | linz |
| beat1.s512k.s0 | SMT 512k steps, LMX, 8,000 OLiMPiC lines (control for longer training) | #35 | 2584 | 512000 | linz |
| beat1.vlm512.s0 | 7B vision-language model at height 512, LMX, 2,000 steps (smoke runs) | #42 | 212 | 2000 | linz |
| beat2.agerender.s0 | round B: scan-damage SMT, 256k steps, 8,000 OLiMPiC + 8,000 rendered lines | #112 | 2560 | 256000 | linz |
| beat3.agerender.s1 | round C: same recipe as round B, other random starts | #114 | 2563 | 256000 | linz |
| beat3.agerender.s2 | round C: same recipe as round B, other random starts | #114 | 2563 | 256000 | linz |
| bench-seedshare.pair0 | speed benchmark (1,000 steps) of sharing one card between runs | #40 | 10 | 1000 | artemis |
| bench-seedshare.pair1 | speed benchmark (1,000 steps) of sharing one card between runs | #40 | 10 | 1000 | artemis |
| bench-seedshare.solo | speed benchmark (1,000 steps) of sharing one card between runs | #40 | 10 | 1000 | artemis |
| both40k.s0 | MuSViT eyes + Hussam's text-trained decoder | #136 | 400 | 40000 | linz |
| both40k.s1 | MuSViT eyes + Hussam's text-trained decoder | #136 | 400 | 40000 | linz |
| combo40k.s0 | MuSViT + LMX-plus + Kirill's damage | #136 | 400 | 40000 | linz |
| combo40k.s1 | MuSViT + LMX-plus + Kirill's damage | #136 | 400 | 40000 | linz |
| format.olimpic8k.both.s0 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.both.s1 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.both.s2 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kern.s0 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kern.s1 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kern.s2 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kernlmx.s0 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kernlmx.s1 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.kernlmx.s2 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.lmx.s0 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.lmx.s1 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format.olimpic8k.lmx.s2 | target-format comparison: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.both.s0 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.both.s1 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.both.s2 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kern.s0 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kern.s1 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kern.s2 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kernlmx.s0 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kernlmx.s1 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kernlmx.s2 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kernlmx.s3 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.kernlmx.s4 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 407 | 40000 | artemis |
| format2.olimpic8k.lmx.s0 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.lmx.s1 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.lmx.s2 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.lmx.s3 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| format2.olimpic8k.lmx.s4 | target-format comparison, second round: kern / LMX / both / kern-LMX targets on 8,000 OLiMPiC synthetic lines, 40k steps | #34 | 400 | 40000 | artemis |
| grpo.A.beat2.agerender.s0.s0 | RL arm A: continued supervised training of round C s0 (256k -> 316k), the control | #138 | 600 | 316000 | linz |
| grpo.A.musvit40k.ft.s1.s0 | RL arm A: continued supervised training of MuSViT 40k s1 (40k -> 68k), the control | #138 | 280 | 68000 | linz |
| grpo.B.beat2.agerender.s0.s0 | RL arm B: GRPO on round C s0, truth-match reward, 3,000 steps | #138 | 3032 | 3000 | linz |
| grpo.B.musvit40k.ft.s1.s0 | RL arm B: GRPO on MuSViT 40k s1, truth-match reward, 2,000 steps | #138 | 2022 | 2000 | linz |
| grpo.C.beat2.agerender.s0.s0 | RL arm C: GRPO on round C s0, truth-match + bar-sum 0.05 + tie 0.05, 3,000 steps | #138 | 3032 | 3000 | linz |
| grpo.C.musvit40k.ft.s1.s0 | RL arm C: GRPO on MuSViT 40k s1, truth-match + bar-sum 0.05 + tie 0.05, 2,000 steps | #138 | 2022 | 2000 | linz |
| grpo.S.beat2.agerender.s0.s0 | RL arm S: supervised-loss only control of the RL loop, start model beat2.agerender.s0 | #138 | 3032 | 3000 | linz |
| grpo.S.musvit40k.ft.s1.s0 | RL arm S: supervised-loss only control of the RL loop, start model musvit40k.ft.s1 | #138 | 2022 | 2000 | linz |
| grpo.cw_bar0.025_tie0.1.musvit40k.ft.s1.s0 | RL sweep cell cw_bar0 (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 203 | 200 | linz |
| grpo.cw_bar0.1.musvit40k.ft.s1.s0 | RL sweep cell cw_bar0 (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 2324 | 2300 | linz |
| grpo.cw_lr1e-5.musvit40k.ft.s1.s0 | RL sweep cell cw_lr1e-5 (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 607 | 600 | linz |
| grpo.cw_lr3e-5.musvit40k.ft.s1.s0 | RL sweep cell cw_lr3e-5 (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 203 | 200 | linz |
| grpo.cw_lr3e-6_6k.musvit40k.ft.s1.s0 | RL sweep cell cw_lr3e-6_6k (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 2526 | 2500 | linz |
| grpo.cw_t1.2.musvit40k.ft.s1.s0 | RL sweep cell cw_t1 (GRPO arm C reward), start model musvit40k.ft.s1 | #138 | 102 | 100 | linz |
| grpo.cwd_bar0.025_tie0.1.musvit40k.ft.s1.s0 | RL sweep cell cwd_bar0 (GRPO arm C reward, alternative weighting), start model musvit40k.ft.s1 | #138 | 3334 | 3300 | linz |
| grpo.cwd_lr3e-5.musvit40k.ft.s1.s0 | RL sweep cell cwd_lr3e-5 (GRPO arm C reward, alternative weighting), start model musvit40k.ft.s1 | #138 | 506 | 500 | linz |
| grpo.cwd_t1.2.musvit40k.ft.s1.s0 | RL sweep cell cwd_t1 (GRPO arm C reward, alternative weighting), start model musvit40k.ft.s1 | #138 | 198 | 196 | linz |
| grpo.long.A.beat2.agerender.s0 | long RL stage, arm A: continued supervised training, same GPU time as C (#163), start model beat2.agerender.s0 | #112 | 69 | 262900 | linz |
| grpo.long.A.musvit40k.ft.s1 | long RL stage, arm A: continued supervised training, same GPU time as C (#163), start model musvit40k.ft.s1 | #136 | 63 | 46300 | linz |
| grpo.long.B.beat2.agerender.s0 | long RL stage, arm B: GRPO, truth-match reward (#163), start model beat2.agerender.s0 | #138 | 586 | 580 | linz |
| grpo.long.B.musvit40k.ft.s1 | long RL stage, arm B: GRPO, truth-match reward (#163), start model musvit40k.ft.s1 | #138 | 586 | 580 | linz |
| grpo.long.C.beat2.agerender.s0 | long RL stage, arm C: GRPO, truth-match + bar-sum + tie reward (#163), start model beat2.agerender.s0 | #138 | 586 | 580 | linz |
| grpo.long.C.musvit40k.ft.s1 | long RL stage, arm C: GRPO, truth-match + bar-sum + tie reward (#163), start model musvit40k.ft.s1 | #138 | 576 | 570 | linz |
| hero1.mix25.s0 | HERO 1 hedge: OLiMPiC share 25% (32,819 lines) | #140 | 2869 | 286900 | linz |
| hero1.mix50.s0 | HERO 1 hedge: OLiMPiC share 50% (16,438 lines) | #140 | 2997 | 299700 | linz |
| hero1.mix50.s1 | HERO 1 hedge: OLiMPiC share 50%, start 1 (00:35Z) | #140 | 2433 | 243300 | linz |
| hero1.mix50.s2 | HERO 1 hedge: OLiMPiC share 50%, start 2 (00:35Z) | #140 | 2447 | 244700 | linz |
| hero1.musvitcombo.s0 | HERO 1: with Kirill's damage (combination stack) | #140 | 3314 | 331400 | linz |
| hero1.musvitlmx.s0 | HERO 1 safety: plain LMX | #140 | 2958 | 294600 | linz |
| hero1.musvitplus.s0 | HERO 1 counted: MuSViT eyes, LMX-plus, all 136,749 lines | #140 | 3259 | 325900 | linz |
| hero1.musvitplus.s0.step_32000.grpo.s98 | GRPO smoke test from hero1.musvitplus.s0 step 32,000 (40 steps) | #138 | 42 | 40 | linz |
| hero1.musvitplus.s1 | HERO 1 counted | #140 | 3259 | 325900 | linz |
| hero1.musvitplus.s2 | HERO 1 counted | #140 | 3266 | 326600 | linz |
| hero1.musvitwide.s0 | HERO 1: decoder width 512 | #140 | 3103 | 310300 | linz |
| hwcheck.olimpic8k.lmx.s0 | hardware check run, LMX recipe on 8,000 OLiMPiC lines, 40k steps | #34 | 400 | 40000 | artemis |
| lmxp40k.ctrl.s0 | LMX control (8k OLiMPiC) | #131 | 400 | 40000 | linz |
| lmxp40k.ctrl.s1 | LMX control (8k OLiMPiC) | #131 | 400 | 40000 | linz |
| lmxp40k.plus.s0 | LMX-plus target (8k OLiMPiC) | #131 | 400 | 40000 | linz |
| lmxp40k.plus.s1 | LMX-plus target (8k OLiMPiC) | #131 | 400 | 40000 | linz |
| memtime.hel.full.none.mb1 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 0 | 0 | artemis |
| memtime.hel.lora.mb1 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 0 | 0 | artemis |
| memtime.hel.lora.mb2 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 0 | 0 | artemis |
| memtime.hel.lora.mb4 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 0 | 0 | artemis |
| memtime.hel.lora.mb8 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 0 | 0 | artemis |
| memtime3.hel.full.none.mb4 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 1 | 1 | artemis |
| memtime3.hel.lora.mb4 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | #34 | 21 | 200 | artemis |
| memtime3.hel.lora.mb8 | memory and speed test of the 7B model on hel (full or LoRA, micro-batch 1-8), a few hundred steps | - | 1 | 1 | artemis |
| musvit40k.frozen.s0 | MuSViT encoder, frozen | #136 | 400 | 40000 | linz |
| musvit40k.frozen.s1 | MuSViT encoder, frozen | #136 | 400 | 40000 | linz |
| musvit40k.ft.s0 | MuSViT encoder, fine-tuned | #136 | 400 | 40000 | linz |
| musvit40k.ft.s1 | MuSViT encoder, fine-tuned | #136 | 400 | 40000 | linz |
| rerun.olimpic8k.kernlmx.s4 | rerun of one format-comparison run (kern-LMX, start 4), 40k steps | #34 | 420 | 40000 | artemis |
| short.olimpic8k.kern.s0 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.kern.s1 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.kern.s2 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.kernlmx.s0 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.kernlmx.s1 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.kernlmx.s2 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 26 | 2000 | artemis |
| short.olimpic8k.lmx.s0 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.lmx.s1 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| short.olimpic8k.lmx.s2 | target-format check at 2,000 steps (kern / LMX / kern-LMX), 8,000 OLiMPiC synthetic lines | #34 | 20 | 2000 | artemis |
| sq40k.lmxv2.s0 | Square: Kirill's damage alone (plain LMX), 50/50 mix, MuSViT | #134 | 400 | 40000 | linz |
| sq40k.lmxv2.s1 | Square: Kirill's damage alone, start 1 | #134 | 400 | 40000 | linz |
| sq40k.plusold.s0 | Square: LMX-plus alone (old damage), 50/50 mix, MuSViT | #134 | 400 | 40000 | linz |
| sq40k.plusold.s1 | Square: LMX-plus alone, start 1 | #134 | 400 | 40000 | linz |
| stage1-data-recipe.mix.n4000 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 200 | 20000 | artemis |
| stage1-data-recipe.olimpic-syn.n2000 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 100 | 10000 | artemis |
| stage1-data-recipe.olimpic-syn.n4000 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 200 | 20000 | artemis |
| stage1-data-recipe.olimpic-syn.n8000 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1-data-recipe.olimpic-syn.n8000.s1 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1-data-recipe.olimpic-syn.n8000.s2 | stage 1 data recipe, 2,000-8,000 lines of OLiMPiC synthetic (and one GrandStaff mix), 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1b.pdmx.n16000.s0 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n16000.s1 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n16000.s2 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n32000.s0 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n32000.s1 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n32000.s2 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n8000.s0 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n8000.s1 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1b.pdmx.n8000.s2 | stage 1b: small SMT on 8,000/16,000/32,000 clean PDMX piano lines, 40k steps | #32 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.page.s0 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.page.s1 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.page.s2 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.pagetext.s0 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.pagetext.s1 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1c.pdmx.n8000.pagetext.s2 | stage 1c: PDMX piano lines (8,000) with page-style scan damage (page or page+text), 40k steps | #33 | 400 | 40000 | artemis |
| stage1n-asconv.olimpic-syn.n8000 | stage 1 data recipe, OLiMPiC synthetic 8,000 lines, 40k steps, converted target (small SMT, no encoder change) | #28 | 400 | 40000 | artemis |
| stage1n-asconv.olimpic-syn.n8000.s1 | stage 1 data recipe, OLiMPiC synthetic 8,000 lines, 40k steps, converted target (small SMT, no encoder change) | #28 | 400 | 40000 | artemis |
| stage1n-asconv.olimpic-syn.n8000.s2 | stage 1 data recipe, OLiMPiC synthetic 8,000 lines, 40k steps, converted target (small SMT, no encoder change) | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe-seeds.mix.n8000.s1 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe-seeds.mix.n8000.s2 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe-seeds.olimpic-syn.n8000.s1 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe-seeds.olimpic-syn.n8000.s2 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe.grandstaff.n2000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 100 | 10000 | artemis |
| stage1n-data-recipe.grandstaff.n4000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 200 | 20000 | artemis |
| stage1n-data-recipe.grandstaff.n8000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe.mix.n2000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 100 | 10000 | artemis |
| stage1n-data-recipe.mix.n4000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 200 | 20000 | artemis |
| stage1n-data-recipe.mix.n8000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| stage1n-data-recipe.olimpic-syn.n2000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 100 | 10000 | artemis |
| stage1n-data-recipe.olimpic-syn.n4000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 200 | 20000 | artemis |
| stage1n-data-recipe.olimpic-syn.n8000 | stage 1 data recipe, normalised kern target, 2,000-8,000 lines of GrandStaff, OLiMPiC synthetic or both, 10k-40k steps | #28 | 400 | 40000 | artemis |
| tup40k.ctrl.s0 | control (round C recipe) | #133 | 400 | 40000 | linz |
| tup40k.ctrl.s1 | control (round C recipe) | #133 | 400 | 40000 | linz |
| tup40k.hidden.s0 | tuplet numbers hidden | #133 | 400 | 40000 | linz |
| tup40k.hidden.s1 | tuplet numbers hidden | #133 | 400 | 40000 | linz |
| tupheavy40k.s0 | tuplet-heavy mix (36% tuplet lines) | #133 | 400 | 40000 | linz |
| tupheavy40k.s1 | tuplet-heavy mix (36% tuplet lines) | #133 | 400 | 40000 | linz |
| v2_40k.s0 | Kirill's new scan damage | #134 | 400 | 40000 | linz |
| v2_40k.s1 | Kirill's new scan damage | #134 | 400 | 40000 | linz |
