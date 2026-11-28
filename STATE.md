# STATE — historical-omr

Owner: Claude session in tmux window `historical-omr` on artemis. Reports to `ruggsea-fd` (manager). Brief: `docs/PLAN_v2.md`.
Records: STATE.md (this file), DECISIONS.md, LIMITATIONS.md, docs/PAPER.md (rules/project-records.md). Older logs (local, not tracked): STATE_ARCHIVE.md, STATE_LOG_20261127.md.

## TOP BLOCK (dated 2026-11-27T18:00Z; true now; everything under HISTORY is dated and may be out of date)

GOAL (Ruggero via the Manager, 2026-11-24): "the goal is establishing the new sota especially on old scans". Hackathon 2026-11-30 to 12-01. Plan: docs/HACKATHON.md. Experiments: docs/EXPERIMENTS.md.
TEST: OLiMPiC scanned, tuning part, 1,396 piano lines, OMR-NED (edit distance to the true score, lower is better). Scoring-code hash 47ede4e5f495926e (from eval.harness.harness_hash(); the old a54b911a7e2d358b is superseded).

WHERE WE STAND (scores on the tuning part, n = number of random starts; source: data/eval/tuning_ledger.jsonl):
- homr 0.7.1 (public program, the bar): 0.2016, n=1 (confirm part 0.2049). homr main: 0.1274, n=1, but trained on our test songs.
- Our best own model: SMT with scan damage (our implementation of the OLiMPiC paper's operations list, not the authors' code) 0.2249, n=1: damage applied per code evidence, no log line; it rests on the score difference alone; a lucky start is possible. Control decoded with the older decoder path, about 0.003 different. Our 7B model 0.2436, n=3. SMT without damage 0.2548, n=3.
- homr transformer retrained by us, 6 of 35 planned epochs, with released staff nets: 0.2159, n=1 (not fully clean yet).
- No model of ours beats homr 0.7.1. We claim no win.

RUNNING OR PENDING (all in the Linz idle queue, estimated starts re-read 2026-11-28 about 06:00Z, all slipped about 14 h since 11-27: S4 decode 11-29 02:53Z, epochs 7-12 02:53Z, segnet 03:30Z, SMT damage start 1 03:30Z, start 2 06:00Z, height-384 rerun 06:30Z; the damage starts end about 11-29 16:30Z and 19:00Z, the rerun about 20:30Z; the three decodes follow; each job has a wait-job that wakes this session):
- 229205 segnet retrain (first step of the fully clean homr chain), then pair build on artemis, relation nets, full decode.
- 228993/228994 homr transformer epochs 7 to 12. 228988 S4 (7B at height 512) decode resume.
- 229208, 229209 SMT damage, random starts 1 and 2. 229210 SMT height 384 rerun.
- Budget: about 416 of 520 H100-hours with these approved runs.

ADDED 2026-11-27T20:00Z: 229899 re-decodes the three SMT control checkpoints with the current decoder path (old control scores carry 'older path, about 0.003'). Linz train/, eval/, ir/ equal commit 9fdb9144 (ops/sync_linz.sh, .synced_commit); manifests now carry code_md5. CI: pull request #61 (branch exp/60-ci), first enabled run green with status ci/tests 'failure' (1 test, fix e3c51e21 committed, not pushed, waits for Fable). Branch cleanup/root-and-docs: root files and docs to .internal/, Hugging Face links on external model names (open).
THE SINGLE NEXT STEP: nothing can be started by hand; the next step is the segnet job 229205. When it ends: export, pair build (at most 48 shared artemis cores, nice 19), relation nets, full decode.
S4 (7B, height 512) will be scored from a decode at mixed batch sizes (first 1,136 lines batch 4, the rest batch 1 in resume 228988; the 7B control was at batch 4); job 230153 re-decodes 50 of the first lines at batch 1 and counts how many predictions differ. Stage 1b scores (hash a54b911a7e2d358b, no run folder here, not rescorable) never stand beside current scores (L-2026-11-27-e).
THEN: epoch 12 decode on the first 200 lines against epoch 6 (0.1438; on those easy 200 lines homr 0.7.1 is 0.1895, never compare with 0.2016); score S4, S1b starts, S2 rerun and copy models with md5; round C (T186) due 11-30.
ENDS WHEN: M5 (a model beats every reproduced baseline on confirmation-dev) and M6 (sealed test opened once, claim table generated and audited).

HF GATE PROBE 2026-11-27T19:03-19:04Z (read-only, one probe per repo, 5 s apart; result file data/ops/hf_gate_probe_20261127.txt): SMT++ mozarteum GATED, SMT++ polish GATED, Legato 2 GATED, PRAIG/SMB OPEN (access granted since 2026-10-11).
READY FOR COLLEAGUES (T209, 2026-11-27T19:30Z): done: clean tree (0 entries), EXPERIMENTS.md with backfilled issues, PR template, DATA.md, HACKATHON.md with issues #50-#56, data/ owner and group cs2 only, git history standardised (56 subjects; main a795f76e then docs on top; old tip under tag archive/before-standard-log-20261128-tip), 20-line CC BY-SA sample with CPU scorer. Open: one real pull request (the next finished experiment), invitations by the Consultant/Manager, docs pickup score 3.0 of 5 (access, licence, place and hours not decided).
docs-refresh 2026-11-28: 3.32, 5 readers, lab-member readers, last round (Fable, cb621f42; two low marks on the full-set path fault, fixed afterwards by the manifest prefix swap, PR #73)
docs-refresh 2026-11-27: README 3.25, 2.95, 3.0 (rounds 1-3); pickup set 2.75; colleague set 2.85 (Fable); in progress, see T209.

## HISTORY: dated entries up to 2026-11-27 are in STATE_LOG_20261127.md; older ones in STATE_ARCHIVE.md. New dated entries go below this line (newest first).

SIZE built=189629 unit=lines at=2026-11-08T18:51:08Z
