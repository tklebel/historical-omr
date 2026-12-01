# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000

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

## 4. Slide table (13:00Z), by hand from the result files, n beside every number
homr 0.7.1 0.2016 (n=1) | round C 0.2043 (n=3) | hero pick greedy | + decode path | + RL | SMB dev2 column (copista-28m 0.1518, round C 0.1641) | drawn twins | scope line: "scanned piano music, one system at a time; multi-part format measured, next".

## 5. Demo (13:00Z)   [filled by worker demo, section 5]
    docs/demo_1201/REBUILD.sh <run_dir>   (regenerates page + offline fallback for the pick in under 10 minutes)

## 6. Hussam's decoder (not applicable to a trained checkpoint)
The three-arm test on #142 (his cards, tonight) decides whether the final run after the talk starts from his LMX-plus text-pretrained decoder; the morning report carries the verdict. Nothing to run here.

## 7. If something is down: docs/HERO1_RESTART.md.
