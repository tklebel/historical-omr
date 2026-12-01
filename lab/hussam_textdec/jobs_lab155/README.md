# Lab-card scripts for issues #142 and #155

Copies of the scripts that ran on the lab cards (NFS: /data/nfs/hussam/textdec). Paths inside them are the NFS paths.

- `cell142.sh`, `cell142b.sh`: one #142 picture run (train, then greedy decode of OLiMPiC tuning). `cell142b.sh` adds CODE, LINES, KEEP, EXTRA.
- `run_train_smt.py`: runs train_smt.py with a fallback for sources that exist only as `<name>-lmx` on NFS.
- `check142.py`: CPU dry check of the line counts each arm draws.
- `autoscore.sh`, `convert_direct.py`, `score_cells.py`: scoring on OLiMPiC tuning (musicdiff, then eval.harness._ned), with the tuplet / other split.
- `evalx.py`: decode and score on smb-dev2 and olimpic-drawn; remaps the smb-dev2 manifest paths to the shared folder and checks each image sha256.
- `../rerank155/`: n-best beam decode and re-ranking with the text decoder and the bar rule (#155 variant 3).

The `train/train_smt.py` patches (text co-training, protected decoder) are not in main. They sit on branch `hussam/train-smt-text-cotrain` (the two patches were never run together, and no text arm helped). `train/train_textdec.py` and `train/textdec_leak.py` stay in `train/`.
