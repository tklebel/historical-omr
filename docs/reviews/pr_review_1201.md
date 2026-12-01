# Review of the three open colleague PRs: #159, #147, #145 (2026-12-01)

Written for Ruggero, who decides what goes into main. Worker review, no GPU, no file of main changed. Each PR was read through `gh`/`git show` and checked out detached in a scratch worktree (removed afterwards). Compile check: every changed .py file parses. Run checks: `--help` and the unit tests where the project .venv allows; the project .venv has torch and pytest but no `transformers`, so `train/train_smt.py` and anything importing it could not be imported here (VERIFIED: ModuleNotFoundError). Hussam's environment on NFS is permission-denied for this account. Anything about those files below comes from reading the diff.

Frozen-file check against main (VERIFIED with `git diff --name-only HEAD...pr/N`): none of the three PRs touches `eval/harness.py`, anything under `data/eval`, `ir/`, the three converter files in `CONVERTER_FILES`, or `harness_hash` inputs. The only file under `train/` that the running jobs execute and that a PR edits in place is `train/train_smt.py` (#159). `train/beam_decode.py` is edited by #145 and conflicts with main (below). The Linz jobs run from their own synced code tree, so a merge does not change a job already running there; it would change the next resync or a resume.

Short table (one line each; details below):

| PR | Who | Lines | Touches frozen | Runs | Recommendation |
|---|---|---|---|---|---|
| #159 | Hussam | +1,406 / -5, 16 files | no (but edits `train/train_smt.py`) | scripts compile; `train_smt.py` not importable here; combined patch never run | accept after named fixes |
| #147 | Tim | +2,813, 34 files, all under `results/hack53_barsum/` | no | scripts are a record: they read Tim's own NFS paths | accept as is, as a results record |
| #145 | Alina | +1,460 / -3, 11 files | no (but conflicts with main in `train/beam_decode.py`) | `--help` of all four entry points works; 22 reward tests pass | hold, as Ruggero said |

## #159 (Hussam): text co-training, protected decoder, re-ranking, lab scoring scripts

PR head e8777c16, one commit on base 9bd83692, 153 commits behind main. A trial merge (`git merge-tree`) is clean. The description calls it a draft "for reading and reuse, not for merge yet".

**What it changes.**
- `train/train_smt.py` (+164/-5): new flags `--text-data`, `--text-every`, `--text-batch` (a decoder-only text step after every N picture steps, cross-attention output zeroed), and `--freeze-decoder-steps`, `--pretrained-lr` (the tensors loaded by `--init-decoder` frozen for N steps, or at their own learning rate). The optimizer is now built from an explicit group list even without the new flags (same single group, same lr). Manifest gains `protect`, `text_cotrain`, `text_steps`, `text_tokens`; resume refuses if these differ from the command line.
- `train/train_textdec.py` (+419, new): builds text-only data folders and trains the decoder alone (`build`, `train`). Entry points are the two subcommands.
- `train/textdec_leak.py` (+105, new): leak check of the text corpus against `data/firewall/eval_grams.json` (that file exists on main).
- `ops/rerank155/` (decode_nbest.py, rerank.py, score_hyps.py, repro.sh): n-best beam decode with the text model's log-probability, then rerank with weights chosen on one half of the lines and read on the other half.
- `jobs/lab155/` (9 files): the launchers and scoring scripts as run on the lab cards.

**Frozen / live code.** Not frozen, not in `harness_hash`. But `train/train_smt.py` is the entry point of every hero run and is imported by the decode scripts (`HEIGHT`, `load_image`, `model_for`). With none of the new flags set the behaviour should be the same: the explicit single group has the same `lr`, `zero_grad(set_to_none=True)` is already used in the picture step (so frozen tensors keep `grad None`), and the saved text step counters survive a resume. That is read, not run. The manifest and `code_md5` change on merge, so a resume of a running hero run after a resync would record new code identity. Not checked: whether any watcher compares `code_md5` on resume.

**Does it run.**
- All 16 files parse (VERIFIED).
- `train/train_smt.py --help`, `train/train_textdec.py --help`, `ops/rerank155/decode_nbest.py --help`: fail with `No module named 'transformers'` in the project .venv (environment, not a PR defect; the SMT checkout under `data/raw/git/smt` needs it).
- `ops/rerank155/rerank.py`, `score_hyps.py`, `jobs/lab155/score_cells.py`: read `data/eval/olimpic-scanned/manifest.jsonl` relative to the current folder at import, so they fail outside the repo root; `evalx.py` fails with an IndexError without arguments (no `--help`). None of these use argparse.
- The description says: the two `train_smt.py` patches "compile, but have not been run together"; no tests added; CI not run. Confirmed by reading: there is no test of the new code.

**Correctness and hygiene.**
- Hard-coded paths: `jobs/lab155/*` and `ops/rerank155/*` point into `/data/nfs/hussam/textdec/...`, a private env under `/data/nfs/hussam/envs/`, and `/data/nfs/datasets/historical-omr` (stated in the README of `jobs/lab155`). `train/train_textdec.py` defaults the corpus to `/data/nfs/hussam/lmx-corpus/corpus` (overridable with `OMR_LMX_CORPUS`); `decode_nbest.py` hard-codes the text model weights path `LM_PATH`. These do not run for anyone else without edits.
- `ops/rerank155/score_hyps.py`: three bare `except Exception:`. Two turn an unparseable prediction into an empty score (which is then scored as all-wrong, a reasonable choice but silent), one turns an unparseable truth file into an empty score and relies on the next `assert len(list(gt.parts))` to stop. The bar-length step silently returns empty lists on failure, which makes that hypothesis look "all bars invalid". Add a counter printed at the end.
- No secrets, no API keys (grep for key, token, netrc, password: none). `autoscore.sh` writes an `EXIT_CODE 0` line into a decode log by itself when the prediction file has rows, so the marker no longer proves the decode exited cleanly; fine for a lab script, not for main.
- Results are written under Hussam's NFS run folders, not into tracked data folders. No result files in the PR.
- Idempotence: `rerank.py` and `score_hyps.py` rewrite their outputs; `evalx.py decode` and `score` write into the run folder. No temp-and-rename.
- `train_smt.py` text step: `TextLines` checks vocabulary size and sha256 against the run's vocabulary and refuses on mismatch (good). Text batches are seeded by `(seed, 1_000_003, epoch)` so a resume replays them.

**Numbers.** The PR description contains no result numbers, only "reproduces the stored greedy scores exactly" (not re-run here, needs his env). His score files exist and match what the decoder review of this morning read: `/data/nfs/hussam/textdec/runs/pretrain.a1.s0/score_tuning.json` 0.1727, `a1.s1` 0.1861, `a3.s0` 0.1770, `a3.s1` 0.1760 (VERIFIED again). None is in `data/eval/results`.

**Overlap with main.** Main already carries three scripts that do the same jobs: `ops/beam_nbest.py` (n-best decode; `rerank155/decode_nbest.py` differs by also storing the text model's log-probability and decoding each line alone in fp32), `ops/beam_rerank.py` (the bar-sum rule on LMX tokens via `tim_share`), and the not yet tracked `ops/text_rerank.py` (Hussam's frozen weights on top of the pick's n-best, written by the decode-experiments worker). `rerank155/rerank.py` is a third implementation of the same bar rule, on MusicXML bar lengths. Hussam's code is the origin of the text-scorer idea, so keep it as the reference, but the experiments on the pick use the main versions.

**Recommendation: accept after named fixes.** (1) Split `train/train_smt.py` from the rest: either run the merged file once (a 200-step smoke test with both patches and with neither) and add a small test, or leave the training patch on its branch, because none of the text-pretraining arms helped and the live entry point should not change for a null result. (2) Move `jobs/lab155` and `ops/rerank155` into a clearly named lab folder and say in the README that paths are Hussam's. (3) Count and print the silent parse failures in `score_hyps.py`. (4) Rebase on main.

## #147 (Tim): bar-sum rescoring of the beam, issue #53

PR head bfe910e6, two commits on main's history, trial merge clean. Adds only `results/hack53_barsum/` (34 files: 3 `results.json`, 3 `results.md`, a README, scripts). `results/` is already a tracked folder on main (hackathon tables), so this is not a data folder. No harness, converter, record or `train/` file touched.

**What it contains.** Scripts and generated tables for: round C n=3 on OLiMPiC scanned tuning (`roundc/`), the same starts on SMB dev2 (`smb/`), MuSViT 40k two starts (`musvit/`), and the first exploratory s0 run (`s0_first_run/`). The rule is in `s0_first_run/select.py`: among the beam-8 hypotheses with the bar count of the top-1, take the one with the largest share of bars whose every staff length equals the expected bar length, ties by log-probability.

**Frozen / live.** Nothing. The PR adds no code that main or a running job imports.

**Does it run.** Not from the repo. The scripts are the record of what ran on Tim's NFS area: they read `/data/nfs/tims/historical-omr-errors/...` (code copies, checkpoints, manifests, an env), `musvit/scripts/fetch.sh` copies checkpoints from Linz scratch by `scp`, `aggregate.py` reads another `select.py` from Tim's folder, and `s0_first_run/boot.py` `exec`s a file from Tim's folder. The raw decodes and scored hypotheses (about 60 MB) are off git ("ask Tim", README). `analyze.py` and `select.py` need arguments and the off-git files; `--help` is not supported (they raise IndexError or FileNotFoundError). This is stated honestly in the README, but nobody else can rerun it without Tim's tree.

**Correctness.** Bare `except Exception` blocks in the scorers: parse failure of a hypothesis becomes an empty score (the line is then scored against the truth as a miss, counted in "score errors", which the tables report as 0), and `consensus_pairs.py` re-raises for the truth file but not for predictions. Those are deliberate and counted. Results are not written into tracked data folders. `select.py` is copied four times (`musvit`, `smb`, `s0_first_run`, `roundc` via `sel_common.py`): same file, risk of drift but no bug found.

**Numbers against result files** (VERIFIED against `data/eval/results`, OMR-NED, tuning tier):
- Greedy baselines match the stored scores: round C s0 0.1967 (`beat2.agerender/olimpic-scanned.tuning.json`), s1 0.1998 and s2 0.2164 (`beat3.agerender/olimpic-scanned.tuning.s1.json`, `.s2.json`; Tim's re-decode reads 0.1997 and 0.2163, differences below 0.0002); SMB dev2 greedy 0.1641 / 0.1716 / 0.1762 (`beat2.agerender/smb-dev2.tuning.json`, `beat3.agerender/smb-dev2.tuning.s1.json`, `.s2.json`); MuSViT 40k 0.2096 and 0.1752 on OLiMPiC (`musvit40k.ft/olimpic-scanned.tuning.json`, `.s1.json`), 0.1348 on SMB dev2 for the first start.
- Beam top-1 of round C s0: Tim 0.1877, main's `decode.beam8.beat2.agerender.s0` 0.1878.
- The reranked numbers of the PR (0.1743 / 0.1748 / 0.1919, mean 0.1803; SMB mean 0.1574) are not in `data/eval/results`; they are scored in Tim's folder only.
- The PR body and `roundc/results.md` agree (greedy 0.2042 to 0.1803, difference -0.0239, interval [-0.0306, -0.0178]).
- Self-description: "Not audited. Section 11 review still to do", "no ledger rows", s0 is the exploratory run reused in the n=3, and "not a result until the owner scores it". These caveats are correct and should stay on every use of the numbers.

**Overlap with main (the question asked).** Main has the same rule in `ops/beam_rerank.py` (variant `barsum`, docstring "Tim's rule, issue #53"), imported at 007da913. It is the same idea, not the same code: Tim's `select.py` computes bar lengths from the MusicXML after conversion, so it needs all eight hypotheses converted and scored; main's version computes them from the LMX tokens through `ops/lmx_rewards_145.py` and needs no conversion. The two give different numbers on the same models, which is worth knowing before either is quoted as "the #53 rule":

| model, set | Tim (#147) rerank | main `decode.beam8rerank.*` |
|---|---|---|
| round C s0, OLiMPiC tuning | 0.1743 | 0.1730 |
| round C s0, SMB dev2 | 0.1516 | 0.1444 |
| musvit40k.ft.s1, OLiMPiC tuning | 0.1561 | 0.1470 |
| musvit40k.ft.s1, SMB dev2 | 0.1126 | 0.1064 |

For the two MuSViT rows, the beam top-1 already differs (0.1730 vs 0.1695 on OLiMPiC, 0.1235 vs 0.1192 on SMB), so part of the gap comes from the n-best decode, not from the rule. The reason was not traced. The direction and size of the gain agree. So #147 does not duplicate main's code; it is the independent original measurement with a larger n (round C n=3, SMB n=3, bootstrap intervals), and main's code is a faster reimplementation whose numbers on the same checkpoints are lower by 0.001 to 0.009.

**Recommendation: accept as is, as a results record.** Optional one-line README addition: scripts are a record, they do not rerun outside Tim's folder, and the tables differ from the main-tree rerank by up to 0.009 for the reason above. The auditor still has to close #53.

## #145 (Alina): GRPO with verifiable music rules, issue #138

PR head 258afbe6, 8 commits (including a merge of main at PR #139). Eleven files: `train/lmx_rewards.py` (+298), `train/grpo_smt.py` (+373), `train/grpo_gate.py` (+229), `train/grpo_arm_a.py` (+79), `train/sample_decode.py` (+42), `train/beam_decode.py` (+11/-1), `ops/lmx_rule_rates.py` (+51), `tests/test_lmx_rewards.py` (+240), `tests/test_grpo.py` (+120), plus small edits to `tests/test_init_decoder_partial.py` and `tests/ci_fast_tests.txt`.

**What it changes.** Entry points: `train/grpo_smt.py` (training, arms B and C; model rebuilt from the start run's manifest), `train/grpo_gate.py sample|pick` (gate 2 and the rerank control), `train/grpo_arm_a.py` (plans the equal-GPU-time control), `ops/lmx_rule_rates.py`. Reward rules run on LMX tokens, ignoring LMX-plus direction marks.

**Frozen / live.** Nothing in `harness_hash`. It edits `train/beam_decode.py`, which main's decode scripts import; the edit is a new keyword argument defaulting to the old behaviour plus a new function. `grpo_smt.py` only reads `eval/harness.py` to hash it into the manifest. Nothing else in `train/` that jobs import is edited. The Linz long RL runs (#163) use their own tree on branch `exp/grpo-long`, not main.

**Conflict with main (named fix).** `git merge-tree` reports a content conflict in `train/beam_decode.py`. Main already added an n-best path in 007da913 (`_beam_one(..., nbest=True)` returning a list of tuples, and `beam_decode_nbest`). #145 added a different one (`_beam_one(..., all_hyps=True)` returning tensors, and `beam_candidates`). Both edit the same lines of `_beam_one`. Only one can stay; `grpo_gate.py` and `tests/test_grpo.py` call `beam_candidates`, main's `ops/beam_nbest.py` calls `beam_decode_nbest`.

**Second copy of the reward code.** `ops/lmx_rewards_145.py` on main is byte-identical to this PR's `train/lmx_rewards.py` (VERIFIED with `diff`; 298 lines). Main's `ops/beam_rerank.py` and `ops/text_rerank.py` import it. So Alina's rule code is already used on main for the picked model's rerank, under a different path. Accepting the PR would give two identical copies; one must be removed or made an import of the other, otherwise they drift.

**Does it run.**
- `train/grpo_smt.py --help`, `train/grpo_gate.py --help`, `train/grpo_arm_a.py --help`, `train/sample_decode.py --help`: exit 0 in the project .venv (VERIFIED). They import `transformers`-dependent code only inside the run path.
- `tests/test_lmx_rewards.py`: 22 passed, 2 skipped (VERIFIED, CPU, 0.2 s). The two skips need data that is not in a bare worktree.
- `tests/test_grpo.py`: 5 passed, 4 failed here with ModuleNotFoundError (no `transformers` in the project .venv). The PR says the same four pass in an environment that has it; not re-run here.
- `ops/lmx_rule_rates.py train` run on the 14,390 true scores of `olimpic-synthetic-lmx`: bar_sum 0.027, key_natural 0.038, key_redundant 0.038, tie_pitch 0.015, slur_same 0.082 (VERIFIED). Matches the description exactly.
- The CUDA path and the step time were not run by the author at the time of writing; since then the GRPO sweep and the #163 long runs have run on the same code (STATE, DECISIONS of tonight).

**Correctness.** No bare excepts, no secrets, no hard-coded NFS paths in the new files (the paths in the repo-wide grep belong to older files). Output goes where `--out` says, never into a tracked data folder; `grpo_gate.py` makes `pred/` in the run folder (it had crashed on that before the fix). Stopping rules (KL above a limit, drift of note counts) are in the loop. Not idempotent: `grpo_smt.py` appends to `metrics.jsonl` and resumes are not described. The edit to `tests/test_init_decoder_partial.py` rewrites how it sets an environment variable so later tests are not poisoned; it is a test-only change.

**Numbers against result files.** The description's only score is the stored tuning answers of `beat1.agepaper.s0`, 0.2249: matches `data/eval/results/beat1.agepaper/olimpic-scanned.tuning.json` (VERIFIED, 0.2249). The per-rule table (346 of 1,396 lines flagged by the bar rule, etc.) was not re-run; its false-alarm companion table was (above). **The description is out of date in one respect**: it says "No GPU run yet". Since then the sweep of 2026-12-01 found no GRPO cell that beats equal-time continued training (best cell 0.1678 against control 0.1680, from DECISIONS 00:25Z and 03:10Z), and the long run #163 is queued. Nothing in the PR claims a gain, so there is no number to contradict, but the PR text should say that.

**Overlap with main.** Described above: the reward code is already on main as `ops/lmx_rewards_145.py`; the n-best function collides with main's. The GRPO training files (`grpo_smt.py`, `grpo_gate.py`, `grpo_arm_a.py`, `sample_decode.py`) exist only here and on branch `exp/grpo-long`.

**Recommendation: hold**, as Ruggero decided at 09:20Z, until the long RL runs (#163) say whether the reward curve keeps going up. When he accepts, first: resolve `train/beam_decode.py` against main (keep one n-best function and point `grpo_gate.py` at it), replace the duplicate `ops/lmx_rewards_145.py` by an import of `train/lmx_rewards.py` (or the reverse), update the PR text with the sweep result, and run `tests/test_grpo.py` in an environment that has `transformers`.
