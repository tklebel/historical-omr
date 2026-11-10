# Historical OMR — execution plan v2 (2026-10-09)

**Goal.** An OMR model that turns messy historical score scans into clean machine-readable scores and
beats every competitor on every usable evaluation set. Training data is built without new human
labelling. Research use under the EU research TDM exception (Ruggero, 2026-10-09): licences are not a
blocker. Access only through legitimate routes — go AROUND anti-bot walls (IIIF, OAI-PMH, APIs,
dumps, mirrors, aggregators), never through them.

Shareable doc version: https://claude.ai/code/artifact/935310f4-289b-4c2b-b2ec-cbdc8562fb86
Source survey (166 sources, probed): `sources_checked.jsonl` next to this file.

v1 was red-teamed by three independent reviewers (~60 sampled failure stories: data/ops, label
quality/leakage, training/eval/claims). They reduce to 12 root causes. v2 answers them with the general
guarantees below instead of per-story patches. **Every guarantee must be shown failing once on a case
it should catch before anything relies on it** (the proof is listed with each).

---

## Part A — Guarantees (build these first; they are the project's infrastructure)

**G1. Content-addressed, write-once store + per-item stage ledger.**
Every fetched file is written to a temp name, verified (magic bytes, decodes, size = Content-Length,
not an HTML error page), then renamed to its sha256. Records carry source, URL, fetch time, IDs, tool
versions. One ledger row per (item, stage, status, error, tool version). Every stage is idempotent and
resumable, and must reconcile: done + failed + skipped = input, or the stage fails. Failures are kept and
reported by source/era — never silently skipped (skips bias toward easy scores).
*Proof:* truncate a file and save an HTML page as .jpg → both quarantined; kill a stage at 50% and
rerun → identical output, no duplicates; plant 3% unparseable files → they appear in the failure report.

**G2. Storage budget with reservations, stream-and-filter by default.**
Budget: **1 TB on NFS** (Ruggero's allowance). Read the BINDING quota (fileset quota / du on the project
dir — never `df` on a mount). Every download/job reserves bytes in a ledger before starting; hard pause
at 80% plus one email. Default is stream → verify → dedup → normalise → keep survivors only, at training
resolution (grayscale, ~1500 px long side, lossy-compressed: ~100–150 KB/page, so 1 TB ≈ 6–7M pages).
Raw originals kept only for a sampled tier. Millions of small files never sit in one directory: pack into
shards (WebDataset/tar or parquet), ≤ few thousand files per dir. Going past 1 TB (the lab `data` server)
is Ruggero's decision, asked for with the measured survivors-per-TB from G3.
*Proof:* set a fake 1 GB budget, request a 2 GB reservation → refused; fill past 80% → crawler pauses
and one mail goes out.

**G3. Systematic source discovery + canary-before-scale with yield gates.**
Discovery is a standing pipeline stage, not a one-off survey: enumerate holders mechanically from RISM
(75k digitised sources with links), Europeana providers, Deutsche Digitale Bibliothek, IIIF/OAI
registries, national-library APIs; the hand-scouted list (`sources_checked.jsonl`) is the recall check.
Every new source and every new stage first runs on a ~1k-item canary; it must clear a written gate
(decode rate, dedup rate, checker pass rate, survivors per GB, s/item) before the bulk run is allowed.
*Proof:* feed a canary from a source that is 90% duplicate → gate blocks the bulk run.

**G4. Politeness controller (one for all crawling).**
Per-host rate limit, exponential backoff with a cap, circuit breaker after N consecutive 403/429 (stop
that host, notify once, never tight-retry), allowlist of approved hosts and routes. Identify honestly in
the User-Agent (no personal email). Walled hosts are routed around via IIIF/OAI/aggregators.
*Proof:* local server returning 429 → backs off, trips, stops; request to an unlisted host → refused.

**G5. Canonical score representation + round-trip tests.**
One internal score IR (voices, ties, grace notes, clefs incl. octave clefs, tuplets, ornaments, figured
bass, editorial marks, explicit "unrepresentable" flag). MusicXML is the stored source of truth; kern /
linearised MusicXML / ABC are views with declared losses. Converter suite asserts GT→view→IR is identity
on every training and test file, and counts unrepresentable symbols per era instead of dropping them.
*Proof:* drop a voice and a tie inside a converter → suite goes red; an unrepresentable symbol shows up
as a count.

**G6. Leakage firewall with three independent keys.**
(1) work identity incl. arrangements/transpositions/reprints (IMSLP/RISM/catalogue IDs),
(2) perceptual-hash + image-embedding near-duplicate clusters across ALL archives,
(3) transposition-invariant symbolic fingerprint (interval n-grams) checked against every symbolic
source (PDMX, OpenScore, Mutopia, Kern, pseudo-labels).
Splits are made at cluster level. Applied at ingest AND before every self-training round. Teacher models
that were trained on a test archive are flagged, and that archive is reported with the flag.
*Proof:* plant a test page re-scanned, re-cropped and transposed into the training pool → each key
catches its case; report how many real leaks were found before declaring the pool clean.

**G7. Calibration set from existing human transcriptions; every automatic signal is measured.**
No new labelling: the human transcriptions already published (OLiMPiC, Polish Heritage subsets,
MusiCorpus, OSSQ, CollabScore, Winterreise, etc.) are split into a CALIBRATION set that never trains.
On it, measure: checker false-accept / false-reject rate per error type (octave, tie, enharmonic, voice,
accidental, clef, rhythm, ornament) with CIs; teacher error correlation (effective independence);
per-tier label noise; synthetic shortcut probes (can image-only nuisance features predict the label?).
An automatic signal is used only for the error types where its measured accuracy clears a written
bound. Any proxy (checker pass rate, render reward, synthetic dev) that rises while the calibration set
is flat trips a stop.
*Proof:* corrupt calibration labels at known rates by type → measured FAR matches; a checker blind to
octave errors must report it, and the filter policy must then refuse to use it for octaves.

**G8. Diversity- and hardness-aware selection for pseudo-labels.**
Teacher-panel / self-training data is selected by stratified quotas per archive × era × notation ×
difficulty, with per-work caps; agreement counts only between teachers with low measured error
correlation (G7); hard pages enter with a lower-weight tier rather than being dropped. Round-on-round,
the worst archive is the stop signal.
*Proof:* run one round with unconstrained top-agreement selection → pool entropy and worst-archive
score fall and the stop rule fires.

**G9. Frozen, versioned evaluation harness.**
- Three tiers: tuning-dev (all selection), confirmation-dev (checked once per stage), sealed test
  (opened only for final candidates; access counter in the harness refuses a second look per model).
- One scorer: efficient-musicdiff OMR-NED at the leaderboard's pinned commit, plus TEDn and per-error-
  type scores (pitch, rhythm, voice, ties, clef, articulation). Harness hash (scorer commit, converters,
  crop rules, token cap) is stamped on every number.
- Denominator fixed to the manifest: crash, timeout, empty or truncated output scores the worst value
  (NED = 1). The harness refuses to emit a number if scored count ≠ manifest count.
- Per-archive table mandatory; headline = worst archive; every number carries n_seeds and a paired
  bootstrap CI over pages.
- Baselines must reproduce their own published number on that paper's set within a stated tolerance
  before they count as a bar; otherwise "unreproduced". Quote-only competitors (LEGATO 2, LA-SMT,
  clefscan, singkumodel) are marked as quoted.
*Proof:* evaluate one model on test twice → refused; inject a crashing, a truncated and an empty output
→ count mismatch goes red; break a baseline (wrong resolution) → reproduction gate rejects it.

**G10. Controlled comparisons with preregistered decision rules.**
Each arm = one config diff from a base; budget in FLOPs/tokens, logged and audited. ≥3 data sizes per
arm with a curve fit; compare the predicted value at the target scale with CIs (choose by slope, not by
the best small point). A file written BEFORE each stage states metric, dev set, rule and tie-break
(winner only if the CI excludes zero, else the cheaper arm). Checkpoints are written temp+rename, data
order seeded by step, so resumes after preemption are reproducible. n=3 seeds for the two closest arms.
Every arm is a GitHub issue before it touches a GPU (research-process rules).
*Proof:* give one arm 2× budget → audit flags it; feed the rule a tie → it picks the cheaper arm.

**G11. Claim ledger generated from the results store.**
A script builds the results table and the SOTA statement: per (eval set × competitor) our score (n, CI)
vs theirs (reproduced / quoted) → win / tie / loss / not run. "Beats everyone on every set" can be
printed only if every cell is "win" and none is "not run"; a set may only be called unusable in a
dated, reasoned entry made before the first baseline run. Milestone emails attach this generated file.
*Proof:* delete one result → the generator downgrades the claim.

**G12. Progress heartbeat with windows, not liveness.**
Every stage writes "items completed in the last window + timestamp". The executing loop's status
reports state "as of T over window W" — never "healthy". The manager checks the heartbeat each tick
(no external cron without Ruggero); a heartbeat flat for N hours is escalated.
*Proof:* SIGSTOP a stage → the next manager tick flags it within the window.

---

## Part B — Data

**Engine (automatic, ordered by realism).**
1. Fake scans built from real material: render clean scores with Verovio + LilyPond + MuseScore
   (randomised layout, many fonts incl. historical-style), composite onto real paper cut or
   notation-erased from real scans, real-ink glyphs harvested from old engravings, non-target markings
   rendered but not labelled, degradation auto-tuned with a real-vs-fake classifier. Shortcut probes (G7).
2. Optional diffusion ageing of paper/texture only, gated by ink-mask match AND an independent reader.
3. Real scans matched to existing transcriptions (OpenScore/MuseScore ↔ IMSLP edition, Polish Heritage,
   Sapp editions, chant MEI, GregoBase, Cantus), aligned per system, kept per G7 checker policy, tier-
   weighted by measured noise. Different-edition pairs are detected (bimodal per-pair distance).
4. Teacher panel (LEGATO, rokot-omr-2b, Transcoda, SMT++) on the unlabelled pool, selected per G8;
   then our own student in later rounds; encoder pretraining on the unlabelled pool.

**Sources (start order).** Clean symbolic: PDMX, OpenScore, KernScores/Humdrum repos (incl. Polish
Heritage 8,918), Mutopia, RISM incipits, GregoBase, Cantus. Paired + calibration: OLiMPiC, Polish,
MusiCorpus, OSSQ-OMR, CollabScore, Winterreise, BPSD, DDMAL MEI. Unlabelled scans via verified machine
endpoints: Internet Archive (`ia`), BSB/MDZ IIIF, Polona API, Norway Nasjonalbiblioteket API (76,627
score items, 25,651 public, per-item IIIF), Japan NDL IIIF + OAI, Czech NKP Kramerius, Swiss
e-rara/e-manuscripta OAI, German regional OAI (Münster, Karlsruhe, Frankfurt, dilibri), Polish
regional OAI (Jagiellonian, Silesian, RCIN), Cambridge + Bodleian IIIF, Spanish Hispana/JCyL OAI,
DDB OAI, Europeana API, Wikimedia Commons API, LoC (20 req/min). IMSLP metadata via MediaWiki API;
IMSLP bulk via its mirror program once Ruggero/Kirill email the admin. Walled (route around or skip):
Gallica, HathiTrust, Finna/Doria, Hungaricana, NLI, Duke, SLUB website.

**Source registry (how every source is scripted).** `registry/SCHEMA.md` defines one YAML row per
source; `registry/sources/*.yaml` holds the rows built so far (partial — completing it is the first
task of Phase 2). Seven generic adapters cover everything: `iiif`, `oai_pmh`, `json_api`, `mediawiki`,
`ia`, `repo`, `mirror`. A row is configuration (endpoint, music filter, pagination, item→image rule,
image request size, metadata paths, rate limit, a sample request proven to work) — never a bespoke
scraper. A row enters the crawl only with `sample_ok: true` from a live request and a passed canary (G3).
`registry/group_*.jsonl` + `hunt/sources_checked.jsonl` are the scouted candidates (166 probed: 129
landing pages OK, 33 machine endpoints verified, 27 walled) still to be turned into rows.

**Composer-driven discovery (systematic, not by hand).** RISM's JSON-LD API answers composer queries
with a digitisation filter — verified 2026-10-10:
`curl -H 'Accept: application/ld+json' 'https://rism.online/search?mode=sources&q=Vivaldi&rows=100&fq=has-digitization:true'`
(rows must be 20/40/100; paged via `view.next`). Vivaldi: 1,330 sources, 511 digitised; Chopin: 7,191,
402 digitised. Recipe: loop a composer list (seed with the ~500 composers with most RISM sources and
most IMSLP works) → page all digitised sources → fetch each source record for its digitisation links →
group links by host → every new host becomes a registry candidate; every link is also a work-identified
scan (composer, work, RISM ID), which feeds the G6 firewall and the matched-pair search. Same pattern
for Europeana providers and DDB partners.

**Storage layout (Ruggero: NFS is fine, ~1 TB OK; never fill a disk).**
`/data/nfs/ruggsea/historical-omr/` — repo, registry, manifests, ledgers, shards of survivors.
Budget ledger per G2 against the binding quota; 80% hard pause + one email. Model weights and HF cache
under the same tree (HF_HOME set explicitly). Nothing bulk on artemis local disk or home.

## Part C — Evaluation suite
IMSLP Piano (32), OpenScore Lieder camera (64), OpenScore Quartets camera (252), Polish (102–117),
Mozarteum (101, on request), OLiMPiC scanned (1,493 systems), OSSQ-OMR, MusiCorpus test (319),
Sheet Music Benchmark (685), mensural (Capitan, SEILS, Guatemala, Mottecta), plus our own multi-archive
held-out set built from paired sources (cluster-split per G6). Rerun: LEGATO, Transcoda, SMT/SMT++,
Zeus, oemer, Audiveris, homr, rokot-omr-2b. Quote-only: LEGATO 2, LA-SMT, clefscan, singkumodel.
Caveat in every claim: IMSLP Piano is 32 pages — no margin claim rests on it alone.

## Part D — Phases, gates, milestones (milestones = the only emails)
0. **Infrastructure** — repo, G1–G12 built and each proven failing once. ✉ M0: "guarantees proven".
1. **Evaluation first** — harness frozen, all eval sets ingested + firewalled, baselines rerun through
   the reproduction gate. ✉ M1: generated baseline table (who reproduced, who did not).
2. **Collect + standardise** — symbolic corpora, paired/calibration sets, then unlabelled sources one
   canary at a time, within the 1 TB budget. ✉ M2: corpus card (pages per source/era/tier, survivors/GB,
   leaks found and removed).
3. **Calibrate** — checker FAR/FRR per error type, teacher independence, tier noise, shortcut probes.
   ✉ M3: calibration report (which automatic signals are trusted for what).
4. **Compare (small/medium, GSC1 4×H200)** — staged per G10: data recipe → target encoding → system vs
   page → backbone (small from-scratch vs pretrained encoder vs open VLM) → ± encoder pretraining.
   ✉ M4: winning recipe with curves and CIs.
   *2026-10-30 (Ruggero, via the manager: "leverage all of the cluster compute to get the ablation done asap to go towards a hero run with all the data when we get all of the data"; "also compare different ratios no?"; "cant we do all 3? idk"; "yeah u can edit the plan file as long as u are making it more concrete instead of scope creep"):* the compare step is one table, issue #34, `train/prereg/stage2_table.md`. Rows = start points (SMT from scratch, copista-28m evidence model retrained, Qwen2.5-VL-7B, SMT pretrained on GrandStaff, Transcoda 59M). Columns = scan-aged share (0/50/100%) x repertoire (PDMX piano vs the mixed converted sources), crossed on the best two start points. 3 seeds each, same lines and steps, frozen harness, tuning-dev to choose, confirm tier read once. Added the same day ("add olmo ocr to things to finetune"; "try to ablate that too across the differnt models"): olmOCR-2-7B as its own row, and target format (kern, LMX, kern then LMX) crossed with the start points after a CPU conversion-floor check on every eval set; seed 0 first, three seeds for the closest. Budget cap 320 GPU-h, expected fill about 11-10 to 11-13. Unlabelled scans enter afterwards (pseudo-labels kept by the checker, image pretraining, render reward) and the hero run takes the winner with all data.
5. **Scale** — winner at full data (GSC1 / Leonardo), self-training rounds (G8), render-reward RL from
   the SFT checkpoint with a reward-hacking tripwire (G7), decoding tuned on tuning-dev only.
   ✉ M5: first model that beats every reproduced baseline on confirmation-dev.
6. **Claim** — sealed test opened once; claim ledger generated (G11). ✉ M6: final generated claim.
Hard failures that need a human (bans, quota, broken access) also email, once each.

## Part E — Decisions still on Ruggero (the loop proceeds around them)
- Email IMSLP admin about a research mirror (until then: IMSLP metadata API + other sources).
- Accept the Hugging Face terms on gated eval sets (guangyangmusic/*, PRAIG/SMB, PRAIG/polish-scores)
  so they can be ingested and firewalled; the loop must not accept terms on his behalf.
- Storage beyond 1 TB on the `data` server, when G3 numbers justify it.
- Request Mozarteum set, Detmold MeasureDetector corpus, licence of Sapp repos (emails in his name).

## Part F0 — First 72 hours (concrete)
1. Create the repo and folders (`registry/ ingest/ ir/ firewall/ eval/ synth/ train/ ops/`), copy this
   plan + registry + survey in, open GitHub issues for M0–M2 tasks.
2. Build G1, G2, G4, G12 (store, budget, politeness, heartbeat) and prove each fails once.
3. Build G5 (IR + converters) on PDMX/OpenScore/Polish; round-trip suite green; unrepresentable counts.
4. Build G9 harness with pinned efficient-musicdiff; ingest the non-gated eval sets; rerun LEGATO and
   Transcoda through the reproduction gate. ✉ M0 when G1–G12 proofs pass; ✉ M1 with the baseline table.
5. In parallel (pi workers for the mechanical part): finish registry rows for the scouted candidates;
   run the RISM composer enumeration; canary the first five unlabelled sources (IA, BSB, Polona, NB
   Norway, NDL).

## Part F — Execution rules for the loop
- Repo on artemis (git, private GitHub under ruggsea), AGENTS.md per folder, files ≤ ~500 lines.
- Python via uv; GPUs only per fleet rules (fleet-ownership.yaml, nvidia-smi before use, artemis GPU 0
  eval lane); W&B entity `ruggero`, project `historical-omr`; HF artefacts to `idealab-cs2` (SUSPENDED: Ruggero 2026-10-12 "Dont use hf to upload shit in the near future." Store on artemis NFS; downloads fine).
- Mechanical bulk work (scraper adapters, converters, boilerplate) delegated to pi workers; judgement,
  verification and anything a claim rests on stays with Claude.
- Reports to the manager after each real step; emails only for milestones/hard failures via
  `~/claude-code-config/bin/notify.sh mail`. Every number with n and window; every status with time.
- Never edit a running script in place; never `pkill -f`; never delete raw data or others' files.


## Part G: Hill-climb protocol (loop contract, added 2026-11-09 from docs/reviews/plan_fable_20261109.md, D-2026-11-09-c)
Replaces "better than the larger seed sd". Applies to any autonomous climb; every number carries n seeds and the harness hash.
1. Before any climb: Zeus and SMT fp-grandstaff on tuning-dev under the frozen scorer. The target is to beat Zeus by at least the minimum detectable gap, not to be lower than last tick.
2. Harness: converters, hum2xml/Delinearizer versions and the decode batch are in harness_hash; confirm allows one look per stage listed in a committed file, not a free string; the sealed test opens only for a checkpoint listed in a committed final-candidates file (at most 2 entries); all CIs resample songs, not lines; every tuning look is appended to a tuning ledger (model, seed, harness hash, time), never overwritten.
3. A change is a WIN only if: 3 seeds against the incumbent's 3 seeds on the same hardware class and decode batch; the song-level paired bootstrap 95% CI of the gap excludes 0 and the mean gap is at least 0.02 OMR-NED (0.03 once more than 30 candidates were tested); predicted/GT symbol ratio within [0.97, 1.03] (OMR-NED rewards leaving notes out); failed-conversion lines and hit_max_len each at most the incumbent's + 5.
4. Each candidate is a GitHub issue with hypothesis and budget before launch; seed 0 first; seeds 1-2 only if seed 0 is within 1 sd of the incumbent or better.
5. At most one third of the remaining GPU-h goes to the climb; a win must cost at most 10 GPU-h per 0.01 NED, or the loop stops and reports.
6. Confirmation-dev is looked at only after a win on tuning under rule 3 and at least 5 ticks since the last confirm look; the expected gap is written first; a confirm gap under half the tuning gap retracts the win.
7. Stop: three consecutive candidates failing rule 3, or 20 GPU-h without a win, ends the climb on that axis and writes a dated "ceiling" entry.
8. Keep a count k of candidates tested; report the expected best-of-k selection gain (sd * sqrt(2 ln k)) beside every claimed gain; a gain below it is not a win.
9. A sealed set is opened once per set, for one checkpoint, after confirm passed and after an opus-auditor read of the page pipeline on 20 ground-truth pages cut and stitched (floor reported). No model is scored on a sealed set before a page pipeline exists and its floor is known.
10. Never score on a sealed set to see where we are; the IMSLP leaderboard counts as a sealed look, one per final model.

Conversion rule (2026-11-09, D-2026-11-09-f): LMX to MusicXML uses the authors' default LENIENT Delinearizer so numbers stay comparable with OLiMPiC/Zeus; the rule and the VLM decode batch are part of harness_hash. The confirm tier of olimpic-scanned holds 80 of the 100 Zeus test songs (20 dropped at ingest); every row quoting it says it is not the paper's test set.

Part G addenda (2026-11-10, from the second cold audit; eval/partg_verdict.py):
- Rule 3, decode batch (2026-11-10): the tool records the decode batch of each seed (parsed from the seed's decode.log: "batch N", or for SMT logs the first progress step) and prints both sides' batches. It compares them only when both sides are the same model family (spec field "family"); across families it records and does not refuse. A same-family side whose batch cannot be read is refused.
- Rule 8, count k (2026-11-10): k = number of distinct models scored on tuning-dev under the current harness_hash, read from the tuning ledger at verdict time. A spec may ask for a larger k, never a smaller one. Hardware class is the "hardware" field of each seed's run manifest (the GPU model of the training run; no decode lane is recorded there), not typed in the spec.
- What the rule leaves open and how the tool reads it today (2026-11-10): (a) the symbol-ratio band applies to the candidate side only; (b) the +5 slack for failed conversions and hit_max_len is summed over the three seeds of each side, incumbent count plus 5; (c) the selection gain uses the incumbent's 3-seed sd of OMR-NED; (d) more than 3 seeds are refused, so the 3 seeds are chosen before looking: seeds 0, 1, 2 only; (e) the gap is the difference of the mean per-seed NED while the CI is centred on the pooled ratio (0.011244 against 0.011488 for SMT-256k vs the 7B).
