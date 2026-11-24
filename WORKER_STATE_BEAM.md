# WORKER_STATE_BEAM (task P2, beam decode)
Done: train/beam_decode.py (beam_decode, blocked_tokens; KV-cache step, per-page beams as batch), predict_smt.py decoder_and_suffix()
(env OMR_DECODE_BEAM=<n>, optional OMR_DECODE_REPEAT_GUARD=1, OMR_DECODE_LP=<x>; output pred/<eval_set>.<tier>.beam<n>[.rg].jsonl),
tests/test_beam_decode.py (written first; first run: 5 failed, ModuleNotFoundError/AttributeError).
Final: `CUDA_VISIBLE_DEVICES='' PYTHONPATH=train:. .venv-gpu/bin/python -m pytest -q tests/test_beam_decode.py tests/test_decode_kv.py` -> 6 passed.
Not done: score() reads only the plain greedy file name, so a beam file must be scored by copying/renaming in a scratch run dir (or a score
variant); not built. No GPU run, speed not measured (beam decode is per page, not batched across pages).
