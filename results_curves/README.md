# results_curves: scores per weight, every eval result, prediction index

Snapshot 2026-12-01 about 09:30Z. Every score is OMR-NED (lower is better) from the frozen scorer; the fingerprint is in the `harness_hash` column. Scores with different fingerprints are not comparable.

- `curves.json`: per kept weight scores of the hero runs on three sets, `{run: {set: [[step, omr_ned], ...]}}`. Written by `ops/curve_watch.py` while the hero runs trained; the watchers were still scoring later weights at the time of this snapshot, so late steps may be missing. One decode per weight (greedy, start 0 of the decode).
- `curves_flat.csv`: the same as `run,step,set,omr_ned`.
- `eval_results.csv`: one row per result file under `data/eval/results/<model>/` (738 files): model, set, tier, omr_ned, 95% interval (over songs for OLiMPiC sets), number of lines (`n_lines` is the `n_pages` field of the result; for the page-level sets it counts pages), number of lines replaced by an empty placeholder, number of random starts and the start label, scorer fingerprint, ground-truth fingerprint, time scored, and the file name. A file name ending `.rescore-<time>-<hash>.json` is a re-score of the same predictions under a newer scorer fingerprint. The label `s1`, `s2` in a file name is the random start; no label is start 0.
- `predictions_index.csv`: one row per model and set for every prediction folder copied to the lab folder: model, weight step, set, path, number of files, sha256 of the sorted list of file names, whether the token file exists, whether the model has a result in `eval_results.csv`.

The per-line scores are in the result files themselves, under the key `pages` (`page_id`, `ed` = edit distance, `gt_numsyms`, `numsyms`, `errors` by class); they are not repeated here.

Notes on `predictions_index.csv`: `n_files` counts every entry in the set folder, so folders written by the decoder with a hidden helper file (`.src`) read one higher than the line count. Rows marked "tokens only" have the token file (`<set>.jsonl`, one JSON per line, key `lmx` or `ekern`) and no MusicXML folder. `transcoda-59M-tuning` holds one JSON per line from the Transcoda program. The prediction files are in `/data/nfs/datasets/historical-omr/runs/<model>/pred/` (group cs2); they are not in git.
