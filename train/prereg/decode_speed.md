# EXP: decode speed, KV cache against the old loop (no training)
Hypothesis: the KV-cache decode with dropping of finished rows (train/fast_decode.py) gives the same predicted tokens as the old loop (train/predict_smt.py decode_slow) on a fixed 480-line sample of olimpic-scanned tuning with checkpoint stage1n-asconv.olimpic-syn.n8000 in bf16 (mismatching lines counted and reported), and reads at least 2x more lines per GPU-hour.
Metric: lines per GPU-hour, old and new, same card (artemis GPU 3, L40S), same batch 48; count of lines whose token sequence differs. No score is claimed.
Budget: under 1 GPU-h. Kill: if more than 2% of lines differ, report the mismatch and keep the old loop for scored runs until the cause is found.
