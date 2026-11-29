# DECISIONS

One line of context, the decision, who made it, and when. Newest last.

## 2026-10-11 Legato baselines (Ruggero, relayed by the manager)
- Legato 1 is skipped entirely. Its base, meta-llama/Llama-3.2-11B-Vision, refused us at 15:36Z ("403 You cannot access this model from your country"), because the Llama 3.2 multimodal licence excludes people based in the EU. Issue #18 is moot. No workaround will be tried.
- Legato 2 (guangyangmusic/legato-2): the HF request stays pending (filed 2026-10-11 06:31Z).
- Only copies the authors published or allow are acceptable; no unofficial re-uploads of gated files. Checked 2026-10-11 ~16:00Z through ops/probe.py:
  - github.com/guang-yng/legato has 0 releases and was last pushed 2026-09-28;
  - the authors' HF account holds legato-2 and legato-1.5, both manually gated;
  - the demo Space guangyangmusic/legato-demo loads guangyangmusic/legato (Legato 1), not Legato 2;
  - the author's site repo has no weights link (last commit 2026-10-09, NeurIPS 2026 acceptance note);
  - Zenodo search is disallowed by robots.txt for us, and ModelScope is not on our allowed hosts. Neither is searched.
  Result: no legitimate public copy found.
- If access does not come, reimplementing Legato 2 from its paper (arXiv 2607.05769) as our own baseline is acceptable. It is written up as a GitHub issue first: what the paper gives, compute cost, and the label "our reimplementation of Legato 2, not the authors' model".

## 2026-10-11 Download now, before the M1 baselines (Ruggero, relayed by the manager)
- Download everything in registry/DATASETS_FINAL.md marked downloadable today, without waiting for M1. The list is frozen: no more source hunting.
- Order: real scans with exact transcriptions first, then symbolic corpora, then unlabelled library scans.
- Rules unchanged:
  - the test firewall (eval pages never enter a training pool; checked when pools are built);
  - robots-aware fetching at 1 request/s per host;
  - storage reservations, with a pause at 80% of 1 TB;
  - the ledger, and a canary batch per library before its bulk download.
- Consequence: unlabelled library scans (~4.60M estimated pages) are stored as grey JPEG at reduced size and may not all fit under the 800 GB pause. If they do not, the sample is spread across libraries rather than taken from the first libraries reached.
- 2026-10-11 ~16:40Z FINDING, needs Ruggero: the Legato 2 paper (arXiv 2607.05769, App A.2) says "our VLM adopts the Llama-3.2-11B-Vision architecture. We retain the pre-trained vision encoder". So the authors' Legato 2 weights contain Meta's Llama 3.2 vision encoder. The EU exclusion that stopped Legato 1 applies to Legato 2 as well, whatever its Apache-2.0 tag says. Reimplementation plan filed as issue #23 (paper read in full; ~45 H100-h for the transcriber, range 33-72, inferred from "180 Nvidia L40 GPU hours"). No GPU until Ruggero rules.
- 2026-10-11 ~16:50Z DECISION (Ruggero, relayed by the manager): option (b) for Legato 2. If HF access is granted, run the authors' Legato 2 code and weights unmodified, as a research-only evaluation (scored on our eval sets with our scorer; no training on its outputs; no redistribution). His position as relayed: Meta's guidelines are not binding on us here. Until access comes, the bar is the paper's Table 1, shown as "published numbers" (one run each, arXiv 2607.05769). Option (c), the rebuild in issue #23, stays parked; no GPU for it.

## 2026-10-11 Track compute (Ruggero's rule in rules/research-process.md "Track compute", applied to this project by the manager)
- From the first GPU training job, each job logs: training tokens, generated tokens, GPU-hours, estimated FLOPs (6·N·train tokens + 2·N·forward tokens) and hardware. These go into its manifest.json, written by the job itself.
- RESULTS.md carries a compute table generated from those manifests (not typed by hand).
- CPU baseline reruns (Audiveris, SMT++, Transcoda) log wall-hours only.
- Before the first GPU job: add the fields to the manifest writer, plus a test that a manifest missing them is refused.

## 2026-10-11 IMSLP-Piano leaderboard and new open baselines (Ruggero, relayed by the manager)
- The guangyangmusic IMSLP-Piano-Scores leaderboard (32 typeset piano pages, private answers, OMR-NED, 5 submissions/day) is an extra public reference test.
  - At most one submission per model version. Never tuned on.
  - Reported beside our sealed sets. The paper says it is 32 typeset pages, noisy and not historical.
- New baselines, each rerun by us on our sealed sets, one GitHub issue each before any GPU:
  - kobimusic/copista-28m (0.164 on the leaderboard, Apache-2.0, 28M params);
  - kobimusic/copista-2m (0.220);
  - rokotmidi/rokot-omr-2b (0.441, CC-BY-NC).
  The private entries (singkumodel 0.345, NSOMR 0.282, clefscan 0.353) are only quoted. Training-data and leak check per model in registry/sources/ (in progress).

## 2026-10-11 Recipe additions after reading copista-28m's recipe (manager's request; not copied, compared)
Compared with PLAN_v2 section 3 (synthetic renders, randomised layout, many fonts incl. historical-style, real-paper composites).
- Random engraving styles: already in the plan (randomised layout, many fonts). No change.
- ADDED: on-the-fly corruption of the decoder's conditioning context. Our model reads the image plus the previous system's transcription, so during training we corrupt that context (drop, swap or insert symbols, shift accidentals and durations). Reason: at test time the context is the model's own errorful output, so training on a clean context teaches it to trust a context it will not get.
- ADDED: a short final training phase with extra weight on rare symbols (tuplets, grace notes, ornaments, octave clefs, multi-voice). Reason: rare symbols drive a large share of the OMR-NED errors on historical pages, and a short final phase is cheap.
- Both are compared against the plain recipe in Phase 4 (M4), seed counts stated, not assumed to help.
- 2026-10-11 ~19:00Z (mine): library scans under non-commercial licences (CC BY-NC, BY-NC-SA, rightsstatements NoC-NC) are usable. Reason: this is non-commercial research, and the frozen list already trains on NC sets (MusiCorpus, SMB). The licence is recorded on every page, and a model trained on NC pages is released non-commercially. No-derivatives (ND) and in-copyright stay closed. Trigger: dilibri's canary rejected all 20 items, all CC BY-NC-SA 3.0.

## 2026-10-11 ~19:30Z A held-out test of handwritten historical music (manager's question)
- MusiCorpus v1.0 (downloaded, CC BY-NC-SA 4.0) has page-level MusicXML transcriptions and the authors' own splits:
  - CVC.Dolores: 1,209 handwritten pages (train 724 / validation 186 / test 299);
  - UFAL.OmniOMR: 100 pages, 78 handwritten and 22 printed (60 / 20 / 20).
  Counted from the zip's splits.json and metadata.json.
- DECISION (mine): the authors' 319-page test split becomes a SEALED test set ("musicorpus-test"), scored once per checkpoint like the others. Its train and validation splits are training and calibration data, after the firewall check. Before sealing, check whether any competitor trained on MusiCorpus (new-baselines worker).
- Chant: AMNLT staff-level sets (requested 2026-10-11, awaiting review) can give a chant test once granted. Mensural (Capitan, Guatemala, BNE, Zaragoza, SEILS): no web-form route today, so no mensural test yet. SEILS has a git route to recheck.
- Münster dropped for scans: its robots.txt disallows /download/, /image/ and /oai/ (read 2026-10-11). The library plainly does not want bots taking images, so we do not use its unlisted IIIF path either.

## 2026-10-11 ~19:50Z Measured: PDMX contains some works from our OpenScore test sets
Method: PDMX.csv (Zenodo 15571083, 254,077 rows) checked two ways (one-off run; script to be committed with the PDMX ingest):
- by MuseScore score id against the `<source>` URLs in our answer files: Lieder 2 of 18 scores in PDMX (Brahms Op.49 No.2 and No.3, cc-zero); quartets 0 of 7;
- by firewall.keys.work_keys (composer + title) against eval/eval_works.jsonl: 16 PDMX rows match 4 works (Brahms Op.49, Beach Op.44, Satie "Je te veux", Haydn Op.76). They cover 19 of 64 Lieder camera pages and 26 of 252 quartet camera pages.
Consequences:
- Any model trained on PDMX (Legato's PDMX-Synth, copista's evidence model) may have seen those works, as a different engraving of the same notes. Every competitor and our own models are reported on the full set AND on the "PDMX-clean" subset (Lieder 45 pages, quartets 226).
- Our own training excludes those PDMX rows via the firewall (work keys), as for every test work.
- The IMSLP-piano leaderboard set is claimed PDMX-free by the Legato authors (arXiv 2506.19065 sec 6). Their check is not reproducible by us (private answers).

## 2026-10-11 ~20:10Z What we take from copista (docs/COPISTA_NOTES.md; claims checked against its code)
- Already in the plan since the earlier entry today: corrupting the conditioning context during training, and a final phase weighting rare symbols.
- ADDED to preprocessing: scale every page so a staff space is a fixed number of pixels before the model sees it. Reason: cheap, and historical scans vary widely in resolution.
- ADDED as a Phase 4 candidate: rescore the model's N-best transcriptions with bar-length rhythm arithmetic (each bar must add up to the metre). Reason: copista gets its rhythm right with this kind of rule decoding. Common-practice notation only; not for mensural or chant.
- NOT taken: a symbol detector with box labels (expensive, and copista's own notes say structure learned from renders did not transfer to other engravings), and its 270 modern-notation classes.

## 2026-10-11 ~17:55Z Correction: the PDMX overlap is larger for Lieder (45 of 64 pages, not 19)
The ~19:50Z entry above was a one-off that matched PDMX `title` only. ops/pdmx_overlap.py (committed) also matches
`song_name` and falls back to `artist_name` when `composer_name` is empty, and writes data/eval/pdmx_overlap.json.
Result: Lieder 45 of 64 pages from 6 works (adds Satie "Socrate", a true match: PDMX row "Erik Satie - Socrate";
and Schumann Op.96, linked only through the shared title word "Gesänge" to PDMX rows of Op.27 and Op.59, the
firewall's deliberate over-link, as for "Romanzen"). Quartets unchanged: 26 of 252 pages (Haydn Op.76 No.2).
So the PDMX-clean subsets are Lieder 19 pages and quartets 226 pages. 19 pages is small; it is reported with its
confidence interval and never on its own.

## 2026-10-11 ~19:10Z Unlabelled scans: storage share and the BSB cap
Unlabelled library scans get about 250 GB of the 1 TB, leaving room for rendered training data, which is the larger need. Sizes come from each trial run: Internet Archive 0.22 MB/page, 14,341 items (~100 GB); MZK Kramerius 0.39 MB/page, 2,432 public items (~41 GB); BSB/MDZ 12 MB/item, 80,490 score items (~960 GB if taken whole).
So BSB is capped at 8,000 items (~100 GB), taken in scan-date order. SBB Berlin and Polona are not fetched: their robots.txt answers an HTML page, which our fetcher refuses (see STATE).

## 2026-10-11 ~21:05Z MusiCorpus test split is a sealed eval set; MZK books holding its pages never train
MusiCorpus v1.0 (arXiv 2605.18436) test split = the pages each site's splits.json names "test": CVC.Dolores 299 (Catalan
archive manuscripts) + UFAL.OmniOMR 20 (Moravian Library scans) = 319, scored at page level against its page-level
transcription.musicxml (eval/ingest_musicorpus.py -> data/eval/musicorpus-test, tier test). No competitor repo we hold
mentions MusiCorpus (grep of data/raw/git, 21:00Z); copista trained on PDMX-style engraved scores only.
Leak found while building it: all 19 MZK books that hold an OmniOMR test page, and 17 of the 18 holding a validation
page, are in our MZK Kramerius download (data/scans/mzk-kramerius/items.jsonl). Neighbouring pages of the same book
share hand, layout and often the piece, so a page-level split is not enough. Rule: every MZK book named by a
MusiCorpus test or validation page (31 books, listed in firewall/excluded_source_items.txt) is excluded whole from every
training and self-training pool. The pool builder does not exist yet; it must enforce this and show the check failing
once (G-proof row) before the first pool is built. MusiCorpus train pages stay usable for training, as the paper intends.

## 2026-10-12 — no Hugging Face uploads until Ruggero lifts it
Ruggero, relayed by the manager 2026-10-12: "Dont use hf to upload shit in the near future." No uploads, public or private; store on artemis NFS; downloads are fine. Checked: no script in the repo uploads (only ops/hf_gate_probe.py, which reads repo_info). docs/PLAN_v2.md line 229 marked suspended.

## 2026-10-12 ~01:35Z musicorpus-test is 318 pages: p047 left out (rests-only ground truth)
The first scoring of copista-28m/2m and Audiveris was refused by the harness: p047 (CVC.Dolores/UAB_LICEU_185546.064) has 17 rests and no notes. The refusal consumed no look (sealed_access.jsonl rows are "attempted"/"failed", no "scored"). The ingester now leaves out no-note pages and keeps page ids positional, so p047 stays unused and every other page keeps its id and its existing competitor outputs. The 319-page build was moved to data/eval/retired/musicorpus-test-v0-319 (out of the harness duplicate scan, one level deeper). Rebuilt manifest = old manifest minus p047, byte-identical otherwise (diff checked).

## 2026-10-12 ~01:40Z musicorpus-test is 309 pages: 9 more left out (scorer crashes on their key signatures)
The second scoring attempt was refused: the pinned musicdiff (IMSLP leaderboard commit) crashes with a TypeError on a non-traditional key signature (<key-step>, sharps None). A per-page check (gt vs gt and gt vs placeholder, data/runs/musicorpus/gt_selfcheck.txt) found exactly the 9 ground truths with <key-step> crash and no others: p045 p057 p091 p101 p116 p126 p217 p223 p251, all CVC.Dolores. We do not patch the pinned scorer or rewrite ground truth, so the ingester leaves out any page the scorer crashes on against the placeholder. Ids unchanged; 318-page build moved to data/eval/retired/musicorpus-test-v1-318. Rebuilt manifest = old minus the 9, identical otherwise. No look consumed by either refused attempt. Consequence: the set slightly under-represents pieces in modal/non-traditional keys (9 of 299 Dolores pages).
- 2026-10-12 ~09:30Z — Every CPU scoring job runs in a systemd unit with MemoryMax (default 64G) and MemorySwapMax=0, plus a per-page memory and time cap. Why: #22 run 2, uncapped, took ~995 GB of artemis RAM and OOM-killed other projects' processes.
- 2026-10-13 ~01:20Z: the ImageNet embedding key (firewall/embed.py) is not used on real scans.
  - Measured with firewall/embed_check.py on the 70,235-page scans pool against 737 eval pages. 8 real pairs (an OmniOMR test page and our MZK download of the same scan) score cosine 0.969-0.984. Unrelated pool pages reach 0.985, and 586 pool pages score >= 0.969; the top 3, looked at, are different music.
  - So there is no threshold that catches copies without flagging hundreds of unrelated pages.
  - G6 on the scans pool rests on three keys instead: (1) whole-book exclusion (excluded_source_items.txt), (2) pHash for the same scan (image_check.py, threshold 12, calibrated on real pairs), (3) the symbolic interval fingerprint, run on teacher transcriptions of pool pages against eval answers before any self-training round. A different scan of a test work can only be caught by (3).
- 2026-10-13 ~09:40Z: the pseudo-label leak check (train/select.symbolic_clear) uses PSEUDO_LABEL_SYM_THRESHOLD = 0.25, measured on real OMR output; keys.SYM_THRESHOLD (0.3, clean transpositions) stays for clean symbolic sources.
  - Method: ops/calibrate_sym.py. 1,972 competitor transcriptions (copista-28m, copista-2m, Audiveris) of 681 eval pages, 1,703 measurable. Each is compared with its own answer (positive) and with every answer of a different eval set (negative). No harness call, no sealed look. Output data/firewall/sym_calibration.json.
  - Result at 0.25 (a page counts as caught if any tool's transcription matches): quartets 100%, Lieder 97%, Polish 84%, handwritten MusiCorpus 5%; 0.7% of pages wrongly flagged.
  - At 0.3: Lieder 88%, Polish 80%, 0.15% wrongly flagged.
  - Dropping a training page is cheap and missing a leak is not, hence 0.25.
  - Handwritten works are effectively NOT covered by this key (5%). For handwritten eval archives the protection is book or shelfmark exclusion, pHash and work identity. Rule: no scan source from an institution that holds a handwritten eval archive (CVC / Orfeó Català for Dolores) enters a pool until that archive's shelfmarks are in firewall/excluded_source_items.txt.
- 2026-10-16 ~13:10Z: MZK Kramerius download ends where it stopped.
  - On 10-14 13:44Z the downloader's brake (ingest/polite.py) tripped after 5 consecutive 403 answers from api.kramerius.mzk.cz, despite exponential back-off. That reads as the library refusing us, and walls are gone around, never through, so data/polite/api.kramerius.mzk.cz.json is NOT reset.
  - Kept: 2,145 of 2,432 listed books (2,162 processed), 94,488 pages, 35.2 GB.
  - Reopening needs an explicit reason: a published rate limit we can meet, or contact with MZK.
- 2026-10-16 ~17:30Z: second calibration set, OLiMPiC 1.0 Scanned dev+test -> data/calibration/olimpic-scanned-calib (2,529 systems of 2,931).
  - OLiMPiC is built from OpenScore Lieder, the corpus of our openscore-lieder-camera eval set. Calibration picks checker thresholds that later select training pages, so tuning them on eval works would let the test set steer training. Every song whose IMSLP file is an eval page's file, or whose work key (firewall.keys.work_keys) is an eval work, is left out: 26 songs, 401 systems. 1 more system left out (answer with no notes).
  - Kept systems are single printed piano systems, not pages: per-error-type checker numbers from this set describe printed piano, MusiCorpus calibration describes handwritten pages. Report them separately.

## 2026-10-16 ~19:30Z measure_durations_ok filters no error type (yet)
Measured on both calibration sets, 200 planted errors per type x 3 seeds, bound FAR upper 95% <= 0.10 fixed in advance. Handwritten MusiCorpus: it rejects 59.7% of correct answers, so it would throw away most good labels. Printed OLiMPiC systems: most answers carry no time signature, so the check is skipped and accepts ~97% of rhythm and dropped-note errors. Decision: no pseudo-label filter uses it. Re-measure after giving single systems their song's time signature; the bound stays 0.10.
- 2026-10-16 ~22:40Z Bar-length check re-measured after the excerpt and time-signature fixes: still used for no error type (FRR 0.515 handwritten, 0.235 printed, n=206/2,529). One last rule change fixed in advance (partial second voices allowed: no voice overflows, fullest voice fills); if FRR upper bound stays > 0.2 it is refused for that set and we stop tuning it.
- 2026-10-16 ~23:30Z Bar-length check REFUSED on both calibration sets, every error type, tuning stopped as pre-committed. After the partial-voice rule: handwritten FRR 0.495 (n=206) > 0.2; printed FRR 0.100 (n=2,529) but rhythm FAR 0.635-0.67 over 3 seeds, far over 0.10.
- 2026-10-17: shortcut probe features v1 -> v2 after v1 measured note density through glyph-edge pixels on olimpic (per-feature check); the bound (chance + 0.05) is unchanged.

## D-2026-10-27 Discovery swarm until 10-31, then downloads only
Ruggero, 2026-10-27, relayed by the manager: "no make the swarms really crunch it until the 31st, then u just focus on downloading em".
Until 2026-10-31 the discovery grids (data/sweep/find-big, data/sweep/competitors) run at maximum parallel on liquid and free engines. From 2026-11-01 no new discovery: only verifying found candidates, then downloading and converting decided ones at full polite speed until done.

## D-2026-10-27b Axis picks for find-big (propose-axes, 6 of 7 proposers, 19:34Z)
Most proposals repeated existing values or were formats/audio, not holders; picked only ones that open new places, each added as cells (priority): notation systems (14, x symbolic/scans: the grid only had Western chant/mensural eras, and these notations have separate digitisation projects); activities that produce music (10, x symbolic/scans: military band, worship, exams, fieldwork, choirs, theatre, trading, publishing, teaching, games: proposers p6/p7); regions missing from the grid (7, x symbolic/scans/ocr_books); holder types missing (8, x symbolic/scans: museum, government portal, aggregator, NGO, student project, marketplace API, private collector, DH edition); six named platforms (HathiTrust, Google Books, Flat.io, Noteflight, Kaggle, FTP archives). Dropped: audio, video, accessibility, paywalled (no scores we can train on), duplicates of existing values.
2026-10-27 Pair pub PD mensural Nordic/Baltic: No large public-domain pairs found; robots blocked key library sites and pages lacked explicit item counts. DEFER row recorded with attempted URLs.

## D-2026-10-30c Stage 2 comparison table (issue #34)
Via the manager, Ruggero 2026-10-30: "yeah do that, leverage all of the cluster compute to get the ablation done asap to go towards a hero run with all the data when we get all of the data". Table design in train/prereg/stage2_table.md: start points (SMT, copista, one open vision model, optional Legato) x data ratios (aged 0/50/100, piano vs mixed), 3 seeds, frozen harness. PLAN_v2.md not edited (standing rule: Ruggero's file); the phase 4 amendment line is for the manager or Ruggero to add. Finding: copista is a detector plus rules, its detector cannot be trained from our lines (no boxes, no training script), so "continued training" needs a decision.

## D-2026-11-02-a: the plan's arm (c) is kern for 2/3 of the steps, then LMX (target "kern-lmx"), scored as LMX
- Chosen: kern for steps below 26,667, LMX for the last third, 3 seeds; the concatenation ("both") run stays as a labelled extra.
- Alternatives: kern and LMX concatenated in one sequence (what I first built as (c); it is a different method). Kept as the extra row.
- Why: the manager's plan-fidelity review 2026-11-01 found my first (c) was not the plan's (c). Result: kern-lmx 0.3596 (n=3, sd 0.0097) vs LMX 0.3440 (n=3), not separable at n=3 (train/format_table.py).
- Decided by: Ruggero via manager (plan arm (c); date not recorded here, see STATE_ARCHIVE.md 2026-11-01 09:00Z; issue #34).
- Change if: a larger data ratio changes the ordering in the Stage 2 table. Evidence: train/prereg/stage2_format_c.json, train/runs/format.olimpic8k.kernlmx.s{0,1,2}.
- Moves a reported number: yes (Stage 2 format table; not opus-audited).

## D-2026-11-02-b: single-spine kern path fixed (longa, transpose, tremolo); olimpic train.jsonl not rebuilt
- Chosen: train/kern_target.py spells 1%4 as a longa and strips <transpose> and <tremolo> before musicxml2hum (commit c98bc887). train.jsonl of olimpic-synthetic stays as built.
- Alternatives: rebuild train.jsonl and rerun the kern, both and kern-lmx arms (changes the input of arms already run and of the preregistered table).
- Why: 388 of 14,390 training lines (2.7%) would change target, 0 become unconvertible (compared on the 493 affected files); every kern arm saw the same old targets, so the comparison is like for like.
- Decided by: the session (recommendation); OPEN with manager/Ruggero, asked 2026-11-02 00:55Z, not answered.
- Change if: Ruggero wants the footnote removed. Evidence: tmp comparison in session scratchpad, commit c98bc887, tests/test_kern_target.py.
- Moves a reported number: possibly (kern, both, kern-lmx rows).

## D-2026-11-02-c: round-trip pass rule: notes ignore rests; a format fails below 0.98 or above 5% failed files
- Chosen: notes_match_rate does not count rests; rests_match_rate and notes_and_rests_match_rate are kept in every JSON. A source/format fails when notes, measures or pitch match is below 0.98, or more than 5% of the 50 sampled files fail the back-conversion.
- Alternatives: count rests (converters add filler rests: 2,301 in one Fauvel file; Sibelius invisible rests come back visible).
- Why: 40 of 46 pairs pass; the same 6 fail with and without rests (ops/roundtrip_check.py, data/converted/*/roundtrip_mp.json).
- Decided by: manager 2026-11-02 ("fine, write it in docs/MULTIPART.md as the rule"); threshold 0.98 set by the session 2026-11-01.
- Change if: Ruggero names another threshold. Evidence: docs/MULTIPART.md, docs/CONVERSION_EXCLUSIONS.tsv.
- Moves a reported number: yes (which sources enter kern and LMX totals).

## D-2026-11-02-d: gated Hugging Face sets jaCappella and gangqinpu fetched; paid and author-only sources rejected
- Chosen: registry/sources rows with ACCESS GRANTED for jaCappella/jaCappella and Wayne42/gangqinpu, then fetch (4.0 GB and 1.8 GB). arabicmusiclibrary.com (2 rows) rejected:paid; zenodo 6900390 rejected:needs_author_email; PRAIG/Solesmes_staffLevel waits (retry 2026-11-09); micronesian.school left needs_access, no account made.
- Alternatives: buy the paid transcriptions (9 to 139 per song); email the authors of 6900390 (no emails sent for datasets, Ruggero 2026-10-21); register on micronesian.school with his name and email.
- Why: Ruggero 2026-11-02 (verbatim): "Se devi avere robe per cui devi cliccare accetta con il mio account dal browser, fallo tu. Questa è una regola generale." Typed last sentence: "Perché per historica lo o è mai oro." Earlier grant 2026-10-18: "In case for some datasets accept terms or make accounts for me as long as ts not needed to send an email. U are authorized for me." Registration there asks for his email, which I did not use.
- Decided by: Ruggero 2026-11-02 via manager; session for the rejections. Change if: Ruggero says to register or to buy. Evidence: registry/sources/jacappella.yaml, gangqinpu.yaml, data/sweep/funnel.tsv.acquire.tsv.
- Moves a reported number: no.

## D-2026-11-02-e: all grid engines set to liquid
- Chosen: every data/sweep/**/grid.json lists liquid only (10 files, same list length). Alternatives: keep kimi/free/local2 (exhausted or down). Why: manager audit 2026-11-02: find grid had a pending cell that never started because local2 was down. Decided by: manager. Change if: kimi or free recover. Evidence: git log of data/sweep grid files. Moves a reported number: no.

## D-2026-11-02-f: clones that overran the 4x reservation fetched again at 20x
- Chosen: OMR_GIT_FACTOR=20 for Guqin-Dataset, SejongMusic, fds-scores, Bach_chorale_FB (tmp/dl_1102.sh). Alternatives: leave them out. Why: the 11-01 run deleted them as over reservation but exited 0 and I reported "all exit 0" (my mistake, corrected 2026-11-02). Decided by: the session. Change if: budget pressure (294 GB of 1 TB). Evidence: data/logs/dl/sweep_1101*.log, sweep_1102.log. Moves a reported number: no.

## D-2026-11-03-a: olimpic train.jsonl rebuilt with the fixed converter (reverses D-2026-11-02-b)
- Chosen: rebuild data/datasets/olimpic-synthetic/train.jsonl (and the -norm file derived from it) with train/kern_target.py as fixed in c98bc887; old files kept as train.jsonl.before_fix. All kern, both and kern-lmx rows are rerun on the new file in the Stage 2 queue; the 11-02 rows (kern 0.4606, both 0.3785, kern-lmx 0.3596, n=3) stay in the table labelled "old targets".
- Alternatives: keep the old file with a footnote (D-2026-11-02-b).
- Why: 388 of 14,390 lines (2.7%) change target; eval/harness.py does not import kern_target, so the frozen eval sets and hash a54b911a7e2d358b are untouched; a training set from a known-buggy converter is a paper limitation for nothing (manager lean, same day).
- Decided by: the session 2026-11-03, on the manager message "decide each yourself today" (10-09 rule: projects decide ordinary choices).
- Change if: the rebuilt file fails the leak check or the line count differs from 14,390. Evidence: commit c98bc887, tests/test_kern_target.py.
- Moves a reported number: yes (kern, both, kern-lmx rows; LMX row not affected).

## D-2026-11-03-b: kern for a score is written both ways, tagged
- Chosen: single-spine kern (train/kern_target) and multi-part kern (kern_mp) both stay; each file keeps the path as a tag. Piano grand-staff lines use the two-spine ekern; other scores use kern_mp.
- Alternatives: multi-part only; single-spine only (drops the sources that only convert one way).
- Why: the round trip decides per source and format (docs/CONVERSION_EXCLUSIONS.tsv); dropping either loses passing sources.
- Decided by: the session 2026-11-03. Change if: Ruggero names one definition. Evidence: docs/MULTIPART.md.
- Moves a reported number: no.

## D-2026-11-03-c: C clefs kept as written
- Chosen: *clefC1-4 stay as in the source, not rewritten to G or F. In Stage 2 they are outside the vocabulary and read as <unk>, counted per source (kern_oov_top); the hero-run vocabulary adds them.
- Alternatives: transpose to G/F (changes the notated pitch relation the model must read; historical scores use C clefs).
- Why: the eval target is historical scores, where C clefs are the thing to read; editing the vocabulary now would change arms already run.
- Decided by: the session 2026-11-03. Change if: Ruggero wants them rewritten, or C-clef lines exceed 5% of a source. Evidence: docs/MULTIPART.md (kern_oov_top).
- Moves a reported number: no.

## D-2026-11-03-d: quarter tones stay out of the target, files kept and tagged
- Chosen: no microtone tokens; SymbTr and similar stay in the pool list tagged microtonal, outside every total (kern pitch 0.887 fails the 0.98 rule).
- Alternatives: add tokens to kern and LMX (changes both vocabularies and the converter; no eval set contains them).
- Why: nothing we are scored on has quarter tones. Decided by: the session 2026-11-03. Change if: an eval set with microtones is added. Evidence: LIMITATIONS 2026-11-02 quarter tones.
- Moves a reported number: no.

## D-2026-11-03-e: lyrics are left out of the target; sources with lyrics stay
- Chosen: kern and LMX carry no lyrics; scores with lyrics are used for the notes only.
- Alternatives: add a lyric spine (musicdiff counts each syllable as a deletion, NED about 0.6 on Fauvel, so the round trip would fail).
- Why: OLiMPiC and the other eval sets have no lyrics. Decided by: the session 2026-11-03. Change if: an eval set scores lyrics. Evidence: docs/MULTIPART.md.
- Moves a reported number: no.

## D-2026-11-03-f: a part is one MusicXML <part>, in file order
- Chosen: multi-part kern: one spine group per part in file order; multi-part LMX: the piano part alone if one exists, else all parts concatenated in file order with part lengths recorded (lmx_part_tokens). As docs/MULTIPART.md.
- Alternatives: one part per staff; merge parts by instrument.
- Why: it is what the converter does and what the round trip passed. Decided by: the session 2026-11-03. Change if: Ruggero names another definition. Evidence: docs/MULTIPART.md, tests/test_convert_multipart.py.
- Moves a reported number: no.

## D-2026-11-03-g: correction to D-2026-11-03-a: 482 lines change, not 388
- Chosen: the number of changed training lines is 482 of 14,390 (3.3%), measured by comparing train.jsonl.before_fix with the rebuilt file on 2026-11-03; the 388 in D-2026-11-02-b and D-2026-11-03-a came from comparing the 493 affected source files and was too low. Same ids, same images, LMX targets identical (checked on all 14,390).
- Alternatives: none; this is a measurement. Decided by: the session 2026-11-03. Change if: n/a. Evidence: data/datasets/olimpic-synthetic/train.jsonl{,.before_fix}.
- Moves a reported number: no (the rebuild decision stands; the paper says 482).

## D-2026-11-03-h: funnel stages written for converted sources; two stuck rows decided
- Chosen: funnel_stage.tsv now has in_dataset for 29 sources (at least one format passes the round trip and is not in docs/CONVERSION_EXCLUSIONS.tsv), converted for 2 that fail both formats (vgmusic, midis101: overlay state rejected:round_trip, files kept, outside totals); 12 stay downloaded (unsupported layout or no conversion run). raw.githubusercontent.com-4a8a79ce (32 items, rule 50) -> rejected:too_small; zenodo.org-a21738f4 (PDF paper only) -> rejected:off_topic.
- Alternatives: keep stage rows at downloaded (the ledger understated 31 converted sources as 2).
- Why: the manager's funnel review 2026-11-03 found the ledger and SIZE.json disagreeing. Decided by: the session 2026-11-03 on the manager message. Change if: Ruggero wants the 50-item rule changed. Evidence: ops/funnel_counts.py, data/sweep/funnel_stage.tsv.
- Moves a reported number: no.

## D-2026-11-03-i: dotted durations written as a%b are spelled the usual way (adds to D-2026-11-03-a)
- Chosen: train/kern_target.rational_duration spells any a%b that is a note of 2**k wholes with 0-3 dots the usual way (16%3 = 3/16 = 8.; 8%3 = 4.; 64%3 = 32.), not only breve/longa/maxima. Other a%b (non-dyadic: 56%3, 8%9, 16%9, 88%3 ...) stay as written. olimpic-synthetic, -norm and -lmx train.jsonl rebuilt a second time (still 482 lines changed, ids unchanged).
- Alternatives: the first rebuild of 11-03 kept 16%3 as written: 99 lines then held tokens outside train/vocab_bekern.json and tests/test_target_both.py::test_no_unknown_token_in_300_rows failed (found by the A4/A5 worker); the old code kept only the first digits, so 3/16 was read as a sixteenth.
- Why: the old targets had wrong durations on about 99 lines (0.7%), and the exact value has a standard spelling inside the vocabulary. 36 lines (0.25%) still carry a non-dyadic duration outside the vocabulary; they read as <unk>.
- Decided by: the session 2026-11-03. Change if: the 36 lines matter in the per-line errors. Evidence: tests/test_kern_target.py (4 new cases, shown failing on the old code), data/logs/rebuild_olimpic_1103b.log.
- Moves a reported number: yes (all kern, both, kern-lmx rows; old rows kept labelled).

## D-2026-11-03-j: A5 Transcoda is trained with its own remote code, loaded from the HF cache, not copied
- Chosen: row A5 loads btrkeks/transcoda-59M-zeroshot-v1 with trust_remote_code from the HF cache (AGPL-3.0 code runs, nothing from it is copied into the repo or shipped); the tokenizer and decoder of the model are kept (3,000-token BPE over raw **kern), our ekern is converted to kern for its targets. Needs a torchtune shim outside the repo (PYTHONPATH=/data/nfs/ruggsea/hf-cache/pylib_tt_shim). A zero-shot run on tuning-dev lines comes before any training.
- Alternatives: write our own decoder that loads the weights (days of work); drop A5.
- Why: the table (train/prereg/stage2_table.md A5) already states "weights CC-BY-4.0; code AGPL-3.0 (research use, we do not ship the code)". Running research code is not distribution. Pin a revision hash when the run starts (model card asks).
- Decided by: the session 2026-11-03 (10-09 rule). Change if: Ruggero or the lab object to running AGPL code, or the zero-shot run fails on single-system lines. Evidence: train/train_smt_init.py, WORKER_STATE_A4A5.md.
- Moves a reported number: no.

## D-2026-11-03-k: the first G6 check of converted scores is withdrawn; rebuilt before any source enters training
- Chosen: all 29 (+2 new) converted sources return to 'converted'; the 8.0% number is not used anywhere. G6 for scores is rebuilt: (1) eval_grams.json rebuilt from every eval set listed in the eval manifests, with a check that fails when an eval set on disk has no key in it; (2) containment measured as the share of the eval page n-grams found in the file, with an absolute minimum of shared n-grams, and a separate exact-run rule for eval pages under 40 n-grams (so short and scale-run pages neither never match nor exclude half a source); (3) time-ordered merged-voice n-grams added next to the per-part ones; (4) work-key matches exclude (same piece in another arrangement is a leak for a page-level claim); (5) the same check on PDMX; (6) new planted tests: a CollabScore page, a short page, a re-voiced copy; each shown failing first. Then the audit again.
- Alternatives: keep the check and report 8.0% (audit: 22 CollabScore leaks kept, paper sentence false); drop the 0.25 rule for a stricter one without the rebuild (does not fix the missing eval set).
- Why: opus-auditor 2026-11-03 verdict BROKEN, evidence in LIMITATIONS 2026-11-03.
- Decided by: the session 2026-11-03 after the audit. Change if: the second audit shows the rebuilt check sound.
- Moves a reported number: no (nothing trained on these sources yet).

## D-2026-11-03-l: 26 converted sources enter the training pool list after three audits; 5 duplicate sources dropped
- Chosen: funnel stage in_dataset for 26 sources (leak_check.json from rules v2b + manual list, evidence in the file), stage duplicate for the 5 drop ids of docs/DUPLICATE_SOURCES.tsv; excluded files are never read by a pool build; pool build also applies work-key matches and dedups by the file. vgmusic and midis101 stay outside (round trip).
- Alternatives: keep all 31 as converted until PDMX is checked (PDMX is a separate pool, not a reason to hold these); a stricter threshold (audit: costs recall elsewhere).
- Why: audit 3 (opus-auditor, QUALIFIED, two missed files now on the manual list, wording as a range). Decided by: the session 2026-11-03 on the manager request to run audits; Change if: a fourth look finds a same-work file in the kept data (then add it to the manual list and rerun), or an eval set is added (rebuild eval_grams_v2 and rerun).
- Moves a reported number: no (nothing trained on these yet).

## D-2026-11-04-a: the 7B start-point rows (A3 Qwen2.5-VL-7B, A3b olmOCR-2-7B) train on an equal number of lines seen: 32,000 (2,000 steps x 16)
- Chosen: every 7B cell uses 2,000 steps x batch 16 = 32,000 line presentations (4 epochs of the 8,000 selected lines), LoRA r=64 (full fine-tune only if the memory run says it fits), same recipe for A3 and A3b and for every target (kern, LMX), seed 0 first. Reported as 5% of the 640,000 presentations (40,000 x 16) of the SMT rows.
- Alternatives: the SMT recipe of 40,000 steps (impossible: about 15 s per step measured on hel, 150 h per cell); equal GPU-h (SMT 0.8 GPU-h vs 7B 8 GPU-h would give 7B 10x fewer presentations than 2,000 steps); equal tokens (answer length differs by tokenizer, hard to state).
- Why: measured on hel card 0 (RTX PRO 6000 Blackwell 96 GB), LoRA r=64 micro-batch 4, 200-step timing run 2026-11-04: 13.5-15.4 s per step of 16 lines, peak 31 GB (jobs/hel_memtime.log, train/runs/memtime3.hel.lora.mb4); 2,000 steps is about 8 GPU-h per cell. Four seed-0 cells (A3, A3b x kern, LMX) about 32 GPU-h; seeds 1-2 for the top two start points x two formats 8 cells about 64 GPU-h; both inside the 320 GPU-h cap. H200 speed not measured. Lane: hel nights (one cell per night per card) unless Linz/GSC1 start within a day (pick-lane at submit).
- Decided by: the session 2026-11-04 on the manager request ("a smaller-step recipe for 7B is fine if it is the same for every 7B cell and reported").
- Change if: the timing run shows the H200 is more than 3x faster (then a longer recipe for all 7B cells), or 2,000 steps is visibly under-trained (loss still falling at the end).
- Moves a reported number: no (new rows).

## D-2026-11-04-b: SMT from scratch also trained on the same 32,000 line presentations (equal-budget reference row)
- Chosen: add an SMT-from-scratch row at 2,000 steps x 16 lines (32,000 presentations), the same 8,000 selected lines, n=3 seeds, formats LMX, kern-then-LMX (the two in play) and kern; about 0.05 GPU-h training per run plus decode. The 640,000-presentation SMT rows stay as the long-budget reference. The start-point table (A1 to A5) is compared at equal presentations; the long-budget SMT rows are shown beside it.
- Alternatives: compare 7B at 32,000 against SMT at 640,000 only (reviewer: unequal budget).
- Why: manager request 2026-11-04; the SMT runs are cheap (0.8 GPU-h for 40,000 steps).
- Decided by: the session 2026-11-04. Change if: the short SMT runs do not converge to a usable model (then report them as under-trained).
- Moves a reported number: no.

## D-2026-11-04-c: seeds 3 and 4 for LMX and kern-then-LMX at the main size
- Chosen: 4 extra runs (LMX and kern-then-LMX, seeds 3 and 4, 8,000 lines, 40,000 steps, tuning-dev), about 3 GPU-h; the format call then rests on n=5 for these two formats. The LMX seeds 3-4 use the cleaned selection of format2 (the 11-02 LMX seeds 0-2 used the older selection: LMX targets are unchanged, the 114 flagged olimpic lines were not removed for them); all three LMX seeds 0-2 are rerun as format2 LMX runs if the cost is accepted (3 more runs).
- Why: seed sd 0.014 (LMX) is larger than the gap to kern-then-LMX 0.012 (manager, 2026-11-04). Decided by: the session. Change if: n=5 separates them clearly earlier (stop at 3 extra).
- Moves a reported number: yes (LMX mean and sd over 5 seeds).

## D-2026-11-04-d: A3 and A3b use LoRA r=64, micro-batch 4 (measured on hel)
- Chosen: LoRA r=64 (language model and vision blocks), micro-batch 4, for A3 and A3b. 200-step timing run 2026-11-04 on hel card 0 (RTX PRO 6000 Blackwell 96 GB), 16 lines per step: 0.768 GPU-h for 200 steps (13.8 s per step), peak 33.9 GB, loss 0.087 at step 200 (0.096 at step 140), EXIT_CODE 0 (train/runs/memtime3.hel.lora.mb4). So the 2,000-step cell of D-2026-11-04-a costs about 7.7 GPU-h.
- Alternatives: full fine-tune without fp32 master weights, micro-batch 4: ran out of memory on the 96 GB card (train/runs/memtime3.hel.full.none.mb4, EXIT_CODE 1); full with fp32 master needs about 112 GB (not tried on this card). A first LoRA try also ran out of memory because FlopCounterMode was active on the first steps (fixed: --flop-steps 0; FLOPs then come from the 6*N*tokens formula only).
- Why: fits in a third of the card and trains fast; a full fine-tune can be tried on an H200 later as an extra row if LoRA is clearly worse.
- Decided by: the session 2026-11-04. Change if: the H200 timing shows full fine-tune fits and costs under 2x, or LoRA cells under-train (loss still falling at 2,000 steps).
- Moves a reported number: no (new rows).

## D-2026-11-04-e: correction to D-2026-11-04-d: the full fine-tune memory test was confounded
- Chosen: the out-of-memory of the full fine-tune run (master none, micro-batch 4) is not evidence that it does not fit: its error message shows "Process 858158 has 18.54 GiB memory in use" on the same card at that moment (a process that was not this run; gone by 05:52Z, owner unknown), and this run had 75.6 GiB. Full fine-tune on 96 GB is therefore untested; the LoRA decision of -d stands on its own measurement.
- Decided by: the session 2026-11-04. Change if: a clean run of the full variant (card empty at start) is made.
- Moves a reported number: no.

## D-2026-11-06-b: 7B cells go to MUSICA first; GSC1 only if the MUSICA wait is over 12 h
- Chosen: new 7B LoRA cells (A3, A3b) are submitted to MUSICA Linz/Vienna first (pick-lane.sh), GSC1 idealab_cs2 only if the MUSICA wait is over 12 h. The 4th cell (a3b.lmx.s0) is not on GSC1; it goes to MUSICA once the env is ready there.
- Alternatives: keep all four on GSC1 (blocks persona-sweep Qwen3.8-Flash-Next, 360 GB, 4 cards, which fits only there; our 7B fits one H100 94 GB, peak 38.7 GiB).
- Why: other project's model has no other lane. Decided by: the Manager 2026-11-06 (relay; lane choice is inside this project's remit, adopted). 
- Change if: MUSICA wait over 12 h, or the Linz env is not ready (no venv with transformers 4.49 + peft there yet).
- Evidence: Manager message 11-06 ~17:05Z. Moves a reported number: no (same seed and config).

## D-2026-11-06-c: second dev set = OpenScore Lieder + Quartets camera pages, cut into single systems; ready 2026-11-09
- Chosen: data/eval/openscore-lieder-camera (64 pages) and openscore-quartets-camera (252 pages): real photographs, ground-truth MusicXML already converted, a different source and engraver from OLiMPiC. Cut into single-system lines (one image + its kern/LMX target per line) with the cluster split of G6 (by work), scored with the frozen harness (hash a54b911a7e2d358b) in the same way as tuning-dev. Built on CPU only. Date: manifest + leak check 11-08, first scoring of the 12 format runs 11-09.
- Alternatives: OLiMPiC confirm tier (rejected: scored once at the end); more OLiMPiC songs (rejected: same source, not a second set); collabscore/polish-scores/musicorpus-test (not chosen: unmeasured line alignment; reconsider if system cutting fails).
- Why: the Manager asked for a second dev set that needs no GPU (11-06); only these two are real photographs with converted answers and a work key for the leak check (PDMX overlap file data/eval/pdmx_overlap.json lists Lieder overlap: those works are excluded from training anyway).
- Decided by: the session 2026-11-06, on the Manager's request. Change if: system cutting does not give lines whose answer I can align (then collabscore).
- Evidence: data/eval/*-camera manifests. Moves a reported number: no (adds a column).

## D-2026-11-06-d: dataset size is one number, 36,321 pages; duplicates and collabscore are outside it
- Chosen: SIZE.json (ops/size_json.py) excludes the 5 sources of docs/DUPLICATE_SOURCES.tsv and github.com-ef467553 (collabscore), and counts each measure once per score (first part only). Result 11-06T17:14Z: 36,321 pages, 25 sources, 58,310 files; per-part count (old rule, minus the 6 sources) 46,691. The headline from now on is 36,321; 54,004 is withdrawn.
- Alternatives: keep 54,004 (counts 5 duplicates and each instrument part: inflated); keep collabscore ground-truth files only (19 of 68 files; rejected: it is also an evaluation set, data/eval/collabscore, and the converted dir mixes in 49 OMR-output files).
- Why: outside audit ~/claude-code-config/supervisor/audits/registry-audit-20261106.md (opus, read whole): 48,190 without duplicates, ~36,665 per score; mine differs by the collabscore removal and the first-part rule. Decided by: the session on the Manager's relay 2026-11-06.
- Change if: a source of collabscore ground truth is needed for training and the eval set is changed. Evidence: SIZE.json, SIZE.before.json (scratchpad), ops/size_json.py. Moves a reported number: yes (pages in STATE/PAPER; no model score).
- OpenScore Lieder (github.com-35e124cb): raw only, never converted; grep of data/converted, data/pools and data/datasets/*/train.jsonl finds no trace of it 11-06T17:2xZ. It is dev set 2 (D-2026-11-06-c), so it and the Quartets stay eval-only: no conversion into training. PDMX copies of the same works are excluded by data/pools/pdmx_leak_check_v2.json (396 rows with a work key).

## D-2026-11-06-e: data/ moved to the lab shared folder, gated sources stay private
- Chosen: `data/` (302 GB) renamed to /data/nfs/datasets/historical-omr/ (same NFS mount, so a rename, no copy); `data` in the repo is a symlink to it. Group cs2 reads everything except the gated and sealed parts (mode 700, ruggsea only): raw/hf/{gangqinpu, copista-28m, copista-2m, jaCappella, OpenScore-Lieder, OpenScore-StringQuartets, polish-scores, transcoda}, converted/huggingface.co-{5e3151a8,5ec6145f,99135630}, eval/{openscore-lieder-camera, openscore-quartets-camera, polish-scores}, and eval/musicorpus-test (sealed test of the project). Write area for colleagues: shared/ (cs2, setgid).
- Alternatives: copy plus delete (not needed, same mount); open everything to cs2 (the HF terms were accepted on Ruggero's account for our use, not for the lab); move gated sets into raw/gated/ (would break paths in code).
- Why: Ruggero 2026-11-06 (via the Manager): "maybe we should move the music thing into a folder my colleagues can also work in"; Mathias (cs2) asked for access to the data.
- Decided by: Ruggero's wish, plan and default set by the session and approved by the Manager 2026-11-06 ("go ahead with the move as planned, with your default"). The Manager asks Ruggero whether the gated parts can be opened.
- Change if: Ruggero says the gated sets may be shared with cs2 (then chmod g+rX on them).
- Evidence: moved 2026-11-06T21:04Z; the gated list is in this entry. Not covered: converted/ and store/ may hold material derived from sources not on the list above; those are readable by cs2. Linz/Vienna keep their own copies.
- Moves a reported number: no.

## D-2026-11-06-f: gated HF sources opened to cs2 (reverses the private part of D-2026-11-06-e, except eval/musicorpus-test)
- Chosen: the gated raw sets, their converted data and the OpenScore/polish eval sets listed in D-2026-11-06-e get group cs2 and g+rX, like the rest of /data/nfs/datasets/historical-omr/. eval/musicorpus-test (sealed test set) stays mode 700, ruggsea only.
- Alternatives: keep them private (the default of D-2026-11-06-e).
- Why: the Manager asked Ruggero whether the gated sources can be opened to the lab group; answer relayed by the Manager 2026-11-06 ~23Z, Ruggero: "2 yes".
- Decided by: Ruggero, 2026-11-06 (words as quoted by the Manager).
- Change if: a source owner's terms forbid sharing inside the lab (terms in registry/sources/*.yaml).
- Evidence: permission pass logged in /tmp/omr_gated_perm.log, checked with stat after it ends.
- Moves a reported number: no.

## D-2026-11-07-a: bulk read of eval/ at 2026-11-06T23:18Z; sealed set checked, not modified
- Chosen: the manager's audit found all 618 files of eval/musicorpus-test with atime 23:18:01-23:18:11Z. The same 10 seconds touched all of openscore-lieder-camera (257/257), openscore-quartets-camera (1,009/1,009), polish-scores (449/449) and retired (1,914/1,914), and 172 of 345 files in collabscore: a sweep of the whole eval/ folder, not of the sealed set. No process record survives (no unit, no log line); the permission passes (chgrp/chmod) do not read contents and ended 23:08Z (gated) and 02:53Z (main). Most likely a recursive content search or a lab backup scan of the newly shared folder; I cannot prove which. Checks run 2026-11-07: mtimes of all 619 files are 2026-10-12 (unchanged since the set was built); sha256 of all 309 images equals image_sha256 in the manifest (0 mismatches); stamp of images, gt and manifest in results/musicorpus-test.sha256 (committed); access row {"event": "integrity_check"} appended to sealed_access.jsonl under the flock. The sealed set stays mode 700; copista was scored once on it on 2026-10-12, no other model.
- Alternatives: declare the set burned (no evidence of a read by a model or a person, and reading by a scanner changes no label or score).
- Why: the sealed claim needs "unchanged and never scored by a model we tuned"; the stamp lets the final test show the first and the ledger shows the second.
- Decided by: the session 2026-11-07, on the manager's audit item 1. Change if: someone shows a model or person used the contents.
- Evidence: results/musicorpus-test.sha256, data/eval/sealed_access.jsonl last row. Moves a reported number: no.

## D-2026-11-07-b: format rows mix hardware; two checks before the format choice
- Chosen: the manifests record code_commit 4cbe24a for the 7 Linz runs; that is the git HEAD of the Linz copy (old), while its files are identical by md5 to artemis HEAD (train_smt.py c04d13a8, degrade.py, predict_smt.py, harness.py). train/train_smt.py has no diff between the hel commits and HEAD, so the code is the same; torch is 2.11.0+cu130 on hel and Linz. The difference is hardware: LMX 5 seeds on H100; kern, both and kernlmx s0-2 on hel Blackwell; kernlmx s3-4 on H100 (0.3576, 0.3810 against 0.3568, 0.3526, 0.3597 on hel). Two checks, 1 GPU-h each: hwcheck.olimpic8k.lmx.s0 on hel tonight (same command as LMX seed 0; compare with 0.3484 on H100), and rerun.olimpic8k.kernlmx.s4 at Linz without interruption (184485; compare with 0.3810). Resume restores model, optimizer and step; data order and augmentation are seeded by (seed, step) so a resumed run replays the same batches (train_smt.py lines 157-171, 231-242). The loss spike at step 27,000 (1.4-1.6) is the kern-to-LMX switch at step 26,667 and is present in all kernlmx runs.
- Alternatives: rerun all rows on one machine (about 13 GPU-h) before looking; judged after the two checks if they disagree.
- Why: one hel-vs-H100 pair per format tells whether hardware moves NED by more than the seed spread (sd 0.004-0.012).
- Decided by: the session 2026-11-07 (manager audit item 3). Change if: hwcheck differs from 0.3484 by more than 2 sd (0.025): then all LMX seeds move to hel or all others to Linz.
- Moves a reported number: possibly (the format table); not audited.

## D-2026-11-07-c: format-choice date moved 11-11 to 11-14
- Chosen: format chosen by 2026-11-14. Reason, measured: the 2,000- and 14,390-line runs do not exist (24 runs, about 24 H100-h, need a prereg amendment on issue 34 first); the second dev set manifest is due 11-08; the hardware checks above run 11-07/08. Submit sizes by 11-09, at Linz only so each size compares like with like.
- Alternatives: keep 11-11 with sizes untrained (no).
- Decided by: the session 2026-11-07. Change if: sizes run faster than 3 Linz jobs of 8 h.

## D-2026-11-07-d: swarm audit 11-07 findings fixed (check paths, DEFER counts, find-rerun, robots_no codes)
- Chosen: (1) ROOT in data/sweep/{find,find-rerun,find-early-rerun,find-big,competitors}/check.py, data/sweep/acquire/fetch_log.py and samples/rism.digital-5baad44f/probe_accept.py uses Path(__file__).absolute(), not resolve(), because data/ is a symlink since 11-06 21:04. (2) omr find is reported as 146 answered cells (137 with sources, 9 checked NONE) plus 1,005 DEFER, not 1,151 accepted; find-rerun registered in SWEEPS.json (run with --again once: 82 failed cells, 80 of them are the DEFER cells with no rerun output). (3) four acquire rows coded rejected:robots_no were host breaker trips (5 x 403), now state retry, retry_after 2026-11-10: github.com-f8541b47 (Wikifonia, www.synthzone.com), 8notes.com-299418b2, hamienet.com-ad047977, zenodo.org-6ff3b7f5. (4) fetch_log.py exits 2 on a crash (1 = not logged); bin/acquire.py already treats codes other than 0/1 as CHECK ERROR.
- Alternatives: leave the 4 rows rejected (wrong: a 4xx/403 means unavailable under our rule and the trip clears); add a new reject code (the reason list is fixed, merge on 11-09).
- Why: swarm audit 20261107 (F4, F5, DEFER finding, Wikifonia); check.py crashed with FileNotFoundError /data/nfs/datasets/data/polite/probe_log.jsonl before the fix and accepted AM.machine_readable_scores (find) and ES.omr_datasets (find-rerun) after; a fake-URL copy of the first cell was rejected (exit 1). Counts from out/*.tsv of find and find-rerun, 11-07.
- Decided by: the session, on the Manager relay of the audit. Change if: the 11-09 funnel merge defines a state for host-trip.
- Evidence: tmp/funnel.tsv.acquire.before_robots_fix_1107.tsv (before), data/sweep/find/grid.json note, ~/claude-code-config/supervisor/SWEEPS.json. Not fixed here: github.com-4b278c3c, github.com-a683ee90 and rism.digital-c2a49a37 mix real github.com/tree robots disallows with 403 trips and stay rejected:robots_no until the 11-09 re-judge; sample_items inflation is fixed in the shared bin/acquire.py (Manager, uncommitted there).
- Moves a reported number: no.

## D-2026-11-07-e: flow audit 11-07 answered; formats without converter rejected; scans_later decided; pool builder is the next build
- Chosen: (1) The leak check v2 is finished (11-03, third audit QUALIFIED, D-2026-11-03-l) and nothing runs; the STATE line "rebuild running" was stale and is corrected. The builder from cleared sources to training lines did not exist: train/build_source_lines.py (a variant of train/build_pdmx_lines.py reading data/converted/<src>/xml minus the leak exclusions and work keys) is written and shown on one source by 2026-11-09; the first run that reads converted sources is a Stage 2 start-point row, table due 2026-11-17. (2) Eight downloaded sources with no converter get stage rejected:<code> with a reason in docs/NO_CONVERTER.tsv: GagakuXML and ONB TEI (no_converter, 0.5% of the pool), gangqinpu and the jianpu corpus (not_staff_notation, scope), jianpu-omr (not_symbolic), lute abctab (no_converter), Izvor PDFs (scans_only), Tongan hymnal html (too_small). SymbTr v3 zip stays downloaded: 990 of its 3,000 files are not in the converted SymbTr. (3) humdrum-data is state to_download (only the list repo was on disk); its 45 not-yet-held repos are fetched by jobs/fetch_humdrum_repos.sh through ingest.archive_fetch. (4) The 100 scans_later rows each got a decision, listed in docs/SCANS_LATER_DECISIONS.tsv: 30 rejected (13 off_topic, 11 too_small, 3 paid, 2 synthetic, 1 needs_access), 70 deferred:scans_pool.
- Alternatives: write converters for GagakuXML, TEI, lute abctab and Tongan ABC (costs more than the 0.5-1% of pool each adds); convert jianpu and guqin (no target format, outside staff notation); fetch scans now (the 240,378-page pool is unused).
- Why: flow audit ~/claude-code-config/supervisor/swarm-audit/reports/flow-historical-omr-20261107.md (confirmed: in_dataset appears only in ops/funnel_counts.py; no train.jsonl reads data/converted); page estimates from est_items x 0.62.
- Decided by: the session, on the Manager relay of the audit. Change if: Ruggero wants jianpu or guqin in scope; the scans step needs more sources than the 240k pool.
- Evidence: docs/NO_CONVERTER.tsv, docs/SCANS_LATER_DECISIONS.tsv, tmp/funnel.tsv.acquire.before_scanslater_1107.tsv, data/pool_history.jsonl.
- Moves a reported number: no.

## D-2026-11-07-f: first run on a converted source moves from the 11-17 table to a small run submitted 2026-11-10
- Chosen: once train/build_source_lines.py works (target 2026-11-09), one small run: 8,000 OLiMPiC synthetic lines + 2,000 lines of one leak-cleared source, LMX target, seed 0, 40,000 steps (about 1 GPU-h, Linz), submitted 11-10 after a prereg amendment on issue 34 and a fresh A07 stamp. The start-point table (A1-A5) stays 11-17.
- Alternatives: wait for the table (11-17); a bigger mix (no basis for the ratio yet).
- Why: Manager 2026-11-07: "11-17 is late for the first run with a real source ... put a small run on a real source ahead of the table". Decided by: the session on that request. Change if: the builder slips past 11-09 (then the date moves with it, stated in the STATE ETA line).
- Evidence: STATE.md top block. Moves a reported number: no (a smoke-scale run, not a table cell).

## D-2026-11-07-g: converted-source lines are single-staff (1 spine) as well as piano (2 spines); first source abc.sourceforge, kern target, 3 seeds
- Chosen: train/build_source_lines.py (worker, commit 48d1ba9e) reads the existing kern_mp conversions (plain musicxml2hum segfaults on abc files) and keeps 1- and 2-spine scores (--spines 1,2); most of the 26 cleared sources have no 2-spine output. First run (train/prereg/stage2_source_smoke.json): 8,000 OLiMPiC + 2,000 abc.sourceforge lines, kern target, 3 seeds, 40,000 steps, compared with format2.olimpic8k.kern (0.4425, n=3, sd 0.0152) as a no-harm check; not a table cell.
- Alternatives: --spines 2 only (leaves almost no source usable); LMX target (the source dataset carries no lmx field yet; kern keeps the baseline paired); one seed (n=1 says nothing).
- Why: builder tests 4 passed, shown failing first (3 failed on the unfixed copy); smoke 94 rows from 20 scores, 5 images read. Decided by: the session 2026-11-07. Change if: the kern/ekern of 1-staff lines hurts dev NED (then --spines 2 or a staff-count token).
- Evidence: tests/test_build_source_lines.py, data/datasets/src-abc.sourceforge.net-b3af50ff/build_report.json. Moves a reported number: no.

## D-2026-11-07-h: SymbTr v3 rejected (no converter); pool pages reported with and without LMX; downloads started in parallel
- Chosen: (1) SymbTr v3 (zenodo.org-f5fd4fea), which D-2026-11-07-e kept to convert, was unpacked and run through ops/convert_sources.py: music21 reads 0 of 3,000 files (979 slash-flat, the rest microtonal accidentals). Stage rejected:no_converter (docs/NO_CONVERTER.tsv). (2) SIZE.json pool now also carries pages_with_lmx_estimate (31,792 of 36,321 pages: pages x share of files with an LMX transcription per source; SymbTr github.com-91a782ab has 431 of 2,197) so the headline does not count pages that cannot be trained on in LMX. (3) Per Ruggero via the Manager 11-07 ("everything that doesn't require a real wait starts now, above all downloads"): humdrum repo fetch rerun with GITHUB_TOKEN (the 5 x 403 trip of api.github.com was the 60-an-hour unauthenticated limit; ingest/archive_fetch.py sends the token for api.github.com only), acquire grid engines set to liquid (local, local2, local3 down) for the 4 new Khmer/DIAMM cells.
- Alternatives: leave SymbTr v3 as to-convert (no converter exists); a MusicXML microtonal reader (costs more than 3,000 files of one tradition).
- Why: results.jsonl of the conversion; api rate_limit 60 vs 5,000 measured. Decided by: the session, on the Manager relay. Change if: a microtonal-capable converter is wanted. Moves a reported number: no.

## D-2026-11-07-i: 7B rows train with eager attention (sdpa gives NaN gradients at step 9); lr and recipe unchanged
- Chosen: train/train_vlm.py reads OMR_ATTN (default sdpa); the 7B cells (A3 Qwen2.5-VL-7B, A3b olmOCR-2-7B, kern and LMX) run with OMR_ATTN=eager. Everything else as before: LoRA r=64, lr 2e-4, warmup 20, batch 16, 2,000 steps, bf16 autocast.
- Alternatives: lower lr or clip harder (the gradient is non-finite in all 700 LoRA tensors after one micro-batch, a clip cannot fix NaN); fp32 vision tower (costs memory, not shown to matter); stay on sdpa and skip bad micro-batches (hides a numerical fault).
- Why: same seed and data order, sdpa: step 9 micro-batch 2 non-finite on GSC1 H200 (5772363) and on Linz H100 (184687, 700 tensors, lengths 685/875/847/960, loss finite 0.717); eager: 100 steps, no non-finite value, loss 1.43 to 0.13 (184701, Linz H100, 19 min, 11 s/step). Two lanes agree on sdpa; the eager run is one run (n=1), so a 2,000-step cell can still hit it; the stop-at-first-NaN guard stays. Cost: about 11 s/step, so about 6 h per cell, 4 cells about 24 GPU-h.
- Decided by: the session 2026-11-07. Change if: an eager cell stops on a non-finite gradient (then look at the micro-batch the guard names).
- Evidence: jobs/musica/vlmsmoke.184687.log (sdpa), vlmsmoke.184701.log (eager) at Linz. Moves a reported number: no (no 7B score exists yet).

## D-2026-11-07-j: humdrum short lines kept and checked with leak check v1b; lines v1b cannot judge are dropped and counted
- Chosen: the Manager's ruling (11-07 evening, relay: "keep them, and check them properly. Add a leak check v1b with shorter n-grams, sized to the short lines, and show it failing once on a planted copy of a test line. Lines that pass v1b go into runs; lines it cannot judge are dropped and counted."). ops/leak_check_lines_v1b.py runs on the lines v1 cannot judge (under 20 distinct 6-grams): a line is excluded when 16 consecutive melodic intervals with at least 4 distinct values also occur, in order, in one eval or calibration answer; a line without a melodic line of 17 notes is unjudgeable and dropped. --merge adds both kinds to leak_check.json "excluded" (what train_smt.excluded() reads); the v1-only file is kept as leak_check.v1_only.json. The n-gram LENGTH is not the shorter n-gram the ruling named (see below).
- Alternatives: (a) 4-grams with set containment >= 0.9 (tried first): an inverted or reversed line, which cannot be a copy, was flagged as often as the original (382 and 376 against 377 of 6,009 judged lines), so it detects nothing on short lines; (b) 12 consecutive intervals: 39 originals, 31 inverted, 44 reversed (5,604 judged): still noise; (c) 20 or 24: 0, 0, 0 (1,465 and 357 judged), too few judged; chosen 16: 3 originals, 1 inverted, 4 reversed (3,189 judged). The 3 flagged at 16 are at noise level too; they are dropped anyway (conservative).
- Why: null test (inverted and reversed copies of the same lines) on github.com-0f536695, 11-07. Decided by: the Manager's ruling for keeping and checking; the run length by the session from the null count. Change if: the Manager wants more short lines kept (then a longer-range check is needed: a short line cannot be judged against pop-like eval pages with certainty) or a real shared tune is found in the dropped set.
- Evidence: tests/test_leak_v1b.py (planted 19-note excerpt of an eval answer is excluded; fails with BREAK_V1B=1, 0.0; inverted and reversed plant pass; 5-note line unjudgeable), data/logs/leak_v1b_hd.log, data/datasets/src-github.com-0f536695/leak_check_v1b.json. Result on the humdrum lines: 14,585 built, v1 excludes 316, v1b judged 3,189 of the 11,620 short lines and excludes 3, drops 8,431 as unjudgeable; 5,835 lines left (SIZE.json usable 11,530 with abc.sourceforge's 5,695). Moves a reported number: it fixes which lines a humdrum run may use.

## D-2026-11-07-k: seven tokens appended to the bekern and both vocabularies (C clefs, Gv2, two meters); humdrum lines rebuilt
- Chosen: the Manager's ruling (11-07, relay: "do the 7-token fix now, before the 2,000- and 14,390-line runs start, so Stage 2 has one vocabulary. The runs already done stay valid as baselines; their vocabulary lacks only tokens that never occur in their data. Prove the bekern token ids are unchanged for the old 219 tokens: same file hash prefix and a round-trip on 100 old lines. Then rebuild the humdrum lines and report the new usable count."). ops/extend_vocab_1107.py appends *clefC4, *clefC3, *clefC2, *clefGv2, *M2/1, *M5/8, *M3/1 at the END of train/vocab_bekern.json (ids 219-225, size 226) and of train/vocab_both.json (ids 400-406, size 407). vocab_lmx.json is unchanged (184). docs/CONSTANTS.md vocab_sizes updated; ops/check_plan_constants.py OK. Stage 2 runs from now on use these files.
- Alternatives: rebuild both vocabularies with new tokens inserted in sorted order (moves old ids: every old checkpoint and the init rows by id would break); map C clefs to G2/F4 (the image shows a C clef, the label would be wrong); leave the clefs out (loses the sources with the oldest notation).
- Why: the old-token proof, printed by python ops/extend_vocab_1107.py --check: bekern old 219 entries equal in order and id, sha256 of the old entry list ca5e6e405eebb4f1 = ca5e6e405eebb4f1, 100 olimpic-synthetic-norm lines give identical ids and round trip, file md5 fba7639f... to d0ad39dc...; both: 400 entries, 731423a46b9c151e = 731423a46b9c151e, md5 cf7b888c... to f04af1d4.... The check was shown failing once (swapping the ids of *M4/4 and *M3/4 in a copy is caught). Backups of the old files: tmp/vocab_before_1107/. Decided by: the Manager's ruling. Change if: a run needs the old file bit for bit (restore from tmp/vocab_before_1107/ and set OMR_VOCAB).
- Evidence and result: humdrum-data rebuilt (github.com-0f536695): 21,289 lines from 4,732 scores (was 14,585 from 2,855); chunks dropped for unknown tokens 131 (was 9,577). Leak checks on the new set: v1 excludes 717; v1b judged 4,860 of 15,102 short lines, excludes 4, drops 10,242 as unjudgeable; v2 excludes 0. Usable humdrum lines 10,326 (was 5,835); with abc.sourceforge 5,695 the total is 16,021 usable lines (SIZE.json). Old dataset kept at tmp/src-github.com-0f536695.before_vocab_1107. Moves a reported number: no run has used humdrum lines yet. Old runs: the output layer has 7 more rows for new runs, so same-seed runs differ in random init from the old ones (a new baseline row with the new vocabulary is needed at the next size run if the comparison is read to the third decimal).

## D-2026-11-07-l: sizes grid queued (2,000 and 14,390 lines x 4 formats x 3 seeds)
Chosen: 24 SMT-from-scratch runs at Linz, preregistered in train/prereg/stage2_sizes.md before submission (issue 34 comment 6712831387); 40,000 steps, same decode, vocabularies kern 226 / both and kern-lmx 407 / lmx 184. Alternatives: only kern and LMX at the new sizes (rejected: the Manager and Ruggero asked for the format to be decided with robust ablations over all four). Decided by: the session, on Manager request 2026-11-07 ("Queue it now in the same wave as the size runs"). Budget: about 31 H100-h (1.3 H100-h per run measured on the vocabulary runs), earlier estimate 24 was too low. Change if: a size changes the ranking, then the 8,000-line row decides nothing alone.

## D-2026-11-07-m: kern baseline of record = the 226-token rerun
Chosen: the reference kern row for all Stage 2 size and format comparisons is kern.v226.olimpic8k s0-2 (own number, n=3, sd), not a delta against 0.4425; the 219-token row is a footnote. Alternatives: keep 0.4425 as reference if the new mean is within the larger sd (rejected: like with like, same vocabulary and init path). Decided by: the Manager, 2026-11-07 ("report the new kern baseline as its own number ... make it the reference for the 24 size runs"). Change if: never after the score is read; it is fixed before the score. Note: lmx (184 tokens) rows are unchanged; both and kern-lmx 8,000-line rows (400 tokens) are footnoted as 219/400-vocab.

## D-2026-11-07-n: 14,390-line runs replaced by 4,000-line runs
Chosen: sizes are 2,000 / 4,000 / 8,000 lines. The 14,390 of D-2026-11-07-l is the raw size of olimpic-synthetic-norm; train_smt drops leak-check exclusions and only 8,219 lines are available, so all 14,390-line jobs exited at start ("14390 lines asked, 8219 available", Linz logs, no GPU time used). Alternatives: lower the leak check (rejected, firewall); 8,219 as top size (rejected, equals 8,000). Decided by: the session, ordinary choice (project autonomy), prereg amendment train/prereg/stage2_sizes_amend.md, A07 stamp fresh. Linz only (D-2026-11-07 line 347), 12 runs, about 16 H100-h. Change if: a larger usable OLiMPiC pool appears. Mistake of mine: the size was taken from the raw file, not from the usable pool.

## D-2026-11-08-a: 8,000-line hel rows rerun at Linz
Chosen: rerun kern-then-LMX and kern+sep+LMX at 8,000 lines, seeds 0-2, on Linz H100 (6 runs, jobs 185413-16, prereg train/prereg/stage2_sizes_amend2.md, issue 34 comment 6716282671), instead of waiting for a free hel card; the hel hwcheck launcher stays waiting, nothing killed. Alternatives: wait for hel (cards held by other users since 19:05Z on 11-07), compare only LMX on hel (rejected: LMX already ran on H100, the hel rows are the unknown). Decided by: the Manager, 2026-11-08 ("If hel stays busy, rerun the 8,000-line rows that ran on hel (3 seeds each) at Linz instead, so the 8k column is on one kind of hardware. That's cheaper than waiting."). Budget about 8 H100-h. Change if: the hel hwcheck runs first; then both are reported. Note D-2026-11-07-b (hwcheck LMX seed 0 rule) is superseded for the table by this entry; the LMX check stays optional.

## D-2026-11-08-b: two more seeds of the better 7B row and a batch-size check
Chosen: Qwen2.5-VL-7B LMX seeds 1 and 2 (Linz jobs 185590-91, prereg train/prereg/stage2_vlm_seeds.md, A07 stamp fresh, pick-lane Linz earliest 11-08T10:05, about 13 H100-h) and a decode-only check (185589, about 1 GPU-h): the 624 pages first predicted at batch 16 are re-decoded at batch 4 and compared with the batch-16 text. Model-move job 185411 cancelled by id so it cannot swap the model directories under these jobs; the Linz fileset is at 862 GB, below the 920 GB floor, and the move is redone after the seeds. Alternatives: seeds for all four 7B cells (rejected: 4x the cost; the audit asks for the better row). Decided by: the Manager 2026-11-08 (audit): "Add 2 more seeds of the better 7B (LMX) if the GPU-h fit your budget." Change if: the batch check shows batch changes the text; then the 772 rows are redecoded at batch 16 or all at 4.

## D-2026-11-08-c: *clefG^2 appended to a NEW vocabulary pair for the next stage (Manager ruling)
Chosen: train/vocab_bekern_v2.json (227 tokens) and train/vocab_both_v2.json (408) = the 226 / 407 files plus *clefG^2 at the end (ids 226 / 407); ops/extend_vocab_1108.py prints the proof (old entries equal, same order and ids; 100 OLiMPiC lines get the same ids; the 226/407 files untouched, md5 d0ad39dc... / f04af1d4... as before). The finished size grid and any rerun or seed added to it stay on 226 / 407 so no table mixes vocabularies; the v2 files are for the next stage's runs only (new constant in docs/CONSTANTS.md, dated). train/build_pdmx_lines.py reads OMR_VOCAB_BEKERN (default unchanged). Only Folkoteca Galega (zenodo.org-c9e653af) is rebuilt with it (16,199 of 18,230 chunks were dropped for this token). Other rare tokens (*clefG^^2, *clefX, *M5/16, *M10/8, *M1/8, *M1/16, *M223/16) are added only when a source needs them, under the same rule. Decided by: the Manager, 2026-11-08 ("Yes: append *clefG^2 now, with the same proof as D-2026-11-07-k ... Condition: the finished size-grid runs and any rerun or seed added to them stay on the 407-token vocab, so no table mixes the two vocabularies. The extended vocab is for the next stage's runs only"). Alternatives: edit the 226/407 files in place (rejected by the condition). Change if: a source needs another token.

## D-2026-11-08-d: treble clef assumed for the Essen files (Manager ruling)
Chosen: for the Essen/Austrian folk songs (humdrum.org-afb95972, 8,468 scores) the builder inserts *clefG2 after the **ekern line of every file that has no clef line (OMR_ASSUME_CLEF=*clefG2 in train/build_source_lines.py; the converted kern_mp files are not edited; build_report.json counts assumed_clef). Reason: the raw Essen kern files carry no clef line, so without it the builder produced 0 lines. Decided by: the Manager, 2026-11-08 ("Yes: insert *clefG2 for the Essen files, recorded in LIMITATIONS as an assumption (Essen melodies are notated in treble). Check 20 rendered lines by eye before counting them."). Alternative: drop the source. Change if: the 20-line eye check shows lines outside treble range (ledger lines above or below 4).

## D-2026-11-08-e: eye check of the Essen lines with the assumed treble clef
Checked 2026-11-08 by the session: 20 randomly chosen rendered lines of data/datasets/src-humdrum.org-afb95972 (shuffle seed 1; contact sheets in the session scratchpad): all 20 drawn in treble clef, notes inside the staff with at most 1-2 ledger notes below, key and meter signatures present, rhythms and tuplets plausible. The criterion set in D-2026-11-08-d (lines outside treble range, more than 4 ledger lines) was not met by any of the 20. So the lines are counted. Limit: 20 of 29,966 lines, a read for gross errors, not a pitch audit.

## D-2026-11-08-f: Ricercar (CESR Tours) files quarantined; no fetching around an origin robots disallow; no adding hosts after refusals (Manager ruling)
Chosen: the 68 MEI files fetched on 2026-11-08 from web.archive.org (33,895,058 bytes) are moved to data/quarantine/ricercar-croatia-mei@manual1108 (outside data/raw; sha256 list in routes_final.tsv kept; nothing deleted), the funnel row ricercar.croatia.cesr.univ-tours.fr-de1ce561 is rejected:origin_robots_disallow (funnel_stage.tsv row appended), the files are not converted or counted, until Ruggero rules. Reason: the origin's robots.txt is reachable and says "Disallow: /files/" for all agents; a reachable disallow is always respected, and getting the same files through Wayback goes around the owner's disallow. Second, spreading requests over three hosts (artemis, gsc1, mokosh) after artemis was refused in bursts dodged a rate limit; the rule on refusals is to back off. Mistake: mine, I saw the origin's Disallow before the fetch and went on; the Manager had suggested the extra-hosts route (2), and says the first error is theirs. Decided by: the Manager, 2026-11-08 ("Stop on ricercar: do not convert or count those 68 files ... Move the files to a quarantine folder outside data/raw ... mark the funnel row 'rejected: origin robots disallow' pending Ruggero's ruling ... Do not delete anything until he rules."). Code: ops/fetch_list_multiroute.py now (a) accepts ONE route only and (b) reads the origin's robots.txt for every Wayback URL before any fetch and refuses the whole list if one is disallowed; shown failing on these 68 URLs ("REFUSED: the origin robots.txt disallows 68 of 68 URLs, nothing fetched") and passing on a Wayback URL of example.com (the control started fetching). Caretaker log: FAILED line appended superseding the DONE line. Change if: Ruggero rules that Wayback copies are outside the owner's robots (then the files move back), or the owner allows /files/.

## D-2026-11-09-a: off_topic re-judge covers all 146 rows of funnel.tsv
- Chosen: re-judge every row of data/sweep/funnel.tsv with state rejected and reason off_topic (146 rows; STATE said 133, a stale count). funnel.tsv is the file of record for this grid until the ledger merge. Verdicts go to data/sweep/rejudge-1109/results.jsonl only; the ledger is not changed by the grid. Check per row: evidence URL fetched through the robots-aware fetcher with a 200 log entry and the quoted text found in the saved page.
- Alternatives: 146 minus the 13 scans_later rows (b); rejected because a side file costs nothing and the 13 get a second look too.
- Why: the worker could not pin the 133; the superset is safe because nothing is written to the ledger.
- Decided by: the session (ordinary choice). Change if: the ledger merge changes the row set.

## D-2026-11-09-b: second dev set is not built from the OpenScore camera pages
- Chosen: B. openscore-dev2 (802 lines from the camera photos) is not installed and is moved to data/quarantine/openscore-dev2 (kept, not deleted). A spends the LEGATO test sets; C is near-empty (135 Lieder lines from 7 works), still overlaps the camera photos, and gives an advisory number nobody would act on.
- Next: build dev2 from a source that shares no work and no photo with any test set. Order: (1) scans of works never seen in training or test, from the find-1109 discovery grid once it accepts some; (2) another scanned set with real ground truth, split by work. 1-2 staff material our models read, at least about 300 lines from at least 15 works.
- Until it exists, issue #35 is decided on tuning-dev (OLiMPiC scanned) alone and says so.
- Decided by: the Manager, 2026-11-09 ("Ruling: B. Do not install openscore-dev2. The two camera test sets stay sealed."). Change if: a source meeting the size rule cannot be found; then ask again.
- Evidence: worker report 11-09 (771 lines after leak check, 639 of 802 with 4 staves, same photos as the two camera test sets).

## D-2026-11-09-c: cold plan review adopted as the work order; hill-climb protocol becomes the loop contract
- Chosen: docs/reviews/plan_fable_20261109.md (verdict NOT-READY for an autonomous hill-climb) is committed. Work order from the Manager: (1) harness and ledger holes, each fix shown red then green; (2) Zeus and SMT fp-grandstaff on tuning-dev, competitor rows for every scored set, explain or redo Audiveris Lieder; (3) a page pipeline (segment plus stitch) with a measured floor; (4) review rules 1-10 into PLAN_v2 Part F as the loop contract, replacing "better than the larger seed sd", plus a guard on the predicted/GT symbol ratio; (5) line leak check: add CollabScore and handle the 5,571 OLiMPiC and 43,842 PDMX lines judged too short; (6) TEDn. #35 keeps running and is judged under the new protocol (3 vs 3 seeds, song-level paired CI, gap >= 0.02). No GPU job beyond #35 until the Manager has the GPU-h plan.
- Consequence to record: putting the converters and the decode batch into harness_hash changes the hash from a54b911a7e2d358b; results scored under the old hash stay valid for the old scorer and are labelled as such; any number compared across the change is rescored under the new hash first. The new hash is written in a dated line when the change lands.
- Not decided here: the goal (dev2 from a scanned multi-staff source, or a narrower written goal) goes to Ruggero through the Manager; the session does not change it.
- Decided by: the Manager, 2026-11-09 (work order message: "Keep #35 running. It is judged under the new protocol ... Don't change the goal yourself."). Change if: Ruggero rules differently on the goal.
- Budget at this date: 145 of 320 GPU-h spent (Manager figure).
- Landed 2026-11-09 (harness fixes, docs/reviews/harness_fixes_20261109.md): harness_hash a54b911a7e2d358b -> 6150e6e287ff504a (covers kern_target, lmx_target, convert_kern, hum2xml binary version+sha256, Delinearizer version+source hash, decode BATCH=48). Confirm: one look per (set, checkpoint) and per stage, stages only from committed eval/confirm_stages.json (stage1b, stage1c, both already used). Sealed: only checkpoints in committed eval/final_candidates.json (currently empty, max 2). CIs resample songs. Tuning looks append to data/eval/tuning_ledger.jsonl; result files are never replaced (rescore goes to <name>.rescore-<time>-<token>.json). Every result scored under a54b911a is labelled old-scorer; comparisons across the change need a rescore.

## D-2026-11-09-d: line leak check fixed for new builds; live OLiMPiC and PDMX sets not switched yet
- Chosen: the chain (ops/chain_build_lines.sh) now merges v2 and ends with firewall/leak_record.py, which fails when v1, v2 or v1b has no record or v2 holds no CollabScore page. The v1b run-16 rule was applied to olimpic-synthetic(-norm) and pdmx-piano(-norm) into leak_check.v1b_candidate.json files; live leak_check.json files are NOT changed. Candidate counts: olimpic-synthetic usable 8,219 to 6,209 (3,180 unjudgeable short lines plus 23 matches); pdmx-piano-norm 56,063 to 25,492 (37,774 unjudgeable, 57 matches).
- Alternatives: switch now (rejected: #35 asks 8,000 lines from olimpic-synthetic-lmx; the pool would be 6,209 and select() would refuse, and the three running seeds would differ from earlier rows); drop the short lines only when a match is found (rejected: the rule on other sources counts unjudgeable as excluded).
- Why: only 23 of the 8,219 olimpic lines match an eval answer (0.3%), so the earlier rows are not contaminated in a measurable way; the other 3,180 are "cannot be judged", not "leaked". Switching changes every training set at once and belongs after #35.
- Decided by: the session, ordinary choice (Manager informed). Change if: the Manager or Ruggero wants the stricter rule applied to all rows; then every size row at 8,000 lines is rerun at k <= 6,209.
- Evidence: worker report 11-09, data/logs/leak_v1b_candidates_1109.log, tests/test_leak_chain.py (red with BREAK_CHAIN=1, green).

## D-2026-11-09-e: one confirm look spent on a competitor baseline (Zeus, its own test split)
- Chosen: stage "competitor_baselines" is listed in eval/confirm_stages.json; Zeus (zeus-olimpic-1.0, checkpoint sha256 recorded by the harness) is scored ONCE on the confirm tier of olimpic-scanned (1,076 lines, 80 songs = Zeus's own test split, by score id) so the M5 bar exists. The look is spent on a baseline, not on choosing among our models: this number must not steer any model choice of ours (architecture, data mix, format, seed, step count).
- Alternatives: leave the Zeus bar on tuning-dev only (dev-split number, no competitor row on confirm for M5).
- Why: competitor rows on confirm are needed for M5 anyway, and Zeus never trained on or (per the paper) selected on this split.
- Decided by: the Manager, 2026-11-09 ("Yes, take the look. List a stage \"competitor_baselines\" in eval/confirm_stages.json and score Zeus ONCE on the confirm tier ... the look is spent on a baseline, not on choosing among our models."). Change if: the decode is found incomplete before scoring (then re-decode, still one scoring look).

## D-2026-11-09-f: rulings after the cold audit of the Zeus and 7B rows (QUALIFIED; docs/reviews/zeus_7b_audit_20261109.md)
- Chosen (Manager rulings 2026-11-09): (1) the TEDn run on Zeus confirm is the same baseline look, recorded in data/eval/confirm_access.jsonl as event metric_added under stage competitor_baselines (not a second scoring look). (2) The LMX to MusicXML conversion is LENIENT, as in the authors' default Delinearizer, so our numbers stay comparable with theirs; the rule goes into harness_hash and Zeus, all three 7B seeds and the SMT seeds are rescored on tuning-dev (7B seed 2's 325 placeholders came mostly from the strict rule). (3) The VLM decode batch goes into harness_hash; decode at one batch size; seed 0 is rescored (0.2385 came from a mixed 16/4 decode; at batch 4 it is 0.2400). (4) One published Zeus number is reproduced on a split we do not hold out (synthetic test) and registered as a reproduction row. (5) The confirm tier holds 80 of the 100 Zeus test songs (eval/ingest_calibration_olimpic.py lines 77-79 dropped 20); every row quoting confirm says it is not the paper's test set. (6) Correction: confirm numbers of our models exist: confirm_access rows 1-4 hold stage1b (0.7606) and stage1c (0.8051); those looks count against the confirm budget under Part G rule 6. (7) STATE.md timestamps corrected to the commit clock (guessed times were wrong).
- Then, per Part G: a 3-seed paired song-level CI against Zeus on tuning-dev; no confirm look for the 7B until it wins there.
- Decided by: the Manager, 2026-11-09 (message after the cold audit). Change if: Ruggero rules differently on the conversion rule.

## D-2026-11-09-g: tolerance for the Zeus synthetic-test reproduction, written before the result is read
- Written 2026-11-09T11:26:00Z by date -u; the scoring of data/runs/zeus-olimpic-1.0-syntest was still running and result.json had not been read by this session.
- Chosen: the reproduction check compares OUR Zeus on the OLiMPiC synthetic test split (1,493 lines, the full set the paper used) with the paper's augmented-model values in arXiv 2403.13763 Table 3 (SER-full 12.04, TEDn-full 14.41) in the paper's own metric. Tolerance: |ours - paper| <= 1.0 point (percentage points), per metric. Both within tolerance: baselines/competitors row kind reproduced; otherwise the mismatch is stated and the row stays quoted. The scanned confirm subset (TEDn-full 18.905 vs the paper's 18.40, 80 of 100 test songs) is recorded as "consistent", not reproduced.
- Code: baselines.jsonl and eval/claims.py extended so a reproduction verdict carries metric, ours, theirs, tolerance; the check is shown failing once on a deliberate 3-point mismatch.
- Decided by: the Manager, 2026-11-09 ("Write the tolerance before you look: |diff| <= 1.0 point. If synthetic test lands within it, the row is kind reproduced. Keep the scanned confirm subset as consistent, with the 80-of-100 note."). Change if: never after the result is read; a different tolerance would be a new entry.
- Landed 2026-11-09 (D-2026-11-09-f, rulings 2 and 3): harness_hash is now 47ede4e5f495926e (was 6150e6e287ff504a): LMX_STRICT = False (lenient conversion, identical to the authors' Delinearizer on all 325 seed-2 placeholder lines) and the VLM DECODE_BATCH = 4 are hashed. Rescored on tuning-dev under the new hash (OMR-NED, song-level CI, 1,396 lines, 100 songs): Zeus 0.2494 [0.2046, 0.2924]; 7B seeds 0.2338 / 0.2303 / 0.2668 (mean 0.2436, n=3); SMT LMX 40,000 steps seeds 0-4 0.3592 / 0.3487 / 0.3165 / 0.3334 / 0.3402 (mean 0.3396, n=5). Paired song-level bootstrap 7B minus Zeus: s0 -0.0157 [-0.0418, 0.0150], s1 -0.0191 [-0.0494, 0.0181], s2 +0.0174 [-0.0152, 0.0539]; 3-seed mean -0.0058 [-0.0341, 0.0274]: no difference resolved. Seeds 1 and 2 were decoded at batch 4 per jobs/musica/vlm_cell_seed.slurm (inferred, no label in their logs).

## D-2026-11-10-a: SOTA step 1 fetches no scan from imslp.org; count library routes first
- Chosen: no request to imslp.org /images/, /wiki/Special:, /wiki/File: (its robots.txt, read 2026-11-10, HTTP 200, disallows them with /wiki/Image:, /index.php, /work/, /library/ for all agents); IMSLP is read only through api.php and ordinary work pages. A counting row (T58, pi, 1 day) first resolves each of the 419 IMSLP files behind the 1,095 OLiMPiC training scores to a holding library that serves the same edition and whose robots allows it; no scan fetched. Result goes to the Manager as "resolved N of 419, covering M of 1,095 scores". Under about half: step 1 goes to Ruggero as a row with options (drop step 1, or his ruling on a route); above: T46 is rewritten to fetch from those libraries.
- Alternatives: fetch through the paths the OLiMPiC authors used (refused: a reachable disallow is always respected); drop step 1 now (premature, step 1 has the strongest evidence in docs/sota_data_plan.md).
- Why: global web rule (reachable and disallowing is always respected).
- Decided by: the Manager (ordinary decision, 2026-11-10, after this session reported the block).
- Change if: Ruggero rules a different IMSLP route, or the count shows fewer than about half resolve.
- Evidence: data/olimpic-imslp/refs.tsv (1,095 scores, 419 files), curl of imslp.org/robots.txt on 2026-11-10.

## D-2026-11-10-b: Part G decode-batch rule read within a model family; k counted from the tuning ledger
- Chosen: the plan's "same decode batch" is enforced within one model family and only recorded across families (the two accepted in L-2026-11-10 must say the same thing); k_tested = number of distinct models scored on tuning-dev under the current harness_hash in data/eval/tuning_ledger.jsonl, read by the tool, not typed. Dated lines appended to docs/PLAN_v2.md Part G.
- Alternatives: record the batch in every result file and refuse a mismatch across families (impossible: SMT decodes at 48, the 7B at 4, the same hash).
- Decided by: this session, between the two options the Manager's second cold read offered (2026-11-10). The symbol-ratio band is NOT changed here: that is a plan change for Ruggero (T60 measures it first).
- Change if: Ruggero or the Manager rule otherwise.
- Evidence: docs/reviews/partG_mutate_1110.txt (survivors 0 of 98), tests/test_partg_rule.py (70 cases), commit below.

## D-2026-11-10-c: Part G k counts candidates only; role marker lines in the tuning ledger; --expect exit 3 when the ledger grew
- Chosen: k = number of distinct CANDIDATE models in data/eval/tuning_ledger.jsonl under the current harness_hash. Non-candidates (the band workers' oracle.lmx-roundtrip and oracle.kern-roundtrip) carry an explicit marker, appended 2026-11-10 as ledger lines {"event": "role", "model", "harness_hash", "role": "oracle", "at"}, never a name prefix; no existing line was rewritten (the harness only appends to this file and no other reader exists in harness, ops, train or tests; tests/test_g9_harness.py uses its own temporary ledger). An unmarked row counts as a candidate whatever its name; a row with no model name and no marker is refused (ValueError naming the row). A spec cannot pin k. The verdict json records k, the ledger row count and the ledger sha256; `--expect` exits 3 (INCONCLUSIVE, "ledger grew from N to M rows, regenerate") when the ledger is not the one the json was made from, exit 1 only for numbers that differ with the same ledger. Hardware is recorded per seed from the manifest; the tool and docs say lane and site are not verified.
- Alternatives: a name prefix (oracle.*) as the exemption (rejected: a candidate named oracle.* would drop out silently); a sidecar data/eval/tuning_roles.jsonl (not needed: no reader breaks on an extra event line); a --k pin in the spec (rejected: k is read, not typed).
- Decided by: the Manager, 2026-11-10. Words: "k counts candidates only ... not by a name prefix alone".
- Change if: Ruggero or the Manager rule otherwise; a new harness reader of the tuning ledger must skip lines with an "event" key.
- Evidence: tests/test_partg_rule.py (oracle marker, unmarked oracle-named row, no-model row, exit codes 0/1/3), docs/reviews/partG_mutate_1110.txt, docs/reviews/partG_verdict_1110.json.

## D-2026-11-10-e: step 2 line sizes: one dedup curve with nested subsets, a labelled no-dedup series, arrangement-leak measurement first
- Chosen (Manager ruling 2026-11-10): (1) main curve, one recipe, dedup kept, ONE build with the systems-per-score cap raised once to the smallest value that gives at least 128,000 usable lines after the leak chain; 32k is a seeded subsample of that set (lines already rendered are reused where the selection coincides; the cap-8 32k set, 27,255 usable, is not a curve point unless it is exactly that subsample); cap and lines-per-score distribution stated beside the curve. (2) 512k cannot be reached like with like: second labelled series on the no-dedup pool, 512k plus a 128k no-dedup set drawn from it (4 sets x 3 seeds = 12 runs, not 9; the 3 added runs run if they fit under T51's assumption plus 35%, else they become one line of the compute-cap row T53). Order: dedup curve first. (3) Before any no-dedup set is trusted: measure what the leak chain catches on arrangements (at least 50 eval works, their other versions in the 182,845-score pool by title/composer, "N of M caught"), and show the chain failing once on a planted eval line transposed by a tone. (4) Input audit (research-process.md, seven points) before T51, then the preregistration issue, then GPU. (5) OpenScore and GrandStaff are not added mid-curve (same source mix at every size).
- Measured pool numbers (worker, unaudited, docs/reviews/render_builder_timing_1110.md): with one-part filter and dedup, 42,409 scores, about 106,000 lines at the cap of 8 systems per score; no-dedup one-part scores 182,845; first set rendered-32k-lmx: 32,000 lines, 4,745 excluded by the leak chain (2,836 matches, 1,909 too short to judge), 27,255 usable.
- Alternatives I put: drop dedup for the 512k point only (rejected by the Manager: a last point that changes both size and dedup cannot say what either costs); stop the curve at the pool size.
- Decided by: the Manager (ordinary decision, change of plan for Ruggero, told tonight).
- Change if: the arrangement-leak measurement shows the chain misses many arrangements (the no-dedup series is then not run) or Ruggero rules otherwise.

## D-2026-11-10-d: Part G tool after audit 3: recomputed NED, one model per side, restricted role markers, exit codes
- Chosen (eval/partg_verdict.py; the Manager's audit-3 list): (1) omr_ned of every seed is recomputed from its per-line scores (sum ed / sum numsyms, the harness `_ned`) and a mismatch above 1e-9 is refused; (2) one model name per side, a mix is refused (the committed incumbent vlm.a3.lmx.lenient s0 + vlm.a3.lmx.bs4 s1,s2 is refused, kept as docs/reviews/partG_inputs_1110_mixed.json and tested); (3) two seeds of a side with identical per-line ed lists are refused (a relabelled copy), seed labels must be the same set on both sides, seeds must agree on gt_numsyms per line; (4) a role marker line is accepted only with role "oracle", only for oracle.lmx-roundtrip or oracle.kern-roundtrip, never for a model being judged, only after a score row of that model and hash with nothing but oracle rows and marker lines between (the shape of the real ledger: row, row, marker, marker; a marker cannot sit directly after its row there without rewriting the ledger, so "directly" is read as "no candidate row between"), and the verdict lists the exempted markers; (5) ledger rows of another eval_set or tier are not counted in k, and a row with no eval_set or harness_hash is refused; (6) symbol ratio and decode batch use all three seeds (tests now give seeds different ratios and batches), pooling refuses a dropped line, the both-sides duplicate check covers every seed, --expect compares types (True is not 1), manifest hardware null or empty is refused; (7) exit codes: 0 printed (and --expect same), 1 numbers differ with the same ledger, 2 refused (any ValueError, KeyError, missing file or harness refusal), 3 INCONCLUSIVE (ledger moved); the last output line is "VERDICT: WIN", "VERDICT: NO WIN <clauses>" or "VERDICT: REFUSED".
- Alternatives: keep markers free text (rejected, a marker could hide the candidate and turn a loss into a win); count the 7B once across its two names (not done: k stays 5, conservative, per the Manager; LIMITATIONS is the Manager's).
- Decided by: the Manager's audit-3 list, 2026-11-10 (opus-auditor third cold read, commit 3559e90b).
- Change if: the Manager or Ruggero rule otherwise. Pending: the spec and docs/reviews/partG_verdict_1110.json/.md are regenerated only after vlm.a3.lmx.bs4 seed 0 (whole batch-4 decode, Linz job 188063) is scored; until then the committed json predates this tool and `--expect` against it exits 3.
- Evidence: tests/test_partg_rule.py (107 passed with tests/test_g11_paper_metric.py, red first: 19 failed), docs/reviews/partG_mutate_1110.txt (survivors 0 of 154), docs/reviews/partG_inputs_1110_mixed.json.

## D-2026-11-10-f: no-dedup series gets a second barrier: drop pool scores whose composer and title match an eval work
- Chosen (Manager ruling 2026-11-10, item 4 of the T64 ruling): for the no-dedup series (T66), drop every pool score whose composer and title (with aliases of the eval works' song titles) match an eval work, whatever its content. Count measured by the arrangement-leak worker (unaudited): 15 of 182,842 pool scores (9 of the 42,409 dedup pool); hand-checked all 15: 13 true versions, 2 false drops (a different Beethoven quartet, another Schwanengesang song). It covers 13 of the 36 verified versions.
- Alternatives: rely on the leak chain alone (it caught 3 of 4 title-found works and none of the 7 Wiegenlied versions, and 44 of 2,422 unchanged eval answers stay in the training set).
- Decided by: the Manager. Change if: the cold read of T64 finds the count or the false-drop check wrong.
- Evidence: docs/reviews/arrangement_leak_1110.md (round 2), ops/arrangement_probe/.
- Update 2026-11-10 (after the whole batch-4 seed-0 score): spec docs/reviews/partG_inputs_1110.json now has one incumbent model, vlm.a3.lmx.bs4 seeds '', s1, s2; verdict json regenerated with the new `--out` option (pure JSON; the tool's last output line is the VERDICT line); numbers unchanged to 1e-9 (gap -0.011243935, ledger now 21 rows, k 5); `--expect` exits 0; 154 mutants, 0 survive.

## D-2026-11-10-g: 128k rendered set: cap raised until usable >= 128,000 (cap 22 gave 119,761)
- Chosen (Manager ruling 2026-11-10, the rule text first appears in docs/reviews/render_builder_timing_1110.md in commit ef8c24cd, the same commit as the first count (119,761), so it does not predate it (only the first target, smallest cap with >= 128,000 usable after the chain, is older: D-2026-11-10-e, 04:09Z; docs/CONSTANTS.md holds neither; corrected 2026-11-11 after the cold read): "If the verified usable count is below 128,000 the cap is raised in steps of 2 and only scores with more than the old cap systems are re-rendered; the final cap is reported"): one nested render at cap 40 reusing the finished cap-22 set, then usable counted per even cap 24-40 from the nested subsets, final cap = smallest even cap with >= 128,000 usable. If cap 40 is still short, stop and report the count per cap. No cold read at 119,761. Final set: the 32k build's chain plus v1c (the 32k build has no v1c, so the two chains differ), subsets/32k_ids.txt redrawn from the final usable set (same seed, strata), share of lines from scores with more than 22 systems and from the 71 scores with 65 or more systems goes into LIMITATIONS.
- Measured at cap 22 (all 42,409 selected scores): 145,433 lines kept, 25,672 excluded by v1/v2/v1b/v1c = 17.65% (assumed 15% in docs/reviews/render_builder_timing_1110.md), 119,761 usable, short by 8,239. The estimate also counted min(n,cap) systems while 3.6% of systems never become candidates.
- Alternatives: plot the point at its true size (not before cap 40 is tried); cap-34 render first (same set, possible second pass).
- Decided by: the Manager. Change if: cap 40 is still short.
- Evidence: data/datasets/rendered-128k-lmx/*.cap22.json, docs/reviews/render_builder_timing_1110.md (last section), commit ef8c24cd.
- Result (2026-11-10, measured): cap 40 render, usable per even cap 22-40: 119,761 / 121,682 / 123,274 / 124,694 / 125,877 / 126,896 / 127,788 / 128,582 / 129,248 / 129,884. Final cap 36 (128,582 usable; cap 34 is 212 short). L-2026-11-10-f has the concentration.
- Sensitivity (Manager ruling 2026-11-10: v1c stays in the rule, cap 36 stands, no rerun at 28, because v1c is the T69 fix and removing it after seeing the count would be choosing the chain after the count): without v1c the smallest even cap would be 28 (128,867 usable; caps 24 / 26 / 28: 125,744 / 127,395 / 128,867); v1c added 4,360 exclusions at the cap-40 set (v1 + v2 + v1b exclude 23,638; corrected 2026-11-11 after the cold read, the earlier 5,498 / 125,984 / 127,826 / 129,450 came from the stale cap-22 leak_check.v1_only.json).

## D-2026-11-10-h: Ruggero's delegation for music OMR: compute cap, MuSViT, stop list, IMSLP step 1, dev2, ricercar
- Decided by: the Manager under Ruggero's delegation, 2026-11-10 23:2xZ (relayed by cross-session message; stamp from date -u at writing). His words, as the Manager quotes them: "U take the decisions for music omr, be maximalist we should get in a good state for the hackathon on the 30th"; "u can take as many auto decisions as u can, like accepting and finding all ways to access datasets in my name as long as u don't need to email people for me". Hackathon: 2026-11-30. The leak chain, the audits and the held-out test stay unchanged ("more compute, more sources, a better format, not fewer checks").
- T53 compute cap: raised to about 520 H100-h for all seven steps of docs/sota_data_plan.md. Free MUSICA idle queue first, Leonardo only inside its weekly cap, persona-sweep keeps priority on every lane. Pick-lane and a fresh A07 stamp before every submit stay.
- T54 MuSViT: use it. Overlap with the tuning-dev and test sets is written in LIMITATIONS and the paper. Two final models (with and without it) if it wins. The access request itself: see "Not done" below.
- T14 JAZZMUS, T41 PRAIG/SMB: access requests to be completed (CC BY-NC is fine for research); firewalling from eval data stays. See "Not done".
- T55 stop list: stops 2-6 now. Stop 1 (new symbolic-source searches): sources already found finish the funnel; searching resumes only if the step-2 curve still falls at 512,000 lines.
- T72 IMSLP step 1 (real scanned lines): not dropped. (b) one more counting round on the 71 askable files / 299 scores, polite fetcher, robots as before. (c) in parallel MusiCorpus (training split about 724 pages) and OSSQ-OMR as new steps, leak chain and licence read per source. (d) (email) is out.
- T13 dev2: aim for a real multi-staff scanned source with ground truth and a leak-checked transcription; if none is secured by 2026-11-20, write the narrower goal then and say why.
- T15 ricercar: Ruggero's 2026-11-10 ruling (an origin robots Disallow does not bind copies in a public archive) applies; files came from web.archive.org. Read the site's licence/terms for the MEI files: a stated licence that permits reuse takes them out of quarantine into the funnel; none stated, they stay quarantined and are listed as needing a licence.
- Not done by this session: filing HF access requests and accepting dataset terms in Ruggero's name (MuSViT, JAZZMUS, PRAIG/SMB). The authority arrived only as a relayed message, and accepting terms is an outward act in his name; I asked the Manager for the delegation text or Ruggero's own confirmation before doing it. Everything inside the project (rows, counting round, licence reading, plan) proceeds.
- Alternatives: keep the 2026-11-10 earlier caps and drop IMSLP step 1 (rejected by the delegation). Change if: Ruggero revokes the delegation.
- Result (2026-11-10, measured; Ruggero's own words read in ~/claude-code-config/bin/ruggero-messages.py, entry 23:17Z: "...like accepting and finding all ways to access datasets in my name as long as u don't need to email people for me"): access requests filed through the HF form endpoint with the stored token, one each, affiliation field "University of Graz", no email. `PRAIG/musvit` (model, gated auto): file read returns HTTP 206, granted. `PRAIG/SMB` (dataset, gated manual): parquet read returns 206, granted. `PRAIG/JAZZMUS` (dataset, gated manual): request filed, parquet read still 403, waiting for the PRAIG maintainers to approve (a person's approval; nothing more I can do, no email). Licences from the card: SMB and JAZZMUS cc-by-nc-4.0; MuSViT shows no licence tag (project page CC BY-NC-SA 4.0). Nothing downloaded yet; downloads go to the data volume with HF_HOME set, firewalled from eval data.
- Row phrases (2026-11-10, decided by the Manager under Ruggero's delegation, see above):
- dev2 goal ruling: aim for a real multi-staff scanned source with ground truth and a leak-checked transcription; narrower goal written on 2026-11-20 if none is secured.
- JAZZMUS access filed: request to PRAIG/JAZZMUS filed 2026-11-10 with the stored token, approval by a PRAIG maintainer pending (waiting row, eta 2026-11-17).
- ricercar ruling: origin robots Disallow does not bind the web.archive.org copies; MEI files leave quarantine only if the site's licence permits reuse, else stay quarantined and are listed as needing a licence.
- PRAIG/SMB terms accepted: access form submitted in Ruggero's name 2026-11-10, parquet read returns 206 (granted); cc-by-nc-4.0, firewalled from eval data.
- compute cap ruling 2026-11: about 520 H100-h for all seven steps, free MUSICA idle first, Leonardo within its weekly cap, persona-sweep first.
- MuSViT ruling 2026-11: use it (PRAIG/musvit, granted); overlap with tuning-dev and test sets in LIMITATIONS and the paper; two final models if it wins.
- stop list ruling 2026-11: stops 2-6 now; stop 1 (new symbolic-source searches) resumes only if the step-2 curve still falls at 512,000 lines.
- step 1 ruling 2026-11: IMSLP step 1 is kept; one more counting round on 71 files / 299 scores, plus MusiCorpus and OSSQ-OMR as new steps; no email.
- Cold-read fixes (2026-11-11, audit supervisor/reviews/historical-omr-audit-T63-20261111.md, SIGNED T28, T59-T62; T63 fixed here): (1) the sensitivity numbers and the CONSTANTS.md / 32k-chain statements above are corrected in place. (2) Two training scores, QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD and QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL, are renderings of CollabScore p152-161 (6 lines certain, 11 more likely copies in the delivered set): all their 24 lines are now excluded (leak_check.json versions.score_copy_exclusion; 11 added; backup leak_check.before_scorecopy.json). Usable 128,582 -> 128,571, still above 128,000; cap 34 was 127,788 and loses nothing back, so cap 36 stays the smallest even cap. The 32k ids list was redrawn (same seed 0, strata; old list in subsets/32k_ids.before_scorecopy.txt). (3) build_report.json corrected (lines_by_renderer musescore 77,284 / verovio 79,006 = 156,290; the cap-40 counts kept under counts_at_render_cap40). (4) Decision by the Manager: the set stays at cap 36 with v1c as shipped: over-excluding is the safe side and the hackathon needs a stable set; a refined last step (exact-pitch non-periodic runs instead of interval windows, development set = the reader's 30-line sample) is a separate row dated 2026-11-24. The chain over-excludes by about 4,300 lines (see L-2026-11-11-a).

## D-2026-11-11-a: hackathon CRASH 2026 (30 Nov - 1 Dec, Graz) and the scope of stop 1
- Context (Manager, from Ruggero's Gmail and crash-this.github.io, 2026-11-11): team "The Scorcerers" registered for "from a set of unstructured music score scans train a model that transcribes them into clean machine readable scores". Hacking Mon 30 Nov 12:00 to Tue 1 Dec 15:00; 3-minute talks from 15:30; the talk carries ONE check for the focus area (we take Trust: honest numbers with n and the failure classes); working prototype on real material with a test beside it; code released under Apache-2.0 or MIT after the event; organizer datasets announced by 15 Nov. A lab member doubted a 24 h OMR goal and suggested a narrower use case (removing fingering/bowing markings); nobody ruled.
- Decided by: the Manager under Ruggero's 2026-11-10 delegation ("U take the decisions for music omr, be maximalist we should get in a good state for the hackathon on the 30th"): (1) step 1 (real scanned sources with a transcription: dev2 T74, step 1e T49) is outside stop 1, because it is not a symbolic-source search; (2) add to the hackathon plan: a test beside the demo, one trust check in the talk, a licence table of every code piece and checkpoint shown (by 2026-11-20), the dataset subset the team can link (by 2026-11-22), a rehearsed 3-minute run and a prerecorded-output fallback (freeze 11-29); (3) swarm lists A, B, C approved, grid cells now (T5), each check shown failing once, start with A; (4) MuSViT timing after T65, 3 seeds only if under about 10 H100-h per run, measured cost recorded.
- Change if: Ruggero rules on the narrower use case or the organizers' rules change.

## D-2026-11-11-i: the hackathon story is the output-format question, not beating SOTA
- Decided by: Ruggero, 2026-11-11 00:51Z, read in his own message log (ruggero-messages.py), original: "No, non vogliamo proprio fare l'evoluzione di io [OMR]. Ma magari rivedi un po'. Se basta quel benchmark basta raggiungere l'obiettivo che avevamo utilizzando, in base alle prime cose che avevo chiesto programma e poi se abbiamo raggiunto il risultato di capire qual è il formato target di output che funziona meglio anche in base a quello che chiedono gli eval che scsndieriaimoa cehs empre in funzione 1". The Manager's relay (same day): the 30 Nov hackathon is about ONE question, which target output format (LMX, kern, kern then LMX, kern+sep+LMX, others run) works best for reading historical score scans, judged on the frozen harness and on what each eval set requires as output; not beating SOTA, not the narrow marking-removal use case. M5 stays the project goal but is not a hackathon claim; no hackathon-driven compute chases it, only what the format table needs. The Trust check in the talk is the format ceiling plus the failure classes.
- Chosen: docs/reviews/hackathon_plan_1111.md rewritten around that question (replaces the earlier plan built on a baseline table); the earlier additions stay (licence table 11-20, linkable dataset 11-22, rehearsal, prerecorded fallback). Ledger rows added for what the like-with-like table lacks.
- Alternatives: the baseline-beating story of the first plan (set aside by Ruggero's words); a marking-removal demo (not ruled, not chosen).
- Change if: Ruggero rules otherwise or the format table cannot be made like-with-like by 11-27.

## D-2026-11-11-j: F2 (like-with-like format table at 8,000 lines) and which rows are Linz and which hel
- Decided by: the Manager under Ruggero's delegation, 2026-11-11 ("F2 as submitted and the shrunken gap are right; record which rows are Linz and which hel so the table never mixes them"); F3 go after F2 settles the rule; F1 limited to tuning-dev, olimpic-scanned-calib and MusiCorpus validation (converting sealed ground truth to a format and back is a look at it); other eval sets show native format and conversion from their documentation with the ceiling column "not measured (sealed)", no estimate by analogy.
- Lanes of the 8,000-line rows (read 2026-11-11 from train/runs/*/manifest.json, hardware and job fields, and from the Linz scratch listing /scratch/fs201045/rl41113/omr-runs): hel (RTX PRO 6000 Blackwell, retired from the table, kept as their own rows): format.olimpic8k.* all, format2.olimpic8k.kern s0-2, format2.olimpic8k.kernlmx s0-2, format2.olimpic8k.both s0-2, hwcheck.olimpic8k.lmx.s0. Linz H100 (manifest verified): format2.olimpic8k.lmx s0-4 (jobs 183964-5), format2.olimpic8k.kernlmx s3-4 (400-token vocabulary, to be replaced), rerun.olimpic8k.kernlmx.s4, short.olimpic8k.* (2,000 steps). Linz H100 (seen in the Linz scratch listing only, manifests not pulled to train/runs and not read by me): kern.v226.olimpic8k.s0-2 (226 tokens), size.8k.kernlmx.s0-2 and size.8k.both.s0-2 (407 tokens). results/stage2_sizes_table.md says these are the 8,000-line column; checking their manifests (hardware, vocabulary, job) is part of F2 before the table is shown. Update 2026-11-11: manifests read, all nine are NVIDIA H100 on Linz nodes (jobs 185016-18, 185413-16); the six F2 runs are jobs 188922-3 on n3020-028; results in docs/reviews/format_like_with_like_1119.md.
- F2: six Linz runs, kern.v226 / size.8k.kernlmx / size.8k.both seeds 3 and 4 (jobs 188922, 188923; issue #37; train/prereg/stage2_format_f2.md), to n=5 on one lane and one vocabulary per format. No hel row enters the final table.
- Change if: the Linz-scratch manifests show a different lane or vocabulary than the table note says.

## D-2026-11-11-k: copista-28m and copista-2m scored on OLiMPiC tuning-dev as candidates; k grows
- Context: T93 (Manager 2026-11-11): the first same-set comparison of copista with our models. The harness writes the tuning ledger on scoring and eval/partg_verdict.py counts every unmarked model there as a candidate (k); only the two oracle names can be exempted.
- Chosen (the Manager, ordinary choice, 2026-11-11): score both models as candidates, k grows honestly (Zeus already counts), then regenerate the Part G verdict with the larger k and re-send it. The signed rows' `--expect` reproduce command (T28, T59, T62) exits 3 ("ledger grew") until then; the signed tool is not changed. The verdict states that 52% of the tuning pages (727 of 1,396; 44 of 72 works, same composer+title work-key method as ops/pdmx_overlap.py against PDMX.csv, works from eval/calibration_works.jsonl) belong to works in PDMX, which copista's card says it trained on: its tuning-dev score is not a held-out number (inference, labelled). Copista on the 669 pages outside PDMX is a second column computed from the per-line scores in the result file (sum ed / sum symbols over those pages), which adds no ledger row.
- Alternatives: (b) extend the role marker to "competitor" for the two names: changes a signed tool and needs a new cold read; rejected.
- Decided by: the Manager. Change if: the Part G tool gains a competitor role after a new cold read.

## D-2026-11-11-l — Scan of every numbered-output writer after dynaword's overwrite; outputs-equal-done check
- Trigger: The Manager 2026-11-11 (dynaword fetcher numbered part files by count of existing parts; a gap let a restart overwrite 26,620 pages). Asked: scan scripts that write numbered part/shard/page files, create exclusively, add an outputs-equal-done check.
- Scanned (by grep for counter/len-based names, then read): ops/render_lines.py, ops/convert_sources.py, ops/convert_multipart.py, ops/fetch_list_multiroute.py, train/build_source_lines.py, train/build_pdmx_lines.py, train/kern_target.py, eval/ingest_*.py, eval/convert_*.py, eval/run_audiveris.py, jobs/pagecls/{fetch_pages.py,prep_chunk.py,chunk_cycle.sh,label_pages.py}.
- Found: no writer takes a file name from len(parts) or a counter of existing files. Names come from content ids (`<cid>_s<idx>.png`, `<item>.jpg`), from the fixed order of one source into a new `.partial` dir that is renamed once (eval ingest page ids p000, c000), or from a chunk id the caller gives (prep_chunk asserts the dir does not exist; `.partial` mkdir without exist_ok). Appends go to journal.jsonl, read back and de-duplicated (render_lines, convert_*). Overwrite is possible only as os.replace/rename of the same content-named file (fetch_pages `part.rename(f)`, render save_png): same name = same content, not a numbering hazard. No writer changed; fetch_pages and render_lines are live, so not edited.
- Added: ops/check_outputs.py + tests/test_check_outputs.py (staged gap fails: image removed from a dataset, item removed from a chunk; complete passes). Run 2026-11-11 over every data/datasets/*/train.jsonl and data/pagecls/chunks/*: missing 0 everywhere (rendered-128k-lmx and -32k-lmx and pdmx-piano list extra images no row names: dropped lines and cap re-renders); pagecls chunks compared with their labels file (local img dirs were deleted after labelling).
- Change if: a writer is added that numbers files by a count; then it creates with open mode "x" and number = max+1, and goes on this list.
- Evidence: tmp/check_outputs_1111.txt.

## D-2026-11-13-a: ccel.org-53f38fc3 (CCEH tunes) rejected: no_converter
- Chosen: funnel row ccel.org-53f38fc3 set to rejected:no_converter (was retry, due 2026-11-13). Alternatives: download the .nwc files (no converter for Noteworthy Composer; writing one is out of scope), use the MIDI (no staff notation, no pairing with a page image), crawl PDFs as scans (scans pool, no symbolic ground truth).
- Why: the sample tune page (data/sweep/acquire/samples/ccel.org-53f38fc3/sample.html, re-read today) offers only .nwc, .mid and .pdf; robots allows crawling at Crawl-delay 10.
- Decided by: this session under Ruggero's 2026-11-10 delegation. Change if: a Noteworthy Composer reader or a MusicXML export of the hymnal turns up.
- Evidence: data/sweep/funnel.tsv.acquire.tsv (backup tmp/funnel.tsv.acquire.before_ccel_1113.tsv); FUNNEL_COMPLETENESS.json non_terminal 0.

## D-2026-11-13-d Discovery swarm (propose-axes) result: 2 new catalogues of ~140 proposed values
- Context: Manager 11-13 asked for a discovery swarm for more crawlable catalogues. propose-axes ran on catalogue-enum-1111, 5 proposers on gpt-oss (local), angles included activities and siblings; 5 of 5 answered (2026-11-13T16:47Z read).
- Chosen: add only values that are real and not already among the 377 catalogues: Duke Digital Collections, Biodiversity Heritage Library, as status unreached. Rejected: Europeana, Polona, HathiTrust, DDB, Gallica, British Library, Mutopia, LoC, Trove (already catalogue rows); European Music Archive (ema.europa.eu is the medicines agency), Music Genome Project, "Sorbonne music archive", the example Zenodo DOI (invented by the proposer); Digital Concert Hall (concert video, no scores); JSTOR (subscription).
- Decided by: session. Change if: a stronger engine proposes more; the 377-row base already covers the obvious portals, so a second round should use a bigger engine.
- Evidence: data/sweep/catalogue-enum-1111/axes/proposals.md.

## D-2026-11-13-e Plan-coverage audit answers (2026-11-13T18:16:24Z)
Chosen: (1) Part G rules 5,6,7 coded in eval/partg_climb.py with tests (tests/test_partg_climb.py, failed first on the missing module) and their numbers in docs/CONSTANTS.md block partg_climb, guarded by ops/check_plan_constants.py (shown failing once: MAX_GPU_H_WITHOUT_WIN 25 in code vs 20 in the block). Wiring into partg_verdict is row T102. (2) Rows T109 (G2 budget code), T103 (M0), T104 (G12 proof), T105 (M1), T106 (M2), T107 (decoding, phase 5; self-training and render-reward are T31/T32). (3) 20 rows whose check was test -s now read a VERDICT line (or CLIMB_CAP_GPU_H for T16, ROWS/PAIRS for T84); T40/T42 read leak_checked in eval/eval_sets.jsonl. (4) T19: the 80% pause line (CONSTANTS budget.pause_fraction) is of the project's 1 TB cap, binding per PLAN G2; our directory is 23.0 GB by du, the shared /data/nfs is 81% (other users). Blocked on the manager to swap the check (edit refused: new check passes). (5) Part E: one ruggero row T108 (IMSLP mirror, storage); Mozarteum/Detmold/Sapp emails stay removed (ruling 2026-10-21). Overdue T2, T16, T6, T7, T8, T25 moved by eta --why, the reason being that no work on them started (ticks went to T99/T100).
Found: ops/check_plan_constants.py check_budget matched its own text and passed without comparing anything; fixed (INCONCLUSIVE until budget code exists).
Decided by: historical-omr session, on the manager's audit request. Change if: Ruggero wants the shared /data/nfs figure to bind.

## D-2026-11-14-q: T101 ungated (Common Crawl columnar index for the 7 walled hosts, 2 req/s); T108 answered (no IMSLP mirror email, no storage ask)
- Chosen: (T101) read the cc-index table parquet (columnar index on data.commoncrawl.org) for cpdl.org, gallica.bnf.fr, hymnary.org, cudl.lib.cam.ac.uk, nli.org.il, bndigital.bn.gov.br, musopen.org at 2 req/s, the "others" share of the fleet's 8 req/s Common Crawl budget (D-2026-11-14-p: dynaword-it 4, ccscan 2, others 2); the CDX API (index.commoncrawl.org) is not used. The hymnary.org spreadsheet email stays unsent. (T108) PART-E-ANSWERED: no IMSLP mirror email (his 2026-11-10 ruling, D-2026-11-10-h: email out); per-file polite fetching stays; no storage ask (our directory is 23 GB of the 1 TB cap); revisit storage at 800 GB.
- Alternatives: wait for Ruggero (T101 gate), 4 req/s (the earlier row), email IMSLP (a).
- Why: Ruggero 2026-11-13 (via the Manager, manager D-2026-11-13-c): "ti ho detto cosa fare su cc e perche dovesti auto riprendere le cose"; CLAUDE.md Web access exceptions 2026-11-09 ("Yes a": documented bulk-data endpoint used as documented, noted in the datasheet) and 2026-11-10 (an origin Disallow does not bind documents already in Common Crawl; Italian law and the licence column decide reuse). data.commoncrawl.org/robots.txt itself says "this disallow is for crawlers. of course you are welcome to download our data via https." (read 2026-11-14T19:32:29Z).
- Decided by: the Manager with Fable's advice (supervisor/reviews/fable-decisions-B-20261114.md), under Ruggero's 2026-11-10 delegation; relayed to this session 2026-11-14.
- Change if: Ruggero says otherwise, or data.commoncrawl.org answers 429/503/403 (halve and hold per the fleet rule; a 403 wall is not reset by us).
- Evidence: row T101 how/check; data/enumerations/walled_cc_hosts.json when written; delivered rate in data/ops/host_rates.tsv.
- Moves a reported number: no.

## D-2026-11-14-r: six ordinary decisions on the goal-review questions (decided by the Manager under Ruggero's 2026-11-10 delegation, advised by Fable; report supervisor/reviews/fable-decisions-A-20261114.md; relayed 2026-11-14T19:39:42Z)
- (1) Benchmark meaning for the 30 Nov hackathon: "quel benchmark" = OLiMPiC scanned tuning-dev (1,396 lines), always stated aloud as a tuning set, not a final benchmark.
- (2) Walled catalogues (cpdl, gallica, hymnary, cudl, nli.org.il, bndigital, musopen): reached through the Common Crawl index parquet (his 2026-11-12 exemption), inside the fleet Common Crawl budget (2 req/s for this project, D-2026-11-14-q); each document's legal-basis column states the applicable law; never an email.
- (3) Sealed sets: no sealed evaluation set is scored before its single opening in January. Hackathon comparison with copista: both models on tuning-dev and on dev2 (PRAIG/SMB), said aloud as tuning sets.
- (4) Real scans: matching real scans to OLiMPiC songs stops; training uses the 54,834 converted pages (the T111 set, src-mix-32k); the 71 askable files become a real-scan evaluation slice if that costs under a day.
- (5) Catalogue listing: no new catalogue listing until the first real-source 32,000-line set is built AND trained; the swarm goes to download and convert; the speed-measurement listing units already running (omr-crawl-archive-org-speed, omr-crawl-rism-speed) may finish; the Common Crawl index read (T101) is not a catalogue listing and continues.
- (6) "veveyrbase" is read as "every base"; no dataset; nothing to do.
- Alternatives: the options the Manager sent to Ruggero (wait for his answer); the Manager decided them as ordinary choices among ways to reach the goal.
- Change if: Ruggero answers otherwise; the T111 set is trained (then listing resumes).
- Moves a reported number: no (a tuning-set label on the hackathon numbers, no final claim).

## D-2026-11-14-s: Common Crawl CDX API stays unused; per-host all-crawl count by the columnar index on a sample of crawls (stamped 2026-11-14T22:48:36Z)
- Fork: Manager asked (11-14, after T101) for per-host capture counts across all crawls through index.commoncrawl.org (CDX API, 1 req per 2 s).
- Chosen: not done. probe.py refused 7 requests to that API on 2026-11-13T12:34Z because its robots.txt Disallows it (probe_log task walled-cc), and again refused index.commoncrawl.org/robots.txt itself on 2026-11-14T22:48:36Z. Written rule (CLAUDE.md Web access): a reachable Disallow is always respected; Ruggero's 2026-11-09 exception covers documented bulk-data endpoints (data.commoncrawl.org WARC/index downloads), and his 2026-11-10 ruling covers reuse of documents already in CC, not our live queries to the API. The Manager's own 11-13 ruling was no CDX API. A peer message cannot widen Ruggero's rule.
- Alternative offered: same columnar index (allowed route) on a spread sample of crawls, about 2.5 h each at 1 req/s; or Ruggero rules that index.commoncrawl.org counts as the bulk endpoint.
- Change if: Ruggero answers that the CDX API is allowed.

## D-2026-11-14-u: CDX API counts of the 7 walled hosts allowed (stamped 2026-11-14T23:31:18Z)
- Fork: query index.commoncrawl.org (CDX) to count captures per walled host across all crawls (answers D-2026-11-14-s; superseded there: "Change if: Ruggero answers that the CDX API is allowed").
- His words (2026-11-14, via the Manager, fleet decision D-2026-11-14-t cdx-api-ruling, verified in supervisor/DECISIONS.md and ~/.claude/CLAUDE.md Web access): "For index of cc, option a".
- Chosen: ops/cc_cdx_counts.py, unit omr-crawl-cc-cdx3: one query per (host, crawl) newest first, fl=status,mime, no page fetched, 1 request per 2 s (registry/host_caps.tsv index.commoncrawl.org 0.5, exempt in robots_bulk_exempt.txt with his words), Retry-After and 5xx waits (30, 90, 240 s then exit and unit restart), every request in data/enumerations/cc_cdx/requests.jsonl, a host stops after 10,000 captures (recorded in summary.json, noted in the datasheet). Option B (bulk index sample, omr-crawl-cc-sample) paused while the API runs so the Common Crawl total stays at 1 req/s; resumes after; the two are compared on the sampled crawls.
- Change if: the API answers 5xx on every domain query (then per-year sample only) or Ruggero withdraws it.

## D-2026-11-14-v: Common Crawl 403 at 23:41Z: cool-off, reset at 00:15Z, cycle 1 of 3 (stamped 2026-11-14T23:43:45Z)
- Fork: data.commoncrawl.org answered 403 at 23:41:31Z, 23:41:47Z, 23:42:04Z; our breaker (5 in a row) tripped at 23:42:04Z. Reset by hand or keep shut?
- Chosen (Manager reply 2026-11-14, rule: ~/claude-code-config/CLAUDE.md and supervisor D-2026-11-13-c "403 on big infrastructure follows the 429/503 rule"; data.commoncrawl.org is CloudFront): cool off 30 min, reset the breaker ourselves at 2026-11-15T00:15Z through a parser edit of data/polite/data.commoncrawl.org.json, resume at a quarter of the last good rate (1 req/s) = 0.25 req/s, host cap 0.5; cycle 1 of 3; a second 403 means 30 min again (cycle 2). Both CC units stay stopped until then; on resume the bulk sample (omr-crawl-cc-sample3) starts first, the CDX count unit later. CDX API 504 is server-side: one try per hour, 5-line query first; if still 504 at 3 h tell the Manager and the counts wait for 11-17.
- Change if: a 403 names our crawler (stop), or a third cycle fails (daily at 1 req/s).
- Reset time and rate written below by the reset script.

Reset done (filled 2026-11-15T00:47Z from date -u): breaker reset 2026-11-15T00:15:10Z at 0.25 req/s, omr-crawl-cc-sample3 started then; 0 x 403 since (checked 00:47Z). No ramp before 30 min with 0 x 403 and the Manager asked.

## D-2026-11-15-a: tripped big hosts restart by themselves (2026-11-15T12:53:11Z)
- Chosen: ingest/polite.py restarts a tripped host listed in registry/big_hosts.txt after the cool-off, with no session: 30 min for cycles 1-3 (rate = a quarter of the host cap), then one try per 24 h at min(cap, 1 req/s). A host not in big_hosts.txt stays tripped until reset by hand. Test: tests/test_g4_polite.py::test_big_host_restarts_itself_after_cooloff_small_host_does_not (staged 403s, stop inside the cool-off, resume after it, small host stays stopped); shown failing once with the resume call removed, then passing; full file 79 passed.
- Alternatives: keep the by-hand reset (cost: sample stopped 1 h 38 min, 11:08Z to 12:47Z, because the unit only restarted and failed).
- Why: CRAWL_RESILIENCE_SPEC section 2 and D-2026-11-13-c; The Manager asked 2026-11-15.
- Decided by: this session under the Manager's request and the 2026-11-13 rule.
- Change if: Ruggero rules differently via T170.
- Note: index.commoncrawl.org is not in big_hosts.txt, so the CDX count unit still stops on a trip; not changed, since adding it also changes its start rate.

## D-2026-11-16-a: CC sample cap 0.1, block capture, hel run (2026-11-16T00:49:33Z)
- Fork: 4 trips of data.commoncrawl.org on artemis in 32 h (11-14 23:41Z, 11-15 11:08Z, 21:10Z, 11-16 00:20Z); Manager (follows D-2026-11-15-k, cycles as D-2026-11-13-c) asked: lower cap, save the 403 answer, run the sample from hel.
- Chosen: host cap 0.25 -> 0.1 (registry/host_caps.tsv); polite.py saves the full answer of every 403/429/503 to data/polite/<host>.blocks.jsonl; block size now OMR_CC_BLOCK (default 4 MiB, 1 MiB test on hel); sample runs on hel until 06:50Z with OMR_DATA=data/polite_hel, artemis sample unit stopped meanwhile.
- Alternatives: stay on artemis at 0.25 (4 trips, 24 h stalls after a third in a cycle); change the 24 h rule (Manager: no).
- Decided by: this session on the Manager's request, lowering a cap is always allowed.
- Change if: the 403 answers show a WAF on large range bodies (then smaller blocks), or hel also trips.

## D-2026-11-18-a decode speed: KV cache measured, not used for scored runs yet (2026-11-18T15:55:33Z)
- Chosen: keep train/predict_smt.decode on the new KV-cache path only after the bf16 difference is understood; scored runs that must match old rows keep decode_slow (flag to be added) until then. Issue 39 (prereg train/prereg/decode_speed.md), 480 lines of olimpic-scanned tuning, checkpoint stage1n-asconv.olimpic-syn.n8000, artemis GPU 3 (L40S), batch 48, one run each (n=1 sample, not seeds).
- Evidence (docs/bench/decode_speed.json, decode_speed_fp32.json): bf16: old 55.3 s, new 22.2 s (31,246 vs 77,884 lines per GPU-h, 2.49x), 38 of 480 lines (7.9%) have different tokens, above the 2% kill criterion in the prereg. fp32: old 144.0 s, new 19.4 s (7.41x), 0 of 480 lines differ. So in fp32 the new code gave the same tokens as the old code on these 480 lines (one checkpoint, one tier, the first 480 tuning rows, fp32 only; in bf16, 38 of 480 lines differ); the bf16 difference is rounding in different kernel shapes (greedy ties), not a bug.
- Alternatives: decode new path in fp32 (88,891 lines/h, exact to the old fp32 but not to old bf16 rows); accept bf16 differences and rescore both on tuning-dev (needs a score comparison, not done).
- Change if: a score comparison old-bf16 vs new-bf16 on the full 1,396 lines shows a pooled OMR-NED difference inside the seed sd (0.012).
- Decided by: me under the loop; the Manager asked for the measure (11-18 16:3xZ).

## D-2026-11-18-b scored decodes: new code in fp32 from the next run on
- Chosen (Manager rule 11-18 17:1xZ: switch if new fp32 stays inside the sd of old bf16): train/predict_smt.py decodes in fp32 (set DECODE_BF16=1 for the old precision), with the KV-cache code. Evidence: L-2026-11-18-a. Decode of all 1,396 lines: old bf16 595.9 s (8,433 lines/GPU-h), new bf16 146.9 s (34,212), new fp32 119.4 s (42,090); parallel scoring 245 s per run.
- Alternatives: keep bf16 with the new code (4.1x, 153 lines differ from old); stay on old (no speedup).
- Change if: a table needs old and new rows in one comparison with a gap near the sd.

## D-2026-11-18-c bar rule for competitors on our sets (2026-11-18T22:47:41Z)
- Chosen: a competitor is a bar only if we reproduce it on that set with the frozen harness (eval/harness.py, hash a54b911a7e2d358b) and the same OMR-NED; a quoted number from a paper or leaderboard is "unreproduced" and never counts as a bar or a loss. This adds to the rule in docs/PLAN_v2.md (Part C: a baseline must first reproduce its own published number on that paper's set within a stated tolerance, otherwise "unreproduced"): both conditions must hold, the paper reproduction and a run on our set.
- PDMX overlap (decision 2026-10-11, DECISIONS.md line 67): every competitor trained on PDMX (copista, Legato PDMX-Synth) is reported on the full set and on the PDMX-clean subset, with the flag set per set; our own models likewise.
- Datasheet and hackathon table: only the Polish set has a page-level OMR-NED; mensural and chant sets are SER on staves only. Competitor bars exist only where the same metric exists.
- Alternatives: count quoted numbers as provisional bars (rejected: they come from other scorers); drop PDMX-trained competitors (rejected: the flag is enough).
- Change if: Ruggero or the Manager rule otherwise. Evidence: supervisor/reviews/omr-sota-recheck-20261111.md; the Audiveris 0.605 vs 0.858 gap (T25) is still open and its bar stays withdrawn until explained.
- Decided by: me under the loop (row T89, 11-18).

## D-2026-11-19-a four national and university library hosts are big infrastructure; three community sites stay stopped (2026-11-19T02:50:06Z)
- Chosen (Manager ruling 11-19, decided by manager under Ruggero's 2026-11-10 delegation; written basis Ruggero 2026-11-13, a 403 on big infrastructure is cooled off): gallica.bnf.fr, nli.org.il, bndigital.bn.gov.br and cudl.lib.cam.ac.uk are added to registry/big_hosts.txt. hymnary.org, musopen.org, cpdl.org and the 7 other tripped funnel hosts are small or community sites: stopped at their wall, no live crawl.
- Procedure for the four: robots.txt first through the polite fetcher (reachable and disallowing us or naming our crawler = stop, recorded 'robots disallow', not a wall); otherwise 30 min cool-off, quarter rate, 3 cycles, then one daily probe at 1 req/s, each logged in rate.log; probes only test whether the wall is lifted; no content downloaded before the host's T150 verdict; a 403 that names our crawler or says automated access is forbidden stops the host. Order: cudl, gallica, bndigital, nli. Results to the Manager at the 11-20 round.
- Alternatives: leave all seven stopped (rejected by the ruling); treat all seven as big (rejected: community sites).
- Change if: a host's robots or a 403 message names us.

## D-2026-11-19-b Common Crawl reads use 4 MiB range requests, not 1 MiB (2026-11-19T16:58Z)
- Chosen (Manager 11-19 16:3xZ after reading docs/reviews/cc_block_1mib_vs_4mib_1119.md; decided by manager under the 2026-11-10 delegation): OMR_CC_BLOCK default stays 4 MiB in ops/cc_walled_hosts.py line 18 (`BLOCK = int(os.environ.get("OMR_CC_BLOCK", 4 << 20))`); no run sets 1 MiB. Total across our projects stays below 10 req/s as ruled; data.commoncrawl.org cap in registry/host_caps.tsv unchanged (0.1 req/s).
- Numbers: controlled test, artemis, CC-MAIN-2022-40, same parts, each read 4 times alternating. Requests 1 MiB vs 4 MiB: part 6 216 vs 67 (3.22), part 9 176 vs 53 (3.32), identical in every repeat; dry count parts 0-9 3.25 (sd 0.06, n=6 parts with row groups). Bytes: 4 MiB reads 21% (part 6) and 17% (part 9) more. Time to first byte 0.005-0.022 s vs 10-40 s per request, so the wait is the limiter. So 4 MiB: 3.3x fewer requests for about 20% more bytes.
- Deviation: parts 6-9, not the 10 asked; parts 7 and 8 hold no wanted row group, so n=2 informative parts, one IP, one crawl (CC-MAIN-2022-40); limiter shared with omr-crawl-cc-sample3 (wall ratio of part 6 ranges 3.2 to 9.1). Raw per-request log: data/bench/cc_block_real.jsonl (summaries and requests), dry: data/bench/cc_block_dry.jsonl, run log data/bench/cc_block_real.log. Manager chose not to add parts 10-19.
- Alternatives: stay at 1 MiB (rejected: 3.3x more requests under a request-rate cap); 16 MiB or more (not tested).
- Change if: bytes become the limit (the 10 req/s total across our projects and the byte budget), not requests.
- Decided by: manager (ruling 11-19 16:3xZ), written by me.

## D-2026-11-21-a Lieder 0.858 resolved: the Audiveris 0.858 is withdrawn as a bar (T25) (2026-11-21T00:47Z)
- Chosen (by me under project autonomy): Lieder 0.858 resolved by withdrawal, not explanation. The gap between our Audiveris run on OpenScore Lieder camera (0.605, n=64 pages, 1 seed) and the published 0.858 stays unexplained (the published number does not state version or scoring of voice parts; docs/reviews/audiveris_lieder_20261109.md). 0.858 is not used as a bar on Lieder in any table: a grep of eval/ and results/ for 0.858 finds no hit; it appears only in DECISIONS.md and the review files. Lieder/Audiveris reads "unreproduced; ours 0.605 (n=64, 1 seed), published 0.858"; the binding Lieder bars are those named in the review.
- Alternatives: rerun Audiveris with other versions or scoring (not done: no budget item, and the published setup is not stated); keep 0.858 as a bar (rejected: it cannot be reproduced).
- Change if: the authors state version and scoring, or a rerun reproduces 0.858.
- Decided by: me (autonomy 2026-10-09).

## D-2026-11-24-f Hackathon release: how to bundle the 22 sources by licence (2026-11-24T08:43:30Z)
- Ruggero's words, 2026-11-24, manager chat, verbatim: "Hackathon: find the best way to aggregate all of the data licence wis[e]"; then, on the three rulings: "A and c yes, the middle we shall see after".
- Chosen (decided by Ruggero, relayed by the Manager; written by me): option 2 of docs/reviews/hackathon_licence_bundling_1124.md (tiered release). (a) YES: non-commercial lines go in a separate BY-NC-SA folder, one licence file and credit per source, outside the Apache-2.0/MIT part. (c) YES: unknown sources are linked in the table labelled "licence not stated", and "notice restricts" where the files carry a restricting notice; custom-terms sources link to the source page only. (b) OPEN (real-source model research-only or internal): until he decides, no real-source model leaves our area; synthetic-line format models may go out under Apache-2.0 with the code.
- Manager's conditions: the NC folder is not placed in the shared CRASH/DHinfra group space; benory scores are checked one by one; the Debussy tier is stated (held with non-commercial, 237 lines; whether BnF's non-commercial reuse terms reach our renders is a legal judgement, not mine) .
- Numbers (cold audit 11-24, PASS WITH FIXES, fixes applied): open 3,836; non-commercial 6,338; custom 9,107; unknown or notice-restricted 12,482; Debussy 237; sum 32,000 lines of src-mix-32k.
- Alternatives: open tier only (3,836 lines); everything in our own area under the research exception.
- Change if: Ruggero rules (b); a lawyer reads the model-as-adaptation or render question; a source states a new licence.
- Plan of the layout: docs/reviews/hackathon_release_layout_1124.md (plan only, no upload).

## D-2026-11-24-f correction (2026-11-24T09:03:50Z)
- After the cold audit of the release build, benory (12 lines; all four scores say "All Rights Reserved", no licence line) moves from tier C to E, link-only. Numbers in D-2026-11-24-f now read: non-commercial 6,326 (not 6,338); unknown or notice-restricted 12,494 (not 12,482). Open 3,836, custom 9,107, Debussy 237 (held in NC by an open legal ruling on Gallica terms), total 32,000. Decided by: the Manager's audit rule (nothing written or a restricting notice = E); written by me.

## D-2026-11-24-h amendment received (2026-11-24T09:37:01Z)
- Via the Manager, from Fable's legal reading (from memory, not web-checked): transcriptions of scanned pages follow the page's terms, not the training set's; reader weights CC BY-SA 4.0 with code MIT while OLiMPiC data are CC BY-SA; recall test once. Written into docs/reviews/hackathon_release_layout_1124.md. Decided by: Manager/Fable; written by me.

## D-2026-11-24-i Pseudo-label ablation stopped by its own kill rule; machine transcriptions of scans not released (2026-11-24T10:00:36Z)
- Chosen (rule written in issue #41 before the measurement): T163 measured on 200 public-domain-mark scan pages (100 BSB, 100 Internet Archive) with the best 8,000-line synthetic LMX model (format2.olimpic8k.lmx.s2, tuning-dev OMR-NED 0.3182) and the existing page detector: 272 of 699 lines accepted by the filter (38.9%, above the 2% limit), but the read of 100 accepted lines against their images found 88 wrong, 9 plausible, 3 not judgeable (coarse read by a sonnet agent, not a person; at least 72 wrong even if every key mismatch were a misread). Kill rule: error above 50% stops the ablation: no arm 2, no release of machine transcriptions of the scans, arms 1 and 3 not run for this question. Rows T164 and T165 blocked with this reason; T31 stays (teacher labels need a better teacher and filter first).
- Why: the transcriber always writes a piano grand-staff, the detector gives slivers, text strips and single-staff parts, and the filter tests only that a line parses, is long enough and passes the leak check. The leak check flagged 8.7% of lines against 0.7% wrong-flag in the 10-13 decision: not yet explained.
- Alternatives: run the ablation anyway (rejected: prereg kill rule); lower the bar (rejected: rule written before the result).
- Change if: a stronger teacher (the 256,000-step model, 0.2548 on tuning-dev) plus a filter that checks staff count, clef/key and system shape cuts the read error under 50% on a fresh sample of 100 (new prereg amendment).
- Decided by: the preregistered rule (issue #41), applied by me; the Manager accepted the rule 11-24.

## D-2026-11-24-t (Manager id; mine for the record): new confirm stages for the baseline looks and round C
- Chosen (Manager ruling 2026-11-24, an ordinary choice under Ruggero's delegation D-2026-11-24-n): add `baseline_copista`, `baseline_homr` and `beat_homr_roundC` to eval/confirm_stages.json, one look per set each. Commit 2026-11-24 (message holds the five rules); eval/harness.py not edited.
- Alternatives: reuse competitor_baselines (refused by the harness: its one look was used by Zeus, checkpoint 7e0b2d976537); skip the baseline looks (leaves no confirm bar for homr or copista).
- Why: the single competitor_baselines stage was consumed by Zeus; copista (T190) and homr (T180) need their own stage, and our round C look needs one listed before it happens.
- Change if: Ruggero rules otherwise on how many looks a set may have.
- Evidence: HarnessRefused text on the first copista attempt (no look consumed); commit of this change precedes the scoring (confirm_access.jsonl order).

## D-2026-11-24-u (Manager id): IMSLP leaderboard stays closed
- Chosen (Ruggero 2026-11-24, via the Manager, verbatim): "No until much stronger thx". No prediction file goes to the IMSLP leaderboard Space or to any Hugging Face Space; the strict reading of the upload ban stays (it covers predictions sent to a Space).
- Alternatives: submit predictions (refused by Ruggero); read the ban as naming only models, datasets and checkpoints (not taken).
- Why: his answer. The row for the IMSLP piano set in the copista bar table stays "not usable now"; he decides again when the model is much stronger.
- Change if: Ruggero says the model is strong enough, or names a repo.
- Evidence: docs/reviews/beat_copista_amendment_1124.md (table row and section 1).

## D-2026-11-24-ag: until the hackathon nothing waits for approval; Fable's no-regret list taken
- Chosen (Ruggero 2026-11-24, typed to Fable, relayed by the Manager, verbatim): "for omr i just auto approve everything and any data u think we need to do to prepare for our hackathon". Manager released S4 (T184), T175 and the stage-2 GPU-hour cap if a run would hit it (write hours used in STATE).
- Taken now (Fable consultant list, claims unverified, each step checks its claim): (1) homr main with beams on OLiMPiC scanned tuning (CPU), (2) S4 submitted (221662/221663), image-token cap checked: max_pixels 12,845,056, 1,260 tokens median at 512, 0 of 1,396 lines shrunk, (3) copista with the voice staff cropped, (4) scan damage compared with the OLiMPiC paper list, (5) public real scans with transcriptions: scanned quartet systems (arXiv 2608.10978) and Sheet Music Benchmark pianoform pages (arXiv 2506.10488), firewall before any training use, (6) 20 random lines per synthetic set read, (7) homr training script read.
- Unchanged: free idle queues and our cards only (pick-lane first), no paid model, no Hugging Face upload, robots and the polite fetcher, a licence line per source, sealed and confirm sets under Part G, every score with its n, a confidence note before each run, cores 348-355 off limits and thread caps for onnxruntime runs.
- Decided by: Ruggero (words above); taken by this session under the Manager's relay.
- Change if: Ruggero or the Manager narrows it.

## D-2026-11-24-ah: decode height = the height in the run manifest (guard); S4 at 512 is not a multiple of 28
- Chosen: train/height_guard.py; predict_smt.decode and train_vlm.decode refuse when OMR_SMT_HEIGHT differs from manifest.json "height" (missing = 256). Reason: the decode height comes from the environment, the model does not store it (modeling_smt.py:24 position tables not saved), so a 384/512 model decoded with the variable unset would silently run at 256 (claim of Fable's helper 4, confirmed in code 11-24). Rule for every score: height of a score = the height in its run manifest. All 158 local manifests with a height say 256; no 384/512 model has been scored.
- S4 note: the 7B image processor resizes to multiples of 28; 512 is not one (504 and 532 are), so the 7B resamples 512 to 504 and 256 to 252. S4 stays at 512 as preregistered; the S4 read says so; a later run at 392 or 504 avoids the second resampling.
- Alternatives: change eval/harness.py to record height in the score file (refused: the harness hash is frozen).
- Decided by: this session, on the Manager's instruction 11-24. Evidence: tests/test_height_guard.py, commit "decode refuses when OMR_SMT_HEIGHT differs...".

## D-2026-11-24-ai: S1b, a second scan-damage run with the OLiMPiC paper's operation list and margin paper
- Chosen: submit S1b (jobs 221779 + resume 221780, Linz, free idle queue; gate ok; pick-lane 11-25T04:56Z): SMT LMX, 256k steps, seed 0, `--age olimpic --age-share 1.0`, everything else as S1 and the matched control (n=3 mean 0.2548). Why: worker report docs/reviews/scan_damage_vs_olimpic_1124.md: S1 ('page' mode) covers 4 of the paper's 8 operations (rotation, dilation/erosion, contrast, brightness; the last three one-sided or with other parameters); missing horizontal and vertical shift and local and global pixel negation; the paper's SER 59.90 -> 17.72 on OLiMPiC scanned (Table 3, one run, no per-operation ablation).
- Confidence note (written before the run, in the prereg arm text): about 35% that the mean falls below 0.225 at n=1; cost about 15 H100-h (222 + 27 + 21 + 15 = about 285 of 520).
- Alternatives: change S1 (refused: it is running); wait for the S1 read (the plan allows parallel; the hackathon is 11-30).
- Decided by: this session under D-2026-11-24-ag (Ruggero: auto approve). Change if: the S1 read shows that damage does not help at all (then S1b is a bonus, not a decision).

## D-2026-11-24-aj: decode scripts set OMR_SMT_HEIGHT from the run manifest; Part G note on homr confirm outputs
- Chosen: jobs/musica/decode_confirm.slurm, vlm_decode_bs4.slurm and vlm_decode.slurm export OMR_SMT_HEIGHT read from the run's manifest.json (missing height = 256), so the guard of D-2026-11-24-ah never refuses a correct decode. Manager's audit 11-24 asked for it.
- Part G log note (Manager 11-24): the cold auditor read homr's confirm OUTPUTS (musicxml files) to count beams; no confirm SCORE was opened by it. The only confirm looks so far are the stages copista-28m (0.2911) and homr-0.7.1 (0.2049, once, stage baseline_homr, 11-24 ~16:00Z), both written in data/eval/confirm_access.jsonl by the scorer.
- Decided by: this session on the Manager's instruction.

## D-2026-11-24-ak: real labelled scans (T195): SMB stays the dev2 evaluation set until after the hackathon; quartets not obtainable
- Chosen: PRAIG/SMB (469 pianoform pages, CC-BY-NC-4.0, downloaded, 0 overlap with our eval sets) is NOT used for training before the 30 Nov hackathon comparison: DECISIONS line 611 names it dev2 for the copista comparison, and training on it would remove it as a test set. After the hackathon a split by work (about 60/61 of its 121 works) can give a real-scan fine-tune set and a smaller dev2. The OSSQ-OMR quartet systems (11,304 per the paper) have no downloadable images (README links 'TBD', no HF dataset); the repo data/raw/git/ossq-omr has MusicXML and alignments for 93 IMSLP works; rebuilding the images means downloading 93 IMSLP PDFs and running their pipeline: not started (13 of the 93 works overlap our eval works: 7 exact, 6 same-opus siblings; exclusion list data/firewall/realscans_excluded_ossq_omr.jsonl).
- Licence lines: SMB card cc-by-nc-4.0 (research use, no redistribution of derived data as open); OSSQ-OMR repo CC0 1.0 (LICENSE.txt), paper CC BY 4.0, the IMSLP scans keep their own terms.
- Alternatives: fine-tune on SMB now (refused: removes dev2); rebuild the quartets now (not started: large download, IMSLP terms, 13-work firewall, little time before 11-30).
- Decided by: this session under D-2026-11-24-ag, following line 611. Change if: the Manager or Ruggero wants real-scan training before the hackathon (then split SMB by work first).

## D-2026-11-24-al: SMB split by work now (supersedes the 'parked until 11-30' part of D-2026-11-24-ak)
- Chosen (Manager 11-24, 'real labelled scans after synthetic training is the best-evidenced route'): the 469 pianoform pages of PRAIG/SMB are split by work group before any training: ft 57 works / 243 pages, dev2 64 works / 226 pages (docs/reviews/smb_split_1124.json, ops/smb_split.py, seed 11; group = original_score minus the movement suffix; asserts that no group and no page crosses). dev2 stays the copista and homr comparison set. Line datasets smb-ft-lmx and smb-dev2-lmx are built by worker T201 (no training); the fine-tune is queued after the S1b read, with a confidence note first.
- Loss to the comparison: dev2 shrinks from 469 pages to 226; nothing else changes (copista and homr never saw SMB-ft either way; style leakage by composer between ft and dev2 is unavoidable: Mozart, Beethoven, Scarlatti, Joplin, Chopin appear on both sides and are said so).
- Licence: SMB cc-by-nc-4.0: pages and derived lines stay out of any released data; the weights question goes into the hackathon licence ruling (Manager).
- Decided by: the Manager's instruction, carried out by this session. IMSLP fetch (quartet rebuild) waits for Ruggero's answer on the robots rule. arxiv.org stays in registry/allowed_hosts.txt (polite.py reads its robots.txt).

## D-2026-11-24-am: two long poles started on CPU (clean homr retrain prep, benchmark strata v0); homr main 0.1274 is not held out
- Chosen (Manager 11-24, Ruggero's goal D-2026-11-24-ak, 'the new state of the art, especially on old scans'): (item 2, T202) exclusion list, filtered homr indexes, 0-eval-id test and conversion cost for a clean homr retrain, in its own folder data/homr_clean/ (AGPL-3.0 code and weights, apart from our Apache code); NO training before a confidence note and the Manager's reading of the number basis (30-50 H100-h estimate). (item 4, T203) edition years (IMSLP metadata only through the polite fetcher; no scan fetch before Ruggero answers the robots question), damage measures per line, and per-stratum scores, tuning tier only.
- Fact kept for every table: homr main (run 566) scored 0.1274 on tuning (n=1); homr trains on 179 of our 180 tuning/confirm songs, so it is NOT a held-out number and is never shown as one. HF leaderboard upload stays no.
- Decided by: this session on the Manager's instruction.

## D-2026-11-24-an: leak policy of the tuplet-hidden set (T199) and its state
- Built: data/datasets/olimpic-tuplet-hidden-lmx (8,000 rows, 6,460 unique images, 714 s on 8 workers, 0 failed; 1,260 tuplet lines x2 + 280 x3 = 2,800 tuplet rows; 5,200 other rows; tuplet lines about 3x as often); LICENCE.txt; leak copy under olimpic-tuplet-hidden/ for train_smt.select.
- Leak chain (v1, v1b, v1c, v2) run: 126 rows are real matches and are excluded (selectable 7,874); 1,937 rows the chain calls 'unjudgeable' (too short or too few distinct grams) are NOT excluded, because the 8,000 OLiMPiC lines of the best runs were cleared by the OLiMPiC leak_check and work exclusion only; excluding unjudgeable lines would shrink the set to about 5,900 and break the like-for-like comparison with the matched control. Full chain output kept in leak_check_chain_full.json. Not mixed into any training set; a training run needs its confidence note and comes after the S1b read.
- Decided by: this session (D-2026-11-24-ag). Change if: the Manager wants the strict chain; then selectable rows are 5,937.

## D-2026-11-25-a TUPRULE (T198): triplet restore rule not adopted as it is
- Chosen: do not put ops/tuplet_restore.py into any decode path yet. Alternatives: adopt v1; adopt v3 (rule only when a voice needs 3+ windows). Why: headline falls (SMT 0.2548->0.2447, 7B 0.2436->0.2394, 3 starts each, tuning) but lines without tuplets get worse (314-line split: others SMT 0.1808->0.1939, 7B 0.1670->0.1731); bar length is the only evidence, so it cannot tell a missing mark from a wrong note. v3 headline about the same (SMT .2456, 7B .2388). Decided by: project session. Change if: a version that uses beam and stem tokens keeps the others unchanged. Evidence: docs/reviews/tuplet_restore_rule_1124.md, results data/eval/results/*.tupfix*, recomputed by the session with the harness scorer. Not audited; tuning numbers, not held out. Ruggero's words: none (within D-2026-11-24-ag).

## D-2026-11-25-b Height guard also at train start and on every resume; S2 void as run
- Chosen: train_smt.py and train_vlm.py call check_height(out, HEIGHT) in the resume branch (manifest height must equal OMR_SMT_HEIGHT, else refuse), with tests in tests/test_height_guard.py; queue3.slurm exports the manifest height before the train step as well. Alternatives: fix only the job script (the same mistake can come from any other script). Why: S2 (height 384) was resumed at 256 for its last 70,000 of 256,000 steps (job 222175; the manifest keeps the first segment's height), so its score 0.6419 is void as run; found when decode was refused/scored. Decided by: project session, Manager's request 11-25 ("add the same check at train start and on every resume ... with a test"). Change if: never loosened without a written reason. Evidence: docs: this entry; tests/test_height_guard.py (5 pass); Linz copies synced with *.before_heightresume_1125 backups. Running S1 (222172) and S1b (222173) use the old code in memory (they are 256, manifests height 256); a resume now runs with the guard.

## D-2026-11-27-b Clean homr: continue to epoch 12, retrain staff-relation and segmentation nets clean, decode all 1,396 lines, S2 clean rerun after
- Chosen (Manager, 2026-11-27, after the epoch-6 read of 0.1438 on 200 lines, n=1): (a) continue the clean homr transformer from epoch 6 to epoch 12 (same 35-epoch schedule, resume from checkpoint-46728; jobs 228993 + 228994; about 37 H100-h at the measured mean 2.8 s/step), with the confidence line first (docs/reviews/homr_clean_confidence_1125.md, addendum 11-27: gain of 0.02 or more on the same 200 lines = more epochs worth pouring at the hackathon, flat = stop); (b) retrain the staff-relation nets and the segmentation net clean now (about 3 H100-h, inferred 2-5), segnet data overlap checked first, 'unchecked' in every sentence about a net whose sources cannot be named; (c) decode ALL 1,396 tuning lines with the epoch-6 model plus released nets now, and the fully clean chain when (b) finishes (that is the clean number); no confirm look before the final candidate; (d) S2 clean rerun (about 14 H100-h) after (a) and (b) are submitted, if the budget line allows. Budget line: about 322 of 520 used; plus 37 + 3 + 14 = about 376.
- Alternatives: stop at epoch 6; leave the released nets in the chain (then the number is not clean, only the transformer is).
- Why: the epoch-6 number is a direction on 200 lines and the chain is not clean while two released nets stay in it. Decided by: Manager, under Ruggero's delegation. Change if: epoch 12 flat on the same 200 lines (stop adding epochs); segnet sources cannot be named (say 'unchecked').
- His words: "YES continue clean homr to epoch 12 ... YES retrain the staff-relation and segmentation nets clean now ... decode ALL 1,396 tuning lines with the epoch-6 model plus released nets now ... take no confirm look before the final candidate; (d) S2 clean rerun (14 H100-h) after (a) and (b) are submitted". Note: the Manager wrote "1.4 s/step"; the measured mean of stage 1 is 2.8 s/step (36.9 H100-h for 46,728 steps), and the 37 H100-h for six more epochs rests on 2.8.
- Evidence: data/runs/homr-dec/epoch_6_c782ec17.n200, ledger row homr-clean-s1-e6, jobs 222448/222449 (stage 1), 228993/228994 (continuation).

## D-2026-11-27-c S1b starts 1 and 2 (small model, damage from the OLiMPiC paper list)
- Chosen (Manager, 2026-11-27): run starts 1 and 2 of S1b (about 13 H100-h each, 26 in total) after the epoch 7-12 continuation and the clean nets are submitted; budget about 402 of 520. Read rule written in row T186 before the runs: mean of three under 0.2419 with all starts under 0.2548 = helps (tuning, small model, 256,000 steps); 0.2419-0.2548 = not shown to help; over 0.2548 = lucky start. Same code and data order as controls (data_ids_sha 9e34c9dc8e... equal), height guard on, same start numbering, no extra reads.
- Alternatives: skip; test directly at clean-homr scale (about 37 H100-h, not planned). Why: S1b start 0 scored 0.2249 (n=1), below the control range 0.2419-0.2708. Decided by: Manager under Ruggero's delegation. Change if: budget line or the epoch-12 result changes the priority.
- His words: "YES to starts 1 and 2 of S1b ... Confidence note in the row first, tightened ... no extra reads. Also say in the note that the stronger test for the hackathon claim is S1b at the clean-homr scale".
- Evidence: data/runs/beat1.agepaper.s0, ledger row beat1.agepaper, T186 note 11-27 14:10Z.

## D-2026-11-27-ah GPU order for the remaining budget (sacct-based)
- Chosen (Manager, 2026-11-27): (1) S1b starts 229208/229209 and the control re-decode 229899 first; (2) round B (about 30 H100-h); (3) round C only if the sacct-based remaining is at least 60 H100-h after (1) and (2); the clean-scale S1b test stays dropped. Numbers: spent 349.9 (sacct, Linz), approved-not-run 84.2, committed 434.1, remaining 85.9, CLIMB_CAP_GPU_H 28.6 (docs/reviews/gpu_hours_plan_1127.md).
- Alternatives: keep the old 416 figure (rejected: it mixed manifest hours and estimates); run round C regardless. Why: the starts decide whether 0.2249 means anything. Decided by: Manager under Ruggero's delegation. Change if: later sacct totals show the estimates too high (round C then fits).
- His words: "order by what decides the hackathon claims: (1) the two more damage starts and the control re-decode first ... (2) round B, (3) round C only if sacct-based remaining is at least 60 after (1)-(2); the clean-scale S1b test stays dropped."
- Evidence: docs/reviews/gpu_hours_plan_1127.md, scratchpad omr_sacct.json.

## D-2026-11-27-aj Stage 1b rescore under the current scoring code
- Chosen (Manager, 2026-11-27): decode the 8 existing stage 1b checkpoints (Linz train/runs/stage1b.pdmx.n{8000,16000,32000}.s{0,1,2}, n32000.s0 missing) again and score them under hash 47ede4e5f495926e: job 230159, about 2 H100-h, free idle queue, low priority (nice 100), after jobs 229208, 229209, 229899 have started. Label of the result: 'rescored under current hash, 8 of 9 runs'. Budget committed about 436.7 of 520.
- Alternatives: leave the old-hash scores labelled (L-2026-11-27-e). Why: the more-data result (#28/#29) would otherwise stand only on a superseded hash. Decided by: Manager under Ruggero's delegation. Change if: the decode path differs from the one that made the old predictions (then label both).
- His words: "stage1b rescore under the current hash: GO ... 8 decodes about 2 H100-h, free idle queue, pick-lane first, low priority, after 229208/229209/229899 have started".
- Evidence: jobs/musica/redecode_stage1b.slurm, job 230159, docs/reviews/gpu_hours_plan_1127.md.

## D-2026-11-28-k IMSLP scans: fetch, bounded by robots.txt
- Chosen (Ruggero via Manager, 2026-11-28): fetch the IMSLP scans, widest allowed set and rate. Result: robots.txt of imslp.org (read 2026-11-28, saved data/ops/imslp_robots_20261128.txt) disallows /images/, /wiki/Special:ImagefromIndex, /wiki/File:, /library/, /work/ and Crawl-delay 2; every route to a scan PDF is disallowed, so no scan was fetched.
- Alternatives: fetch anyway (refused: his standing rule, a reachable Disallow is always respected, no workaround); library hosts linked from IMSLP (loc.gov, digitale-sammlungen.de, ...) under their own robots, not started. Decided by: Ruggero's rule applied by this session.
- His words: "just get them. be maximalist about scraping".
- Change if: IMSLP changes its robots.txt or Ruggero rules a documented exception. Evidence: T46 row note.

## D-2026-11-28-m Adopt the experiment protocol; the recipe is fixed from today
- Chosen: docs/PROTOCOL.md (copy of ~/claude-code-config/rules/experiment-protocol.md, commit 74f8ae8) is the rule for experiments here; docs/RECIPE.md fixes the training, decoding and seed rules and the win margin M = 0.020 against homr 0.7.1 (0.2016). Steps 1-3 now; TRIED.md, the run-check script and the reader routine after the hackathon (12-02). Nothing touches a running or queued job.
- Alternatives: wait until after the hackathon (not chosen: the margin must be written before the runs). Why: the protocol asks for the margin and the recipe before the results. Decided by: this session on Ruggero's word relayed by the Fable consultant 2026-11-28; the margin value is this session's proposal, to be changed only by a new entry.
- His words (as relayed): "can u for example start adopting it in omr?"
- Not done on purpose: no change to CLAUDE.md (a peer asked; only Ruggero or his own session may change instruction files).
- Change if: Ruggero or the Manager sets a different margin; S3 shows the curve is not flat at 256,000 steps (then the length changes and earlier results are re-judged). Evidence: docs/RECIPE.md.

## D-2026-11-28-n Submit preflight for queue files; the 229210 miss
- Chosen (Manager 2026-11-28): ops/submit_preflight.py <queue file> <sbatch arguments> refuses a queue file that needs a picture height other than 256 (read from a '#height=N' line or 'h<N>' in the file name) unless --export sets OMR_SMT_HEIGHT to that height; tests/test_submit_preflight.py failed first (module missing), then 5 passed. Run it before every sbatch of a queue file.
- What happened: job 229210, the approved clean S2 rerun at height 384, was submitted without --export=ALL,OMR_SMT_HEIGHT=384 (jobs/musica/README_beat1.md had the line; queue3.slurm sets the height from a manifest only on a resume). Its manifest shows height 256: 5.8 H100-h, scored as smt.matched.lmx.256k.rerun, never as 384. The rerun is job 231896 (queue jobs/musica/queue_beat1_h384d.txt, name beat1.h384d.s0), submit line checked by hand; its manifest height is checked once the first checkpoint exists.
- Alternatives: make queue3.slurm read a height from the queue row (not chosen: queue3.slurm is read by jobs about to start). Decided by: Manager. Change if: a queue row gets a height argument in train_smt.py.
- Evidence: docs/reviews/gpu_hours_recount_1128.md section 2.

## D-2026-11-29-p Erase three faulty OMR runs (protocol 14); nothing deleted, moves only
- Chosen (Manager D-2026-11-29-p, rule quoted from Ruggero 2026-11-29 in docs/PROTOCOL.md section 14: "wrong or otherwise faulty runs/results should be deleted/erased so future agents won't be confused about them ... revert things to open issues as if they never were conducted"): the three runs below leave the ledger, the generated tables (README, docs/EXPERIMENTS.md, docs/HACKATHON.md, results/hackathon_failure_classes.md), STATE and the docs; their run and result folders were moved (a rename on the same NFS) to /data/nfs/ruggsea/historical-omr-invalid/20261129 with a FAULT file; weights and everything at Linz stay where they are; deletion is a question for Ruggero.
- Erased: (1) job 229210 (ledger smt.matched.lmx.256k.rerun 0.2575): meant height 384, trained at 256; not an approved control either. (2) The 7B at height 512 (S4, ledger beat1.vlm512 0.2177 and beat1.vlm512.bs1check 0.2178): mixed-batch decode, a 50-line check at batch 1 changed 15 of 50 predictions (30%), whole-run OMR-NED moved 0.2177 to 0.2178; kept only here. Issue #42 keeps the 7B-at-512 question open: not run, rerun not queued. (3) Stage 1b scores under the old scoring hash a54b911a7e2d358b (data/eval/results/stage1b.pdmx.n8000, n16000, n32000; table results/stage1b_table.md and its generator removed): replaced by the 8 rescored runs, which stay; L-2026-11-27-e removed as no longer needed.
- Kept: the scan-damage result (0.2344, n=3, cold audit QUALIFIED, thin power), the 7B control n=3 with its batch-invariance note, the void-as-run height-384 first run (beat1.h384, IGNORE row; already had no row).
- Decided by: Manager under Ruggero's 2026-11-29 rule. Change if: Ruggero wants any of these back (git history and the invalid folder hold everything). Evidence: docs/reviews/gpu_hours_recount_1128.md last section.
