VERDICT: Keep one piece of Tim's lab (the voice-block reset, to be re-built and re-measured on the hero); do not train a clean from-scratch model now, because round C is already that model and one hour of training reaches only about 0.36 to 0.39.

# Review of the overnight lab in issue #162 and the clean from-scratch question (2026-12-01)

Written 2026-12-01 about 11:50Z for Ruggero's two questions: what in #162 is worth keeping, and could we train our own homr-like model from scratch so that nothing in it has seen the test pages. No GPU, no training, no decode was used. No result file was changed.

How to read it. VERIFIED = I read it in the file named. ISSUE = a number only in the text of issue #162 (interim, tuning, not audited by us). INFERRED = my arithmetic. Scorer: OMR-NED, lower is better, frozen scorer 47ede4e5f495926e. Sets: OLiMPiC scanned tuning (1,396 lines), SMB dev2 (909 systems), drawn twins (1,392 lines). Noise rules used: 0.02 between neighbouring checkpoints (the project margin for a model change), 0.005 for a decode rule on the same weights.

## 0. What I could and could not read

- Tim's lab folder `/data/nfs/tims/omr-lab` is NOT readable by this account (Permission denied, also for `/data/nfs/tims`). Everything about the lab comes from the text of issue #162 (opening post, interim results at 04:00Z, morning summary at 07:10Z). There are no comments on the issue.
- The only lab code in our repository is PR #147 (`results/hack53_barsum/`, the bar-sum rerank, already part of our decode path). The voice reset, the solver, the pooled reranker and the ruler head are NOT in any PR or branch of ours (checked: `gh pr list`, `git branch -a`, grep for the reset in our `.py` files).
- So "exact code location in Tim's lab" cannot be given from the folder. Where I say "needs Tim's script", the ask is: Tim copies the script and its SPEC into a pull request (the issue says verdict files stay on pippi until copied into a PR). Where I can name the place in OUR code where it plugs in, I do.
- All lab numbers are Tim's agents' own, from heavy selection on the tuning lines (the issue says so: "optimistic even with song-level CV"). None is audited. Most were measured on round C or MuSViT 40k, not on the hero.

## 1. One row per project

Plain words, then the number Tim's issue reports, then the four judgements. "On hero without retraining" = can it be applied to our picked model hero1.mix50 step 96k by changing only how its output is decoded or converted.

| P | what it is | reported number (all ISSUE, n = starts, set) | clean? | on hero, no retraining | verdict |
|---|---|---|---|---|---|
| P1 | A learned reranker. For each line it takes the answers of several systems (seven: round C x3, MuSViT 40k x2, hero step 96k greedy, homr e12) and learns, with song-level cross-validation, which candidate to trust. | Seven systems + reset: 0.1002 to 0.1047 on tuning, SMB 0.086 to 0.087. Five systems (no hero, no homr): 0.1060 to 0.1133, SMB 0.087 to 0.090. Earlier medoid 0.1416. Song-level CV, tuned and selected on tuning. | No. MuSViT is in the pool (IMSLP exposure, L-2026-11-30-musvit-contamination). The seven-system pool also holds homr e12 "with clean nets", which in our own run is the 0.3520 system (docs/reviews/homr_clean_full_number.md), so it adds little. A "fully clean pool" arm (e11c) exists, its number is not in the issue. | Yes, but it needs the beam output of seven systems per line, not hero alone. | LATER. Largest claimed gain (hero reranked 0.1316 to about 0.10), but it is a pool of seven models, selected on the lines it is scored on, and Tim himself says it must be run once on an untouched set. Our untouched set is the sealed confirm part, which is Ruggero's word. Not integrated now. |
| P2 | Bar-local re-decoding. For bars that do not add up, the model decodes again only that bar under constraints, and a five-model judge picks among the candidates. | 0.1677 (n=3, round C), minus 0.0092 against the #53 rerank (0.1711 vs 0.1803 n=3 tuning). The 07:10Z summary says the gain is about 40% smaller once the voice reset is on. | Round C only: clean in the sense of not using MuSViT. The five-model judge uses MuSViT systems, so the judge arm is not clean. | Yes (second decode pass, no training). | DROP. 0.0092 times 0.6 is about 0.0055 on round C, at the 0.005 rule edge, on a model that already has a bar-sum rerank, and costs a second decoding pass per bad bar. Not measured on the hero. |
| P3 | A different target format that writes music by time slice. | 40k steps, 4 starts: tuning minus 0.024 but SMB plus 0.020. Tim's verdict: no gain. 120k continuation running (about 12Z). | Own training, clean of MuSViT unless built on it. | No, it is a new format (retraining). | DROP. Better on one set and worse on the other by the same size is not a result. Reopen only if the 120k continuation improves both sets. |
| P4 | Self-supervised encoder pretraining (SimMIM, MAE) on about 330k old scans. | Test-time MAE adaptation "catastrophic" (no number in the issue). Pretraining arms still training on MUSICA, 08Z to 09Z. | Unknown. Depends on where the 330k scans come from; if they are IMSLP-linked library scans they can include the test works. Not stated in the issue. | No (retrains the encoder). | LATER. The test-time adaptation part is DROP. The pretraining arms are the only route in the lab to a clean MuSViT-like encoder (section 3). Wait for the 40k arms, read them against the drawn twins and the MuSViT 40k control. |
| P5 | Reinforcement learning with truth-free rewards: bar validity, render-and-compare. | SMB 0.1641 to 0.139-0.145, single starts. The matched supervised run "does as well or better on tuning". Replay control running, ends 11-12Z. | Own training. | No (training). | DROP. Our own long RL result is the same: GRPO at 3e-6 equals equal-time continued training (0.1678 vs 0.1680, STATE.md), and every rate at 1e-5 or higher was worse than the start. Tim's own control already says the same. |
| P6 | A ruler head: a small extra output that predicts the x position of each note, used to check rhythm against the page. | No gain: with rerank at most minus 0.0012, about 0 with the reset. Also #149 (attention ruler) and #150 (homr x repair): no gain. | n/a | n/a | DROP. 0.0012 is a quarter of the 0.005 rule. |
| P7a | The voice-block reset. Our LMX models often write a `<backup>` of the wrong size, so a voice starts at the wrong place. The fix puts every voice back at the bar start. No parameters. | Round C greedy minus 0.0216 (n=3), SMB minus 0.0145. MuSViT 40k minus 0.0130 / minus 0.0086 (n=2). Hero step 96k greedy 0.1566 to 0.1431 (start 0 only, minus 0.0135). Repair precision 0.96 to 0.995. | Yes for what it uses: only the model's own output, no truth, no other model, no pretrained nets. It repairs output of any model, MuSViT or not. | Yes. It is a change in how the predicted tokens become MusicXML. | KEEP. The only item with a gain well above the 0.005 rule on three round C starts, on SMB, and on the hero start measured. See section 2. |
| P7b | The rhythm solver. For bars that do not add up, a constraint solver picks durations using homr e12 durations and x positions as evidence. | Round C + #53: 0.1803 to 0.1610 (n=3), held-out half minus 0.0190 [minus 0.0257, minus 0.0123]; SMB minus 0.0182. "Clean evidence only" arm: round C + #53 minus 0.0186 (held-out half, n=3), MuSViT minus 0.0120, SMB minus 0.0195. | The 0.1610 arm is NOT clean: homr e12 uses released staff nets that saw the test songs (Tim says so himself). The "clean evidence only" arm is clean of homr, but I cannot tell from the issue which systems supply the evidence; if MuSViT outputs do, it inherits that caveat. | Yes (uses n-best and evidence files). | LATER. Re-measure on the hero after the reset is on: the reset removes many of the same invalid bars (P2 shrank 40% when the reset was added), so the 0.019 will shrink by an unknown amount. Needs Tim's script and the evidence definition. |
| P8 | Targeted synthetic training data for residual failures (tuplets, old-style quarter rests). | Old-style quarter-rest confusion minus 96% on the affected songs; overall not significant at n=2. 3-seed and scratch runs on MUSICA. | Own data. Clean of the test pages only if the glyph data is drawn, not cut from scans; not stated. | No (retraining). | LATER (and DROP if the 3-seed result at about 12Z is flat). A big drop on a few songs with no overall change is not a result. Retraining the hero has no slot before the confirm decision. |
| other | #160 MBR inside one beam, #148 bar penalty in the beam, #149, #150, #151 combinations | all "no gain" (ISSUE) | n/a | n/a | DROP, all done. |

Also in the issue: "#157 hero mix50 checkpoints + #53 rerank, padded decode path: step 32k n=3, 0.2255 to 0.2079 (SMB 0.1541 to 0.1396)". Rerank gain 0.0176 at step 32k (an early point, not the pick); our own number at 96k is 0.1525 to 0.1316 (0.021, n=3, one run each, tuned on these lines). Same direction, nothing to integrate.

Overlap with work already running here. Weight averaging of the pick is #164 (decode only, partial: 0.1349 on start 0, starts 1 and 2 pending). The text-decoder scorer on the rerank is #165 (about 0.001, under its 0.005 rule, STATE.md). Tim's pooled reranker would be a third way to add a scorer on top of the same candidates and should be read against those two.

## 2. The KEEP: voice-block reset (P7a)

**Where it is in Tim's lab.** Not readable. The issue names no path for it; it says only that it "fixes mis-sized `<backup>` in LMX outputs" and that it "changes only the system's output, not the truth or the scorer". The frozen pipeline folder is `results/final_pipeline` on pippi. Ask Tim to put the reset into a pull request (one function, its SPEC, the repair-precision check). I could not verify any detail of how it decides a backup is mis-sized.

**Where it plugs in on our side.** The LMX-plus to MusicXML converter, `train/lmxplus_target.py`: `lmxplus_to_musicxml()` writes the file the scorer reads, and the class method `process_backup` (about line 128, inside the `_plus_classes()` block that runs in the lmx venv) is the place a `<backup>` becomes a position inside the bar. The same converter is used for the training labels, so the reset must be a flag that is on only when converting predictions, never truth (the truth is the digital score, not LMX output; the hero's own labels are LMX-plus, so a reset on labels would change the training target).

**What it needs.** Input: the predicted LMX-plus token string per line, exactly what is in `/data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.step96000/pred/olimpic-scanned.tuning.jsonl` (and `smb-dev2.tuning.jsonl`). Output: the same line as MusicXML with every voice reset to the bar start, then the unchanged frozen scorer. Rescoring needs no GPU: the rerank n-best are text too.

**Effort (my estimate).** Re-building from the one-line description: 45 to 90 minutes of code and a unit test (token string with a wrong backup in, expected bar out). Rescoring 1,396 + 909 lines for three starts on CPU: about 30 minutes. If Tim sends the script it is 20 minutes of wiring. Total 1 to 2 hours, all CPU.

**Expected gain on the hero.** Greedy: Tim measured 0.1566 to 0.1431 on start 0 (one start, minus 0.0135), against minus 0.0216 on round C n=3 and minus 0.0130 / minus 0.0086 on MuSViT 40k. INFERRED for the hero: minus 0.010 to minus 0.014 greedy, SMB about minus 0.010. On top of the bar-sum rerank the gain is smaller, because the rerank already picks beam candidates with valid bars (Tim: P2 gain 40% smaller, ruler 0.0012 to about 0). INFERRED: minus 0.004 to minus 0.010 on the reranked 0.1316. That is at or above the 0.005 rule, and it must be re-measured on the three hero starts before any claim.

**Caveats to write down when it is adopted.** (1) Tim's numbers are on round C and MuSViT 40k and one hero start, tuned on tuning, not audited. (2) The converter is already outside the scorer hash (LIMITATIONS 2026-12-01 05:10Z: mean 0.158 without the added direction symbols); a reset adds a second converter-side change, so it needs its own version stamp, a LIMITATIONS entry, and a result reported both with and without it. (3) A cold audit (opus-auditor) before any number goes into the paper. (4) The reset repairs the output, it does not make the model read better; the drawn twins and SMB are the checks that it also holds off the tuning lines.

No other row is KEEP. P1 and P7b are LATER because their gain on the hero is unmeasured and their code and evidence are not available to us.

## 3. Clean from-scratch homr-like model: is it doable in 1 hour, does it help?

### 3.1 What "no test contamination" requires

1. The encoder must never have seen IMSLP pages. MuSViT was pretrained on 9.7 million IMSLP pages with no released list (LIMITATIONS L-2026-11-30-musvit-contamination); OLiMPiC scanned tuning is made of IMSLP scans. So the hero encoder is excluded. A random-start encoder (ConvNeXt, as in round C) is clean in this sense. A self-supervised encoder is clean only if its scan source excludes the test works.
2. The decoder must start random (hero already does; Hussam's text-pretrained decoders were from a corpus with a leak history and gave no gain).
3. The training lines must not contain the test songs or other versions of them: the line-leak chain (v1, v2, v1b, work key) is in place; its measured gaps are in docs/reviews/arrangement_leak_1110.md (44 of 2,422 unchanged eval lines kept in the pool, 28 tuning and 16 confirm; other arrangements of the same work are caught for 9 of 19 versions found by hand).
4. Any helper nets must also be clean. This is where homr broke for us (below).

Which of our data are clean in this sense (from README, STATE, LIMITATIONS; I did not re-run any check):
- Clean of IMSLP exposure: our own rendered lines (verovio and MuseScore from scores of PDMX, OpenScore and similar; the full set is 156,290 lines), the OLiMPiC synthetic lines (drawn, 8,219), scan damage applied on top, and the drawn twins as a test set.
- Not clean: anything using the MuSViT encoder; SMB dev2 ("not called clean", STATE.md); homr 0.7.1 and homr main (trained on our test songs, 0.1274); homr e12 with released nets (released nets unchecked, L-2026-11-27-a); copista (PDMX overlap with Lieder and quartets, LIMITATIONS 212).

### 3.2 Is round C already that model?

Mostly yes. Round C (beat2.agerender.s0, beat3.agerender.s1, .s2): SMT, 10.9M parameters, ConvNeXt encoder from random weights, scan damage, 8,000 rendered lines plus the OLiMPiC synthetic lines (16,000), 256,000 steps. OLiMPiC scanned tuning 0.1967 / 0.1998 / 0.2164, mean 0.2043, n=3 (README, STATE). It has no IMSLP-pretrained component. What it still carries: the leak chain's measured gap (3.1 item 3) and the same selection-on-tuning caveat as every model here. It does not beat homr 0.7.1 (0.2016, n=1) by the 0.020 margin: no win claim.

Our own attempt at "homr-like infrastructure from scratch" already exists and is the answer for that half of the question: the homr transformer retrained by us on data without our test songs (issue #49, T210, docs/reviews/homr_clean_full_number.md). With the released staff nets it reads 0.1737 (n=1, but not clean). With staff segmentation and relation nets also trained clean by us it reads 0.3520 (n=1, 13 lines failed). The transformer alone cost about 37 H100-hours for 6 epochs (D-2026-11-27-b, 2.8 s per step) and the run stopped at epoch 12 of 35. The cause of the net failure was not found. A homr-style model with the full staff-detection chain is therefore a multi-day job with a known open fault, not a one-hour job. The line-reader route (round C, hero) skips the staff nets and is the cheaper clean path.

### 3.3 What 1 hour on 4 GPUs buys (measured speeds, not guesses)

| run type | speed | source |
|---|---|---|
| Round-C-recipe SMT (ConvNeXt, scratch), 40k steps, batch 16, Linz H100 | about 1.0 GPU-h (11 steps/s): format2.olimpic8k.lmx s0-s4 each 1.008 to 1.012 h | VERIFIED, train/runs/*/manifest.json |
| same, 256k steps | 8.4 GPU-h (8.4 steps/s): beat2/3.agerender 8.42 to 8.43 h | VERIFIED, manifests |
| same, 40k steps on hel L40S | 0.75 to 0.93 GPU-h (about 14 steps/s) | VERIFIED, manifests format2.*.s0 to s2 |
| Hero (MuSViT + 8-layer d256 decoder, 94M), Linz H100 | 6.8 steps/s stated in #140; manifest mix50.s0: 260,000 steps in 9.63 GPU-h = 7.5 steps/s. 40k steps = 1.5 to 1.6 h | ISSUE #140; VERIFIED manifest |
| Artemis cards 0 to 3 | L40S, 46 to 49 GB each, 21 to 41 GB already in use at 11:50Z (nvidia-smi), so not free now | VERIFIED nvidia-smi |

What fits in one hour: four independent starts of 40k steps on four cards (about 1.0 h each on H100 speed, 0.75 to 0.93 h on L40S as measured on hel). I did not find a measured multi-GPU speed-up for one run, so I do not count on 4 cards training one model faster. A 256k-step run is 8.4 H100-hours per start: not one hour on any count.

### 3.4 What number it would reach

- From scratch, 40k steps, round-C recipe, OLiMPiC tuning: 0.3643 / 0.3897 (tup40k.ctrl.s0/s1, in STATE.md); plain LMX with ConvNeXt 0.4341 / 0.3986 (ctrl40k, hussam_decoder_review_1201.md 1.2). So one hour gives about 0.36 to 0.39, which is 0.16 to 0.19 worse than round C and about 0.2 worse than homr 0.7.1.
- At 256k steps the same recipe gives 0.2043 (round C, n=3); more steps beyond that were not tried for this recipe except the 512k round A, which is not better in our records of the earlier rounds (I did not re-read it).
- With the MuSViT encoder the same 40k steps give 0.2096 / 0.1752 (musvit40k.ft), and Hussam's fresh 512-wide decoder 0.1665 / 0.1496 (B pictures only, 40k, overfit to B, SMB and drawn not scored). Hero reaches 0.1525 (n=3, 96k). All of these carry the MuSViT caveat; the gap between ConvNeXt scratch and MuSViT at equal steps (about 0.17 to 0.19 at 40k) is the encoder.
- A clean 1-hour model therefore reads about 0.36 to 0.39. A clean 8-hour model reads about 0.20. Reaching the hero's 0.15 needs a better encoder, not more hours on the same one.

### 3.5 Does it bring a benefit over the drawn-twins control we already use?

Not enough to pay for it, because the control already answers the contamination question as far as it can be answered:

- Round C (clean encoder) on the drawn twins: mean 0.1460 (3 starts); on the scans 0.2043; scan gap 0.0589 (docs/reviews/clean_drawn_vs_scanned_1130.md, VERIFIED).
- Hero on the drawn twins 0.1019 / 0.1011 / 0.1145 (mean 0.1058); on the scans 0.1525 (n=3). Gain over round C: 0.040 on the drawn twins (pictures that no IMSLP crawl contains), 0.052 on the scans. The extra 0.012 on the scans is the most one could blame on page familiarity; it equals one start SD (0.012) of the hero, so it cannot be told from zero. INFERRED, and not clean as an experiment: hero also differs from round C in target (LMX-plus), data mix, damage and size, so part of the 0.040 is not the encoder either way.
- So the data say: most of the encoder gain shows on pictures the encoder cannot have seen. A scratch model would remove the doubt about the remaining 0.012 at the price of a worse model (0.20 at best in 8 hours).
- The one thing a clean model would add that the control cannot: an absolute number on the real scans with zero IMSLP exposure, to quote against homr. Round C is that number today (0.2043, no win).

The cheaper way to a clean encoder is P4: pretrain our own encoder on scans that exclude the test works, then fine-tune as MuSViT is. Whether it can match MuSViT is not known; Tim's arms finish at 08Z to 09Z on MUSICA, and the issue gives no score yet. That is the only experiment that would produce "hero-like and clean", and it is a multi-hour job on a free-queue GPU, not a one-hour job.

### 3.6 Recommendation (one paragraph)

Do not train a clean from-scratch model in the hour. Round C is already the clean-encoder model and reads 0.2043, which does not beat homr 0.7.1; one hour of the same recipe reaches only 0.36 to 0.39, and retraining the full homr chain was tried (37 H100-hours for the transformer, 0.3520 with clean staff nets) and failed on the staff nets. The contamination worry about MuSViT is already bounded by the drawn twins: the hero gains 0.040 over round C on drawn pictures that no crawl contains, against 0.052 on the scans, and the 0.012 difference is inside one start's spread. Spend the hour on the voice-block reset instead (section 2), and keep the drawn twins as the stated control in the paper. If Ruggero wants a fully clean headline number later, the route is Tim's P4 encoder (or our own pretraining on non-IMSLP scans) read at 40k steps against the MuSViT 40k control, not a from-scratch rebuild.

## 4. Open items for whoever picks this up

1. Ask Tim for read access to `/data/nfs/tims/omr-lab` or a pull request with the reset, the solver, the P1 `final_pipeline` script and its SPEC. Speaking to Tim is Ruggero's.
2. The P1 pooled reranker is to be run once on untouched data. We have exactly one such set (the sealed OLiMPiC confirm part). That decision is Ruggero's; confirm stays sealed until the RL and decode work is done (STATE.md).
3. Issue #158 (round C + rerank on confirm, one look without authorisation) is already in LIMITATIONS; nothing in this review uses it.
4. I did not check that the lab's "clean" pools never used the confirm part: #158 shows an agent did look once, so each claim of "untouched" needs the ledger.

VERDICT: Keep the voice-block reset (re-build it in our converter and re-measure on the three hero starts, 1 to 2 hours on CPU), park the pooled reranker and the solver until they can be re-measured, drop the rest; do not build a clean from-scratch model now, since round C already is one and an hour of training reaches only 0.36 to 0.39.
