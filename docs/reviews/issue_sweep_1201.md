# Issue sweep and repo cleanliness check, 2026-12-01 (about 09:40Z, date -u)

Written by a worker of the historical-omr session. Nothing was deleted, closed or moved. Issue comments and the label `ready-to-close` (created today) were added; the Manager closes as auditor (docs/PROTOCOL.md). Sources for each class are in the comment posted on the issue.

Counts of the 40 open issues: done 12 (ready-to-close), running 8, stale 10, open and current 10, duplicate 0.

## 1. Issue table

| # | class | action taken |
|---|---|---|
| 1, 2, 3 | stale (M0, M1, M2 checklists never ticked) | comment asking Ruggero, label stale |
| 5, 6, 7, 14 | stale bug; still reproduces in code at main | comment with the re-check, label stale |
| 9, 10 | stale bug / open decision, no work | comment asking Ruggero, label stale |
| 28 | done (stage 1 data recipe: mix and OLiMPiC-synthetic tie, GrandStaff worse) | verdict comment, ready-to-close |
| 32 | stale (8 of 9 rescored, ninth checkpoint missing, untouched since 11-27) | comment asking whether it closes as "8 of 9", label stale |
| 42 | done (rounds A to C; S4 7B arm never run) | verdict comment, ready-to-close |
| 49 | done (homr retrain: e12 0.1737 not clean, 0.3520 clean nets) | verdict comment, ready-to-close |
| 53 | done (bar-sum rerank, round C 0.1803 vs greedy 0.2042, n=3) | verdict comment, ready-to-close |
| 57 | open and current (repo tidy, deferred until after the hackathon by design) | none |
| 119 | done (Transcoda 0.4991, Audiveris 0.7315; SMT++ not scored) | verdict comment, ready-to-close |
| 134 | open and current (kept open on the lead's word, reopened 02:22Z) | none |
| 138 | open and current (PR #145 not accepted; #163 is the follow-up) | none |
| 140 | running (ten hero runs on Linz) | state comment |
| 141 | running (Hussam, 512-wide cells now under #142) | none, his own posts hold the state |
| 142 | running (Hussam, 512-wide fresh-decoder twins at step 28k); arms 1 vs 3 already read: no gain | none |
| 143 | open and current (Mathias, error analysis, hero atlas added 02:29Z) | none |
| 146 | open and current (Mathias; section 4 asks Ruggero for two decisions: smb-dev2 truth LIMITATIONS or fix, homr smb-dev2 ledger row) | none |
| 148 | done (rejected) | verdict comment, ready-to-close |
| 149 | done (rejected) | verdict comment, ready-to-close |
| 150 | done (rejected) | verdict comment, ready-to-close |
| 151 | done (margin not met) | verdict comment, ready-to-close |
| 152 | open and current (proposal filed 11-30, under 2 days; evidence from #149 posted) | none |
| 153 | running (plan filed 00:10Z on pippi, no result) | comment asking Tim for state |
| 154 | open and current (proposal filed 11-30) | none |
| 155 | running (Hussam's variants of arm 1, none helps so far) | none |
| 156 | done (not confirmed) | verdict comment, ready-to-close |
| 157 | done (verdict plus padded-decode amendment) | verdict comment, ready-to-close |
| 158 | leak-log matter | read only, no comment, reported to the lead |
| 160 | done (rejected) | verdict comment, ready-to-close |
| 161 | open and current (filed today, no plan comment yet) | none |
| 162 | open and current (Tim's overnight lab record, morning summary 07:08Z) | none |
| 163 | running (six long RL runs, first weights about 10:30Z) | state comment |
| 164 | running (start 0 scored, starts 1 and 2 decoding) | state comment |
| 165 | running (text-scorer logp computation) | state comment |

Duplicates: none found. Related pairs, not duplicates: #142 / #155 (variants split out on purpose), #141 / #142 (cells moved), #165 / #155 variant 3 (same re-rank idea, different models), #154 / #138 (reward idea inside GRPO).

Notes for the Manager as auditor:
- Verdicts of Tim's issues (#53, #148-#151, #156, #157, #160) sit on pippi; the issue comments hold the numbers, the result files are not yet in a pull request (#162).
- #28 closes on old-hash scores for most rows; a rescore exists only for olimpic-syn n8000 (data/eval/results/diag-rescore.*).
- #119: SMT++ row is "not scored"; confirm the wording before closing.

## 2. Repo cleanliness (report only; the commands are NOT run)

### 2a. Main tree, git status --short
- ` M SIZE.json`: rewritten by the size counter; commit with the next ops commit or `git checkout -- SIZE.json` (not run).
- `?? ops/avg_ckpt.py`, `ops/text_lm_logp.py`, `ops/text_rerank.py`: the E1/E2 workers (decodeexp) are running them now. Do not touch; commit when those verdicts land: `git add ops/avg_ckpt.py ops/text_lm_logp.py ops/text_rerank.py`.
- `?? ops/grpo_long_watch.py`: running (watcher for #163, pid in `ps`). Commit after the run: `git add ops/grpo_long_watch.py`.

### 2b. Tracked files that look like artifacts or logs
- By name (`*.log *.pt *.pth *.bak* *.safetensors *.bin *.ckpt *.pyc __pycache__`): none tracked. `git ls-files | grep -E '\.(log|pt|pth|safetensors|bin|ckpt|pyc)$|__pycache__|\.bak'` printed nothing.
- Over 5 MB (git ls-files + stat): two files.
  - `docs/damage_viewer_lab.html` 73,487,439 bytes
  - `docs/damage_viewer.html` 8,771,083 bytes
  - DECISIONS D-2026-11-30-b published the lab viewer in the public repo on purpose; the size stays in history either way. If it should leave the tree: `git rm --cached docs/damage_viewer_lab.html && echo docs/damage_viewer_lab.html >> .gitignore`, then move the file to the shared datasets folder and link it from README (needs Ruggero, public repo).
- `docs/untracked_20261127.txt` is tracked despite its name; check it is meant to be.

### 2c. tmp/ (git-ignored, 5 entries)
- `tmp/commit_plan.tsv` (11-27), `tmp/decode_e12_full.log`, `tmp/decode_e12_n200.log`, `tmp/decode_e12_relnets_full.log` (11-29): old logs; the results are in data/eval/results/homr-clean-s1-e12-*. Move off the tree: `mkdir -p data/ops/old_tmp && mv tmp/commit_plan.tsv tmp/decode_e12_*.log data/ops/old_tmp/`
- `tmp/e1e2/` is in use by decodeexp today. Leave.

### 2d. Local branches and worktrees
85 local branches, 22 worktrees besides main (20 when the lead counted; workers added more) (listed by `git worktree list`). Process check: `readlink /proc/*/cwd` against each worktree path at 09:40Z.

Worktrees with no process inside, clean, and branch merged (or detached): stale.

| worktree | branch | state | command that would remove it |
|---|---|---|---|
| .claude/worktrees/agent-a8953eb85ae7da2dd | exp/136-eyes-mind (merged) | no process, clean | `git worktree remove .claude/worktrees/agent-a8953eb85ae7da2dd && git branch -d exp/136-eyes-mind` |
| .claude/worktrees/agent-aa879b921688055a0 | exp/131-lmxplus (merged) | no process, clean | `git worktree remove .claude/worktrees/agent-aa879b921688055a0 && git branch -d exp/131-lmxplus worktree-agent-aa879b921688055a0` |
| /data/nfs/ruggsea/historical-omr-worktrees/review-145 | detached | no process, clean | `git worktree remove /data/nfs/ruggsea/historical-omr-worktrees/review-145` |
| .../review-147 | detached | same | `git worktree remove /data/nfs/ruggsea/historical-omr-worktrees/review-147` |
| .../review-159 | detached | same | `git worktree remove /data/nfs/ruggsea/historical-omr-worktrees/review-159` |
| /tmp/claude-1004/homr-audit3-20261110T033732Z | detached (11-10) | no process, clean | `git worktree remove /tmp/claude-1004/homr-audit3-20261110T033732Z` |
| scratchpad/erran (this session's scratchpad) | exp/error-anatomy (merged, PR #144) | no process, clean; belongs to worker erroranat | ask erroranat, then `git worktree remove <path> && git branch -d exp/error-anatomy` |

Worktrees NOT stale (branch has commits not in main, so removal loses work, or processes are inside):
- exp/beam-rerank (wt-beam-rerank, 9 ahead, 4 processes), exp/page-reader (wt-pagereader, 9 ahead, 15 processes, 2 dirty), hack/integration (scratchpad/integ, PR #139 merged but 2 commits ahead, 21 processes: the curve watchers and decodes run from it).
- No process now but unmerged work, owner must push or merge first: exp/demo-1201 (14 ahead), exp/138-grpo-pilot2 (19), exp/grpo-long (12), exp/138-grpo-int (9), exp/138-grpo-pilot (6), exp/complement (4), exp/linz-decode (3), exp/gsc1-decode (2), exp/multipart-format (2), docs/hero1-linz-decode (1), exp/tuplet-share (1), share/all-run-logs-1201 (1 ahead, untracked results_curves/). No removal command given; `git log main..<branch>` shows what would be lost.

Merged local branches: 59 are merged into main. Three have a worktree (above). The other 56 have none and can go with the safe delete (`-d` refuses an unmerged branch):

```
git branch -d $(git branch --merged main | sed 's/^[ *+]*//' | grep -vx -e main -e exp/136-eyes-mind -e exp/131-lmxplus -e exp/error-anatomy -e worktree-agent-aa879b921688055a0)
```

The 56 names:

- cleanup/links-and-index
- cleanup/root-and-docs
- docs/7b-batch-note
- docs/colleague-setup
- docs/confidence-note
- docs/damage-numbers-audit
- docs/damage-pending-note
- docs/data-access-note
- docs/decision-ah
- docs/demo-decode
- docs/demo-interim
- docs/demo-labels
- docs/demo-sample-s2
- docs/demo-unfinished
- docs/failure-classes
- docs/gpu-block
- docs/protocol-14-steps
- docs/protocol-adopt
- docs/protocol-erase-rule
- docs/protocol-full
- docs/readme-note3
- docs/stage1b-s4-labels
- docs/state-1128
- docs/state-1128b
- docs/state-1129
- docs/sync-note
- exp/60-ci
- fix/colleague-score-route
- fix/m1-table-audit
- fix/m1-verdict
- fix/manifest-hours-on-resume
- fix/manifest-steps-on-resume
- fix/rescore-stale-baselines
- fix/shared-manifest
- fix/t2-audit
- ops/allow-loc-labs
- ops/decode-images
- ops/demo-job-pythonpath
- ops/erase-faulty-runs
- ops/erase-faulty-runs2
- ops/erase-h384-headers
- ops/h384d-spread
- ops/handoff
- ops/handoff2
- ops/imslp-fetch-widen
- ops/imslp-library-fetch
- ops/logs-to-scratch
- ops/relnets-fail-on-missing
- ops/relnets-scratch
- ops/round-b
- ops/round-b-result
- ops/scan-rights-map
- ops/score-h384d
- ops/submit-preflight
- ops/sync-jobs
- worktree-agent-aa879b921688055a0

(Squash merges would not show as merged by ancestry; none of the unmerged branches above has a pull request except hack/integration, so nothing was missed that way.)

### 2e. docs/ files not linked from README or any other markdown file
Searched: path or file name in any tracked text file; a file counts as unlinked when no other tracked `.md` names it. Scope: docs/ top level and docs/reviews (133 files); docs/demo_1201, docs/slides_src and docs/img not checked. 57 files:

```
docs/COST_OF_RUNS.md
docs/damage_viewer.html
docs/reviews/arch_opponents_facts.md
docs/reviews/benory_scores_1124.md
docs/reviews/clean_drawn_vs_scanned_1130.md
docs/reviews/copista_teacher_prereg_draw2_1124.md
docs/reviews/demo_decode_confidence_1129.md
docs/reviews/detector_filter_1124.md
docs/reviews/error_anatomy_1130.html
docs/reviews/error_anatomy_1130.json
docs/reviews/error_anatomy_reference_1130.html
docs/reviews/error_anatomy_reference_1130.json
docs/reviews/g12_heartbeat_proof.md
docs/reviews/hackathon_release_second_reader.md
docs/reviews/ia_mark_setters_1124.md
docs/reviews/leak_recalibration_1124.md
docs/reviews/lmxplus_feasibility_1130.md
docs/reviews/musvit_encoder_feasibility_1130.md
docs/reviews/readme_criteria_B.md
docs/reviews/readme_criteria_C.md
docs/reviews/readme_pickup_1201.md
docs/reviews/readme_round1_A.md
docs/reviews/readme_round1_B.md
docs/reviews/readme_round1_C.md
docs/reviews/readme_round2_A.md
docs/reviews/readme_round2_B.md
docs/reviews/readme_round2_C.md
docs/reviews/readme_round3_A.md
docs/reviews/readme_round3_B.md
docs/reviews/readme_round3_B2.md
docs/reviews/readme_round4_A.md
docs/reviews/readme_round4_B.md
docs/reviews/readme_round4_C.md
docs/reviews/scan_pool_embed_check_prereg_1124.md
docs/reviews/slides_cost_check.md
docs/reviews/slides_data_slide_check.md
docs/reviews/slides_layout_check1.md
docs/reviews/slides_layout_check3.md
docs/reviews/slides_readability.md
docs/reviews/slides_restyle_render.md
docs/reviews/slides_restyle_round1_render.md
docs/reviews/slides_restyle_round2_notes.md
docs/reviews/slides_round1_A.md
docs/reviews/slides_round1_B.md
docs/reviews/slides_round1_C.md
docs/reviews/slides_round2_A.md
docs/reviews/slides_round2_B.md
docs/reviews/slides_round2_C.md
docs/reviews/slides_round3_A.md
docs/reviews/slides_round3_B.md
docs/reviews/slides_theme2_render.md
docs/reviews/slides_theme2_render2.md
docs/reviews/slides_theme2_round1_render.md
docs/reviews/slides_theme2_round2_notes.md
docs/reviews/smb_dev2_eval_1130.md
docs/reviews/t0_cut_prereg_1124.md
docs/untracked_20261127.txt
```

Groups and what would clear them (nothing run):
- 35 round-review files (`docs/reviews/readme_round*`, `readme_criteria_*`, `readme_pickup_1201.md`, `slides_*`): reader-panel records of the README and slide work. Move to an archive folder and link one index line: the exact names (the globs would also catch linked files):

```
mkdir -p docs/reviews/archive_readme_slides && git mv docs/reviews/readme_criteria_B.md docs/reviews/readme_criteria_C.md docs/reviews/readme_pickup_1201.md docs/reviews/readme_round1_A.md docs/reviews/readme_round1_B.md docs/reviews/readme_round1_C.md docs/reviews/readme_round2_A.md docs/reviews/readme_round2_B.md docs/reviews/readme_round2_C.md docs/reviews/readme_round3_A.md docs/reviews/readme_round3_B.md docs/reviews/readme_round3_B2.md docs/reviews/readme_round4_A.md docs/reviews/readme_round4_B.md docs/reviews/readme_round4_C.md docs/reviews/slides_cost_check.md docs/reviews/slides_data_slide_check.md docs/reviews/slides_layout_check1.md docs/reviews/slides_layout_check3.md docs/reviews/slides_readability.md docs/reviews/slides_restyle_render.md docs/reviews/slides_restyle_round1_render.md docs/reviews/slides_restyle_round2_notes.md docs/reviews/slides_round1_A.md docs/reviews/slides_round1_B.md docs/reviews/slides_round1_C.md docs/reviews/slides_round2_A.md docs/reviews/slides_round2_B.md docs/reviews/slides_round2_C.md docs/reviews/slides_round3_A.md docs/reviews/slides_round3_B.md docs/reviews/slides_theme2_render.md docs/reviews/slides_theme2_render2.md docs/reviews/slides_theme2_round1_render.md docs/reviews/slides_theme2_round2_notes.md docs/reviews/archive_readme_slides/
```
 (then add one line to docs/EXPERIMENTS.md or README naming the folder).
- error anatomy outputs (`error_anatomy_1130.html/json`, `error_anatomy_reference_1130.html/json`): link from #143's PR text or docs/EXPERIMENTS.md; if superseded by Mathias's atlas on main, `git mv` them to the archive folder.
- one-off prereg and check notes from 11-24 (`benory_scores_1124`, `copista_teacher_prereg_draw2_1124`, `detector_filter_1124`, `ia_mark_setters_1124`, `leak_recalibration_1124`, `scan_pool_embed_check_prereg_1124`, `t0_cut_prereg_1124`) and `g12_heartbeat_proof.md`: referenced only from scripts or data files; add one line each to docs/EXPERIMENTS.md or archive.
- `docs/COST_OF_RUNS.md`, `docs/damage_viewer.html`, `docs/untracked_20261127.txt`, `docs/reviews/{arch_opponents_facts,clean_drawn_vs_scanned_1130,demo_decode_confidence_1129,lmxplus_feasibility_1130,musvit_encoder_feasibility_1130,smb_dev2_eval_1130,hackathon_release_second_reader}.md`: link from README or EXPERIMENTS.md.

## 3. Five most valuable clean-up commands
1. `git branch -d $(git branch --merged main | sed 's/^[ *+]*//' | grep -vx -e main -e exp/136-eyes-mind -e exp/131-lmxplus -e exp/error-anatomy -e worktree-agent-aa879b921688055a0)`: 56 merged branches, safe delete.
2. `git worktree remove` for review-145, review-147, review-159, homr-audit3 and the two `.claude/worktrees/agent-*` trees (table 2d): six dead worktrees, plus `git branch -d exp/136-eyes-mind exp/131-lmxplus worktree-agent-aa879b921688055a0`.
3. the `git mv` of the 35 named readme and slides review files into `docs/reviews/archive_readme_slides/` (full command in 2e): clears 35 of 57 unlinked docs.
4. `mkdir -p data/ops/old_tmp && mv tmp/commit_plan.tsv tmp/decode_e12_*.log data/ops/old_tmp/`: empties tmp/ except the live e1e2 folder.
5. The 73 MB `docs/damage_viewer_lab.html` in the public repo (2b): needs Ruggero's word first, because DECISIONS D-2026-11-30-b published it on purpose.
