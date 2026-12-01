# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000


**Added 02:50Z (date -u), from the night:** the pick reads OLiMPiC tuning and SMB dev2 together: a checkpoint whose SMB is more than 0.02 above the run's previous point is skipped for the previous one (hero1.musvitplus.s1 at 128k: OLiMPiC 0.2277 but SMB 0.1933 from 0.1288, 0 failed lines). State of the curves at 02:45Z: hero1.mix50.s0 (OLiMPiC share 50%) 0.1566 / SMB 0.1173 at 96k, the best hero run; its two sister starts mix50.s1/.s2 are 2.5 h behind (32k: 0.2137 / 0.2386) and give the win rule its three starts if they follow; counted starts (6% share) 0.23-0.25 at 96k-128k; combo and wide 0.2163 at 96k. If mix50 is the pick, the win rule's three starts are mix50.s0/.s1/.s2 at the same step, not the counted starts; say so in the slide. **04:50Z: at step 96,000 the three mix50 starts read 0.1566 / 0.1390 / 0.1618 (mean 0.1525; audited 05:10Z, PASS WITH FIXES; talk sentence: "On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data." Always add: converter outside the scorer hash (mean 0.158 without direction symbols); rerank 0.1337 is one start, tuned here; SMB not called clean; IMSLP encoder exposure not excluded): a development result chosen on these lines (NOT the registered #140 rule, whose runs are musvitplus s0-s2; audit 05:10Z); the pick chooses the common step (96k, or a later one if all three are better there and SMB does not rise), then the cold audit (section 4), then the rerank on all three (section 2). **Decision for Ruggero this morning (only he can take it): open the OLiMPiC confirmation part once, for the picked checkpoint of the three starts, so the M5 rule (beat every reproduced baseline on confirmation-dev) can be judged before the talk; without his word the talk shows tuning-set numbers only, labelled so.** RL stage: OFF, decided 03:10Z (sweep closed: no GRPO cell beats the equal-time continued-training control 0.1680; best cell 0.1678 at lr 3e-6 / 2k; lr 3e-6 / 6k 0.1717; every lr >= 1e-5 cell worse than the start). Section 1 is therefore: continue training the picked checkpoint on Linz with the same recipe for the window, and run beam-8 + bar-sum rerank at decode (section 2): measured 03:45Z on hero1.mix50.s0 step 96k: greedy 0.1566, beam 8 0.1533, beam 8 + rerank 0.1337 (results hero1.mix50.s0.step96000.beam8 / .beam8rerank). RL code stays for a later round.

## 1. RL stage on the pick (09:05Z-12:00Z), Alina's recipe   [filled by worker grporeview, section 1]
    (one command: takes a run folder and a step count, writes a new run folder <PICK>.grpo ready for decode; two starts; GSC1 or Linz; weights and arm chosen tonight)

## 2. Decode path on the pick, in parallel with 1 (09:05Z-10:30Z), Tim's rule   [filled by worker beamrerank, section 2]
Decision tonight (docs/reviews/beam_rerank_1130.md, branch exp/beam-rerank): beam 8 + bar-sum rerank (Tim rule, same bar count as the beam top-1). The key check is NOT used: it added nothing (MuSViT s1 scanned 0.1576 with and without it on Alina's bar-sum; round C 0.1738 vs 0.1745).
Measured on MuSViT s1 / round C s0, tuning: OLiMPiC scanned 0.1752 -> 0.1470 / 0.1967 -> 0.1730; SMB dev2 0.1236 -> 0.1064 / 0.1641 -> 0.1444; drawn 0.1261 -> 0.0993 (MuSViT).
    cd /data/nfs/ruggsea/wt-beam-rerank          # branch exp/beam-rerank (merged main)
    # put the weights at train/runs/$PICK/last.pt with manifest.json (target lmx), then:
    ops/hero_decode.sh $PICK "2 3 0"             # one card per set, in parallel; flock per card; scores at the end
Writes train/runs/decode.beam8rerank.$PICK/{manifest.json,decode.log,pred/<set>.tuning.jsonl} for olimpic-scanned, smb-dev2, olimpic-drawn (the layout `train/predict_smt.py score` reads), then scores each as model decode.beam8rerank.$PICK (frozen scorer, 10 GB cap, tuning rows in the ledger). Refuses to rerank an unfinished decode (line count vs manifest). Resumable: rerun the same command. The score line of each set is printed at the end; logs in logs/.
Tested on the best hero so far, hero1.mix50.s0.step96000 (LMX-plus, MuSViT, n=1 start), tuning tier. Pooled OMR-NED, models hero1.mix50.s0.step96000.beam8 and .beam8rerank (harness results in data/eval/results/<model>/<set>.tuning.json); gain = greedy minus variant, 95% song-bootstrap interval:
| set (lines) | greedy | beam 8 top-1 | beam 8 + rerank | lines changed by rerank | tuplet lines: greedy -> rerank | other lines: greedy -> rerank | gain over greedy |
|---|---|---|---|---|---|---|---|
| olimpic-scanned (1,396; 314 tuplet) | 0.1566 | 0.1533 | 0.1337 | 146 | 0.3208 -> 0.2600 | 0.0892 -> 0.0812 | +0.0229 (+0.0129 to +0.0342) |
| smb-dev2 (909; 171 tuplet) | 0.1173 | 0.1158 | 0.1073 | 68 | 0.1841 -> 0.1559 | 0.0994 -> 0.0942 | +0.0100 (+0.0041 to +0.0178) |
| olimpic-drawn (1,392; 314 tuplet) | 0.1019 | 0.0997 | 0.0829 | 135 | 0.2132 -> 0.1613 | 0.0549 -> 0.0494 | +0.0190 (+0.0094 to +0.0295) |
The gain holds off the OLiMPiC scan dialect (SMB dev2, the drawn twins), smaller on SMB where fewer lines have tuplets; lines without tuplets do not get worse on any set. Beam 8 top-1 alone is not significant on any set. The rerank strips LMX-plus direction marks before the bar rules (ops/beam_rerank.py).
The three 50% mix starts at step 96,000, OLiMPiC scanned tuning (1,396 lines, 314 with tuplets), n=3 starts:
| start | greedy | beam 8 top-1 | beam 8 + rerank | lines changed | tuplet lines: greedy -> rerank | other lines: greedy -> rerank | gain over greedy (95% CI) |
|---|---|---|---|---|---|---|---|
| s0 | 0.1566 | 0.1533 | 0.1337 | 146 | 0.3208 -> 0.2600 | 0.0892 -> 0.0812 | +0.0229 (+0.0129 to +0.0342) |
| s1 | 0.1390 | 0.1411 | 0.1186 | 157 | 0.2623 -> 0.2037 | 0.0878 -> 0.0827 | +0.0205 (+0.0093 to +0.0340) |
| s2 | 0.1618 | 0.1591 | 0.1424 | 166 | 0.3441 -> 0.2942 | 0.0873 -> 0.0798 | +0.0194 (+0.0097 to +0.0333) |
| mean | 0.1525 | 0.1512 | 0.1316 | | | | +0.0209 |
All three starts gain by about 0.02 and keep the order (s1 best, s0, s2); the start with the best greedy stays best after rerank. Beam 8 alone is -0.002 to +0.003 (s1 got worse by 0.002). Beam 8 decode took 19.4 min per start on an empty card.
Morning command for one checkpoint and one set (decode, rerank, score; models <run>.beam8 and <run>.beam8rerank):
    ops/rerank.sh <run under train/runs> <eval_set> [gpu]      # e.g. ops/rerank.sh $PICK smb-dev2 2 ; three sets at once: ops/hero_decode.sh $PICK "2 3 0"
Wall time of this checkpoint on a shared artemis card: 37.6 min for 1,396 lines (scanned), 27.9 min for 909 (SMB), 38.9 min for 1,392 (drawn); 8 threads each.
Decode time, beam 8, one card per set (the three sets run at the same time, so the wall time is the longest set):
| set (lines) | shared artemis card (load about 100% from other jobs) | GSC1 H200 (no other job on the card) |
|---|---|---|
| olimpic-scanned (1,396) | 24 min round C, 39 min MuSViT (full runs; 19 and 18 min from a 200-line timing) | about 17 min (200 lines in 144 s; greedy 12 s) |
| smb-dev2 (909) | 16 min | 12.6 min (measured, 756 s) |
| olimpic-drawn (1,392) | 20 min | not run, expect about 17 min |
| rerank + scoring | about 5 s rerank, 2 to 3 min scoring per set | same, scoring stays on artemis |
No H100 was measured. The H200 is hardly faster than a loaded artemis card: the beam loop is bound by the step-by-step Python loop, not by the card. The only speed-up is more cards: the hero decode is about 20 to 40 min wall on 3 cards, about 25 percent less if the scanned set is also split in two halves (not scripted). Do not wait for a single-card decode of all three sets (about 1 h).
    Optional homr selector [filled by worker complement, section 2b]: only if tonight's verdict is yes; one command that takes our pred/ and homr's and writes a selected pred/.

## 3. Score (10:30Z-12:30Z)
Frozen scorer, model names: <PICK> (greedy, already on the board), <PICK>.beam (decode path), <PICK>.grpo.s0/s1 (RL), <PICK>.grpo.beam (RL + decode path), <PICK>.sel (selector) on olimpic-scanned tuning, smb-dev2, olimpic-drawn:
    systemd-run --user --scope -q -p MemoryMax=10G /data/nfs/ruggsea/historical-omr/.venv/bin/python train/predict_smt.py score train/runs/<folder> <set> tuning <model> <seed>
Page level (homr cutter): docs/... [filled by worker pagereader, section 3b]: one command per model on smb-dev2-pages, musicorpus-val, Lieder dev, Quartets dev, results under <model>.pr.
Cold audit: opus-auditor on the numbers that go on the slide (12:30Z-13:00Z); the auditor reads the result files, not this kit.

Demo status (06:08Z, date -u, worker demo):
  1. The demo runs on hero1.mix50.s0 step_96000 with beam 8 + bar-sum rerank (LMX-plus, tested end to end, 55 s): docs/demo_1201/REBUILD.sh /data/nfs/datasets/historical-omr/shared/demo_1201/runs/hero1.mix50.s0.step96000. Swap at 09:00Z: copy the picked step file to <dir>/last.pt with its manifest.json (set "step" in the copy to the step of the file: the Linz manifest holds the newest step), run REBUILD.sh <dir>; for greedy only: DEMO_DECODE_FLAG=--greedy. Then fill the last table row of docs/demo_1201/SCRIPT.md by hand.
  2. Pool scans: the 200-crop parse count was not run (only 20 pool crops are cut, data/demo/crops_1129). On those 20, with the same decode: parsed 20 of 20 into MusicXML, 20 of 20 finished (none ran to the length limit). Not a score; there is no truth.
  3. Prerecorded fallback: docs/demo_1201/fallback/ (printable.html = one offline file with the 15 panels inside, plus fallback/panels/*.png), rebuilt on the 96k model; SMB panels only in the private bundle /data/nfs/datasets/historical-omr/shared/demo_1201/full/page_inline.html (CC-BY-NC). No screen recording (not possible from here).

## 4. Slide table (13:00Z), by hand from the result files, n beside every number
homr 0.7.1 0.2016 (n=1) | round C 0.2043 (n=3) | hero pick greedy | + decode path | + RL | SMB dev2 column (copista-28m 0.1518, round C 0.1641) | drawn twins | scope line: "scanned piano music, one system at a time; multi-part format measured, next".

## 5. Demo (13:00Z)   [filled by worker demo, section 5]
    cd /data/nfs/ruggsea/wt-demo-1201   # branch exp/demo-1201 (or main after the merge); needs the data symlink, REBUILD.sh makes it
    docs/demo_1201/REBUILD.sh <run_dir>   # run folder with manifest.json + last.pt, LMX or LMX-plus; decode on one free card (>= 12 GB, under flock), waits up to 15 min
  Measured 2026-11-30 with musvit40k.ft.s1 (94 M parameters): 46 to 50 s end to end, 18 pictures; two fresh decodes gave byte-identical output. Use a new work dir
  (second argument) only to force a re-decode; the default work dir /data/nfs/datasets/historical-omr/shared/demo_1201/work/<run name> reuses decoded.jsonl.
  Output: docs/demo_1201/page/page.html (public), docs/demo_1201/fallback/printable.html (offline, one file) and fallback/panels/*.png; private bundle with the 3 SMB
  panels (CC-BY-NC, not for git): /data/nfs/datasets/historical-omr/shared/demo_1201/full/page_inline.html. Then fill the last table row of docs/demo_1201/SCRIPT.md
  from the result files by hand and re-check the numbers quoted in its spoken text; commit and push docs/demo_1201/ and results_public.json.

## 6. Hussam's decoder (not applicable to a trained checkpoint)
The three-arm test on #142 (his cards, tonight) decides whether the final run after the talk starts from his LMX-plus text-pretrained decoder; the morning report carries the verdict. Nothing to run here.

## 7. If something is down: docs/HERO1_RESTART.md.

**Section 2 numbers, 05:04Z (one run each, 1,396 OLiMPiC tuning lines; rerank rule tuned here):**

| start, step 96k | greedy | beam 8 | beam 8 + bar-sum rerank |
|---|---|---|---|
| mix50.s0 | 0.1566 | 0.1533 | 0.1337 |
| mix50.s1 | 0.1390 | 0.1411 | 0.1186 |
| mix50.s2 | 0.1618 | 0.1591 | 0.1424 |
| mean | 0.1525 | 0.1512 | 0.1316 |

Start 0 on SMB dev2: 0.1173 / 0.1158 / 0.1073; drawn twins: 0.1019 / 0.0997 / 0.0829. Beam alone does nothing; the rerank gains about 0.02 on every start and set. Decode at the talk and in the demo: beam 8 + rerank, said as "we take the eight most likely readings and keep the one whose bars add up".
