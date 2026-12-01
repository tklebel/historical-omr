# Hussam's text-decoder lab scripts (issues #142, #155)

These scripts run only on the lab network. They read `/data/nfs/hussam/...` and `/data/nfs/datasets/historical-omr`, a private environment, and the text model weights path hard-coded in `rerank155/decode_nbest.py`. They are kept as a record and as the reference for the text-scorer idea; they do not run for anyone else without edits.

- `jobs_lab155/`: launchers and scoring scripts as run on the lab cards.
- `rerank155/`: n-best decode with the text model log-probability, re-ranking, and scoring. `score_hyps.py` now counts and prints the candidates it had to score as empty (unparseable prediction, failed bar-length step, unparseable truth) and writes the flags into each output row.

Experiments on the picked model use `ops/beam_nbest.py`, `ops/beam_rerank.py` and `ops/text_rerank.py`.
