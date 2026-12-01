# P6 E5: re-fit the x head on the fine-tuned trunks (does the trunk carry x, separately from head convergence?)

Written 2026-12-01 03:42Z (real UTC), before E4 or E1 results exist (E4 at 4k of 10k steps; E1 at 8.5k of 40k). Reason: the heads
inside training learn slowly (AdamW lr 1e-4; train-mode L1 at 4k steps: ruler-ft ~37 px, ctrl-ft ~127 px, while a probe fitted with
lr 1e-3 on frozen round C states reached 26 px). A head that has not converged would make E3/E4 negative for the wrong reason.

## Hypothesis (falsifiable)
A head re-fitted (E2 probe recipe) on the frozen trunk of each E4 ruler-ft model locates notes better than the same re-fit on the
ctrl-ft trunk (held-out L1 lower by > 3 px in all 3 starts), and the x-consistency rerank with the re-fitted ruler-ft heads lowers tuning
OMR-NED vs #53 by more than 0.005 (mean over 3 starts).

## Method
- Trunks: E4 ruler-ft-sK and ctrl-ft-sK last.pt (10k steps), K = 0, 1, 2.
- Re-fit: scripts/probe_states.py (same 9,752 lines, 2 augmented copies, same seeds) + scripts/probe_train.py (Adam 1e-3, 20 epochs,
  batch 4096, val = probe_val lines) — exactly E2's recipe, only the trunk differs.
- Held-out x error: scripts/heldout_x.py with the re-fitted head (200 e1_heldout lines; clean and augmented).
- Rerank: scripts/xrerank.py on the ORIGINAL round C n-best, x^ from the re-fitted head on its fine-tuned trunk (scripts/tf_xpred.py),
  w chosen on SMB per arm (same grid), tuning scored once. Same decision rule as E2/E4 (margin 0.005, 3 starts same sign, song-bootstrap
  CI excludes zero, non-tuplet not worse).
- Also reported: scan diagnostics (scripts/xdiag.py) for every head (in-training head vs re-fitted head).

## Really tested
The re-fitted ruler-ft head reaches < 16 px held-out; otherwise the question "does accurate x help reranking" stays open (Under-powered).

## Cost
pippi CPU: probe states 6 trunks x ~4 min (48 procs), probe fits ~1 min each, teacher forcing 6 x ~4 min. About 1 h.

## This does not test
Training-time effects (E1), heads on other layers, other penalties.
