# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000

## 1. RL stage on the pick (09:05Z-12:00Z), Alina's recipe   [filled by worker grporeview, section 1]
    (one command: takes a run folder and a step count, writes a new run folder <PICK>.grpo ready for decode; two starts; GSC1 or Linz; weights and arm chosen tonight)

## 2. Decode path on the pick, in parallel with 1 (09:05Z-10:30Z), Tim's rule   [filled by worker beamrerank, section 2]
    (one command: beam 8 + bar-sum rerank [+ key check if it won tonight], writes pred/ for olimpic-scanned, smb-dev2, olimpic-drawn; decode time per set from tonight's measurement)
    Optional homr selector [section 2b, worker complement]: ON OLiMPiC the verdict is yes, but the SMB dev2 half of the gate is NOT measured (no homr SMB predictions exist), so use only if homr SMB is run first; otherwise "not used".
      One command (homr MusicXML for the same set in <homr dir>; output is a new pred folder, refused if it exists):
      systemd-run --user --scope -q -p MemoryMax=10G /data/nfs/ruggsea/historical-omr/.venv/bin/python ops/select_homr.py train/runs/<folder>/pred/<set>.tuning <homr dir>/<set>.tuning train/runs/<folder>/pred/<set>.sel [--rule bar]
      then section 3 with model <PICK>.sel on train/runs/<folder> pointing at <set>.sel (or ops/score_manifest.py data/eval/<set>/manifest.jsonl <out> --tier tuning for a look-free check).
      Default rule bar (homr only when its LMX has strictly fewer bar-sum violations; set-agnostic). Numbers, OLiMPiC tuning, 1,396 lines, n=1, musvit40k.ft.s1 0.1752 alone: bar 0.1505 (reproduced with the scorer on the output folder), rule t2bar (adds a tuplet rule tuned on OLiMPiC, may hurt on SMB) 0.1327. Details docs/reviews/complement_homr_1130.md.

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
