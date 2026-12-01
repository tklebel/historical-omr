# cs2omr-dev-checkpoint on the IMSLP Piano Scores leaderboard (2026-12-01)

Status: predictions and the submission file are ready; the Space refused the programmatic upload, so the score is NOT known yet. Ruggero's request: "should we get a score on the IMSLP-Piano-Scores-leaderboard? call it cs2omr dev checkpoint or something".

## What was run
- Images: gated HF dataset guangyangmusic/IMSLP-Piano-Scores (32 pages, one parquet). Gate was already open for the ruggsea account. Copied to `/data/nfs/datasets/historical-omr/eval-external/imslp-piano-32/` (`images/NN.png`, `index.csv` with position, HF index, sha256). Dataset order = parquet row order = HF `index` 1..32.
- Space check: app.py and src/envs.py read again 2026-12-01. Format unchanged from 2026-10-11: one JSON list of raw MusicXML strings, length must equal the private set (32), written as 0.xml..31.xml, scored by `musicdiff --ml_training_evaluation`, score = `df.iloc[-2].iloc[-1]`, daily limit 5. Space last modified 2026-01-18. The Space moved to the owner name guang-yang (old name redirects).
- Cutter: homr 0.7.1 staff finder (fp16 segnet, GPU) through `ops/page_reader.py find`. 32 of 32 pages found systems, 166 systems in total, 0 pages without systems. (On mokosh the finder fails on missing cuDNN, so the finder ran on artemis GPU 2 with the cuDNN libraries of `.venv-gpu` on LD_LIBRARY_PATH.)
- Reader: `train/runs/hero1.mix50.s0.avgB/last.pt` (start 0, averaged weights B, 93,978,317 parameters, sha256 be49424d...), beam 8 with the bar-sum rerank per system crop, `ops/page_reader_beam.py` (branch exp/page-reader, commit e24574d5), mokosh GPU 0. All 166 systems converted, 32 of 32 pages joined.
- Reset: `lab/tims_overnight/voice_reset/voice_reset.py` on the joined pages. 12 pages changed (57 bars), 7 pages could not be parsed by the reset and passed through unchanged.
- Check: all 32 files parse with lxml-free ElementTree and with music21 (0 failures, 860 measures in total, shortest page 10 measures).
- Submission file: `data/eval/results/cs2omr-dev-checkpoint.imslp-piano-32/submission.json`, 32 strings, 2,857,964 bytes, sha256 d8a38aac...e33772 (full values and paths in `manifest.json` in the same folder; the folder is under the untracked data directory).

## Submission
One programmatic attempt with gradio_client and the ruggsea HF token, parameters Model Name `cs2omr-dev-checkpoint`, Hub ID empty, Parameters 0.094. Answer: "Please login with Hugging Face to submit (Click the button on the top)". The Space needs the browser OAuth login. No second attempt made. Whether the refused call used one of the 5 daily slots is not known (the app writes the quota entry only after the login check).

Browser steps for Ruggero (about 2 minutes):
1. Open https://huggingface.co/spaces/guang-yang/IMSLP-Piano-Scores-leaderboard, tab "Submit & Evaluate".
2. Click "Sign in with Hugging Face", log in as ruggsea, authorise.
3. Upload `/data/nfs/ruggsea/historical-omr/data/eval/results/cs2omr-dev-checkpoint.imslp-piano-32/submission.json`.
4. Model Name `cs2omr-dev-checkpoint`; Model Hub ID empty; Parameters (Billion) 0.094.
5. Press "Start Evaluation". The score appears in the log box and in `results.csv` of the dataset guangyangmusic/IMSLP-Piano-Scores-leaderboard-results.

## Table before our entry (read 2026-12-01 through the Space, 55 rows; lower is better)
| Rank | Model | OMR-NED |
|---|---|---|
| 1 | Tanin | 0.1232 |
| 2 | Tanin_V1 | 0.1271 |
| 3 | copista-28m-1.3.4 | 0.1643 |
| 4 | NSOMR-AR8-A2-SB | 0.1991 |
| 5 | copista-2m-1.3.4 | 0.2200 |

## Caveats
- One system, one start (start 0), 32 pages: a page-level fresh-data number with a wide interval, not an audited result.
- The leaderboard metric is musicdiff's OMR-NED on the hidden truth, not our frozen harness; the two are not comparable number for number.
- One look at the hidden set per system: no tuning on the score. Our model is a dev checkpoint trained on synthetic and rendered scores plus OLiMPiC lines, read page by page through a homr cutter.
- The Tanin rows (0.1232, 0.1271) are the undocumented entries noted in docs/reviews/sota_landscape_1201.md.
