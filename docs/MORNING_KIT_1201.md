# Morning kit, 2026-12-01. Written 22:35Z 11-30; the day report below is kept current (last update 10:20Z, date -u).

## Day report, 2026-12-01 09:45Z (label corrected from 11:20Z) (what stands now; numbers one run each unless n is given; lower is better)

**Words.** OMR-NED: edit distance between the written-out music and the true score divided by the true length (0.15 = about 15 wrong symbols in 100). OLiMPiC: the public scanned piano test set; its tuning part (1,396 lines) is the half we may look at, the confirmation part (1,076 lines) is sealed; scorer hash 47ede4e5. homr 0.7.1 and copista: the public programs we compare with. MuSViT: a picture encoder pretrained by PRAIG on 9.7M score pages, fine-tuned by us. LMX-plus: our output text format. SMB dev2: 909 real scanned systems (PRAIG Sheet Music Benchmark) never trained on. GRPO: Alina's reinforcement learning (8 sampled readings, pushed toward the better-rewarded ones). Start: one training run from one random seed. Readable also as a page: https://claude.ai/artifact/Ng5rdEaCzxr1QUAnYh6aSe

**The model.** hero1.mix50: MuSViT encoder fine-tuned + 8-layer decoder, LMX-plus target, OLiMPiC synthetic share raised to 50%, scan damage, constant learning rate, trained on Linz since 11-30 evening. Picked at 08:00Z: step 96,000, three random starts.
- OLiMPiC greedy 0.1566 / 0.1390 / 0.1618 (mean 0.1525, n=3); beam 8 + bar-sum rerank 0.1337 / 0.1186 / 0.1424 (mean 0.1316). homr 0.7.1: 0.2016. Previous best of ours: 0.1752.
- SMB dev2 (909 lines) 0.1173 / 0.1070 / 0.1237; rerank on s2 0.1162. Drawn twins (1,392) 0.1019 / 0.1011 / 0.1145.
- Pages: Lieder dev (24 pages) 0.1117 / 0.1152 / 0.1231; Quartets dev (82) 0.8652 / 0.8629 / 0.8787; MusiCorpus val (198) 0.7936 / 0.7970 / 0.8418. SMB dev2 pages: set being created now (221 pages), first numbers today.
- Pool scans (200 random old pages, no truth): the page reader + pick parsed 136 of 200; of the failures looked at, 11 of 12 pages carry no music.
- 13:20Z best decoding approach (development result, not audited, 3 decodes per line): averaged weights + rerank + voice reset + per-line vote of the three starts: OLiMPiC 0.0897 (single starts 0.0955), SMB dev2 0.0805 (0.0831), drawn 0.0656 (0.0685); DECISIONS 13:20Z.
- Later steps: the three-start mean is flat with noise from 96k on (128k 0.1525, 160k 0.1577, 192k 0.1481); single points swing 0.02-0.05; start 0 reads 0.1346 at 288k.

**What it is (cold audit 05:10Z, PASS WITH FIXES).** A development result: the 50% mix was added after seeing early tuning scores and the step was chosen while watching the same lines. Not the registered #140 rule (that named the 6% share runs, which sit at 0.23-0.25). Not a test on fresh data: the confirmation part is sealed (Ruggero, 09:20Z: keep it sealed until the RL and decode work is done and the best model is decided). Converter outside the scorer hash (mean 0.158 without the added direction symbols). SMB dev2 not called clean. Encoder pretrained on IMSLP images. Sentence for every slide and page: "On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data."

**Running now (results today).**
- Weight averaging (E2, #164): average of the 64k/96k/128k weights of start 0 reads 0.1349 / SMB 0.1001 / drawn 0.0852, about 0.02 better than the single weight on every set; starts 1 and 2 decoding; then rerank on top.
- Hussam's text scorer on the rerank (E1, #165): gain about 0.001 on OLiMPiC, under its 0.005 rule; SMB pending; heading for null.
- Long RL (#163, Alina's GRPO): arms A (control) / B / C on musvit40k.ft.s1 and beat2.agerender.s0, 30,000 steps on Linz, scored every 2,000 steps on OLiMPiC + SMB; first weights about 10:30Z. RL goes to the hero only if B or C beats A by 0.005 at two consecutive weights without losing on SMB. The short sweep (9 settings, 2k-6k steps) never beat the control.
- Page-level and rerank fills for every model (pagelevel2); SMB pages set.
- PR with every run's training curves (159 runs), the eval table and a prediction index, predictions copied to /data/nfs/datasets/historical-omr/runs/<model>/pred/, for Hussam, Kirill and Alina (exportlogs).
- Ten hero runs keep training on Linz (counted starts past 318k, mix50 s0 past 291k, s1/s2 past 235k).

**Done this morning.** Demo rebuilt on the pick and rehearsed (VERDICT READY; test beside it prints OMR-NED 0.0997 on 20 lines; fallback regenerated), freeze verdict FROZEN; README rewritten with the audited wording and read by two cold readers; compare tables (copista, homr, ours) and slide table; Hussam's decoder work reviewed (text pretraining never helped; 512-wide fresh decoder beat 256 at 40k, unposted); RL not applied to the hero after the short sweep (the long runs #163 test it again); board RL section made one table.

**Open for Ruggero.** After lunch: which is the best model (single 96k weight, averaged weights, with or without rerank), then whether to open the confirmation part once. Alina's PR #145: not accepted yet (his word). Width-512 training on the mix (E3, 15-18 GPU-h) waits for his word. Talk: not being made yet (his word).
Ruggero: "i want all of it tested, tuned and applicable on the best hero run by tomorrow morning". Four ideas; three apply to a checkpoint, one to the next training run.

**10:45Z additions.** Weight averaging (#164, mean of 3 starts, OLiMPiC / SMB / drawn, greedy): average 96k-256k 0.1255 / 0.0974 / 0.0898 against the single 96k weight 0.1525 / 0.1160 / 0.1058 (OLiMPiC gain 0.027, 95% interval 0.020-0.034); average 64k-128k 0.1357 / 0.1034 / 0.0943. Text scorer (#165): null, dropped. Running: averaged weights + bar-sum rerank. Long RL (#163): six runs training since 09:00Z, step about 2,400 of 30,000; first weights being scored on the lab H100s (Ruggero 10:25Z: any lab GPU today). Share PR #166 open (curves of 159 runs, every eval result, predictions of 179 models in the lab folder). E3 (512-wide decoder) dropped on Ruggero's word. Arm S (matched supervised control of the pilot) added to the board.

**11:16Z additions.** Legato comparison (docs/reviews/legato_compare_1201.md): on the one like-for-like set, OpenScore Lieder camera pages (page level, OMR-NED), ours 0.1117 on 24 of 64 pages (one start, development number) against Legato 0.449 and Legato 2 0.436 on all 64; on Quartets camera ours 0.8652 against 0.316 (behind, four parts do not fit our format); Legato reports no OLiMPiC, SMB, Polish or MusiCorpus number; its IMSLP piano set (0.342) is unscored by us. Verdict: state of the art on piano and voice pages by a wide margin, not on quartets, unproven on their set. Merges: #147 (Tim's rerank record) and #145 (Alina's GRPO code, reconciled: one shared bar-sum rule ops/barsum.py) merged; #159 (Hussam) replaced with the review fixes; #168 (Tim's lab code, voice-block reset) under review and measurement. Long RL step 2,000: every arm within 0.005 of its start; reward flat or falling; not positive. A second long RL with the shared bar-sum rule is submitted when the code lands. Formal rules: no verified checker exists anywhere; one shared exact-fraction function instead. Clean from-scratch model: round C already is one; not worth an hour today.

**11:41Z additions.** Averaged weights + rerank (OLiMPiC / SMB / drawn, one run): s0 0.1019 / - / 0.0701, s1 0.1001 / 0.0903 / 0.0734 (96k rerank 0.1337 / 0.1186; homr 0.2016); s2 running. Voice-block reset (Tim's fix, PR #168 merged): s0 rerank 0.1337 -> 0.1229, s1 0.1186 -> 0.1108, SMB s1 0.1012 -> 0.0961; above the 0.005 keep rule so far. Long RL step 4,000: B 0.1780, C 0.1770 on MuSViT, worse than step 2,000 and than the start 0.1753; the plain-training control at 50,000 steps: 0.1484. RL negative; plain training wins by 0.03. Candidate best model for the after-lunch choice: averaged weights + rerank (+ voice reset once measured on it).

**11:44Z addition, state of the art (docs/reviews/sota_landscape_1201.md).** On our lines and scorer we beat every open system we could run: OLiMPiC tuning 0.1525 (3 starts) vs homr 0.2016, Zeus 0.2494, copista-28m 0.2841; SMB dev2 0.1160 vs copista 0.1518, homr 0.2668; at 94M parameters (Zeus ~7M, SMT ~11M, copista 31M, Transcoda 59M; Legato ~0.95B, U-MusT ~0.35B, rokot and Cecilia 2B have no number on our lines). No published table contains us; U-MusT's SER 13.67 on the official OLiMPiC test is another metric on a split we have not run; the IMSLP leaderboard has an entry at 0.1232 (copista 0.1643), we have none. Verdict: some truth; one leaderboard submission plus one SER run on the official test would settle it.

**12:42Z additions.** FULL STACK (averaged weights 96k-256k + beam-8 bar-sum rerank + Tim's voice-block reset), one run per start: OLiMPiC 0.0948 / 0.0937 / 0.0982, mean 0.0956; drawn 0.0677 / 0.0698 / 0.0679; SMB (without the reset) 0.0847 / 0.0903 / 0.0856, mean 0.0869. Against single 96k greedy 0.1525 and homr 0.2016. Candidate for the after-lunch choice; same development-result caveats. Voice reset verdict KEEP (0.011 greedy, 0.009 reranked, no set worse). Page cutter: the Legato 2 detector matches homr on SMB pages (1,243 systems each) and scores worse behind our reader on Lieder (0.1457-0.1725 vs 0.1117): keep homr as cutter. Long RL step 4,000 on round C: B 0.1949, C 0.1945 (start 0.1967), flat; MuSViT control at 90k 0.1484. PRs: #145, #147, #167 (Hussam, replacing #159), #168 merged; #166 open. Issues: 30 open, 11 ready-to-close for the Manager. Clean-up: branches 60 -> 33, 34 review files archived.

**13:26Z additions.** BEST DECODING APPROACH: three-start consensus on the full stack (Tim's rule re-measured with our scorer): OLiMPiC 0.0897, SMB 0.0805, drawn 0.0656 (full stack per-start mean 0.0956 / 0.0831 / 0.0685; homr 0.2016); three decodes per line. Page level of the averaged stack, Lieder dev: 0.0931 / 0.0998 / 0.0992 (with reset 0.0922 / 0.0990 / 0.0940) against 0.1117 for the single weight: the gains carry over to whole pages. IMSLP piano leaderboard: 32 pages decoded, submission JSON ready, the Space needs Ruggero's browser login (sent to him). Deck live at https://ruggsea.github.io/cs2omr-pitch/ (slot 15:00Z). Archive: Mahler Trauermarsch piano arrangement (Lühl 1996, ARCHE) read and played; time-signature check in progress.

## 0. Pick the checkpoint (09:00Z)
Board: https://fate-championships-resources-river.trycloudflare.com (hero section). Rule (#140): per start, the last kept weight unless its OLiMPiC curve turned up; among starts (musvitplus s0/s1/s2, musvitlmx, musvitwide, musvitcombo, mix25, mix50) the lowest OLiMPiC tuning score with SMB dev2 and the drawn twins not contradicting (a start that wins OLiMPiC by 0.01 but loses SMB by 0.03 is not the pick; write the reason in DECISIONS). Weights: musica-lnz:/scratch/fs201276/rl41113/omr-runs/<run>/step_<N>.pt (+ manifest.json). Pull into the worktree as train/runs/<run>.step<N>/last.pt; the curve watcher's folders already have it for scored points.
    PICK=<run>.step<N>     # e.g. hero1.musvitplus.s1.step288000


**Added 02:50Z (date -u), from the night:** the pick reads OLiMPiC tuning and SMB dev2 together: a checkpoint whose SMB is more than 0.02 above the run's previous point is skipped for the previous one (hero1.musvitplus.s1 at 128k: OLiMPiC 0.2277 but SMB 0.1933 from 0.1288, 0 failed lines). State of the curves at 02:45Z: hero1.mix50.s0 (OLiMPiC share 50%) 0.1566 / SMB 0.1173 at 96k, the best hero run; its two sister starts mix50.s1/.s2 are 2.5 h behind (32k: 0.2137 / 0.2386) and give the win rule its three starts if they follow; counted starts (6% share) 0.23-0.25 at 96k-128k; combo and wide 0.2163 at 96k. If mix50 is the pick, the win rule's three starts are mix50.s0/.s1/.s2 at the same step, not the counted starts; say so in the slide. **04:50Z: at step 96,000 the three mix50 starts read 0.1566 / 0.1390 / 0.1618 (mean 0.1525; audited 05:10Z, PASS WITH FIXES; talk sentence: "On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data." Always add: converter outside the scorer hash (mean 0.158 without direction symbols); rerank 0.1337 is one start, tuned here; SMB not called clean; IMSLP encoder exposure not excluded): a development result chosen on these lines (NOT the registered #140 rule, whose runs are musvitplus s0-s2; audit 05:10Z); the pick chooses the common step (96k, or a later one if all three are better there and SMB does not rise), then the cold audit (section 4), then the rerank on all three (section 2). **Decision for Ruggero this morning (only he can take it): open the OLiMPiC confirmation part once, for the picked checkpoint of the three starts, so the M5 rule (beat every reproduced baseline on confirmation-dev) can be judged before the talk; without his word the talk shows tuning-set numbers only, labelled so.** RL stage: OFF, decided 03:10Z (sweep closed: no GRPO cell beats the equal-time continued-training control 0.1680; best cell 0.1678 at lr 3e-6 / 2k; lr 3e-6 / 6k 0.1717; every lr >= 1e-5 cell worse than the start). Section 1 is therefore: continue training the picked checkpoint on Linz with the same recipe for the window, and run beam-8 + bar-sum rerank at decode (section 2): measured 03:45Z on hero1.mix50.s0 step 96k: greedy 0.1566, beam 8 0.1533, beam 8 + rerank 0.1337 (results hero1.mix50.s0.step96000.beam8 / .beam8rerank). RL code stays for a later round.

## 1. RL stage: NOT APPLIED (decided 03:10Z, sweep closed 04:00Z, 9 of 9 cells)   [written by the lead 07:10Z; grporeview did not answer]
Closed table, OLiMPiC scanned tuning (1,396 lines, frozen scorer, one run each). GRPO = the model samples 8 readings per line and is pushed toward the ones the reward prefers; "cwd" = the same cell with the reward's bar-sum and tie terms weighted (the cw_ cells use weights 0.05/0.05 unless stated; cwd_ cells use the alternative weighting named in the cell).
- Pilot, start beat2.agerender.s0 (0.1967): arm A continued SFT 0.2065; arm B truth-match reward 0.1940; arm C truth + bar-sum 0.05 + tie 0.05 0.1923.
- Pilot, start musvit40k.ft.s1 (0.1752): arm A (equal-time control) 0.1680; arm B 0.1735; arm C 0.1678.
- Sweep on musvit40k.ft.s1 (arm C reward, 4,000 steps unless stated; control 0.1680): lr 1e-5 0.1821; lr 1e-5 bar 0.025 tie 0.1 0.1960; lr 1e-5 t 1.2 0.2063; lr 3e-5 0.2353; cwd lr 3e-5 0.2769; cwd t 1.2 0.1970; lr 1e-5 bar 0.1 0.1702; lr 3e-6 6k 0.1717; cwd bar 0.025 tie 0.1 0.1953.
- Verdict: no cell beats the equal-time continued-training control (best 0.1678 vs 0.1680, within noise); higher lr or temperature is worse than the start. RL is not applied to the hero; the window goes to continued training of the pick plus the decode path of section 2. RL code and Alina's PR #145 stay for a later round (merge verdict pending from grporeview).

## 2. Decode path on the pick, in parallel with 1 (09:05Z-10:30Z), Tim's rule   [filled by worker beamrerank, section 2]
    (one command: beam 8 + bar-sum rerank [+ key check if it won tonight], writes pred/ for olimpic-scanned, smb-dev2, olimpic-drawn; decode time per set from tonight's measurement)
    Optional homr selector [filled by worker complement, section 2b]: only if tonight's verdict is yes; one command that takes our pred/ and homr's and writes a selected pred/.

## 3. Score (10:30Z-12:30Z)
Frozen scorer, model names: <PICK> (greedy, already on the board), <PICK>.beam (decode path), <PICK>.grpo.s0/s1 (RL), <PICK>.grpo.beam (RL + decode path), <PICK>.sel (selector) on olimpic-scanned tuning, smb-dev2, olimpic-drawn:
    systemd-run --user --scope -q -p MemoryMax=10G /data/nfs/ruggsea/historical-omr/.venv/bin/python train/predict_smt.py score train/runs/<folder> <set> tuning <model> <seed>
Page level (homr cutter): docs/... [filled by worker pagereader, section 3b]: one command per model on smb-dev2-pages, musicorpus-val, Lieder dev, Quartets dev, results under <model>.pr.
Cold audit: opus-auditor on the numbers that go on the slide (12:30Z-13:00Z); the auditor reads the result files, not this kit.

## 4. Slide table (the one table for the talk slide; filled 2026-12-01 by the README worker from the result files, 6 rows; n beside every number)
(The brief called this "section 5"; the file's section 5 is the demo, owned by worker demo, so the table is here under its original heading.)
Lower is better, frozen scorer 47ede4e5f495926e, development lines, one decode run per start.

| model | OLiMPiC scanned (1,396 lines) | SMB dev2 (909 systems) | drawn twins (1,392 lines) |
|---|---|---|---|
| homr 0.7.1 (n=1) | 0.202 | 0.267 | not scored |
| copista-28m (n=1) | 0.284 | 0.152 | not scored |
| our round C, earlier best (OLiMPiC: mean of 3; others n=1) | 0.204 | 0.164 | 0.137 |
| our 6% share runs, step 256k (3 starts) | 0.208 / 0.199 / 0.233 | 0.115 / 0.103 / 0.126 | 0.100 / 0.094 / 0.115 |
| our pick, 50%-mix step 96k, greedy (3 starts) | 0.157 / 0.139 / 0.162 | 0.117 / 0.107 / 0.124 | 0.102 / 0.101 / 0.115 |
| our pick + beam 8 + bar-sum rerank (OLiMPiC 3 starts; others start 0 only, n=1) | 0.134 / 0.119 / 0.142 | 0.107 | 0.083 |

Under the table, verbatim: "On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data." Footnote: "rerank rule tuned on these lines, one run each; converter outside the scorer hash (mean 0.158 without direction symbols); SMB dev2 not called clean; encoder pretrained on IMSLP images; homr 0.7.1 probably saw our test songs." Scope line: "scanned piano music, one system at a time; multi-part format measured, next".
Sources: data/eval/results/<model>/<set>.tuning.json; docs/reviews/hackathon_compare_1126.md has the same numbers with ci95.

## 5. Demo (13:00Z)   [filled by worker demo, section 5]
    docs/demo_1201/REBUILD.sh <run_dir>   (regenerates page + offline fallback for the pick in under 10 minutes)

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

**Pick table, 07:00Z (three mix50 starts, greedy, OLiMPiC / SMB / drawn):**

| step | s0 | s1 | s2 | mean OLiMPiC |
|---|---|---|---|---|
| 96k | 0.1566 / 0.1173 / 0.1019 | 0.1390 / 0.1070 / 0.1011 | 0.1618 / 0.1237 / 0.1145 | 0.1525 |
| 128k | 0.1620 / 0.1122 / 0.1051 | 0.1334 / 0.1209 / 0.1017 | 0.1622 / 0.1242 / 0.1054 | 0.1525 |
| 160k | 0.1417 / 0.1043 / 0.0916 | 0.1712 / 0.1138 / 0.1362 | 0.1601 / 0.1202 / 0.1139 | 0.1577 |
| 192k | 0.1419 / 0.1155 / 0.0920 | 0.1626 / 0.1186 / 0.1151 | 0.1399 / 0.1119 / 0.1015 | 0.1481 |

**PICK, decided 08:00Z: step 96,000** (tie with 128k on OLiMPiC, better on SMB, rerank done on all three starts; 192k mean 0.1481 is inside the noise and start 1 is worse there than at 96k). Shown model: start 0 (page-level, atlas and demo already on it) unless the demo can swap to start 1 (0.1186 reranked) in time.

**09:25Z, Ruggero's answers (DECISIONS 3ab085a7):** confirmation part stays sealed until the RL and decode work is done after lunch and the best model is decided; the talk is not being made now; Alina's PR #145 not accepted yet; new experiment: long RL runs on the experimental models (worker rllong, issue to be filed), RL goes to the hero only if the line keeps going up and OLiMPiC + SMB improve; Hussam's decoder work reviewed for follow-up experiments (worker decoderrev). Keep training, evaluating and trying.
