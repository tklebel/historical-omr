# Morning kit, 2026-12-01 (talk at 14:00Z / 15:00 Vienna). Run top to bottom from 09:00Z. Written 22:35Z 11-30.

Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000

## 1. RL stage on the pick (09:05Z-12:00Z), Alina's recipe   [filled by worker grporeview, section 1]
    (one command: takes a run folder and a step count, writes a new run folder <PICK>.grpo ready for decode; two starts; GSC1 or Linz; weights and arm chosen tonight)

## 2. Decode path on the pick, in parallel with 1 (09:05Z-10:30Z), Tim's rule   [filled by worker beamrerank, section 2]
    (one command: beam 8 + bar-sum rerank [+ key check if it won tonight], writes pred/ for olimpic-scanned, smb-dev2, olimpic-drawn; decode time per set from tonight's measurement)
    Optional homr selector [filled by worker complement, section 2b]: only if tonight's verdict is yes; one command that takes our pred/ and homr's and writes a selected pred/.

## 3. Score (10:30Z-12:30Z)
Frozen scorer, model names: <PICK> (greedy, already on the board), <PICK>.beam (decode path), <PICK>.grpo.s0/s1 (RL), <PICK>.grpo.beam (RL + decode path), <PICK>.sel (selector) on olimpic-scanned tuning, smb-dev2, olimpic-drawn:
    systemd-run --user --scope -q -p MemoryMax=10G /data/nfs/ruggsea/historical-omr/.venv/bin/python train/predict_smt.py score train/runs/<folder> <set> tuning <model> <seed>
### 3b. Page level (homr cutter + our line reader), results under <model>.pr
One command per model, from a checkout of this branch or main with ops/page_reader_all.sh (needs data/eval/smb-dev2-pages, created by the manager, for the SMB row; without it that set is only scored with the manifest scorer and writes no result file):
    ops/page_reader_all.sh train/runs/<folder> <PICK>.pr <seed>
It runs, for smb-dev2-pages, musicorpus-val, openscore-lieder-camera-dev and openscore-quartets-camera-dev in this order: decode every system of every page on a free artemis card (flock), join the systems into one MusicXML per page, find the pages on which musicdiff crashes (they count as NED 1 and are listed in <work>/<set>/score_manifest.json), then score with the frozen scorer (tuning tier, no ledger look) so the rows land in data/eval/results/<PICK>.pr/. System boxes come from homr 0.7.1 and are cached in eval_pages/smb-dev2-pages/results/*.systems.json (model independent), so homr does not run again. Test run without result files: prefix HARNESS=0. Only some sets: SETS="openscore-lieder-camera-dev".
Time per set, measured with beat2.agerender.s0 on one free artemis card (NVIDIA L40S), crops written cold: smb-dev2-pages 376 s, musicorpus-val 506 s, Lieder dev 41 s, Quartets dev 130 s; whole command 17.5 min. A second model reuses the crops and is a few minutes faster; the 94M musvit encoder decodes slower than beat2 on the same card, so plan 20 to 25 min per musvit model. Models run one after the other; two at once need two free cards.
Reading the rows: every page is cut whatever its staff count, so Quartets (4 staves) and MusiCorpus (mostly 1 staff) score near 0.85 to 0.89: our model reads piano systems. The comparable rows are SMB pages and Lieder dev (piano form). Board so far (n=1 decode each): musvit40k.ft.pr s1 Lieder 0.1276, Quartets 0.8790, MusiCorpus 0.8694; s0 0.1456, 0.8884, 0.8277; beat2.agerender.pr s0 0.1968, 0.8623, 0.8755. hero1.mix50.s0.step96000.pr (seed 0, step_96000.pt pulled from Linz 12-01 03:20Z, LMX-plus target) Lieder 0.1117, Quartets 0.8652, MusiCorpus 0.7936 (frozen-scorer rows), SMB pages 0.1296 (manifest scorer, n=221, set not yet in data/eval). Round C was not run at page level (no run dir); the page-level comparison for the slide is hero against musvit40k.ft.s1 (Lieder 0.1276, SMB pages 0.1388). The same command repeats on the picked checkpoint; this run took 15 min.
Cold audit: opus-auditor on the numbers that go on the slide (12:30Z-13:00Z); the auditor reads the result files, not this kit.

## 4. Slide table (13:00Z), by hand from the result files, n beside every number
homr 0.7.1 0.2016 (n=1) | round C 0.2043 (n=3) | hero pick greedy | + decode path | + RL | SMB dev2 column (copista-28m 0.1518, round C 0.1641) | drawn twins | scope line: "scanned piano music, one system at a time; multi-part format measured, next".

## 5. Demo (13:00Z)   [filled by worker demo, section 5]
    docs/demo_1201/REBUILD.sh <run_dir>   (regenerates page + offline fallback for the pick in under 10 minutes)

## 6. Hussam's decoder (not applicable to a trained checkpoint)
The three-arm test on #142 (his cards, tonight) decides whether the final run after the talk starts from his LMX-plus text-pretrained decoder; the morning report carries the verdict. Nothing to run here.

## 7. If something is down: docs/HERO1_RESTART.md.
