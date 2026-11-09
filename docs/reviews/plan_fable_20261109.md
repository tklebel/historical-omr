# Cold review: historical-omr training and evaluation plan (PLAN_v2 + STATE/DECISIONS/LIMITATIONS/PAPER + code)

Reviewer: cold, read-only, 2026-11-09. Everything below was checked against the files named; paper numbers come from the project's own
docs/eval_landscape.md (which states its read depth) and docs/COPISTA_NOTES.md. I did not re-read any paper myself; where a claim about a
competitor rests on those notes I say "per project notes".

Repo: /data/nfs/ruggsea/historical-omr (data/ -> /data/nfs/datasets/historical-omr).

## Verdict: NOT-READY for autonomous hill-climbing

Not because the harness is sloppy (it is unusually careful) but because (1) the only dev distribution is one printed single-system set that
shares nothing with four of the five sealed page-level test sets, (2) there is no page-level inference path at all, so the loop cannot
produce a test-set number for its own models, (3) the confirm and sealed ledgers do not enforce the one-look rule against a loop that mints
new stage names or new checkpoints, (4) every CI is per line, not per song, so every "win" is anti-conservative, (5) the prediction
converters are outside the frozen harness hash, and (6) the bar (copista-28m 0.090 NED on quartets, reproduced) is far below anything in
reach of 91k monophonic folk lines plus 8k OLiMPiC lines on 175 remaining GPU-h.

## 1. Baseline coverage

What a reviewer of an OMR paper on printed historical / handwritten / camera scores, outputs kern/LMX/MusicXML/ABC, expects (2026):
end-to-end page models LEGATO 1 and 2 (ABC), Transcoda-59M (kern), SMT++ (kern; and SMT/SMT-NeXt for system level), Zeus (LMX, system
level, the OLiMPiC authors' model), copista-28m/2m (detector+rules, MusicXML, current leaderboard top), rokot-omr-2b (ABC, system level),
rule systems Audiveris, oemer, homr; plus the leaderboard-only entries (clefscan, singkumodel, NSOMR) as quotes.

Status in this project (data/eval/sealed_access.jsonl, data/eval/baselines.jsonl, eval/competitors.jsonl):

| System | Runnable | In plan | Actually run through the harness | Gate | Cost to finish |
|---|---|---|---|---|---|
| Audiveris 5.9.0 | yes (AGPL) | yes | quartets 0.771, lieder 0.605, polish 0.858, musicorpus 0.979 | quartets reproduced (0.754 pub.); lieder UNREPRODUCED (0.858 pub. vs 0.605 ours) | done; Lieder discrepancy unexplained (version 5.9 vs Legato-2's run; needs a row explaining it or a 5.11 rerun, hours CPU) |
| copista-28m / 2m 1.3.4 | yes (Apache) | yes | quartets 0.090/0.113, lieder 0.184/0.183, polish 0.560/0.617, musicorpus 0.868/0.877 | quartets reproduced (both) | done, but only the quartets cell is registered in competitors.jsonl; lieder/polish/musicorpus rows missing, so the claim generator prints "no competitor listed" for lieder |
| Transcoda-59M | yes (weights CC-BY, code AGPL) | yes | polish only, 0.524 (rescored; own-scorer verdict reproduced 0.674 vs 0.658) | ok | missing on lieder/quartets camera, musicorpus, collabscore: ~2-4 GPU-h total, code already cloned |
| Zeus (OLiMPiC) | yes (MIT code, CC BY-SA weights, GitHub release per project notes) | listed in Part C | NOT run | - | <2 GPU-h. This is the native baseline for the very set the loop climbs (OLiMPiC scanned, system level, LMX). Its absence means the loop has no competitor bar on tuning-dev. Highest-value missing baseline. |
| SMT++ / SMT | yes (PRAIG/smt-fp-grandstaff ungated MIT; smtpp_mozarteum/polish gated) | listed | NOT run (only A4 "start point" planned) | - | 2-5 GPU-h page decoding; kern output -> existing convert_kern path |
| rokot-omr-2b | weights yes (CC-BY-NC, 4.3 GB) | listed | NOT run | - | system-level only (page pipeline unreleased): ~2 GPU-h on tuning-dev lines; cannot give page numbers honestly |
| oemer | yes (pip, MIT) | listed | NOT run | - | 3-5 min/page GPU per its README: ~900 test pages = 45-75 GPU-h, or days of CPU. Decide now whether it is worth it (SMT++ paper shows it near 70-90% error) |
| homr | yes (pip, AGPL) | listed | NOT run | - | hours-days CPU; leaderboard 0.905 |
| LEGATO 1 | weights MIT but encoder = Llama-3.2-11B-Vision, Meta refuses EU | skipped (D 2026-10-11) | - | - | not runnable legitimately; quote Table 1 |
| LEGATO 2 | no weights | quote | - | - | reimplementation issue #23 ~45 H100-h; keep as quote |
| LA-SMT, clefscan, singkumodel, NSOMR | no | quote | - | - | quote only (LA-SMT paper not even read, per notes) |

So of the 8 systems the plan says "Rerun", 3 are run (Audiveris, copista, Transcoda-on-Polish-only). The claim table (data/eval/CLAIMS.md)
has 3 cells and "no competitor listed" on lieder. Nothing is registered for musicorpus-test or collabscore, and no paper reports OMR-NED on
either (per notes), so "beats every competitor" there can only mean "beats what we ran".

## 2. Evaluation sets

Ingested (data/eval/*/manifest.jsonl): olimpic-scanned 1,396 tuning + 1,076 confirm (100 + 80 songs, 0 songs across tiers, 0 overlap with
the 1,093 synthetic training songs: checked), openscore-lieder-camera 64 test, openscore-quartets-camera 252 test, polish-scores 112 test
(kern GT), musicorpus-test 309 test (10 pages removed for scorer crashes), collabscore 172 test.

Missing or weak:
- IMSLP Piano 32: private GT, leaderboard only (5 submissions/day, each is a look). Plan handles it as "beside". Fine.
- SMB 685 (PRAIG, manual gate pending), Mozarteum 101 (gated), OSSQ-OMR (bulk unpublished), mensural Capitan/SEILS/Guatemala/Mottecta
  (no packaged route): none usable today; none is listed in eval/unusable_sets.jsonl (which eval/claims.py requires to be committed BEFORE
  the first baseline run; baselines.jsonl already has rows from 2026-10-11, so these sets can no longer be declared unusable by the
  generator's own rule: eval/claims.py docstring, "unusable_sets" paragraph). The claim generator will therefore never say "every usable set".
- Second dev set: quarantined (D-2026-11-09-b). The project has exactly ONE dev distribution (printed piano single systems, IMSLP prints of
  OpenScore Lieder accompaniments) while the five sealed sets are full pages: camera photos of 4-stave quartets, 3-stave Lieder, Polish piano
  scans (scored in kern), handwritten Catalan manuscripts, Saint-Saens first editions. Tuning-dev is not predictive of any of them.
- Polish: GT is kern (112 of PRAIG's 117); every published Polish number came from another scorer (Transcoda's own, which read 33/112 GT as
  empty) or from MusicXML GT (copista). Our Polish numbers are comparable only with our own reruns. Say so in every table.
- Lieder camera: 45 of 64 pages are works present in PDMX (D 2026-10-11 ~17:55Z); the PDMX-clean subset is 19 pages. Copista trained on PDMX
  (per its card) so the reproduced bar on Lieder/quartets may be contaminated in the competitor's favour; the project reports PDMX-clean
  subsets, good, but copista's own numbers cannot be split that way.
- Metric comparability: OMR-NED at the pinned efficient-musicdiff commit 646bef94 matches the leaderboard, LEGATO, Legato 2, copista,
  OSSQ-OMR. Zeus/OLiMPiC (SER, TEDn) and SMT++ (CER/SER/LER) are NOT comparable: the plan's "TEDn" is a TODO in eval/harness.py:35. So
  numbers on OLiMPiC cannot be compared with Mayer et al. until Zeus is rerun under our scorer.
- Leakage by image: pHash exists for the scans pool; the ImageNet embedding key was abandoned (cosine 0.969-0.985 for both copies and unrelated
  pages, D 2026-10-13). Rendered-vs-scanned copies of a test work are caught only by the symbolic key (recall 0.38-0.98 depending on edit,
  0.05 on handwritten; LIMITATIONS 2026-11-03). Leakage by work: title/composer keys plus a manual list; polish-scores has no titles, so it is
  covered only by n-grams. MusiCorpus: whole MZK books excluded, good.

## 3. Robustness for hill-climbing

Facts:
- Tuning-dev: 1,396 lines, 100 songs, median 12 lines/song, max 37. Seed sd at 8,000 lines, 40k steps: 0.0075-0.0244 (results/stage2_sizes_table.md),
  0.012 for the LMX row at n=5.
- Minimum detectable effect at n=3 vs n=3 with sd 0.012: SE(diff) 0.0098, 95%/80% MDE about 0.027; at n=5 vs n=5 about 0.021. The hardware
  effect the project itself measured (hel vs Linz, +0.018/+0.022 at n=3) is the same size as the MDE. Format differences in play (LMX vs kern-then-LMX
  at 8k: 0.034) are barely above it; the 7B-vs-SMT "gap" (0.06, sd 0.073) is noise.
- The rules actually used in prereg files are "better than the other arm by more than the larger seed sd" (train/prereg/stage2_format.md:26,
  stage2_sizes_amend.md) and "mean <= baseline + larger sd" (abc no-harm check, STATE 2026-11-07). An sd is not an SE and n=3 sds are
  themselves noisy (a 3-sample sd has ~50% relative error). train/decide.py (log-log fit over >=3 sizes, bootstrap CI) exists but no Stage 2
  decision has used it.
- CIs: harness.bootstrap_ci and paired_bootstrap resample LINES (eval/harness.py:379-382, 400-406). Lines of one song are correlated; the
  project's own stage1b caveat says the line-level CI is about half the song-level width. decide.py inherits this. Every CI shown is too
  narrow by roughly 2x.
- Dev reuse: data/eval/results has about 50 model names x up to 5 seeds already scored on tuning (121 manifests). There is NO ledger for
  tuning looks; a rescore of the same (model, seed) silently overwrites the result file (harness.py:348-352). So nobody can count how many
  times tuning-dev has been consulted. With 100 effective clusters and an adaptive loop, the noise floor of "best of k" grows like
  sd*sqrt(2 ln k): at k=50 that is about 2.8 sd = 0.03 of pure selection gain. The loop will "find" 0.02-0.03 improvements that are not there.
- Tuning vs confirmation separation: good by construction (different songs, 0 shared). But confirm is the SAME source and layout as tuning
  (OLiMPiC scanned, Lieder piano systems), so it confirms the fit to OLiMPiC, not transfer. And both tiers' GT files ARE the calibration set
  (ingest_olimpic_dev.py reads data/calibration/olimpic-scanned-calib; gt paths point there), on which checker thresholds and shortcut-probe
  margins were tuned (DECISIONS 2026-10-16). Not a model leak, but the confirm tier has steered the pseudo-label filter.
- Confirm tier has already been consumed twice (stage1b, stage1c; confirm_access.jsonl). Its one-look rule is keyed on (eval_set, stage,
  checkpoint_sha256) where `stage` is a FREE STRING (harness.py:230-231, 268-276); tests/test_g9_harness.py:137 asserts that the same
  checkpoint gets a second look under a new stage name. An autonomous loop that names stages "stage3a", "stage3b" ... has unlimited confirm looks.
- Sealed test is keyed per checkpoint hash (harness.py:11-12, 230, 275); the docstring admits a caller "can hash one model and submit another's
  output" (harness.py:236-239). Each new checkpoint is a fresh look on every test set. "Opened once" is policy, not code. For a loop producing
  a checkpoint per tick this is no protection at all.
- Matched compute: SMT rows are 40k steps x 16 at ~1 GPU-h; 7B rows are 2,000 steps (32k presentations vs 640k) at ~6.4 GPU-h; issue #35 adds a
  256k-step SMT row to match GPU-h. Three different "equal" definitions are now in the table (presentations, GPU-h, steps). Pick one for the
  loop (I recommend GPU-h on one hardware class) and label every other row as off-budget.
- Multiple comparisons: none. Stall/kill: per-row kill criteria exist (stage2_table.md, stage2_matched.md); no plateau rule for the loop, no
  rule for "no change in k rounds", no budget-per-win rule.
- Metric gaming:
  (a) OMR-NED charges a substitution 2 and a deletion 1 (per notes, Eq. 1 of SMB paper / musicdiff code). Omitting an uncertain symbol beats
      guessing it wrong. A hill-climb on NED alone will drift toward under-transcription (shorter outputs, dropped ornaments/accidentals).
      No run reports predicted/GT symbol ratio. Add it as a guard (ratio within [0.97, 1.03] on tuning or the run is not a win).
  (b) Pooled (micro) NED: long lines dominate; a model that improves on long lines and worsens on short ones wins. Report also the macro (per
      song) mean.
  (c) Failed conversion = NED 1 (good, incentive-compatible) but the converters that turn predictions into MusicXML are NOT in harness_hash
      (see 5). The loop can "improve" by editing train/lmx_target.py or train/kern_target.py leniency.
  (d) Length cap 1,512 tokens and repetition loops: counted (hit_max_len) but not gated.
  (e) Vocabulary/tokenizer changes (226 -> 227 tokens) change init and the output layer; scoring is on MusicXML so NED itself is not gamed, but
      "same seed" comparisons across vocabularies are not same-seed (D-2026-11-07-k notes this).

## 4. The training plan vs the data and the cap

Data actually usable for lines: 91,253 built lines pass the leak check (SIZE.json), from BFDB 32.6k, Essen 30k, Norbeck ABC 12.9k, humdrum 10.3k,
abc.sourceforge 5.7k, Fondo Tradicional 2.1k, and a few hundred others: almost all MONOPHONIC folk/chorale melodies rendered to one staff.
Plus 8,219 usable OLiMPiC synthetic piano systems and the PDMX piano pool (80k lines, stage 1b: 0.78 NED at 32k lines). 54k "converted pages"
(measures/24) are symbolic scores with no scan; 240k unlabelled scans unused; 0 real scan-transcription pairs in training. The one real-source
run (abc, STATE 2026-11-07) did "no measurable good".

Targets: quartets camera (copista 0.090), Lieder camera (copista 0.184), Polish (Transcoda 0.524 rescored, copista 0.560), musicorpus handwritten
(copista 0.868, Audiveris 0.979), collabscore (nothing). Our best: 0.34 NED on single printed piano systems of the easiest set. There is no
page segmenter (grep: eval/system_cut.py is used only by the quarantined dev2 ingester and says "Nothing here is trusted on its own"), so no
model of ours can be scored on any sealed set today. Compute: 145 GPU-h logged in manifests (+11 lost to NaN runs) of the 320 cap; start-point
rows A4/A5, the 36-run ratio table, the hero run, self-training and the missing baselines all remain.

Biggest risks, in order: (1) no page pipeline -> no test numbers at all; (2) dev-test domain gap -> the loop optimises the wrong thing;
(3) monophonic folk lines will not move quartets/handwritten; (4) the cap is spent on format/start-point tables that compare 1-GPU-h models
to each other, not on the thing the goal needs; (5) copista's 0.090 is a detector+rules system trained on 87k pages of boxed renders; an
end-to-end 8M-parameter SMT trained on 8k lines will not beat it in this budget.

Cut: the 36-run ratio table (Part B) and seeds 3-4 on formats; oemer and homr reruns (cost >> information). Add: Zeus on tuning-dev (hours);
a system segmenter + page stitcher with a measured floor on the camera sets (GT pages cut by annotated measures as collabscore already does);
a real dev2 from a non-OLiMPiC scanned source; a rendered-pages pipeline that produces multi-staff systems (quartet/voice+piano) from PDMX,
since the test sets are multi-staff. Rewrite the goal: "beats every reproduced competitor on OLiMPiC scanned and on the PDMX-clean Lieder subset"
is a goal 320 GPU-h can test; "every usable set" is not.

## 5. Code findings (file:line, failure scenario)

1. eval/harness.py:72-77 harness_hash() covers the scorer commit, music21, converter21, harness.py and ir/score_ir.py only. The code that
   turns model output into the scored MusicXML (train/kern_target.py:223-239 ekern_to_musicxml incl. merge_parts and MERGE_PARTS, eval/convert_kern.py,
   the hum2xml binary, train/lmx_target.py lmx_to_musicxml and the external Delinearizer venv data/tools/lmxenv) is outside it. G9 says
   "converters" are hashed; they are not. Scenario: a loop edits lmx_to_musicxml to repair a dangling prefix token; 54 failed lines become
   scores; NED drops 0.02 under the same hash a54b911a; the "win" is accepted and is paired-bootstrap-comparable with old results.
   The conversion floor already differs by format (0.0620 kern vs 0.0266 LMX, PAPER.md).
2. eval/harness.py:230-231, 268-276 confirm look keyed on a caller-chosen `stage` string; tests/test_g9_harness.py:126-138 enshrines a second look
   with a new stage name. Scenario: loop tick k calls score(..., stage=f"tick{k}") every tick; confirm becomes a second tuning set.
3. eval/harness.py:11-12, 234-239, 275 sealed look keyed per checkpoint hash; every new checkpoint gets one look per set. Scenario: the loop
   evaluates each tick's checkpoint on the five test sets "to see if we are there yet" and selects on them; nothing refuses.
4. eval/harness.py:379-382 bootstrap_ci and 388-406 paired_bootstrap resample lines, not songs (manifest rows carry "song"). Scenario: a 0.015
   gap between two arms gets a CI excluding 0 on lines that includes 0 on songs; declared a win. (Project's own stage1b caveat confirms ~2x.)
5. eval/harness.py:348-352 tuning results overwrite in place; no tuning ledger. Scenario: a run is rescored after a converter change; the old
   number is gone; the count of dev looks is unknowable; the claim "dev used k times" cannot be made.
6. train/leak_check_lines.py:25 reads data/firewall/eval_grams.json (v1, 2026-10-16: 3,472 answers; keys checked: no collabscore). Only the v2
   --merge step (ops/leak_check_lines_v2.py) adds collabscore. Any new line set run through v1 alone is unchecked against 172 collabscore pages;
   abc.sourceforge's leak_check.json shows no v2_added key (STATE says v2 excluded 0; the file itself carries no record of the v2 run).
7. train/select.py symbolic_clear and leak_check_lines.py: containment with MIN_GRAMS 20 (firewall/keys.py:26) cannot judge 5,571 of 14,390
   OLiMPiC lines and 43,842 of 80,002 PDMX lines (leak_check.json n_too_short_to_check); they pass unchecked. The humdrum set drops them
   (D-2026-11-07-j) but OLiMPiC-synthetic and PDMX do not. Inconsistent rule across sources.
8. train/predict_smt.py:60-62 pads a width-sorted batch of 48 with white to the widest line; outputs then depend on batch composition
   (the project measured 224/624 texts differing by batch size for the 7B). Not a bug, but any decode-batch change is a confound; pin BATCH in
   the harness hash or decode one line at a time for reported numbers.
9. train/train_smt.py:231-243 FlopCounterMode on the first 20 steps extrapolated to all steps: fine for SMT; for 7B rows FLOPs are estimated
   (LIMITATIONS 2026-11-06). The "equal compute" comparisons in #35 rest on wall-clock GPU-h on different hardware (hel vs H100), which the
   project measured to move NED by ~0.02.
10. eval/claims.py unusable-set rule: entries must be committed before the first baseline run (2026-10-11); none exist, so SMB/Mozarteum/OSSQ/
    mensural can never be marked unusable and "every usable set" can never be printed true. Either amend the rule (with a dated decision) or
    accept that the claim is unprintable.
11. eval/competitors.jsonl: copista rows exist only for quartets although copista has sealed scores on lieder, polish, musicorpus. Transcoda
    only on polish. The generator's "win" needs a row; the loop cannot win on sets with no row.
12. Audiveris Lieder reproduction failed (0.605 vs 0.858 published, baselines.jsonl); kept as "unreproduced" with no explanation. The
    reproduced quartets row is the same binary, so one of the two published numbers or our invocation differs (Legato 2 ran Audiveris with
    upscaling per copista notes). Unexplained.

## Recommended hill-climbing protocol (numbered rules)

1. Before any climb: run Zeus and SMT (fp-grandstaff) on tuning-dev under the frozen scorer; the loop's target is "beat Zeus on tuning-dev
   by >= MDE", not "lower than last tick".
2. Fix harness: (a) add the prediction converters, hum2xml/Delinearizer versions and decode BATCH to harness_hash; (b) make confirm keyed on
   (eval_set, checkpoint) with a hard cap of ONE look per calendar stage listed in a committed file, not a free string; (c) sealed test opens
   only for a checkpoint whose hash is listed in a committed "final candidates" file (max 2 entries) and refuses otherwise; (d) song-level
   (cluster) bootstrap everywhere; (e) an append-only tuning ledger (model, seed, harness hash, time).
3. A change is a WIN only if: 3 seeds vs the incumbent's 3 seeds on the same hardware class and same decode batch; song-level paired
   bootstrap 95% CI of the gap excludes 0 AND the mean gap >= 0.02 (the pre-set MDE; raise it to 0.03 once k > 30 wins have been tested);
   predicted/GT symbol ratio in [0.97, 1.03]; failed-conversion lines <= incumbent + 5; hit_max_len <= incumbent + 5.
4. Each candidate is a GitHub issue with a one-line hypothesis and the budget before launch (already the rule); seed 0 first; seeds 1-2 only
   if seed 0 is within 1 sd of the incumbent or better.
5. Budget: at most 1/3 of the remaining GPU-h on the climb; a win must cost <= 10 GPU-h per 0.01 NED or the loop stops and reports.
6. Confirmation-dev is touched only when a candidate has won on tuning under rule 3 AND at least 5 ticks have passed since the last confirm
   look; the look is preregistered (expected gap written first); a confirm gap under half the tuning gap retracts the win.
7. Stall: three consecutive candidates that fail rule 3, or 20 GPU-h with no win, ends the climb for that axis; the loop writes a dated
   "ceiling" entry rather than trying variants.
8. Multiple comparisons: keep a running count k of tested candidates; report the expected best-of-k selection gain (sd*sqrt(2 ln k)) beside
   every claimed gain; a gain below it is not a win.
9. Sealed test: opened once per set, for one checkpoint, after confirm passed, after an opus-auditor read of the page pipeline on 20 GT pages
   cut and stitched (floor reported). No model is scored on a sealed set until a page pipeline exists and its floor is known.
10. Never score a model on a sealed set to "see where we are"; the leaderboard (IMSLP) counts as a sealed look too, one per final model.

## Top 5 fixes, ranked

1. Build the page pipeline (system detection + stitching) and measure its floor on GT pages; until then the goal is untestable.
2. Close the three ledger holes (confirm free-string stage, sealed per-checkpoint, converters outside harness_hash) and switch to song-level CIs.
3. Run Zeus (and SMT fp-grandstaff) on tuning-dev; register copista/Transcoda/Audiveris rows for every set they were scored on.
4. Build a real dev2 from a scanned non-OLiMPiC source (multi-staff), or declare the goal as OLiMPiC + PDMX-clean Lieder only, in writing.
5. Replace the "larger sd" decision rule with the protocol above (MDE 0.02, 3 vs 3 seeds, same hardware, song-level paired CI, symbol-ratio guard, tuning ledger).
