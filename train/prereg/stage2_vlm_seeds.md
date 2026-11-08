# Stage 2: two more seeds of the better 7B row (Qwen2.5-VL-7B-Instruct, LMX targets)

Written 2026-11-08T07:26:13Z, before these runs exist. Issue #34. Audit 11-08 (via the Manager): the 7B-versus-SMT direction is reportable at n=1; the ranking among the 7B rows is not.
## Runs (2)
Qwen/Qwen2.5-VL-7B-Instruct, LoRA, LMX targets, olimpic-synthetic-lmx, 8,000 lines, 2,000 steps, seeds 1 and 2 (seed 0 exists: 0.2385), Linz H100, decode batch 4, 8 h limit each. Run names vlm.a3.lmx.s1, s2.
## Reading
OMR-NED on OLiMPiC scanned tuning-dev, lower is better; report mean and sd over 3 seeds next to the SMT LMX row (0.3376, n=5) with the 2,000 against 40,000 steps difference stated. Budget about 6.5 H100-h per run, 13 H100-h of the 320 GPU-h cap. Also one decode-only check (about 1 GPU-h): the first 624 pages of vlm.a3.lmx.s0 re-decoded at batch 4 and compared with the batch-16 text.
