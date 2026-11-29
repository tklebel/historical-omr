*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# GPU-hour recount, 2026-11-28 20:10Z (updates docs/reviews/gpu_hours_plan_1127.md; same method)

Method: SPENT = sacct of the project's Linz jobs (working directory /data/fs201045/rl41113/historical-omr, user rl41113, from 2026-10-01, one GPU = one H100, H100-h = GPUs x elapsed hours), read 2026-11-28 20:05Z. Cap 520 H100-h.

## 1. Spent: 382.8 H100-h (349.9 on 11-27 21:30Z; +32.9, itemised below)
By end state: COMPLETED 260.7, TIMEOUT 82.1, FAILED 29.5, CANCELLED 0.4, RUNNING 10.2 (228993 9.6, 230153 0.4, 230159 0.2, 231896 0.0).
New since 11-27: 229208 7.9, 229209 7.9, 229210 5.8, 228993 9.6 so far, 228988 0.9, 229205 0.2, 229899 0.1 = 32.4 (the other 0.5 are the two checks and the new rerun, running).

## 2. Waste, own line: 17.4 H100-h measured for the height-384 step, 11.6 + 5.8
- S2 first run (job 222175, manifest beat1.h384.s0, gpu_hours 11.64): its last 70,000 of 256,000 steps ran at height 256 after a resume (D 11-25, height guard added), so it is no clean height-384 run.
- 229210 (manifest beat1.h384c.s0, gpu_hours 5.72, sacct 5.8): meant as the height-384 rerun, trained at 256 because the submit line had no OMR_SMT_HEIGHT=384. It is a second start-0 control (scored as smt.matched.lmx.256k.rerun), not a loss of information, but not what was approved.
- The Manager's "about 15 + 5.8 = about 21": I cannot reproduce the 15 from my records. For the height-384 step I get 11.6 + 5.8 = 17.4. Other FAILED jobs of round A (7B first attempts 7.9, agepaper first try 4.1) are in the 29.5 FAILED of section 1 and were resumed or rerun from checkpoints in part; I have not itemised them, so I do not add them.

## 3. Approved, not yet run (estimates, itemised)
| item | H100-h | jobs |
|---|---|---|
| epochs 7-12 clean homr transformer, rest | 18.7 (measured rate: 62,100 of 93,456 steps after 9.6 h, 1,650 steps/h, about 28.3 h in all; the 11-27 estimate was 37) | 228993 running, 228994 |
| staff-relation nets, clean | 3 (estimate) | not submitted |
| S2 clean rerun at height 384 | 11.6 (the measured cost of the first S2 run) | 231896 running |
| stage 1b rescore (8 decodes) and S4 batch-1 check | 2 and 1 (estimates) | 230159, 230153 |
| total | 36.3 | |

## 4. Committed, remaining, climb cap
Committed = 382.8 + 36.3 = 419.1. Remaining = 520 - 419.1 = 100.9 H100-h (11-27: 85.9). Climb cap = one third of the remaining = 33.6 (11-27: 28.6). Round B about 30: remaining after it 70.9, which is at or above the 60 that round C needs, so round C is allowed by its rule IF the estimates hold (the rule's wording is the Manager's 11-27 order, section 5 of the 11-27 file). The two changes since 11-27: the measured homr rate is 19 H100-h lower than estimated for the epochs 7-12, and the damage starts cost 15.8 instead of 26 (the first estimate counted 13 each).

## 5. What is in the 17.4, and the other losses (answer to the Manager, 11-28)
In the 17.4 H100-h (height-384 step only): S2 first run 11.64 (sacct jobs 221521, FAILED, 8.6 h, and 222175, FAILED, 3.3 h; manifest beat1.h384.s0 gpu_hours 11.64; the 8.6 h is the part the Manager calls the height-384 resume bug, it is inside the 11.64, not on top of it) + 229210 5.76 = 17.4.
Other losses, NOT in the 17.4 (sacct FAILED total 29.5 H100-h; the six big FAILED jobs below add to 27.5, the rest are many jobs under 0.4 h):
| job | what | H100-h | lost? |
|---|---|---|---|
| 185077 | queue job, early failure | 2.88 | not checked |
| 221593 | 7B S4 first try, out of memory at step about 60 | 1.12 | lost |
| 221662 | 7B S4 second try, FAILED | 6.81 | partly: final manifest beat1.vlm512.s0 shows 20.75 h against 17.3 h for the finishing job 222180, so about 3.4 h were carried by resume, about 3.4 h lost (inferred, not read per log) |
| 221779 | agepaper (damage start 0) first attempt, FAILED | 4.12 | not lost: manifest beat1.agepaper.s0 shows 16.88 h = 4.1 + 13.0 of the finishing job 222173, resumed from the checkpoint |
| 221597, 221598 | start failures | 0.72 | lost |
TIMEOUT 82.1 H100-h: mostly by design (4 h queue chunks and the 24 h homr stage 1, all resumed from the last checkpoint); the steps between the last checkpoint and the kill are lost, not measured per job.
So one figure with parts: height-384 step 17.4 (measured) + about 5 from the 7B tries and start failures (1.12 + 3.4 + 0.72, partly inferred) = about 22 H100-h of lost work that I can name; the TIMEOUT loss is unmeasured and is not in it.

## 6. Addition 2026-11-28 (Manager): script bug
Job 230153 (S4 batch-1 check, my script took 52 lines instead of 50, the assert failed and the job decoded everything until the 1 h limit): 1.0 H100-h lost (sacct 01:00:17, one GPU). Corrected total of named lost work: 17.4 (height-384 step) + about 5 (7B tries and start failures, partly inferred) + 1.0 (script bug) = about 23.4 H100-h; the TIMEOUT loss since the last checkpoint is still unmeasured and not in it.

## Runs erased under protocol 14 (2026-11-29, one line each; folders in /data/nfs/ruggsea/historical-omr-invalid/20261129, FAULT file there)
- 229210, 5.8 H100-h: trained at height 256, not 384.
- 7B height 512 (S4: 221593, 221662, 222180, 228988; about 20.75 h in manifest beat1.vlm512.s0, plus decode 228988 0.9 and check 230153 1.0): mixed-batch decode, 15 of 50 lines differ.
- Stage 1b old-hash scores (decodes of 2026-11-0x, hours not itemised here): scored under superseded hash; the rescore (230159, about 2 h) replaces them.
