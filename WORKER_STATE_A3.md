# A3 worker state (train/train_vlm.py, rows A3 / A3b)
Plan: train/train_vlm.py (train + `decode` subcommand), tests/test_train_vlm.py (tiny random Qwen2.5-VL, CPU), jobs/gsc1/vlm_*.sbatch (not submitted).
Decisions: full mode = bf16 params + fp32 master (or --master none = stochastic rounding); LoRA r64 on LLM linears; --batch = lines per optimizer step (16, same lines/step as SMT), --micro-batch for memory; scoring reuses train/predict_smt.py score (reads manifest target + pred jsonl).
Status: peft install, tokenizer download next.
Status: train_vlm.py + tests/test_train_vlm.py written; running tests (CPU).
Status: tests pass (8). Mutation of label mask fails test. Next: measure token lengths, write sbatch + plan, commit.
Done: code, tests (8 pass, mutation of label mask fails test), jobs/gsc1/vlm_train.sbatch + vlm_requirements.txt. Committed. Nothing submitted. Measured (real Qwen tokenizer, 8000 lines): kern answer BPE mean 452 max 1428; lmx mean 523 max 2010; image tokens mean 376 max 747.
