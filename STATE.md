# STATE — historical-omr

Owner: Claude session in tmux window `historical-omr` on artemis. Reports to `ruggsea-fd` (manager). Brief: `docs/PLAN_v2.md`.
Records: STATE.md (this file), DECISIONS.md, LIMITATIONS.md, docs/PAPER.md (rules/project-records.md). Older logs (local, not tracked): STATE_ARCHIVE.md, STATE_LOG_20261127.md.

## TOP BLOCK (dated 2026-11-29T21:37Z, hand-over to the hackathon team 11-30 08:00Z, see HANDOFF.md; true now; everything under HISTORY is dated and may be out of date)

GOAL (Ruggero via the Manager, 2026-11-24): "the goal is establishing the new sota especially on old scans". Hackathon 2026-11-30 to 12-01. Plan: docs/HACKATHON.md. Experiments: docs/EXPERIMENTS.md.
TEST: OLiMPiC scanned, tuning part, 1,396 piano lines, OMR-NED (edit distance to the true score, lower is better). Scoring-code hash 47ede4e5f495926e (from eval.harness.harness_hash(); the old a54b911a7e2d358b is superseded).

WHERE WE STAND (scores on the tuning part, n = number of random starts; source: data/eval/tuning_ledger.jsonl):
- homr 0.7.1 (public program, the bar): 0.2016, n=1 (confirm part 0.2049). homr main: 0.1274, n=1, but trained on our test songs.
- Our best own model: SMT with scan damage (our implementation of the OLiMPiC paper's operations list, not the authors' code): 0.2344, mean of n=3 (0.2249, 0.2405, 0.2379; SD 0.0083) against the control on the same decoder path 0.2566 (n=3): difference 0.0222, Welch p = 0.025, permutation p = 0.10 (cold audit QUALIFIED, docs/reviews/tuning_table_audit_20261111.md). Start 0 has no damage-check log line and its decoder path is inferred. Older control 0.2548 (n=3, older decoder path). Our 7B model 0.2436, n=3. No claim over homr 0.7.1.
- Round B (11-29): our SMT with scan damage plus 8,000 rendered piano lines, beat2.agerender, 0.1967, n=1 (0.005 under homr 0.7.1, inside the 0.020 margin: no claim); round C starts 1 and 2 (issue #114) running.
- homr transformer retrained by us: epoch 6 0.2159 (n=1, released staff nets); epoch 12 0.1737 with released staff nets (n=1, not clean) and 0.3520 with our clean staff nets (n=1, the only fully clean number; the clean nets are far worse, cause not found): docs/reviews/homr_clean_full_number.md.
- No model of ours beats homr 0.7.1. We claim no win.

RUNNING OR PENDING (all in the Linz idle queue, estimated starts re-read 2026-11-28 04:27Z, earlier than the 11-28 06:00Z read: epochs 7-12 18:00Z, segnet 21:00Z, SMT damage start 1 22:00Z, start 2 23:00Z, height-384 rerun 11-29 02:53Z; the damage starts end about 11-29 11:00Z and 12:00Z, the rerun about 17:00Z; the decodes follow; each job has a wait-job that wakes this session):
- DONE 2026-11-28: 229205 segnet, 229208/229209 damage starts, 229899 control re-decode. DONE 2026-11-29: 231896 height-384 rerun scored 0.2665, n=1 (beat1.h384d). RUNNING: Budget recount: docs/reviews/gpu_hours_recount_1128.md (spent 382.8, remaining 100.9).
- DONE 2026-11-29: round B beat2.agerender 0.1967, n=1 (issue #112; no claim). RUNNING: round C starts 1 and 2 (issue #114, Linz jobs 235165, 235166, estimated start 11-30 01:02Z).
- DONE 2026-11-29: 228993/228994 homr transformer epochs 7 to 12 (stop step 93,456); decodes scored (T210 verdict written).
- 229208, 229209 SMT damage, random starts 1 and 2. 231896 SMT height 384 rerun.
- Budget: about 416 of 520 H100-hours with these approved runs.

ADDED 2026-11-27T20:00Z: 229899 re-decodes the three SMT control checkpoints with the current decoder path (old control scores carry 'older path, about 0.003'). Linz train/, eval/, ir/ equal commit 9fdb9144 (ops/sync_linz.sh, .synced_commit); manifests now carry code_md5. CI: pull request #61 (branch exp/60-ci), first enabled run green with status ci/tests 'failure' (1 test, fix e3c51e21 committed, not pushed, waits for Fable). Branch cleanup/root-and-docs: root files and docs to .internal/, Hugging Face links on external model names (open).
ADDED 2026-11-28T19:30Z: experiment protocol adopted on Ruggero's word (docs/PROTOCOL.md, docs/RECIPE.md with win margin 0.020 against homr 0.7.1, templates; D-2026-11-28-m; steps 4-6 after 12-02). IMSLP (T46, D-2026-11-28-k): imslp.org robots disallows every scan route, nothing fetched there; a helper fetches scans from IMSLP-linked library hosts under each host's own robots (data/scans/imslp-library/, report docs/reviews/imslp_library_fetch_1128.md).
THE SINGLE NEXT STEP (2026-11-29T21:37Z): score round C starts 1 and 2 (jobs 235165, 235166, end about 11-30 03:00Z), mean of three starts against 0.1816 (D-2026-11-29-aj), cold audit by a sonnet agent before any win is stated. Older text of this line (11-29T02:30Z): (1) clean homr chain T210: clean segnet and both relation nets are trained and exported (relation .pth trained on Linz, ONNX exported on artemis, equal to the .pth on 100 pairs); epochs 7-12 (228993, then 228994) end about 11-29 17:00Z+; then the three hand-over checks, the 200-line decode, the full decode of the 1,396 lines = the fully clean number. (2) S2 height-384 rerun 231896 ends about 11-29 09:40Z; then rounds B and C. (3) Hackathon: docs/DEMO.md (interim demo on tuning-dev scans), results/hackathon_failure_classes.md; 20-crop decode of library scans is job 232209 (beat1.agepaper.s2, the median start). (4) Library scans: 18,159 files, 33 GB, rights mapped per file (ops/scan_rights_map.py), 2,001 non-commercial files in imslp-library-nc, 7 eval-source files in imslp-library-evalsrc; Linz fileset fs201045 is full (its owner Ruggero decides what to remove); dev2 ingest waits for the freeze to end.

THEN: epoch 12 decode on the first 200 lines against epoch 6 (0.1438; on those easy 200 lines homr 0.7.1 is 0.1895, never compare with 0.2016); score the S2 rerun and copy models with md5; round C (T186) due 11-30.
ENDS WHEN: M5 (a model beats every reproduced baseline on confirmation-dev) and M6 (sealed test opened once, claim table generated and audited).

HF GATE PROBE 2026-11-27T19:03-19:04Z (read-only, one probe per repo, 5 s apart; result file data/ops/hf_gate_probe_20261127.txt): SMT++ mozarteum GATED, SMT++ polish GATED, Legato 2 GATED, PRAIG/SMB OPEN (access granted since 2026-10-11).
READY FOR COLLEAGUES (T209, 2026-11-27T19:30Z): done: clean tree (0 entries), EXPERIMENTS.md with backfilled issues, PR template, DATA.md, HACKATHON.md with issues #50-#56, data/ owner and group cs2 only, git history standardised (56 subjects; main a795f76e then docs on top; old tip under tag archive/before-standard-log-20261128-tip), 20-line CC BY-SA sample with CPU scorer. Open: one real pull request (the next finished experiment), invitations by the Consultant/Manager, docs pickup score 3.0 of 5 (access, licence, place and hours not decided).
docs-refresh 2026-11-28: 3.32, 5 readers, lab-member readers, last round (Fable, cb621f42; two low marks on the full-set path fault, fixed afterwards by the manifest prefix swap, PR #73)
docs-refresh 2026-11-27: README 3.25, 2.95, 3.0 (rounds 1-3); pickup set 2.75; colleague set 2.85 (Fable); in progress, see T209.

## HISTORY: dated entries up to 2026-11-27 are in STATE_LOG_20261127.md; older ones in STATE_ARCHIVE.md. New dated entries go below this line (newest first).

SIZE built=189629 unit=lines at=2026-11-08T18:51:08Z
