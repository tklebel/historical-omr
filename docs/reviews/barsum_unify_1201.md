# One bar-sum rule for the re-rank and the RL reward (2026-12-01)

Ruggero, 2026-12-01: "we shouldn't have two different logic for barsome ... find the best most complete better for re ranking and training because I guess summing up the bar is one logic thing that should be the same between RL and team thing".
Worker `barsum`. No GPU, no decode, no training. Frozen scorer `eval/harness.py` and `data/eval` untouched; new result folders only.

Question: do the notes of each measure add up to the length of the measure? Tim had one rule for the beam re-rank (#53, `ops/beam_rerank.py`), Alina had another for the RL reward (#138, `ops/lmx_rewards_145.py`). Both read the music through the same parser (`parse`, `staff_lengths`, `voice_lengths`), so they agree on how long a note is. They differ in which bars they judge and in how they find the bar length.

## 1. The rules, side by side

| Rule | Tim (re-rank, before) | Alina (reward, before) | Shared (`train/barsum.py`) |
|---|---|---|---|
| Note length | base x dots x tuplet ratio, dot before ratio | same code | same |
| Grace note, chord note | 0 | 0 | 0 |
| Forward | adds to its voice | adds to its voice | adds to its voice |
| Backup | adds nothing | adds nothing | adds nothing |
| Voices | length of a voice = sum of its events | same | same |
| Multi-staff | a voice belongs to the staff of its first note or rest; staff length = fullest voice | same | same |
| Whole-bar rest | fills the bar | fills the bar | fills the bar |
| Tolerance | exact fractions | exact fractions | exact fractions |
| Direction marks (LMX-plus) | removed first | removed first | removed first |
| Bars judged | all bars | inner bars only (not first, not last) | all bars |
| First bar | judged; a short bar whose staves agree passes (pickup) | not judged | short bar whose staves agree passes; else judged |
| Last bar | judged, no exception | not judged | same exception as the first bar |
| Bar length E | time signature in force, else most common staff length over bars after the first (all staves, over all 8 hypotheses of the line in the re-rank) | time signature in force, else most common length of the longest voice over inner bars | as Tim |
| No bar with notes, no time signature | bar not counted as ok | bar skipped | bar skipped (status None) |
| Staff that has no voice in the bar | counts as length 0, so the bar is bad | not judged | not judged |
| Empty bar (no note, no rest) | bad (staves at 0) | passes | bad |
| Voice longer than E | bad | bad ("overfull") | bad ("overfull") |
| Staff shorter than E | bad | bad ("underfull") | bad ("underfull") |
| Output | share of ok bars, used with "same number of bars as the top-1", ties by log-probability | list of broken inner bars; penalty = broken / inner bars | both: `share_ok` for the re-rank, `bar_sum` and `bar_frac` for the reward |
| Ties, slurs, keys | not used | not used by this rule | not used |

Where the two old rules look alike, they are the same code. Everything that differs is in four rows: which bars, the bar length when no time signature, absent staves, empty bars.

## 2. Same inputs, three rules

Inputs: OLiMPiC scanned tuning, 1,396 lines. Predictions: greedy decode of `hero1.mix50.s0.step96000` (`/data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.step96000/pred/olimpic-scanned.tuning.jsonl`). Truth: the `.lmx` of the 1,392 lines whose source file exists under `data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic` (4 missing, as in `barsum_measure_1124.md`). Script: `ops/barsum_compare.py` (the two old rules are copied in it unchanged).

| | predictions: broken bars | share | lines with one | truth: broken bars | share | lines with one |
|---|---|---|---|---|---|---|
| Tim | 909 of 5,330 | 17.1% | 498 of 1,396 | 321 of 5,304 | 6.1% | 183 of 1,392 |
| Alina | 307 of 2,542 | 12.1% | 206 | 34 of 2,525 | 1.3% | 27 |
| Shared | 717 of 5,330 | 13.5% | 434 | 83 of 5,304 | 1.6% | 68 |

Tim's numbers agree with `docs/reviews/barsum_measure_1124.md` (909 of 5,331 and 321 of 5,306; the one and two bars fewer here are bars with no bar length at all).
Alina counts 2,542 bars because she skips the first and last bar of every line; that is why her share looks lower on predictions.

Bars on which the rules disagree (broken under one, ok under the other, same inputs):

| | Tim vs Alina, first bar | last bar | inner bars | shared vs Tim | shared vs Alina, inner bars |
|---|---|---|---|---|---|
| predictions | 265 | 266 | 107 | 192 | 30 |
| truth | 82 | 93 | 118 | 238 | 8 |

Reading the causes (counted on the same bars):
- **First and last bar** (Alina never judges them). On truth Tim breaks 82 first bars and 93 last bars. Of those 175 true bars, 128 pass under the shared rule: bars where one staff has no voice of its own (next point) or a bar cut by the line edge.
- **Staff with no voice in the bar** (Tim only). 77 predicted and 110 true inner bars. Cause: a voice that starts on one staff and moves to the other (arpeggios across the hands) leaves the other staff without a home voice, although the bar adds up. The true score trips this on 4.4 percent of inner bars, a predicted line on 3.0 percent, so the flag carries no signal.
- **Bar length without a time signature** (30 predicted and 8 true inner bars). Which mode is right was checked against the true time signature, found by reading the earlier lines of the same piece (known for 1,377 of 1,396 lines; lines with at least 3 bars and no time signature of their own):

| mode rule | predictions right | true scores right |
|---|---|---|
| Tim (all staff lengths, bars after the first) | 994 of 1,045 | 1,039 of 1,041 |
| Alina (longest voice, inner bars) | 946 of 1,045 | 1,024 of 1,041 |

  Tim's rule finds the bar length more often, and also works on lines of 2 bars where Alina has no inner bar at all.
- The shared rule keeps Tim's bar length and drops the flag for a staff without a voice. On true bars that removes 238 of Tim's 321 broken bars; the false alarm falls from 6.1 to 1.6 percent. On predictions it removes 192 of 909.

False alarms on the 14,390 true training scores (`olimpic-synthetic-lmx`, share of lines with at least one broken bar, the number `tests/test_lmx_rewards.py` limits to 3 percent): 2.7 percent before (Alina, measured 2026-11-30), **5.7 percent with the shared rule**, because the first and last bar are now judged. On the scanned tuning truth the line rate is 68 of 1,392 (4.9 percent), the bar rate 1.6 percent. The reward is a share of bars, so what matters is the bar rate: 1.6 percent of true bars against 13.5 percent of predicted bars.

## 3. Ten disagreements, read by hand

Format: line, bar, what the bar holds. "length" is the sum of the voice in beats (a quarter is 1). All lines have no time signature of their own, so the bar length is the line's.

| # | line, bar | what the bar says | Tim | Alina | Shared | Right |
|---|---|---|---|---|---|---|
| 1 | truth o0677, bar 1 | Voice 1 is eight 16ths (length 2) that start on the left staff and go up to the right; voice 5 length 2; the line's bar length is 2 | broken | ok | ok | Alina and shared: the bar adds up; Tim's flag is only that the right staff has no voice of its own |
| 2 | truth o0882, bar 0 (first) | arpeggio across both hands, voices 3 and 3, bar length 3 | broken | not judged | ok | shared: bar is full |
| 3 | truth o0222, bar 3 (last) | right and left hand both 4 beats in a bar of 4 | broken | not judged | ok | shared: bar is full; Tim's flag is the missing home voice |
| 4 | truth o0363, bar 1 | quarter, three triplet eighths, quarter, three triplet eighths: length 4 in both hands; Tim's mode says 3 | broken | ok | broken | Alina: the bar is a full bar of 4. Shared is wrong here (it inherits Tim's bar length) |
| 5 | truth o0587, bar 1 | voices of 3/2, 1 and 3/2 beats (a bar of three eighths); Tim's mode says 2 | broken | ok | broken | Alina: the bar is a full 3/2. Shared is wrong here for the same reason |
| 6 | pred o0883, bar 3 | right and left voices 3 and 3, bar length 3 | broken | ok | ok | Alina and shared: the bar adds up |
| 7 | pred o0910, last bar | right hand 3 beats, left hand 4 beats, bar length 4: the right hand is a beat short | broken | not judged | broken | Tim and shared: a real error at the line end, not a cut bar, because the hands disagree |
| 8 | pred o0838, first bar of a 2-bar line | voice 1 is 5 beats in a bar of 4 (its notes and rests sum to 5) | broken | not judged | broken | Tim and shared: overfull by one beat. A 2-bar line has no inner bar, so Alina's rule never sees it |
| 9 | pred o0609, last bar | right hand voice sums to 3, left hand voice sums to 2, bar length 3 | broken | not judged | broken | Tim and shared: left hand a beat short while the right hand is full |
| 10 | pred o0517, bar 2 | three voices of length 3; the bar length Alina takes for the line is not 3, Tim's is | ok | broken | ok | Tim and shared: the bar is a full 3 |

Two more that matter for the decision: pred o1137 bar 1 (three voices of 3 beats, Tim and shared say the bar length is 2, so both flag a good bar; Alina ok) is a mode error of the same kind as 4 and 5. Pred o0857 bar 4 has the right-hand staff missing entirely; the bar adds up (Alina ok), and the shared rule does not flag it either. A missing staff is caught by comparing `check()["staffs"]` with the truth, not by this rule.

## 4. Decision

One module, `train/barsum.py`, with the rules stated in its docstring. Both users import it: `ops/beam_rerank.py` (`tim_share` is now a thin wrapper, `text_rerank.py` still imports it) and `ops/lmx_rewards_145.py` (`bar_sum`, `bar_frac`, `voice_lengths`, `staff_lengths` come from it, so `check()` keeps its keys). The shared rule is Tim's rule with three changes, each measured above:
1. A staff without a voice in the bar is not judged (removes 238 of 321 false alarms on true bars; no signal lost, predictions break it on fewer bars than the truth does).
2. A short last bar whose staves agree passes, like the first bar (a cut bar).
3. An empty bar counts as broken (1 predicted bar, 0 true bars).
It keeps Tim's bar length (finds the right length on 95 percent of predictions against 90 percent), and it keeps judging the first and last bar, which Alina did not. Alina's rule is kept only as a name: her `bar_sum` returns the same kinds ("overfull", "underfull").

### Effect on the rerank selection (saved n-best only, no decode)
n-best files: `train/runs/hero1.mix50.s{0,1,2}.step96000/pred/olimpic-scanned.tuning.nbest8.jsonl` of the beam-rerank worktree `/data/nfs/ruggsea/wt-beam-rerank`. Selection with `ops/beam_rerank.py ... barsum`; scored with the frozen harness through `train/predict_smt.py score`. OMR-NED, OLiMPiC scanned tuning, 1,396 lines, pooled.

| start | beam 8 top-1 | rerank before (Tim) | rerank after (shared), `data/eval/results/hero1.mix50.sN.step96000.beam8rerank.shared` | lines whose pick changed | of those, fewer / more edits |
|---|---|---|---|---|---|
| s0 | 0.1533 | 0.1337 | 0.1337 | 19 | 10 / 8 |
| s1 | 0.1411 | 0.1186 | 0.1174 | 20 | 11 / 6 |
| s2 | 0.1591 | 0.1424 | 0.1416 | 24 | 12 / 5 |
| mean | 0.1512 | 0.1316 | 0.1309 | | |

The change is small and not worse on any start (0.0000, -0.0012, -0.0008). It is not tested against zero by a bootstrap; the effect is 17 to 18 lines per start, and I read it as "the same, slightly better". The gain over greedy in `barsum_measure_1124.md` (mean 0.0209) becomes 0.0216.

Variants scored on the same n-best (same frozen scorer, mean of the three starts, folders `bsx.*` under `data/eval/results`; these are for the comparison and carry no claim):

| variant | s0 | s1 | s2 | mean |
|---|---|---|---|---|
| Tim before | 0.1337 | 0.1186 | 0.1424 | 0.1316 |
| **shared (chosen)** | 0.1337 | 0.1174 | 0.1416 | 0.1309 |
| shared, but the first bar only may be cut (Tim's pickup) | 0.1336 | 0.1185 | 0.1424 | 0.1315 |
| shared, but a staff without a voice is bad (Tim) | 0.1338 | 0.1175 | 0.1416 | 0.1310 |
| shared, but first and last bar judged only when overfull | 0.1362 | 0.1198 | 0.1427 | 0.1329 |
| shared, but first and last bar not judged (Alina's choice) | 0.1455 | 0.1307 | 0.1527 | 0.1430 |

Not judging the first and last bar costs 0.012 to 0.014 on every start. That is the reason the end bars stay in the reward as well: 77 predicted first bars and 75 predicted last bars are short with staves that disagree, against 0 true ones.

### What changes for the RL reward
- `bar_frac` is now broken bars over all checked bars (was: over inner bars). The penalty weight 0.05 in `PILOT_WEIGHTS` is unchanged; a broken bar costs a little less in a line with many bars, as before.
- Lines of 1 or 2 bars are no longer free of the penalty.
- Share of true lines flagged is 5.7 percent instead of 2.7 percent. Bar-level false alarms are 1.6 percent. If a later reward test wants a lower line rate, the bar length of lines with a time-signature change (about 2 percent of true lines, they have a first bar longer than the rest) is the next thing to fix.
- Running reward jobs already in flight (the GRPO long runs, #163) use their own code tree and are not changed by this commit (see section 6).
- PR #145 (`tests/test_lmx_rewards.py`): two tests would fail against the shared rule (checked by running the PR's test file against `ops/lmx_rewards_145.py`: 21 of 24 pass, the third failure is only the old module name `lmx_rewards` in a monkeypatch): the missing-beat example expects `bar_frac == 0.5` (now 0.25, one broken bar of four), and the false-alarm test limits the line rate to 3 percent (now 5.66 percent, measured on all 14,390 scores). The reward code on main was byte-identical to the PR file before this change, so when #145 is accepted its copy must be replaced by an import of `train/barsum.py` and these expectations updated. Done in section 6.

### Open
- Bar length without a time signature is still wrong for about 5 percent of predicted lines (0.2 percent of true lines): lines with a meter change inside the line, and tuplet-heavy lines (examples 4 and 5). Not fixed here.
- A missing whole staff is not caught by this rule (example o0857). `check()["staffs"]` shows it.
- The `alina` and `alinakey` variants of `ops/beam_rerank.py` now pick the same lines as `barsum` for the bar part; kept so the names in old logs still run.

## 5. PR #147 (Tim)

See the merge status below. What the PR holds: scripts and tables for #53 (round C on three starts, SMB dev2, MuSViT 40k), all under `results/hack53_barsum/`. Nothing in it is on main. All three parts are positive results (gain over greedy: round C -0.0239, SMB dev2 -0.0132, MuSViT 40k -0.0158 mean), so none was dropped as a failed result. Kept as they are. Added from main: a section in the README of the folder that says how the rule in these scripts relates to the shared rule and to the numbers on the pick. Duplicated files inside the PR (the same `select.py` four times, `score_hyps.py` twice) were left, because every script folder is a self-contained record of one run.

Merge: `gh pr merge 147 --squash` run at the end of this work; commit 25483174 on main. The trial merge (`git merge-tree`) was clean before, GitHub reported mergeable "UNKNOWN". Tests: `.venv/bin/python -m pytest -q tests` (without the 5 files that need `transformers` or `safetensors`, which this venv lacks): 1,056 passed, 18 failed, 7 errors; none of the failures touches the bar-sum files (they are missing `transformers`, two tracked HTML files over 5 MB, leak-check and partg-rule tests that need data or the harness ledger) and the PR adds only files under `results/hack53_barsum/`. The new `tests/test_barsum.py` passes (10 tests). The 18 failures were not compared with a run before my change; they do not import anything I edited.

Added to the PR folder: README section "Relation to main" (how the rule and the numbers relate to main and to the shared rule). Dropped: nothing, all three result sets are positive and none is on main.

## 6. PR #145 reconciliation (Alina's GRPO), 2026-12-01

Branch `exp/145-reconcile` = main + the head of `exp/138-grpo` (merge commit) + the changes below. Ruggero, 2026-12-01: "I told you to reconcile Tim's reranking, Alina's thing and then the Alina conflict with main. Can you try to reconcile all of this and merge the PRs for the thing."

- **One n-best function: main's `beam_decode_nbest`.** It returns the same hypotheses as Alina's `beam_candidates` (all final beams, best first by the same score, summed log-probability, finished flag) as Python lists, and is what `ops/beam_nbest.py`, `ops/beam_rerank.py` and `ops/text_rerank.py` already read. Alina's returned tensors and kept the `<bos>` column; nothing she did is lost. `train/beam_decode.py` is therefore main's file unchanged. `train/grpo_gate.py` now calls `beam_decode_nbest` (ids after `<bos>`, so its text step skips nothing), and its test became `test_nbest_first_row_is_the_beam_answer` (same assertions: best first, row 0 equals the beam answer and its score). No behaviour change.
- **One reward file, one import path: `train/lmx_rewards.py`** (the path the GRPO trainer, gate, arm planner, rule-rate script and tests already use). `ops/lmx_rewards_145.py` is gone (moved, git history kept). `ops/beam_rerank.py`, `ops/text_rerank.py`, `ops/barsum_compare.py`, `ops/barsum_counts.py` and the tests now import `lmx_rewards` with `train/` on the path.
- **One bar-sum module: `train/barsum.py`** (moved from `ops/`), imported by `train/lmx_rewards.py` (so `check()`, `reward()` and the GRPO trainer use it) and by the re-rank. `train/grpo_smt.py` lists it in `CODE_FILES`, so its hash goes into the manifest of every run.
- **Tests:** the two expectations named in section 4 were updated (`bar_frac` 0.25; bar-sum line rate limit 6 percent, measured 5.66 percent). 24 of 24 tests in `tests/test_lmx_rewards.py` pass; with `tests/test_grpo.py`, `tests/test_beam_decode.py`, `tests/test_init_decoder_partial.py`, `tests/test_barsum.py` 52 pass (run with `.venv-gpu`, which has `transformers`). The rerank picks of the three starts are byte-identical to the picks scored in section 4 when run from the new paths.
- **Behaviour change a reader must know (the one judgement call):** the RL penalty `bar_sum` now follows the shared rule, as section 4 says (first and last bar judged, `bar_frac` over all checked bars). Any GRPO run started from main after the merge sees it; the six long runs of #163 do not.
- **Frozen files:** `eval/harness.py`, `ir/`, `data/eval` and the converters are not in the diff against main; `harness_hash` is 47ede4e5f495926e before and after.
- **Linz long runs (#163):** launched from the separate tree `/scratch/fs201276/rl41113/grpo-long-tree` on branch `exp/grpo-long` (DECISIONS 09:00Z). `ops/grpo_long_watch.py` only pulls weights with rsync and scores them with the frozen scorer on this machine. A merge on main touches neither. Read, not tested by a run.

VERDICT: Tim's rule is the better base (finds the bar length more often and judges the line ends, which are worth 0.012 OMR-NED); with Alina's idea of not judging a staff that has no voice in the bar it is one shared rule in train/barsum.py, the rerank is the same or slightly better on all 3 starts, and PR #147 is merged as a results record.
COUNTS: truth bars broken 321 of 5,304 (Tim), 34 of 2,525 inner (Alina), 83 of 5,304 (shared); predicted bars broken 909 of 5,330 (Tim), 307 of 2,542 inner (Alina), 717 of 5,330 (shared); OMR-NED rerank s0/s1/s2 before 0.1337/0.1186/0.1424, after 0.1337/0.1174/0.1416.
