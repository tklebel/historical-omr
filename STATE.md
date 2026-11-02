# STATE — historical-omr

Owner: Claude session in tmux window `historical-omr` on artemis. Reports to `ruggsea-fd` (manager).
Brief: `docs/PLAN_v2.md` (copy of handoff/PLAN_v2.md, 2026-10-09). Started 2026-10-10.

## GOAL (set 2026-11-02, manager relay of Ruggero; numbers as of 2026-11-02T18:30Z)
Deliver: an OMR model that reads historical score scans and beats every reproduced competitor on every usable evaluation set, scored with our frozen harness (eval/harness.py hash a54b911a7e2d358b), plus the training data built without new human labelling.
Numbers now:
- Symbolic training text: 55,226 pages of converted MusicXML (measures / 24), 59,343 files, 31 sources (SIZE.json, 18:24Z; vgmusic, jaCappella and gangqinpu still converting). 40 of 46 source/format pairs pass the round trip (6 excluded, docs/CONVERSION_EXCLUSIONS.tsv). Unlabelled scans: 240k, not yet used.
- Model: no model beats a competitor yet. Best from-scratch SMT on 8,000 OLiMPiC lines, OMR-NED on tuning-dev (lower is better, n=3, not audited): LMX 0.3440, kern then LMX 0.3596, kern+sep+LMX 0.3785, kern 0.4606.
Ends when: M5 (a model beats every reproduced baseline on confirmation-dev) and M6 (sealed test opened once, claim table generated and audited by opus-auditor). Compute cap Stage 2: 320 GPU-h.


## Plan (what ends the work: M6 — sealed test opened once, generated claim table)
Phase 0 — guarantees G1–G12, each shown failing once on a case it should catch.   ← NOW
Phase 1 — frozen eval harness, eval sets ingested + firewalled, baselines rerun (M1).
Phase 2 — collect symbolic, paired, then unlabelled sources one canary at a time (M2).
Phase 3 — calibrate automatic signals (M3). Phase 4 — compare recipes on GSC1 (M4).
Phase 5 — scale + self-training (M5). Phase 6 — claim (M6).
Next preregistered M4 run after #28 (stage 1c, scan-likeness; prereg file before any GPU): the 3 stage-1 recipes all train on clean
renders with only SMT's own augmentation (perspective, elastic, small affine, erosion/dilation, brightness, contrast, each p=0.2; no
blur, JPEG, noise, paper texture, lighting gradient or bleed-through) and no real scans. First run: train loss 0.045 vs scanned
tuning-dev NED 0.426. Arms at the stage-1 winner's data and size: (a) SMT augmentation (= stage-1 run, reused); (b) + scan-style
degradation (blur, JPEG, noise, paper texture cut from blank regions of our own unlabelled scans, lighting, bleed-through);
(c) + real scans with agreement-selected pseudo-labels (#27 tiers), only after G6 clears the scans and the labels. Same steps, 3 seeds.
Stage 1b (more clean data: PDMX piano / OpenScore / Mutopia / humdrum-polish minus eval works, Verovio line renders) and 1c are
judged on ONE fixed budget so neither wins by more data or more steps (manager 20:4xZ): every arm trains 40,000 steps x batch 16
(the #28 8k-line budget, 1.76e17 FLOPs); 1b arms at 8k, 16k, 32k lines (the size curve, same steps, so fewer epochs at more lines);
1c arms at 8k lines (scan damage on/off), then the damage on the 1b winning size. Both on tuning-dev, 3 seeds per reported point.
Read-out: if 1b's 32k point beats 1c(b) at 8k by more than seed noise, data size is the lever; if not, scan-likeness is.

## Now / next (F0, first 72 h)
- 2026-11-02T18:30Z: jaCappella (1,828 files, 4.0 GB) and gangqinpu (61 files, 1.8 GB) fetched after ACCESS GRANTED rows (Ruggero quotes 10-18 and 11-02); omr-conv-1102c converts them, omr-conv-1102b still on vgmusic then fuga. SIZE.json refreshed 18:24Z: 55,226 pages, 59,343 files, 31 sources (script fix: all data/converted/*/xml). micronesian.school: no account made (needs Ruggero's email); default reject login_required. Reboot rule: no multi-hour job exists; cite CURRENT_PROGRAMS 'Reboot rule' (e1992a4) in any future unit file. Check at 20:23Z: conv_1102b.log / conv_1102c.log ALL_DONE, rerun ops/size_json.py.
- 2026-11-02T18:10Z (manager asks): grids -> liquid (10 grid.json). Re-fetched the 3 clones the 4x reservation had deleted on 11-01 (Guqin 488 files, SejongMusic 261, fds-scores 724) plus Bach_chorale_FB 758 and zenodo 15864673 (fuga, 1.1 GB); 13 downloaded stages added (41 downloaded sources). humdrum-data clone is a list repo (22 txt), jianpu-omr-datasets has no MusicXML: both unsupported by the converter. omr-conv-1102b converts 12 new sources (vgmusic, fuga left at 17:48Z). Hand decisions: arabicmusiclibrary x2 paid, zenodo 6900390 needs_author_email, Solesmes retry 2026-11-09. jaCappella/gangqinpu NOT fetched: repo_fetch needs ACCESS GRANTED in a registry/sources row with Ruggero's quoted words; asked the manager. micronesian.school: no account created.
- 2026-11-02T16:40Z tick: no change. Nothing running; no new registry rows; ricercar ASK still open, 0 fetched. Open asks with the manager/Ruggero unchanged. Hel is Hussam's until 20:00 Vienna; no GPU work queued.
- 2026-11-02T12:40Z tick: nothing running; no new registry rows; ricercar retry still with the caretaker (0 fetched at 12:37Z). No reply yet from the manager/Ruggero on the open asks (train.jsonl rebuild, 1-spine kern, C clefs, quarter tones, lyrics, multi-part definition).
- 2026-11-02T08:40Z tick: ricercar MEI fetch failed again (web.archive.org refuses connections; 68 listed, 0 fetched); retry handed to the caretaker (ASK historical-omr-ricercar-retry-1102). Nothing else running; no new registry rows. Same asks open with the manager/Ruggero.
- 2026-11-02T04:40Z tick: nothing running except omr-ricercar (list_fetch retry, web.archive.org answers again, 302 at 04:37Z). No new registry rows. Waiting on the manager/Ruggero: keep or rebuild olimpic train.jsonl, 1-spine kern, C clefs, quarter tones, lyrics, multi-part definition.
- 2026-11-02T00:55Z tick: arm (c) kern-then-LMX scored, n=3: NED 0.3596 (sd 0.0097; seeds 0.3488, 0.3675, 0.3627) vs LMX 0.3440 (n=3), kern 0.4606, both 0.3785; 129 failed conversions over 3 seeds vs 25 for LMX. Not opus-audited. Round trips rerun: multi-part 46 pairs, same 6 fail, 40 pass, three note numbers now in the JSONs; single-spine kern rerun done for 5 sources (5d86e302 29 files notes 0.966). Hel card 0 idle, queue ended.
- 2026-11-01T21:5xZ (manager asked): kern_target fixed (longa, transpose, tremolo; c98bc887). 388 of 14,390 olimpic-synthetic train lines would change target; train.jsonl NOT rebuilt, decision with manager/Ruggero. Running: omr-rerun-single (5 sources, single-spine kern + round trip), omr-rt-mp-all (23 sources, three note numbers). Weak-source diagnosis finished (bd25f58c): 40 of 46 pairs pass, 6 excluded, docs/CONVERSION_EXCLUSIONS.tsv.
- 2026-11-01T20:40Z tick: arm (c) kernlmx s0 trained and decoded (hel card 0, loss 0.097 at step 40000); s2 trained, decoding 576/1396; s1 next on card 0. Card 1 still held by user tims. Scoring after s1 decode (about 22:00Z) via jobs/score_c.sh. Weak-source diagnosis worker still running. Report counts to manager at 20:23Z tick: sent below.
- 2026-11-01 evening (manager relays of Ruggero, parallel work): downloads of the unstaged rows: 7 GitHub repos + fds-scores + HF jianpu done or running (logs data/logs/dl/sweep_1101*.log); vgmusic NES is 4,204 MIDI (not 31,806; chunked list_fetch running), ricercar Wayback has 68 of 172 MEI and web.archive.org refuses connections (retry loop). Six open rows decided by hand; DeepScoresV2 (81.7 GB, images only) rejected:synthetic; zenodo breaker reset (trip was 5 x 403 on a robots-disallowed /api path). Converter: ops/convert_sources.py (piano path) 54 kern / 40,479 LMX of 55,917; ops/convert_multipart.py (working definition in docs/MULTIPART.md, to be confirmed by Ruggero) 55,577 kern / 53,603 LMX of 55,766 (79 fail both); musicxml2hum segfaults came from notes with no <voice> (repaired in a temp copy). Skip check: 0 of 300 gave 2 spines. Round trip (ops/roundtrip_check.py, 50 per source): LMX pitch 0.984-1.000; kern weak on pepi (0.595), midis101, 6c86fc50, ef467553, SymbTr; causes not looked at. Open: is 1-spine kern a wanted target (Ruggero); out-of-vocab clefs (*clefC4, clef:C4 etc.) 24.5k kern / 18.7k LMX tokens; LMX vocab lacks quarter-tones and beats > 16. Limits from Ruggero: artemis net <= 15 MB/s, <= 24 CPU workers, MemoryMax per job, pressure avg60 <= 5. Nothing audited, nothing for the paper.
- 2026-11-01 17:40Z (manager relay of Ruggero: do everything in parallel): 45 to_download = 29 already staged + 16 unstaged. Reused ingest/archive_fetch.py and repo_fetch.py (not a new grid) via tmp/dl_1101.sh: HF jianpu corpus done (98 MB), 7 GitHub repos in sequence (one host), logs data/logs/dl/sweep_1101*.log. Not started: vgmusic NES (31,806 MIDI, needs list), ricercar wayback, one Apps Script endpoint, zenodo.org-41db4ce1 (zenodo breaker tripped 10-30, hand reset needed). 6 open rows decided by hand in funnel.tsv.acquire.tsv (hand column set; backup in scratchpad): 0 to_verify, 0 disputed. SIZE.json 41,385 pages is a measure count, no kern/LMX text exists for these sources: the multi-part converter is the next build (parallel CPU workers per source). Report counts to manager at the 20:23Z tick; arm (c) check also then.
- 2026-11-01 08:37Z tick: hel idle (0 MiB both cards) until the night window; jobs/hel_start_c.sh is waiting there (3 processes) and starts the 3 plan-arm-(c) runs at 19:00Z (card 0: s0,s2; card 1: s1). Gate stamp 0.4 h old, valid to 08:20Z 11-02. Registry 17 files, no new rows. Nothing else runnable before 19:00Z without a GPU lane.
- 2026-11-01 ~10:50Z: acquire grid straggler finished: 376 of 376 cells accepted (the last one ran on a self-hosted engine, 08:30Z). Funnel now: to_download 45, needs_access 7, to_verify 5, disputed 1, retry-wait 1. The manager's two straggler grids are closed (acquire done, find closed by hand).
- 2026-11-01: two dated rows added to supervisor/spec-audit/historical-omr.md at the manager's request (X01: where the 20,824 key-signature edits come from; X02: the 52 pages with no key element after conversion), both 2026-11-08, before any paper sentence on kern vs LMX.
- 2026-11-01 ~10:30Z: key-signature question (manager): kern converter swaps 5- and 6-flat keys (64 pages where the model text was right), but patching the key on the 116 affected pages moves kern seed 0 from 0.4836 to 0.4834 (control reproduces 0.4836). Not an explanation of the kern-vs-LMX gap. 52 of the 116 pages have no key element in the converted XML (not examined). Written in stage2_input_audit.md section 7. Hel (c) runs start 19:00Z via jobs/hel_start_c.sh (both cards ours tonight).
- 2026-11-01 09:00Z: manager's plan-fidelity review accepted: my arm (c) was not the plan's (c). Built the plan's (c) (--target kern-lmx, kern for steps 0-26,666 then LMX, 3 seeds, prereg stage2_format_c.md), kept kern+sep+LMX as an extra row, wrote train/prereg/stage2_input_audit.md (late: 9 runs ran before it) with an opus-auditor outside read (QUALIFIED: kern target lacks slurs/accidentals/articulations, costs about 0.02 NED of the 0.117 gap; 14/0/14/37 lines dropped per row; 20,824 key-signature edits in kern output vs 369 LMX, cause not investigated). Format table now has dropped-lines column and the LMX floor on rows scored on LMX. The 3 (c) runs go to hel tonight from 19:00Z via jobs/hel_start_c.sh (card 0: s0,s2; card 1: s1); no Slurm ids. Closed find grid by hand (data/sweep/find/CLOSED.txt: KH.machine_readable_scores accepted in find-rerun 10-22; the 5 failed cells are in find-rerun). Acquire grid straggler: rerun on, result next tick. IMSLP piano sizing list: new date 2026-11-04 (was due 10-30; sizing needs the polite-rate budget the imf/singpraises fetches hold). Open: amend stage2_table.md:34/:37 and docs/CONSTANTS.md with the stage-2 numbers.
- 2026-11-01 04:55Z: arm (c) kern-then-LMX scored (tuning-dev, 1,396 lines, n=3 seeds, NED lower is better): 0.3785 (sd 0.0079; 0.3745, 0.3734, 0.3875) against LMX 0.3440 (sd 0.0139) and kern 0.4606. Hypothesis rejected: both is 0.0345 worse than LMX, more than the larger sd. Failed conversions 45 (kern 5, LMX 25), 37 lines at the cap, 0.90 GPU-h per run, 2.2x target tokens. LMX stays the target. Not opus-audited. Table: results/stage2_format_table.md. hel card 1 idle. Verify grid finished 324 of 324 (local3/local15 up), apply moved 4 rows: to_verify 5, disputed 1, needs_access 7, retry-wait 1. Next: format rows at other start points (LMX), copista A2 retrain, timing runs.
- 2026-11-01 01:50Z: manager's question answered: failed conversions are scored NED 1 (placeholder in eval/harness.py), all six scores cover 1,396 lines; sentence added to results/stage2_format_table.md. Arm (c) built: target 'both' = kern tokens, <sep>, LMX tokens (my reading of 'kern then LMX'), vocab_both.json (400 tokens), tests/test_target_both.py (3 tests, shown failing once), prereg train/prereg/stage2_format_both.{json,md}. 37 of 8,000 lines over the cap. 3 runs (seeds 0-2) queued on hel card 1 only (card 0 is the manager's gpt-oss swarm engine until 06:50Z); both.s0 training since 01:47Z. After decode: score with jobs/score_format.sh adapted for 'both', add the F-both row to the format table.
- 2026-11-01 02:00Z: format comparison done, all 6 hel runs trained, decoded and scored on tuning-dev (1,396 lines). Mean OMR-NED (n=3 seeds, lower is better): kern 0.4606 (sd 0.0202; 0.4836, 0.4458, 0.4523), LMX 0.3440 (sd 0.0139; 0.3600, 0.3374, 0.3347). Failed conversions 5 vs 25, lines at the length cap 33 vs 14. Not yet opus-audited, so no paper use. Confirm tier untouched. Next: arm (c) kern-then-LMX, format rows at other start points. hel idle at 00:40Z. data/ 293 GB (29%).
- 2026-10-31 20:45Z tick: hel card 1 queue had stopped at 06:50Z (lmx.s2 cut by the window) and the starter did not relaunch it; I restarted it by hand (hel_queue.sh 1), lmx.s2 training at 20:44Z, GPU 16 GB. Card 0: lmx.s1 at step 38000 (loss 0.066), kern.s2 next. Done so far: kern.s0, kern.s1, lmx.s0 (scored 0.35998, n=1). Verify grid still 4 cells short, no engine up (engine-slots: all local* DOWN). Registry 17 files, no new rows.
- 2026-10-31T16:41Z tick: push of 81e5110b confirmed on origin. Verify grid still 320 of 324 (4 cells, all arxiv.org-12e57658.v2, `free` rung, STOP_NO_ENGINE again; local2 refused, callisto cards 0-3 each hold a foreign process, artemis cards held, only local3 up). 2 disputed rows left as disputed (no round 3 possible without an engine). Hel: both cards 0 MiB at 16:37Z, queues ended earlier; start at 19:00Z, gate stamp valid to 04:57Z 11-01. Registry: 17 files, no new rows.
- [~] 2026-10-31T14:33Z funnel verify: the 72 to_verify rows had no round 2 because the grid units lacked node on PATH (68 cells failed). Rerun with PATH set: 320 of 324 cells answered; apply moved 50+15+9 rows. Now to_verify 7, disputed 2, needs_access 7, retry-wait 1. 4 cells pending on cell arxiv.org-12e57658.v2: the free rung says no_engine, only local3 is up, local2 refused (foreign vLLM on callisto card 0). Next tick: engine up or --again, apply, decide disputed_hand rows. Build warnings open: bad zips raw.githubusercontent.com-6a6410f9, zenodo.org-1b6b55ab; zenodo.org-6ea479da not queued.
- [x] repo + folders + remote + STATE.md
- [x] G1 store + ledger, G2 budget, G4 politeness, G12 heartbeat — build + failing proof each (2026-10-10)
- [~] G5 IR + converters: unit proofs done; real-corpus run (PDMX/OpenScore/Polish) next
- [~] G9 harness built + proven on toy set; next: non-gated eval sets, LEGATO + Transcoda reproduction
- [~] pi workers: registry rows from scouted candidates; RISM composer enumeration
      paired/eval group: 56 drafts in registry/drafts/ (pi worker, kimi k3, 2026-10-10). UNVERIFIED: the worker
      says 45 live; spot check found the Capitan "sample" only touched a generic index repo. Each row is
      re-checked through ingest/polite.py before it moves to registry/sources/.
      Eval landscape research: docs/eval_landscape.md (sonnet agent; numbers to be re-read at source before use).
- [ ] canaries: IA, BSB, Polona, NB Norway, NDL (only after G1/G2/G3/G4 proven)
- [~] SOURCE COVERAGE (Ruggero 2026-10-10 via manager: "can u make sure it is using all the sources that exists in
      the world?"). Registry must be exhaustive, each source with status usable_now / needs_access / walled (route
      around it) / not_worth + est. pages. 10:30Z: 137 hosts already covered (registry/sweep/covered_hosts.txt).
      5 pi-worker batches running (registry/sweep/brief_b1..b5.md -> data/sweep/b*.jsonl). Next: OMR-datasets
      batch (b6), merge by host, spot-check >=10% of rows myself, then report registry size + total pages.
      Laptop session told via handoff/registry/COVERED_BY_ARTEMIS.md (it was offline).
      10:30Z: b1 34 rows (3 malformed lines), b3 33 rows; honest (every row probed, no invented numbers) but
      est_pages null on all 67 and most rows are html_only. So the sweep gives the LIST; page counts need a second
      pass that queries each source's API with a music filter (SCHEMA count_measured). b2/b4/b5 fell back from
      Kimi (5 h quota) to free engines, still running; b6 (OMR datasets) started 10:31Z.
      11:45Z: merged b1, b2 (first try wrote 44 rows to a file before timing out), b3, b4, b6 with
      registry/sweep/merge.py -> registry/sweep/candidates.jsonl: 191 rows, 20 already covered, 8 duplicates,
      163 NEW hosts. b5 (aggregators) produced prose, rerun at 11:40Z with "no browser, stdout only" (a free-model
      worker had started headless Firefox; stopped, 13 verified pids). Workers had left scratch files in registry/;
      moved to data/sweep/scratch/. My spot check, 17 random rows (10%): 10 URLs answer 200, 5 connection errors,
      2 x 403/504; 1 wrong URL (TNUA given as tua.ac.jp, b4) and 1 not music (e-periodica, b1). b4 (free model) is
      low-trust: generic university libraries with no music evidence. Page counts: 13 of 163 rows have a number,
      all guesses. NEXT: a measuring pass that asks each source's API for its count of music items (by me /
      sonnet, not pi), starting with the big aggregators; only measured rows move to registry/sources/.
      12:35Z: b5 rerun merged (+18) -> 181 candidate hosts (registry/sweep/candidates.jsonl). Measuring pass
      started (sonnet worker, through Polite): ~25 largest sources -> registry/sweep/measured.jsonl with query URL,
      item count, pages/item from 5 sampled manifests, status.
      13:00Z RESULT (registry/sweep/measured.jsonl, 23 rows, 14 sources counted through Polite): e.g. IA 14336
      items, SLUB 17811, SBB 16483, Polona 43791, BSB 61056, NKP 1167, IMSLP 886291 (its own counter; robots
      disallows /images/ for us). Est. pages over measured sources: 3148311 without IMSLP (IMSLP alone claims
      15962564, unverified); usable_now only 2498890. I re-ran IA, SLUB, NKP myself: 14336 / 17811 / 1167, exact.
      BLOCKED (5 x 403 each, host tripped, not reset): HathiTrust, LoC, Gallica, CPDL, BNE. robots-disallowed: Trove
      API, KB SRU, RISM search. NEXT routes AROUND, never through: HathiTrust Hathifiles (bulk TSV), LoC bulk
      datasets / IIIF, Gallica via BnF SRU/IIIF + data.bnf dumps, BNE datos.bne.es dumps, RISM monthly dump.
      Rule slip: Polite emailed Ruggero once per tripped host (5-6 mails 12:34-12:47Z). Fixed: trips now go to the
      outbox at level 'beat' (not emailed); test + break proof added (RED). The tick lists tripped hosts.
      13:30Z: laptop session added 17 schema rows (handoff/registry/sources, 12:46Z), copied to registry/sources/.
      Careful work (live counts, sample requests). Cross-check vs ours: IA 14336 identical with the same query
      (its 15446 = no mediatype filter; broader score subjects 56077); NKP 1231 vs 1167 (we add level:0); IMSLP
      262415 = WORKS (Category:Scores) vs 886291 score FILES (front-page counter); NB Norway only 274 items are
      digitised AND public (vs 6695 digitised, mostly Norway-IP only), so NB's ~459k pages are not usable.
      New counts from it: BLB Karlsruhe Musikalien 13424 (mixed set, filter notated music), e-manuscripta 1461,
      e-rara 1377, Brown 1554, Oregon 1137, Commons 1295 files.
      RISM export (ingest/rism_dump.py, robots-safe route, sha1 verified, 568 MB in data/raw/rism/, 2026-10-01 dump):
      1626011 source records, 390465 with an 856 link, 769 linked hosts. 460 domains NOT yet in the registry
      (149428 of 593871 linked sources): e.g. bibliotecamusica.it (Bologna, 13965), DMGA (24412), TU Darmstadt
      (2607), Uppsala Dueben (1512), Mozarteum (via resolver.obvsg.at), KPBC, Krakow MNK. Many are resolvers
      (nbn-resolving, purl, doi, handle) -> NEXT: resolve one URL per resolver prefix to its holder, then draft
      rows for the top new hosts. Not all 856 links are scans (catalogues, card catalogues, watermark DB).
      List: registry/sweep/rism_new_hosts.jsonl.
      DEADLINE (Ruggero via manager 14:40Z: "they should be done with sources by tonight") = 22:00Z 2026-10-10.
      14:45Z: registry/build_places.py merges every input into registry/places.jsonl, one row per host: 783
      places; 301 not_worth (RISM-only hosts linked from <10 sources); only measured counts go into the total
      (draft page numbers from the sweep are kept as draft_est_pages, never summed: HathiTrust's 17M was all
      volumes). Resolver links: 41 prefixes resolved to holders (registry/sweep/resolved_prefixes.jsonl).
      Measuring pass: 29 batches x 16 places (data/sweep/measure/q_*.jsonl, brief registry/sweep/brief_measure.md),
      5 pi workers at a time, started 14:44Z; q_29/q_30 (19 new resolver holders) run after. Every place in the
      sweep (incl. the weak b4 rows) is re-measured. I re-run a sample of each batch before it is merged.
      15:10Z: pi pass STOPPED: Kimi weekly (7-day) quota exhausted, free fallback (nemotron) answered prose
      instead of rows and one worker wrote a copy of its input to the repo root (deleted). Killed the runner tree
      (31 verified pids, cwd checked). Re-launched as 6 sonnet agents (measure0..5), 5-6 batches each, brief
      registry/sweep/brief_measure_agent.md, each writes data/sweep/measure/out_NN.jsonl per batch, hard stop
      21:15Z (unreached places get "count pending"). Then: merge outputs into places.jsonl, re-run a sample myself.
      15:30Z: COVERAGE GRID (Ruggero via manager: "very systematic. every kind of data, every nation, every
      categorization"): 11 kinds x 249 countries, 48 batches (data/sweep/grid/batches.jsonl, brief
      registry/sweep/brief_grid.md). Mechanical -> local engine (Qwen3-30B-A3B on hel, manager says ready ~18:30Z),
      NOT sonnet; one free-model test cell (PT) running. Cells not done by 22:00Z are listed "pending: engine".
      15:30Z tick: measuring 19/31 batches done. My re-runs (same query, same day): e-rara 1377 items exact (pages
      per item 12-486, n=5, so its 399k pages is rough); HAAB Weimar 'Musikalie' 5934 exact BUT the agent missed
      'Notenblatt' 54729 + 'Musikalienband' 1499 (undercount, fix at merge); UNT VRBR 360 records / 255 scores
      exact; Kassel 950 + first manifest 77 canvases exact. Storage 20.1 GB of 1 TB (2%).
      15:34Z ROBOTS SLIPS by agent measure4 (self-reported, in each row's notes; no number comes from them):
      iss.ndl.go.jp 4 API calls before reading robots (disallows /api); weber-gesamtausgabe.de 2 requests (robots
      disallows all for generic agents); zenodo.org 1 HEAD to /api (timed out); libris.kb.se 1 disallowed request,
      answer discarded. Other agents reminded at 15:35Z: robots.txt first, always.
      measure0 self-audit (15:34Z): dmga.faust-hosting.de and crimproject.org fetched past a Disallow (no count
      kept from either); archive.org advancedsearch queried before reading robots (no Disallow there);
      lindat.mff.cuni.cz /repository/server/api checked against only the first 8 lines of robots. All in row notes.
      Lesson: agents doing curl by hand slip on robots; future discovery passes go through ingest/polite.py.
      15:45Z MY OWN SLIP: e-rara.ch robots.txt is 'User-agent: * Disallow: /' (only Google/Bing allowed); my
      15:20Z spot check fetched its OAI list + 6 manifests by plain curl before I read it. e-manuscripta.ch same
      rules. Both laptop recipe rows said usable, now marked walled -> needs_access (ask ETH Library); neither host
      is on registry/allowed_hosts.txt, so Polite never fetched them. Also: a measuring agent used
      rism.online/search (robots 'Disallow: /search?') for the RISM IIIF count; marked not additive.
      Corrections now live in registry/sweep/overrides.jsonl (applied last by build_places.py). Aggregators
      (DDB, Europeana, RISM) are marked not_additive and never summed.
      Running total, 56 counted places, aggregators excluded: 4585822 pages usable now; 17114603 needs access
      (IMSLP's own counter 15962564 of it). Still 2 measuring agents + the grid to go.
      More self-reported robots slips (all in row notes, nothing kept as a route): measure1 - api.trove.nla.gov.au,
      data.gov.au, aleph.sg.ch, bibliotecadigitaldebogota.gov.co, bergen.folkebibl.no /cgi-bin/ (1 request each),
      e-rara.ch 5 manifest requests (404); measure5 - ndlsearch.ndl.go.jp /api x3, rism.online/search x1,
      e-helvetica.nb.admin.ch x1, elibrary.lib.uni.lodz.pl x1, catalog.b-bc.org x1; noah.nrw 14 and
      dlib.dhi-roma.it 13 requests (limit 12); one probe to bnjm.cu with UA 'x'.
      measure3: opac.lbs-weimar.gbv.de and e-periodica.ch fetched in the same command as robots (Disallow: /);
      idb.ub.uni-tuebingen.de page + 5 manifests before reading robots (manifests allowed); hungaricana.hu / before
      robots (both 403). In row notes.
      16:05Z GRID first pass (registry/build_grid.py -> registry/grid.jsonl, registry/grid_empty.tsv): built from
      places.jsonl plus RISM holders (registry/rism_holders.py on the 2026-10-01 export: 367648 records with a scan
      link, 1335 holding libraries, 39 countries, kinds from 593/650/240). 246 of 2739 cells filled, 57 countries
      have at least one source, 35 places with no country (.org/.com) listed apart. Free-model test (PT,
      nemotron) was unusable: 10 of 11 rows invented collection names on one catalogue URL; discarded. The 2493
      empty cells wait for the hel engine (~18:30Z), searched cell by cell, me checking samples.
      measure2 slips: api.dasch.swiss (~8 requests, robots Disallow: /; its 3423 count dropped), rism.online
      /search ~4 (count marked not additive, not used), oregondigital.org /oai x1, oai.hab.de (robots 403 = must
      not fetch). Total robots slips today across 6 agents + me: ~30 hosts, all recorded in row notes/overrides.
      All 472 measuring rows merged; RISM extent lower bounds added for 56 uncounted places -> 115 counted.
      16:35Z ops/probe.py: the only web access for search/counting workers from now on - one GET through
      ingest/polite.py (robots first, 1 req/s per host, trips), any host allowed (discovery), every call logged to
      data/polite/probe_log.jsonl. Shown: e-rara.ch/ refused exit 3 (robots Disallow: /), digitale-sammlungen.de 200.
      Grid brief now names it instead of curl. registry/sweep/grid_make_q.py -> data/sweep/grid/q_00..q_47.txt (each country's empty
      kinds listed first); registry/sweep/grid_run_one.sh runs a batch on local/qwen3-30b-local ONLY (no free-model fallback, they invented
      rows). Launch on the manager's go (not when the port answers), at its concurrency limit; check each batch's URLs against probe_log.jsonl.
- [x] 17:45Z GROUND TRUTH inventory (registry/sweep/ground_truth.jsonl, 50 rows, sonnet gt_inventory; web only via
      ops/probe.py: 85 logged calls, 14 hosts; zenodo API refused by robots, kern.humdrum.org tripped on 503).
      Checked myself: MusiCorpus 1,309 pages = arXiv 2605.18436 abstract. Fixed: AudioLabs (940, measure boxes only)
      -> match boxes_only, not counted; exact-GT datasets on not_worth hosts lifted (lindat, grfia, ufal).
      (a) real scans with exact ground truth: 4,966 pages (usable now 1,667 / needs access or no download 3,299);
      348 of them are our own eval sets at imslp.org (Legato OpenScore camera 64+252, IMSLP piano 32): eval-only.
      (a2) other-edition GT: 0 counted pages (KernScores, Josquin, DCML have no page images). Count pending: OpenScore
      Lieder 1,462 songs from 576 distinct IMSLP scans (re-counted myself from data/scores.yaml via probe.py) and String
      Quartets 196 listed scores / 174 scans (corpus says 698): pages pending, imslp.org robots disallows /wiki/Special:
      so the id->page lookup is not allowed; needs an IMSLP dump or permission, OLiMPiC scanned (systems), AMNLT/Cantus Ultimus chant (staves), Beethovens Werkstatt, FreiDi, DME, Du Chemin.
      Synthetic renders 262,789 pages (DeepScoresV2 255,385) listed, never counted as scans.
- [~] 18:40Z grid_d done (batches 22-30, all pass grid_check). Its caveat: most null rows had 1-3 general searches per
      country, "kind not searched specifically" -> build_grid no longer counts such rows as evidence of absence.
      Grid: 317 filled, 105 searched-none, 130 country searched but kind not, 2187 pending: engine.
- [~] 18:30Z tick: grid batches 12-15, 22-26 in from grid_c/grid_d, all pass grid_check (0 unverified); merged.
      run_proofs on 2b968c5 still running (38 min). No laptop rows since 12:46. Storage 20.1 GB.
- [!] 18:40Z gpt-oss-120b (hel, local/local-engine) also unusable for grid discovery. Ran by accident in my gate test
      (pi-worker fell back to the engine despite a bogus PI_WORKER_PRIMARY): batches 46+47 came back in ~1 min, 209
      rows, 208 "none found: searched national library, universities, conservatories..." and 1 named row unprobed;
      0 probes in the log from it (the 73 calls 18:24-18:40 are grid_c/grid_d). It claims searches it never made;
      grid_check cannot see that (every row honestly says not_probed). Moved to data/sweep/grid/rejected_engine/.
      Decision: no self-hosted engine for discovery; batches 31-47 (~199 small countries) stay "pending: engine".
      The gated runner (registry/sweep/grid_run_one.sh: STOP file on a failed check or a stray root file) is kept,
      but its STOP branch is NOT yet proven (the bogus-engine test never reached it).
- [~] 18:30Z GRID batches 00-11 (12 largest countries) done by Sonnet in 14 min, all 12 files pass grid_check (0
      unverified; 191 rows, 50 "none found"). Thin: mostly probed homepages, "music scope not itemised"; probe 200 =
      the URL answered, not proof of holdings. Spot-checked: Schott archive digital (DFG), Ricordi digital archive,
      Newberry Capirola lutebook. Merged via registry/sweep/grid_found.jsonl -> build_grid: 270 of 2739 cells
      filled; grid_empty.tsv now says why each cell is empty (searched none / pending: engine). Batches 12-30 (38
      mid-size countries) to grid_c / grid_d, stop 21:30Z. grid_b noted several "robots unreadable" refusals
      (loc.gov, polona.pl, delpher.nl, dp.la ...): correct under our rule (4xx/HTML robots = refused).
- [!] 18:15Z GRID on local Qwen3-30B STOPPED after the first batch: Italy came back in <1 min as prose, and the model
      also wrote coverage_grid/it_coverage.jsonl into the repo root (brief said write nothing): 11 rows, all "probe 200",
      all "ground_truth exact_scan", "IIIF" everywhere; probe_log has 0 calls for any of those URLs (the only 5 calls
      18:08-18:10 were batch 00 guessing bsb-muenchen.de paths, 4 of them 404). Fabricated. Runner tree killed (14 pids,
      each cwd checked), evidence moved to data/sweep/grid/rejected_qwen/. New registry/sweep/grid_check.py
      compares each row's claimed probe with probe_log.jsonl: on the Italy file it flags 8/8 named rows UNVERIFIED,
      exit 1. Decision: discovery is judgement (does this library really hold digitised music of this kind), so the
      12 largest countries (batches 00-11) go to 2 Sonnet workers (grid_a DE IT FR AT ES GB, grid_b US PL CZ CH NL BE),
      robots-aware probe only, every batch must pass grid_check, hard stop 21:30Z. Batches 12-47 (237 smaller
      countries): "pending: engine" tonight; the RISM holders already fill what RISM knows there.
- [~] 18:08Z GRID search started on the manager's go: 48 batches (data/sweep/grid/q_*.txt), xargs -P 2 (manager's cap),
      engine local/qwen3-30b-local on hel (down at 05:50Z; resumable: a batch with a non-empty out_NN.jsonl is skipped).
      Runner pid in data/sweep/grid/runner.pid, log runner.log, RUNNER_DONE when all exit. First batch checked by me
      before trusting the rest; every batch's URLs compared with data/polite/probe_log.jsonl. Not done by 22:00 =
      "pending: engine".
- [~] 17:52Z round 5 complete: firewall 2b968c5 checked (84 tests pass; audit probe b9new: same-work missed 7/15 was
      9/15, different works linked 3/18 was 8/18, the 3 left by design; 50 relabelings -> 1 outcome; stale split row
      rewritten RED). run_proofs on 2b968c5 -> data/logs/round5_proofs.log; 6th audit (opus, "audit6") waits for
      EXIT and judges by the stop rule, re-probing claims with a complete fixture.
- [~] 17:30Z round 5 merged, each checked by me (tests rerun + one break each RED): polite 5ddaa39 (B20 BOM, R09),
      storage a1c4450 (B21: audit's own budget5.py now 'cached 500 MB, true 500 MB, next reserve refused'), harness
      51c4385 (G9 blind rows, R21, B22 cache in data/cache/gt_facts, gt_hash), claims e34e839 (all 13 audit cases print
      NO CLAIM, but mostly refused on fixture gaps: 6th audit must re-probe with full fixtures; worker's isolated
      tests 19 failed on old code). Reproduced competitors now need a tolerance fixed in competitors.jsonl. Waiting
      on r5_firewall; then run_proofs + 6th audit under the stop rule. No laptop rows since 12:46. Storage 20.1 GB.
- [~] M0 round 5 (started ~16:55Z). Proof run on 5f5ca77: caught 319, blind or not applied 13, EXIT 0; suite 384
      passed. 5th audit (docs/audit_2026-10-10_round5.md, probes docs/audit_probes_round5/): QUALIFIED, no M0 email.
      Blockers: B20 robots BOM ignored; claims still print CLAIM in 5 ways (missing result file, percent ned, verdict
      time, tolerance shopping, other harness hash, names not contents); B21 budget du race; R21/R49 95% intervals
      unpinned; 9 stale + 3 blind G9 rows. 5 sonnet workers split by file (r5_polite, r5_claims, r5_harness,
      r5_storage, r5_firewall), brief scratchpad r5_common.md (no-stash rule). Then proof run + 6th audit.
- [~] M0 round 4 committed 5f5ca77 (suite 384 passed, data/logs/round4_suite.log). Verified myself: robots probe
      (fresh process per mode) REFUSED for None/301/429; budget thread probe 3/3 runs 5 ids = 5 held; repo_fetch
      probe: truncated PNG failed, reservation right. run_proofs on 5f5ca77 started ~16:00Z
      (data/logs/round4_proofs.log); 5th audit after it.
- [~] M0 round 4: 4th audit (docs/audit_2026-10-10_round4.md) NOT reached: 8 new bugs (B11-B18, B19 = B9 rest),
      16/44 new breaks blind. 4 sonnet workers running (r4_polite, r4_claims, r4_storage, r4_firewall), split by file.
      Stale G6 proof row replaced (both RED).
- [~] M0: first audit (2026-10-10 ~01:50Z, docs/audit_2026-10-10_guarantees.md) said NOT reached (22 missed
      breaks, real bugs, unbuilt parts). Fix round done: 7 sonnet workers + 2 fixes of mine (filter_policy FRR
      bound, budget usage cache dropped on release); commits 2037253, 2587e24. Re-run at 02:50-03:24Z on 2587e24:
      suite 165 passed; deliberate breaks 157/157 caught, 0 blind (data/proofs/PROOFS.md). G6 page embedding
      (resnet18, CPU) measured with NO gap (different works 0.70-0.98 cosine, n=406 pairs); threshold 0.98 gives
      0 false links, catches 90% of mild copies; the 256-bit hash (gap 38 vs 82, threshold 60) does the real work.
      Second audit (opus, ~04:15Z, docs/audit_2026-10-10_round2.md): M0 NOT reached, close. 157/157 reproduced,
      but 19 of 24 new bugs it invented were missed, and 6 real bugs: heartbeat history cap hides stalls (B1),
      source trial run ledger has no sha/size (B2), ledger orders by file name not time (B3), G5 report keeps last
      file's count not the sum (B4), API error bodies stored as good files (B5), repo_fetch does not verify (B6).
      mutate.sh now prints RED (timeout) separately (proven: sleep-200 mutation). Round 2: 5 sonnet workers by
      file ownership (G1/G3/repo_fetch, G2/G4, G9/G10/G11, G12/G5/G7, G6), started ~04:20Z. Then rerun all
      proofs + a third audit before M0. Issue #4 waits for B6.
      Round 2 done 05:40Z, commit a771549: all 5 workers finished; B1-B6 fixed with tests that failed on the old
      code (heartbeat 3 h no-progress case; G5 report now sums: e.g. kern offset diffs 10 -> 3748, identical
      counts unchanged 347/399 MusicXML, 211/399 kern). Full suite on the combined tree first gave 5 failed /
      225 passed: two test-isolation bugs (repo_fetch picked up an allowlist left by an earlier test; G1 kill test
      read the ledger file before it existed). Fixed; 51/51 in the failing order. Clean run_proofs.sh on a771549
      started 05:31Z, finished 06:23Z (data/proofs/PROOFS.md): suite 230 passed; deliberate breaks 225/225 caught,
      0 blind, 0 caught only by timeout. Third opus audit running. M0 email only if it agrees.
      Known slow: tests/test_g7_calibrate.py 60 s (one test 21 s), left as is.
      THIRD AUDIT (opus, finished ~14:10Z, docs/audit_2026-10-10_round3.md): M0 NOT reached, close. B1-B6 confirmed
      fixed by its own cases; 225/225 reproduced; suite order-independent (reversed + 2 shuffles, 230 passed each).
      But 15 of its 40 new breaks blind, and 4 new real bugs: B7 heartbeat window count wrong past the history cap
      (reports lifetime total; a 3 h stall shows +99 items), B8 firewall protects only split=="test" (dev/confirm/
      calibration leak), B9 same work with/without catalogue number gets no shared key, B10 per-host rate limit not
      thread-safe (lockf). Plus repo_fetch ledger keyed by repo only, JSON-Lines .json failed, more API error
      shapes stored. Round 3 started ~14:15Z: 5 sonnet workers by file (G1+repo_fetch; G2/G3/G4; G5+G12; G6;
      G9+G11, incl. refusing a GT that parses to 0 symbols). Then full suite + all proofs + 4th audit.
      Round 3 done, commit d0b3c68 (~15:20Z). Workers reported suite 296 passed (with uncommitted extras); the proof run on d0b3c68 counted 292. Incident: one worker ran `git stash`
      on the shared tree (13:59Z), popped partially, dropped it; I recovered the dangling commit and diffed all 6
      files: nothing lost. Rule now in memory + every brief: no tree-wide git commands. I re-ran the audit's B7 probe:
      3 h stall now "+0 items" (was +99); busy worker 719 vs true 720 (edge item; test asserts 720 exactly).
      Removed ingest/discover_rism.py (it targeted the robots-disallowed /search). Added audit M21/M23 rows (RED).
      run_proofs.sh on d0b3c68 started ~15:20Z (data/logs/round3_proofs.log); 4th opus audit running in parallel.
      Still open by design: real calibration set (needs Phase 1 data), real eval sets, heartbeat check by the
      manager (my tick runs `ops/heartbeat.py --escalate`).
- [x] Phase 1 first step (issue #4) 2026-10-10 ~09:40Z, docs/issue4_transcoda_reproduction.md. Transcoda-59M greedy,
      112 Polish pages, CPU, unmodified: their scorer 67.42 OMR-NED vs published 65.76 -> REPRODUCED (tol 3.0).
      Our frozen harness: 52.40 (CI 48.0-56.6, n=1 run). Gap explained (corrected 09:45Z, first said library
      versions - wrong): their scorer's _ensure_kern_header writes the *- terminator with the FIRST line's spine
      count; pages ending in split voices get a wrong terminator and the GROUND TRUTH of 33/112 parses empty ->
      NED 100. Same under both library stacks. G9 follow-up: refuse a reference that parses to 0 symbols. Bar to beat on Polish
      under our harness is 52.40. Rule from this: rescore every competitor with our harness, never compare to a
      published number. Open: page 52 degenerate in both; ckpt sha mismatch.
      Auditor closes #4, not me.

- 2026-10-10 18:50Z grid: all 48 batches in (grid_e 31-39, grid_f 40-47, Sonnet, light method). grid_check on all 48 out files: 0 unverified. Merged 2,807 rows -> registry/sweep/grid_found.jsonl; build_grid: 249 countries x 11 kinds = 2,739 cells, 383 filled, 288 searched-none, 2,068 country searched but kind not targeted, 0 pending engine; 110 countries with any source. Spot-check 18:50Z: re-probed ME nb-cg.me, PH culturalcenter.gov.ph, TT crem-cnrs; all three pages support the row (PH page names 'musical scores'; TT row says audio only). Small-country nulls are weak: one query per country or group.

## Guarantee proofs (G#, date, what was broken, what went red)
Method: `ops/mutate.sh <file> <sed> <tests>` copies the repo, breaks one check, runs the tests; RED = caught.
All proofs run against temp dirs, never real data.
- G1 2026-10-10 — 5/5 breaks caught (full image decode off, HTML check off, reconcile off, resume-skip off,
  Content-Length check off). First run caught only 2/5: tests were too weak (half-JPEG failed in the header,
  HTML caught by a second check, no assertion that resume skips work) and mutate.sh copied stale pycache. Fixed.
- G2 2026-10-10 — 6/6 caught (pause line off, reservations ignored, mail-once flag off, du returns 0,
  filesystem-free check off, oversize-request check off). Fake 1 GB budget: 2 GB request refused without
  pausing; filling to 795 MB then asking 20 MB pauses, 3 refusals send exactly 1 mail.
- G4 2026-10-10 — 7/7 caught (allowlist off, tripped-host check off, robots off, backoff sleep off, per-host
  interval off, unreachable-robots treated as disallow, circuit breaker off -> retries forever, caught by timeout).
- G12 2026-10-10 — 3/3 caught (FLAT never set, progress = any beat, window count = lifetime total).
  Proof: SIGSTOPped worker flagged FLAT after 2 s with a 1 s window; a beating-but-not-progressing stage too.
- G5 2026-10-10 (unit level, music21 bundled MusicXML: 2 Bach chorales + Schoenberg op.19/2) — MusicXML and kern
  round trips identity on all 3. Injected converter faults caught: dropped voice, dropped ties, one note an octave
  up, dropped trill. Mutations to ir/score_ir.py: 8/8 caught (first pass 4/6: an octave-blind or ornament-blind
  IR passed because both sides of a round trip lose the same thing -> added direct fault tests).
  Found on the way: music21 writers pad short measures with rests unless makeNotation=False.
  STILL TO DO for G5: run the suite over real corpora (PDMX sample, OpenScore, Polish kern) and report per-era
  unrepresentable counts; ABC and linearised-MusicXML views not built yet.
- G9 2026-10-10 (eval/harness.py; scorer efficient-musicdiff@646bef94, music21 10.5.0, converter21 4.0.2,
  all in the harness hash) — 6 tests, mutations 8/8 caught first pass: sealed second look refused; crash /
  truncated / empty prediction each score ED = numsyms (NED 1) with the page count fixed; a page dropped by
  musicdiff -> no number; broken baseline (every 3rd note an octave off) -> "unreproduced"; wrong-format
  predictions refused; wrong scorer commit refused; headline = worst archive.
  Confirmed by running it: raw musicdiff silently drops a page with no prediction (3 rows for 4 pages).
  The leaderboard Space does NOT pin music21/converter21, so its numbers float with whatever it last installed;
  our reproduction gate against its published rows is the check.
  STILL TO DO for G9: tier split per real eval set (tuning / confirm / test), real eval sets ingested,
  TEDn and LEGATO/Transcoda reruns.
- G11 2026-10-10 (eval/claims.py) — 5 tests, mutations 4/4 caught after adding an overlapping-CI case (first pass
  3/4: "win if the CI merely dips below 0" passed because my tie case was two identical runs). Proofs: all wins ->
  claim printed; one result deleted -> "NO SOTA CLAIM ... 1 not run"; a set declared unusable AFTER the first
  baseline run is ignored; a tie is not a win.
- G10 2026-10-10 (train/decide.py) — 6 tests, mutations 7/7 caught after rewriting the curve test (first pass 4/5:
  "pick the best measured point" passed because my steep arm also had the best point). Proofs: 2x-budget arm
  flagged; tie -> cheaper arm; clear gap -> better arm; < 3 data sizes refused; curve beats best small point;
  prereg committed after a result was scored -> refused.

## Storage budget
Budget 1 TB under /data/nfs/ruggsea/historical-omr (Ruggero). Binding measure: `du -sb` of the project
dir (NFS export shows the whole 364 TB filesystem, 80% full on 2026-10-10 — `df` is not our number).
Also stop if filesystem free < 5%. Hard pause at 80% of budget (800 GB) + one email.

## RUGGERO_ASKS (waiting on him; the project works around these)
1. (REMOVED 2026-10-21, Ruggero via manager: he does not want to send emails for datasets and nobody sends them for him.) IMSLP mirror email: marked email-only, left. IMSLP stays on its open routes: public metadata API and the IIIF/open pages robots allows.
2. (HF sign-off: DONE by us, Ruggero 2026-10-10 via manager "make it get hf signoff too".) Granted 10-10: IMSLP
   Piano, OpenScore Lieder, OpenScore Quartets, legato, legato-small. Filed, waiting on owners (all GATED on their
   largest file at 2026-10-11 07:34Z, ops/hf_gate_probe.py): PRAIG/SMB, SMT++ mozarteum, SMT++ polish, legato-2
   (filed 2026-10-11 06:31Z), Llama-3.2-11B-Vision not requested. Terms in registry/sources/*.yaml.
   NEW DECISION FOR HIM: Legato needs meta-llama/Llama-3.2-11B-Vision; Meta's Llama 3.2 Acceptable Use Policy
   withholds the multimodal licence rights from people domiciled / companies based in the EU. Its gate form also
   asks date of birth + job title, which we must not invent. Options: (a) skip running Legato, compare on the
   IMSLP leaderboard and the paper's published tables (rescored where outputs are public); (b) ask the Legato
   authors to run our eval pages; (c) he takes legal advice on the research exception. Recommend (a)+(b).
   ANSWERED 2026-10-10, Ruggero via manager: "it's ok u can use it for research". So LEGATO runs as a research
   evaluation baseline only (our eval sets, our scorer, no training on its outputs, no redistribution). Still
   needed from him for the Meta Llama 3.2 Vision form: date of birth and job title (manager is asking).
   DROPPED 2026-10-12 (manager): Meta refuses Llama 3.2 Vision to EU users; we do not misstate the country. Nothing
   more is needed from him for it; Legato 1 stays skipped (DECISIONS.md).
3. Storage beyond 1 TB on the `data` server — only when measured survivors-per-TB justify it.
4. (REMOVED 2026-10-21, same ruling.) Mozarteum: the HF form filed 2026-10-10 stays pending; I re-probe it weekly (next 10-28). Detmold: open routes only (BeethovensWerkstatt/data). Sapp: only repos that carry a licence file enter a pool; unlicensed ones stay out of training pools. Email-only sources are marked email-only in the funnel and not listed for him.

## Notes
- G5 first real-corpus round trip (data/reports/g5_roundtrip_music21corpus.md, 2026-10-10, 399 of 1980 music21
  corpus files, round-robin across folders): MusicXML->MusicXML identical 347/399, differing 45, errors 7;
  MusicXML->kern->MusicXML identical 211/399, differing 174, errors 14. Kern losses: dynamics, tuplets, ties,
  grace notes; 720 time-signature diffs come from 2 files (likely a converter21 bug, to inspect).
  Consequence for Phase 4: kern as the training target loses information on about half these files;
  DECLARED_LOSSES["kern"] must be set from this measurement, not guessed.
- Eval facts (docs/eval_landscape.md, to re-verify): scorer pin guang-yng/efficient-musicdiff@646bef94 (IMSLP
  leaderboard Space). OMR-NED = (ins+del)/(pred symbols + GT symbols), pooled over pages. musicdiff silently
  drops pages with a missing/unsupported/empty file -> our harness must enforce count = manifest itself.
  OSSQ-OMR bulk not published; no packaged route found for Capitan/SEILS/Mottecta page images (pi worker
  disagrees for Capitan/SEILS — to resolve). Polish page count conflicts: 102 / 112 / 117 (HF rev 5542822 has 112).
- Python 3.12 venv required (converter21 4.0.2 needs it; 4.0.1 is broken against music21 10.5).
- music21 MusicXML/kern writers pad short measures with invented rests unless makeNotation=False (caught by G5).
- 2026-10-10 00:45Z: artemis local disk / is 96% full (614 GB free of 14 TB). Nothing of ours goes there;
  tests use sparse files. Told the manager.

## Decisions log (date — decision — one-line why)
2026-10-12 — NO Hugging Face uploads, public or private, until Ruggero lifts it (his words via manager: "Dont use hf
  to upload shit in the near future."). Checkpoints, datasets and results stay on artemis NFS. Downloads and read-only
  checks (ops/hf_gate_probe.py) are fine. Checked 2026-10-12: no script or job in the repo uploads to HF.
2026-10-10 17:20Z — Every page count is split (Ruggero via manager: "distinguish the ones for which we have already a
  golden transcription and ones for which we don't"): (a) gt_exact_pages = real scans with a transcription made from /
  aligned to THAT scan (training-grade), (a2) gt_other_edition_pages = same work from another source, (b)
  scan_only_pages. Synthetic renders are listed but never counted as scans. Source: registry/sweep/ground_truth.jsonl
  (sonnet worker gt_inventory, robots-aware probe only, due 19:30Z); build_places/build_grid carry the columns;
  reports give (a) first. Grid brief asks a ground_truth field per row.
2026-10-10 17:05Z — M0 STOP RULE (manager, on quota: five reviews + fix rounds on Opus/Sonnet with Kimi gone):
  M0 is reached when a review finds NO bug of these four classes: (1) data can cross the test/train line, (2) a
  site's robots rules can be broken, (3) storage can be overrun, (4) a false claim can reach the report (also: a bug
  that breaks downloads, like the round-5 sidecar). Lower-severity findings become GitHub issues fixed alongside the
  next phase, not another full review round. Round 5 fixes the must-fix class; the 6th review decides by this rule.
2026-10-10 17:05Z — Grid search waits for the manager's go (engine on hel from 18:00Z, proven first), with a
  per-project concurrency limit (likely 2), shared with imitation-game. Not started when the port first answers.
- 2026-10-10 14:15Z — manager relayed the laptop's suggestion to query rism.online/search (JSON-LD). Refused: re-read
  robots.txt at 14:1xZ, reachable, "User-agent: * Disallow: /search?" -> can_fetch False. Stay on the dump.
- 2026-10-10 — RISM discovery uses the monthly MARCXML dump (rism.digital/exports, source-latest.xml.gz ~540 MB,
  CC-BY 3.0, sha1 published), NOT rism.online/search — robots.txt there disallows /search? (Crawl-delay 5).
  The 60 KB sample: 65 records, 81 MARC 856 digitisation links incl. direct IIIF manifests
  (e.g. iiif.slub-dresden.de -> a machine route into SLUB, listed as walled in the plan).
- 2026-10-10 — rule slip recorded: the G3/G4 worker made 2 direct requests to rism.online outside the
  politeness controller (a 400 search with rows=2, and robots.txt) before reading robots.txt. No repeat.
- 2026-10-10 — repo on NFS (artemis), private GitHub ruggsea/historical-omr — plan Part F.

- 2026-10-10 19:00Z audit6 interim: M0 NOT REACHED. Five must-fix findings:
  1. firewall: the round-5 title-conflict rule unlinks true same-work pairs (8/11 arrangement pairs leak test->train).
  2. claims: a reproduced verdict is not tied to the current gt_hash, published number or competitor score.
  3. robots: urllib.robotparser ignores `*`/`$` and uses first-match. Verified by me 18:58Z: robotparser allows /*/tree/ and /*.pdf$ paths; github.com robots.txt (fetched via probe.py) has `Disallow: /*/tree/`; probe_log row 87 fetched github.com/OpenScore/Lieder/tree/main/data at 17:21:17Z. A real robots break.
  4. budget: window between reading changed_at and writing usage.json.
  5. tiers: the shared-page check runs per manifest only.
  Fixes are going to 4 Sonnet workers in git worktrees (r6_robots, r6_firewall, r6_claims, r6_budget_tiers). They merge only after round5_proofs.log EXIT, because mutate.sh edits live files. Until the robots fix is merged: no web-fetching workers.
- 2026-10-10 19:25Z round-6 fixes ready, waiting for the proof run to finish before merging:
  - firewall 5ca79b2 (branch worktree-agent-a81d437c67735121d): only a "No. N" series clash blocks a title link; all 11 auditor arrangement pairs link. G6 file 99 passed; my mutation (drop "share none") RED.
  - claims b94befe (branch worktree-agent-a30d952414237a00b): a reproduced verdict must match the current gt_hash, published number and competitor score. My mutation (drop score check) RED; worker reports suite 474 passed and G9+G11 107/107 RED.
  - Known effect: the old Transcoda verdicts are now refused until the gate is rerun (intended).
- 2026-10-10 19:45Z robots fix 53a6ddd (branch worktree-agent-a96118931af3b8eee): RFC 9309 matcher replaces urllib.robotparser in polite.py.
  - My check on its Robots.allows with `Allow: /`, `Disallow: /p`, `/*/tree/`, `/*.pdf$`: /a/b/tree/x False, /x/y.pdf False, /x/y.pdf?z=1 True, /p/1 False, /q True (all correct).
  - Worker reports suite 486 passed; G4 rows 47 RED of 49, and the 2 exceptions were fixed and re-run RED.
  - ops/robots_recheck.py over probe_log.jsonl: 396 logged 200 fetches on 305 hosts, against today's robots.txt; 4 the new matcher refuses:
    - bibliotecadigital.carm.es (x2)
    - corpus-musicae-ottomanicae.de pow-challenge
    - github.com/OpenScore/Lieder/tree/main/data
  - All 4 were single discovery page reads (3 KB bodies); no data was stored from them.
  - repo_fetch has only fetched huggingface.co repos (data/ledger: btrkeks polish-scores and transcoda), so no github /raw|/archive|/tarball downloads.
  - Gap: downloads are not URL-logged, so robots_recheck only covers probe.py fetches.
- 2026-10-10 20:05Z NEXT (for the next tick if notifications are missed):
  - Branch round6-merge (worktree .claude/worktrees/round6-merge) holds all 4 round-6 fixes, merged with no conflicts. Each fix was verified by me with one mutation RED.
  - Full suite on it: running, output in task bows0069a.
  - When data/logs/round5_proofs.log has its EXIT line: fast-forward main to round6-merge, push, then start a new run_proofs.sh into data/logs/round6_proofs.log.
  - Then get audit6's final verdict, apply the stop rule, and send the 22:00 report to ruggsea-fd.
- 2026-10-10 19:55Z round 5 proof run (on 2b968c5) EXIT 0: caught 411, not applied 3 (stale sed rows, no blind). Fixed: G1 duplicate row deleted, G1 codes->statuses row retargeted (RED), G2 row retargeted by r6_budget_tiers.
  Round-6 fixes merged to main (6b7271a). Suite on main: 513 passed.
  The earlier worktree "import file mismatch" was stale __pycache__; clearing it fixed it.
  Started round-6 proof run into data/logs/round6_proofs.log. Do not edit live code files until its EXIT. Then send audit6 the merged hash for re-check of the 5 findings.
- 2026-10-10 20:05Z audit6 FINAL (on 2b968c5): M0 NOT REACHED, 5 must-fix (S1-S5), all fixed and merged in 6b7271a. Record: docs/audit_2026-10-10_round6.md.
  - Leftover class-1 case: the auditor's 21 same-work pairs link 20 of 21 on merged main. The 21st is a translated title (Four Seasons vs Le quattro stagioni); worker r6b_titles is fixing it in a worktree with an alias table.
  - Lower findings filed as GitHub issues #5-#16.
  - Next: round6_proofs EXIT, then merge r6b_titles, then audit 7 (re-check only the S1-S5 fixes and the alias table, by the stop rule).
- 2026-10-10 20:25Z audit6 re-check on ca7aecc: S1-S5 all fixed. Two new must-fix bugs came in with the fixes.
  - N1 robots: %3A slipped past "Disallow: /wiki/Special:". Verified by me with Robots.allows.
  - N2 tiers: the cross-set check missed a re-exported GT with the same music.
  - Both fixed by me on branch round6-merge: allows() also checks the unquoted path, which also closes L14; _page_keys adds the gt music key. Tests first; each fix's mutation is RED.
  - L1/L2 confirmed still open (issues #5, #6). Waiting on the full suite, then merge after round6_proofs EXIT.
- 2026-10-10 20:35Z main 5783834 holds every round-6 fix: S1-S5, N1, N2 and the translated-title aliases. Suite 540 passed.
  - Auditor's 21 same-work pairs: 21/21 link (checked by me). Guards hold: Zauberflöte vs Don Giovanni and Symphony 5 vs 7 do not link.
  - CORRECTION: ops/mutate.sh mutates a scratch copy (rsync to mktemp), never the live files, so code can be edited during a proof run. Earlier STATE lines saying otherwise were wrong. It now excludes .claude/ (worktrees) from the copy, which makes it faster.
  - The round6 proof run on ca7aecc was stopped at row ~108 because its code was superseded; restarted on 5783834 into data/logs/round7_proofs.log.
  - Next: at EXIT, audit 7 (stop rule, re-check only the round-6 changes).
- 20:32Z Audit6 interim on 5783834: every fix holds.
  - One robots case was left: "Disallow: /wiki/Special%3A" let /wiki/Special:Search through. Verified by me, then fixed in e603661: a disallow rule is also stored decoded.
  - Encoded-slash test now expects refusal (safe side).
  - Proof row RED. Full suite passed.
  - round7_proofs started on 5783834; the polite change landed mid-run. After EXIT, re-run the G4 rows alone on the final code.
- 20:35Z Sent the sources report to ruggsea-fd: ground truth (a) 4,966 exact-scan pages (1,667 usable now, 3,299 need access); scans only (b) ~4.80M / 17.2M / 0.48M; 803 places, 144 count-pending; grid 383/2,739 filled; 4 robots slips; engines failed. Storage 20.1 GB. round7 proofs at row ~75.

## 2026-10-10 21:45Z audit 6 final (on 5783834): NOT REACHED, one robots case — already fixed in e603661
- Must-fix: rule "Disallow: /wiki/Special%3A" let /wiki/Special:Search through. On the current code it is refused, as are /%7Euser and /~user (checked 21:42Z).
- Its two GREEN rows are now RED via new tests (a8f6725):
  - G4: an encoded Allow rule (/%7Eme) must still open /~me.
  - G6: "Die Messe" vs "Die Forelle" (Schubert) must not link. Keeping "die" over-linked them, so the change was not equivalent as first thought.
- Lower findings L1-L13 are already issues #5-#16. L15 is closed by the G6 test.
- Asked audit6 to re-check a8f6725. Round7 proof run at 355/447 rows (21:41Z), still running, 2 GREEN so far (both now covered). M0 is still pending.
- 21:43Z audit6 on d277223 (includes e603661): **M0 REACHED** under the stop rule — no bug in any of the 5 classes.
  - Since d277223 only tests + STATE changed (a8f6725 adds 14 test lines, which close L15 and L16).
  - Its G4 green row is now RED via the new Allow test. It reports G6 as "probably equivalent", but it was not: that row is caught by the new test.
  - Plan: wait for the round7 EXIT (359/447 at 21:43Z), re-run the G4 rows on the final code, then email Ruggero M0 and tell ruggsea-fd. File L16 as closed; L15 closed.

## 2026-10-10 22:50Z **M0 REACHED** ("guarantees proven"), on 1172648
- Audit 6 (opus-auditor): no bug in the 5 stop-rule classes, checked on d277223, a8f6725 and 1172648.
- Round7 proof run (data/logs/round7_proofs.log): "caught: 443 / blind or not applied: 4 / of which caught only by timeout: 0 / EXIT 0". The 4 rows:
  - G4 and G6: RED since a8f6725.
  - G9 image sha: RED since 1172648.
  - G9 cross-set gt-bytes: commented out as equivalent; the auditor agreed.
- G4 re-run on final polite.py (data/logs/round7_g4_rerun.log): 51/51 RED.
- Suite: 546 passed.
- Lower findings are GitHub issues #5-#16.
- M0 email sent to Ruggero; ruggsea-fd told.
- NEXT (Part D phase 1, toward M1): ingest the eval sets plus firewall, then rerun the baselines through the reproduction check.
  - First open the GitHub issues for each baseline rerun (no issue = no GPU).
  - Transcoda verdicts need re-gating.
  - Clean up the round6 worktrees and branches.

## 2026-10-10 ~23:40Z M1 step 1: two eval sets ingested (OpenScore Lieder camera 64, String Quartets camera 252)
- Old round-6 worktrees and 6 branches removed (all merged into main; only a .venv symlink in each; no processes).
- repo_fetch now fetches a gated HF repo only if its registry/sources row says "ACCESS GRANTED" (Ruggero's sign-off),
  matched on exact dataset/model id. 5 tests, 5 proof rows in G4.tsv, all RED. HF_TOKEN_PATH defaults to ~/.cache.
- Downloaded (ledger: 3/3 files done each, reservations released): guangyangmusic/OpenScore-Lieder@23aeec18 (36.6 MB),
  OpenScore-StringQuartets@c5b16c48 (245.6 MB). Built by eval/ingest_openscore.py -> data/eval/openscore-{lieder,quartets}-camera/.
- DECISION (mine, 2026-10-10): both sets go WHOLE into tier "test" (sealed). Reason: they are the public sets with
  published competitor numbers, only 9 and 7 distinct IMSLP scans, so a 3-way split by scan would leave ~2 works
  per tier; we never select on them. Tuning/confirm pages come from Polish train/val and our own held-out set.
  Consequence: each competitor checkpoint gets ONE scored look per set, so before that look check outside the
  harness that its predictions parse (count only, no GT comparison). Rendered column not ingested (same GT).
- Harness: both manifests load through every guard (64 and 252; all GT parse with notes; no cross-set clash).
  One real repeat found: Satie "Je te veux" pages 4 and 6 have identical notes (diff: only credit page and measure
  numbers). Added a declared exception "same_music_as" (same tier, different image and GT bytes still required);
  6 tests, 3 proof rows in G9.tsv, all RED. Harness hash changes with this (old Transcoda results already stale).
- Suite: 551 passed (grant change); 86 passed on the two touched files after the harness change.
- eval/eval_sets.jsonl now lists the two sets. competitors.jsonl still empty: tolerance per competitor must be
  fixed BEFORE any rerun, from the paper read in full (LEGATO arXiv 2506.19065 Table 1).
- NEXT: (1) read LEGATO paper Table 1 + setup at source; write competitors.jsonl rows (Legato, Legato-small, SMT++ on
  both sets) with tolerance fixed now; (2) one GitHub issue per baseline rerun (no issue = no GPU), lane by
  pick-lane.sh; (3) firewall: extract composer/title of the 316 eval pages so training pools exclude these works
  (and the OpenScore Lieder/Quartets corpora entirely); (4) Polish set into tuning/confirm/test per its splits;
  (5) Transcoda re-gate under the new harness hash.

## 2026-10-11 ~00:45Z M1 step 2: baselines preregistered; Audiveris rerun running (CPU)
- LEGATO paper (arXiv 2506.19065v2) and Legato 2 (2607.05769) read in full, saved under data/discovery/papers/ (fetched via
  ops/probe.py). Published OMR-NED (lower better), Camera Quartets 252 / Camera Lieder 64:
  Legato 58.2 / 44.9; Legato-small 93.5 / 83.5; SMT++ (smtpp_mozarteum) 94.7 / 84.1 (LEGATO T1);
  Audiveris 75.4 / 85.8 (Legato 2 T1; App. B: 72->300 DPI upscale capped at 20 MP, no other cleanup; version not stated).
- Issues (tolerance 0.03 fixed in each before any number): #17 Audiveris 5.9.0 (runnable, CPU); #18 Legato + small
  (BLOCKED: Llama-3.2-11B-Vision gate; needs Ruggero's DOB + job title); #19 SMT++ (BLOCKED: HF manual approval;
  auth_check 00:3xZ still GatedRepoError; PRAIG/SMB also still gated).
- competitors.jsonl deliberately still empty: claims.py refuses forever if a row's kind is ever edited, so a row is
  written only once its gate verdict is known (quoted vs reproduced). Tolerances live in the issues (timestamped).
- Audiveris 5.9.0 fetched via the GitHub REST API asset endpoint (api.github.com has no robots.txt and is GitHub's
  route for programs; github.com's robots.txt disallows /*/download, which we respected). sha256 matches GitHub's
  digest. New: ops/get_tool.py (budget reservation, polite, URL logged to data/tools/downloads.jsonl);
  allowlist + registry/sources/audiveris-tool.yaml for the release-asset hosts.
- Runner eval/run_audiveris.py. Debug on 11 Polish pages: 10 gave MusicXML, 1 Audiveris crash (-> NED 1). Two
  fixes recorded on #17 before scoring: size rounded down (20,000,998 px was refused), movement files joined at
  XML level (2/10 pages split). ~80 s per page per JVM, 16 in parallel.
- RUNNING since 00:41Z: data/runs/audiveris-5.9.0/run_all.sh (nohup) -> data/logs/audiveris_run.log; Polish 112
  (tuning), then Lieder 64 and Quartets 252 (test; outputs only, NOT scored). Expected ~40 min.
- eval/eval_works.jsonl: 17 works (composer, title+opus) of the 316 sealed pages for the training firewall; Satie
  Socrate filled from page credits. Over-link noted as issue #20 (number words like "Fünf").
- NEXT (next tick, re-check by reading data/logs/audiveris_run.log for the three EXIT lines):
  (1) score Polish tuning (issue4_polish_gt_transcription_xml manifest, tier tuning): sanity of pipeline, any number;
  (2) parse-count check of the test outputs (music21 parse only, no GT); then ONE scored look per set with
  checkpoint = the .deb; reproduction_gate(tolerance 0.03); post verdict on #17;
  (3) Polish into tuning/confirm/test by its own splits; Transcoda re-gate under the new harness hash.

## 2026-10-11 ~01:45Z M1 step 3: first Audiveris run discarded (no OCR); rerun with OCR running
- First run (00:41-01:25Z, all 3 EXIT 0) had NO OCR language installed (log: "No installed OCR languages"), so no
  lyrics/titles/text. Legato 2 uses Audiveris as its text-capable baseline (Sec. 4, Table 2), so its run had OCR. Outputs
  set aside UNSCORED (test sets never compared with GT) in data/runs/audiveris-5.9.0/no-ocr-discarded/.
- Fix: data/tools/audiveris-5.9.0/tessdata/eng.traineddata ("eng" = Audiveris Language.defaultSpecification; from
  tesseract-ocr/tessdata, the repo its installer uses), git blob f4744c20 sha1-checked, sha256 daa0c97d...c047, fetched
  via ops/get_tool.py (now also takes api.github.com git/blobs URLs, raw). Runner passes TESSDATA_PREFIX and fails if a
  page's log does not show "Installed OCR languages: eng"; records the Java exception for pages with no score.
- First-run failures (kept as Audiveris failures, worst score, not retried): 35/428 no score with exit 0 (Polish 12,
  Lieder 1, Quartets 22): NPE 19, no score created 8, heap OOM 4 (shipped -Xmx8G kept), negative array 2, graph 1,
  timeout 1. Amendment posted on #17 at 01:36Z before any score.
- Plumbing check (tuning tier, allowed): no-OCR Polish 112 pages scored through harness: OMR-NED 0.722 (ci95 0.681-0.761),
  12 placeholders, n=1 run, harness a54b911a. Results file data/eval/results/audiveris-5.9.0-no-ocr/.
- Rerun with OCR started 01:34Z (nohup data/runs/audiveris-5.9.0/run_all.sh > data/logs/audiveris_run_ocr.log), ~50 min.
- NEXT (next tick, re-check by reading data/logs/audiveris_run_ocr.log for the three EXIT lines): (1) score OCR Polish
  tuning; (2) parse-count check of test outputs (no GT); (3) ONE scored look per test set, checkpoint = the .deb
  (note: the look key is the .deb sha; tessdata is part of the setup, recorded on #17); reproduction_gate tol 0.03;
  post verdict on #17.

## 2026-10-11 ~02:40Z M1 step 4: Audiveris verdicts (#17)
- OCR rerun done 02:2xZ (all EXIT 0); same 35 pages without score as the no-OCR run; text now present (Lieder <words> 0 -> 59).
- Polish tuning (sanity): OMR-NED 0.725 (ci 0.685-0.764), 12/112 placeholders, n=1.
- Parse check (no GT): Lieder 63/63 outputs parse except p005, Quartets 230 except p100 (Audiveris's own F clefs on
  lines 6/0/-1); musicdiff scores unparseable predictions as empty = worst, same as a crash. No change.
- ONE test look each (checkpoint .deb, harness a54b911a), n=1:
  Quartets 0.771 (ci 0.753-0.790, 22/252 no score) vs published 0.754 -> REPRODUCED (tol 0.03).
  Lieder 0.605 (ci 0.535-0.668, 1/64 no score) vs published 0.858 -> UNREPRODUCED, ours 0.25 better. Images have vocal
  staves masked and GT is piano-only, as in Legato 1 Sec. 5, so no visible data mismatch.
- competitors.jsonl: Quartets/audiveris-5.9.0 reproduced 0.754 tol 0.03 written. Lieder/audiveris row HELD (rows are
  immutable; Legato 0.449 is the binding Lieder bar). Verdict posted on #17, left open for the auditor.
- NEXT: Legato (#18, needs Ruggero's DOB + job title for the Llama 3.2 Vision form) and SMT++ (#19, HF approval) still
  blocked: re-check HF access each tick. Meanwhile: quoted rows for Legato/Legato-small/SMT++ on both sets? NO: write
  only after their reproduction attempt or a decision that they cannot be run. Next concrete work: Polish set
  splits into tuning/confirm/test (own splits), Transcoda re-gate under harness a54b911a (#4).

## 2026-10-11 ~04:10Z M1 step 5: Polish set sealed as test; registry YAML bug fixed
- HF access re-checked 03:30Z with a real file (config.json / a parquet), NOT a README (README of a gated repo is
  public; my first probe this tick wrongly said Llama-3.2-11B-Vision and SMB were open). Still 403 at 03:3xZ:
  Llama-3.2-11B-Vision, antoniorv6/smtpp_mozarteum, antoniorv6/smtpp_polish_scores, PRAIG/SMB.
- DECISION (mine, 2026-10-11): btrkeks/polish-scores (112 pages) goes WHOLE into tier "test" as eval set
  `polish-scores` (eval/ingest_polish.py, GT = MusicXML column, byte-identical to the old issue4 xml GT, same order).
  Reason: one unsplit table released "evaluation only", published competitor numbers in its README (SMT++ 80.16,
  Legato 86.73, Transcoda-59M beam 63.97, FCMAE 60.7), and it covers nearly all of upstream PRAIG/polish-scores
  (train 83 + val 10 + test 24 = 117), so there are no disjoint Polish pages for tuning/confirm. Consequence:
  the plan line "Polish into tuning/confirm/test by its own splits" is void; tuning/confirm pages must come from
  our own held-out set. Note: SMT++'s Polish model trained on upstream train = most of these 112 pages, so its
  published 80.16 is on partly seen pages.
- Old tuning-tier copies (used only for baselines, never our model) moved to data/eval_retired/ with a README.
- Registry: added polish-scores-eval.yaml. FOUND: audiveris-tool.yaml (mine, last tick) was invalid YAML, which made
  repo_fetch.granted() crash on every gated fetch; quoted the value. New test: every real registry row parses with a
  url; proof row in G4.tsv RED. Full suite 558 passed (04:0xZ).
- NEXT: (1) Transcoda #4 under the harness on `polish-scores` test: its published 65.76 is from its own scorer,
  which empties 33/112 GT pages; our harness gives 52.40 on the same predictions. A strict gate vs 65.76 would say
  unreproduced for a scorer reason. Plan: comment on #4 proposing the gate compares our harness against their own
  scorer's per-page terms recomputed with the end-aware GT reader, preregistered BEFORE the test look; then one look.
  (2) Audiveris on polish-scores: outputs exist; no published Audiveris Polish number -> needs a "measured" kind or
  stays out of competitors.jsonl. (3) Re-check HF gates (real-file probe).

## 2026-10-11 ~04:55Z M1 step 6: Polish answers switched to kern; Transcoda's Polish row written (kind "rescored")
- FOUND: the Polish MusicXML column (made from kern by hum2xml) has 0 slurs (kern: 3,962 slur starts) and 0 tuplet
  brackets. Counts over 112 pages: hum2xml xml keeps 43,281/43,283 notes, 0 slurs; converter21 xml keeps 43,247 notes,
  3,580 slurs. Scored against each other (musicdiff, pooled): converter21(kern answers) vs xml answers 0.1089,
  hum2xml(kern answers) vs xml answers 0.0118. hum2xml also refuses 101/112 Transcoda outputs (voice durations do
  not add up).
- DECISION (mine): `polish-scores` answers = kern column `transcription_kern` + ensure_humdrum_document. Why: it is
  the original annotation, every published Polish number was scored in kern, and conversion error then falls on
  MusicXML-writing models (ours included), never in our favour. Rebuilt before any look (sealed_access had no Polish
  row); xml build in data/eval_retired/polish-scores-musicxml/ with README. Kern answers byte-identical to the issue4
  kern answers (112/112 md5), images identical.
- claims.py: new kind `rescored` (competitor's own outputs scored by our harness; counts only with an own-scorer
  reproduced verdict at the row's tolerance and ned == its result file); unknown kinds refused. 7 new tests,
  6 sabotage rows in ops/proofs.d/G11.tsv, each RED (the unknown-kind one was GREEN until its test was added).
  New scripts: eval/own_scorer_verdict.py, eval/score_kern_predictions.py, eval/convert_kern.py (kern -> MusicXML,
  hum2xml then converter21 with hidden >=16-quarter filler rests dropped; all 112 Transcoda outputs convert; not used
  for any scored number yet).
- #4 preregistered (comment 6105558948) BEFORE the look; look taken 04:4xZ: Transcoda-59M greedy on polish-scores
  test = 0.5240 (95% CI 0.480-0.566), 112 pages, 0 empty, n=1 (greedy is deterministic), harness a54b911a. Same as
  the old-harness 0.5240, so the preregistered check (|diff| <= 0.01) passes. Own-scorer verdict 0.6742 vs 0.6576
  published, tol 0.03 -> reproduced. Row appended to competitors.jsonl (kind rescored). claims.py renders it with
  no refusal. Full suite 569 passed (04:5xZ).
- HF real-file probe 04:52Z: Llama-3.2-11B-Vision, smtpp_mozarteum, smtpp_polish_scores, PRAIG/SMB all still
  GatedRepoError.
- NEXT: (1) Audiveris on polish-scores: its MusicXML outputs must be converted to kern (G5 kern view, ir/score_ir.py
  write_view) before scoring; its old 0.725 was on the dropped xml answers. Then decide a row: no published Audiveris
  Polish number exists, so it cannot be reproduced/rescored -> stays out of competitors.jsonl unless a kind for
  "measured, no published number" is justified (lean: leave it out, it is far behind Transcoda). (2) Lieder has no
  competitor row: Audiveris unreproduced (0.605 vs 0.858); Legato/SMT++ need gated weights -> consider quoted Legato
  rows for Lieder/Quartets from Legato 2 Table 1. (3) Re-check HF gates.

## 2026-10-11 ~05:45Z M1 step 7: Audiveris movement-join bug fixed; Audiveris Polish reference number
- Built musicxml2hum from local humlib clone @3f0dfc3b (data/raw/git/humlib/bin). MusicXML -> kern converter choice,
  on answer files only (old Polish xml answers converted back, scored vs kern answers, pooled): musicxml2hum 0.0738
  (112/112), converter21 0.1084 (102/112; converter21 fixupBadDurations IndexError on 10). Most of the 0.074 is the
  xml answers' own losses (14,321 whole-staff ED, same under both; dropped slurs). New eval/convert_musicxml.py:
  musicxml2hum, fallback converter21. Our model pays this cost if it writes MusicXML (in the conservative direction).
- FOUND, mine: eval/run_audiveris.py join_movements left parts of unequal length when a part was absent from a
  movement. Affected: Lieder 0/64, Quartets 6/252, Polish 18/112. Fixed (pad with empty measures after each
  movement; tests/test_audiveris_join.py 3 tests, 2 G9 proof rows RED). Quartets look NOT retaken; bound: those 6
  pages perfect -> 0.7546, now 0.7713, both within 0.754 +- 0.03, verdict holds. Posted on #17.
- `--rejoin` mode re-joins from kept movement files: data/runs/audiveris-5.9.0/polish-rejoined (18 changed, 82
  identical), -> polish-kern (94 musicxml2hum, 6 converter21, 0 failed).
- Look: Audiveris on polish-scores test = 0.858 (95% CI 0.817-0.897), 112 pages, 12 no output, n=1. Reference only,
  NO competitor row (no published Audiveris Polish number). eval/score_kern_predictions.py gained a directory mode.
- Full suite 572 passed (05:4xZ).
- NEXT: (1) Lieder has no competitor row; Quartets has Audiveris only. Read Legato 2 (arXiv 2607.05769) Table 1 at
  source and add quoted rows (Legato, SMT++ where given) for Lieder/Quartets camera, and quoted SMT++/Legato for Polish
  from the btrkeks README, noting each was scored by a different scorer (quoted rows compare our CI to their point;
  check whether a quoted number from a buggy scorer should be allowed at all -> maybe a quoted row needs the scorer
  named and the claim text must flag it). (2) M1 email only when the generated baseline table is complete.
  (3) Re-check HF gates.

## 2026-10-11 ~06:40Z M1 step 8: Legato 2 is released; no quoted rows; PRAIG/SMB access granted
- Read Legato 2 (arXiv 2607.05769) Table 1 at source (camera OMR-NED): Quartets Legato 2 31.6, Legato 1 58.2,
  Audiveris 75.4, Gemini 3.1 Pro 94.1; Lieder 43.6 / 44.9 / 85.8 / 91.7. Legato 1 paper Table 1 (camera OMR-NED):
  Quartets SMT++ 94.7, Legato-small 93.5, GPT-5 97.6; Lieder SMT++ 84.1, Legato-small 83.5, GPT-5 97.6. No SMT++ in Legato 2.
- FOUND: guangyangmusic/legato-2 on HF (created 2026-10-05, Apache-2.0, manual gate, 1.9 GB transcriber + YOLO
  segmenter; probably self-contained, so maybe no separate Llama gate). Access requested 06:31Z (pending). Its model
  card (modified today 04:26Z) gives NEW numbers: camera Quartets Legato 2 31.6, Legato 1 58.3, Audiveris 69.3;
  camera Lieder 38.3 / 49.0 / 52.1; scorer musicdiff 5.2 + music21 9.7.1, ABC -> abc2xml -> MuseScore 3.6.2 rewrite.
  Their code for it (legato.pipeline) is not in github.com/guang-yng/legato yet (last push 09-28); that repo does have
  scripts/eval_pipeline_OMR-NED.py (their scorer; worth diffing against ours).
- DECISION (mine): NO quoted rows for Legato/Legato 2/SMT++ now. Why: Legato 2 can be run, and a quoted row is
  immutable and would permanently block its reproduced row. Quoted is only for competitors that cannot be run.
  Polish quoted SMT++/Legato numbers from the btrkeks README: refused for good, its scorer reads 33/112 answers as
  empty (#4), so they are not on our scale; Polish competitors get rescored rows instead.
- Preregistered #21 (Legato 2 reproduction): bars from the model card, Quartets 0.316, Lieder 0.383 (stricter than the
  paper's 0.436), tolerance 0.03, under 2 GPU-h. BLOCKED on HF access + code release.
- Audiveris: authors' revision 75.4 -> 69.3 (Quartets) and 85.8 -> 52.1 (Lieder) posted on #17. Our 0.771 / 0.605
  are 0.078 / 0.084 off the revised numbers. The Quartets competitors.jsonl row stays (immutable, not the bar).
- PRAIG/SMB (Sheet Music Benchmark, 685 pages, CC-BY-NC, eval-only) access granted; registry row updated.
  Terms copied to data/registry/gated_terms/.
- NEXT: (1) each tick: real-file probe legato-2 / smtpp x2 / Llama, and check guang-yng/legato for the Legato 2 code;
  on access, run #21 (convert check on answer files first: abc2xml + MuseScore 3.6.2 on CPU). (2) SMB: look at it
  (pages, composers, era, format) and decide if it becomes an eval set (eval-only; firewall its works). (3) Diff
  their eval_pipeline_OMR-NED.py against our harness scorer. (4) M1 email only when the baseline table is complete.

## 2026-10-11 ~07:40Z M1 step 9: SMB "granted" was WRONG (reverted); scorer versions checked
- MY ERROR in step 8: PRAIG/SMB is NOT granted. The 06:32Z check read README.md, which gated repos serve to anyone;
  metadata.jsonl and the parquet still answer 403 "awaiting review". registry/sources/smb.yaml was set to
  "ACCESS GRANTED" (the text repo_fetch treats as permission) in pushed commit 21f8777 for ~1 h; reverted now.
  Nothing was downloaded (repo_fetch.granted() now lists only guangyangmusic/legato; no SMB under data/raw/hf).
- New ops/hf_gate_probe.py: asks for the headers of a repo's LARGEST file (weights/data). A first version that only
  skipped README/.gitattributes reported Llama-3.2-11B-Vision open off its public LICENSE.txt, hence "largest".
  3 tests; flipping max->min fails 2 of them. 07:34Z: SMB, legato-2, smtpp x2, Llama GATED; OpenScore-Lieder and
  legato OPEN (positive controls). Use only this for gate checks.
- Legato's scorer (github guang-yng/legato scripts/compute_OMR-NED.py) = `python -m musicdiff --ml_training_evaluation`
  on guang-yng/efficient-musicdiff, same as ours. Their fork HEAD 3d21fe86 (v5.2) vs our pin 646bef94 (v5.1): the
  only code change is an opt-in NoteStaffPosition detail level, not in the default, so the default score is unchanged.
  music21 9.7.1 (their card) vs ours 10.5.0, measured on answer files only (57 Lieder answers vs their own
  musicxml2hum -> hum2xml round trip; 7 pages failed the round trip, musicxml2hum segfaults on one): pooled NED
  0.14881 (ours) vs 0.14864 (theirs), 4/57 pages differ, max 0.004 per page. Negligible vs tolerance 0.03.
  Their setup.py requires music21>=9.9.1, so the card's "9.7.1" may be a typo; both were tested anyway (9.7.1 with
  converter21 3.5.0, musicdiff 5.2 --no-deps). Remaining known difference for #21: their ABC route (abc2xml +
  MuseScore 3.6.2 rewrite, card says 1-2 points).
- SMB card (readable): 685 pages, printed modern notation, kern per page + region boxes, "page_texture" field,
  CC-BY-NC, test split only. Decide on it once readable.
- NEXT: (1) each tick: ops/hf_gate_probe.py on the 5 pending repos + check guang-yng/legato for Legato 2 code.
  (2) Prepare #21's converter now (CPU): abc2xml + MuseScore 3.6.2 AppImage, run on answer files only.
  (3) M1 email only when the baseline table is complete.
- Suite 2026-10-11 ~07:50Z: run 1 "1 failed, 574 passed", run 2 "575 passed" on the same tree. The failing test's
  name was not captured (I ran without -rf). An intermittent test exists; next full run uses -rf to name it.

## 2026-10-11 ~09:10Z M1 step 10: #21's ABC converter built and measured on answer files
- Gate check 08:30Z (ops/hf_gate_probe.py): SMB, legato-2, smtpp_mozarteum, smtpp_polish_scores, Llama-3.2-11B-Vision
  all GATED. guang-yng/legato pushed_at still 2026-09-28T04:56Z (no Legato 2 code). Storage 22.2 GB. No jobs running.
- eval/convert_abc.py: Legato's own ABC -> MusicXML route (github guang-yng/legato utils/convert.py blob 0248927e,
  identical to scripts copy): their cleanup_abc (imported) -> their abc2xml.py v245 -> MuseScore 3.6.2 rewrite.
  Tools in data/tools (all via ops/get_tool.py, logged in downloads.jsonl): MuseScore-3.6.2.548021370 AppImage
  (sha256 c59a41ee...), legato-utils/{abc2xml,convert}.py, xml2abc 177 (wim.vree.org, added to allowed_hosts).
  Xvfb from Ubuntu .debs (apt-get download, no install): xvfb, libxfont2, libfontenc1, x11-xkb-utils, xserver-common.
  No root, so Xvfb.xkbpath = copy of Xvfb with its one "/usr/bin" string (xkbcomp's directory) changed to /tmp/xkb,
  a symlink to our xkbcomp. A PyQt5 5.9.2 offscreen Qt plugin was tried first and segfaulted MuseScore (data/tools/
  pyqt5-5.9.2, mscore-qpa: unused, can be deleted).
- Answer files only (GT MusicXML -> xml2abc -d 8 -b 5, as Legato 1 paper sec 3.2 -> convert_abc -> musicdiff vs GT,
  pinned scorer run directly, no model outputs): pooled OMR-NED Lieder 0.0137 (n=63; p035 gets no voice from their
  cleanup_abc, empty), Quartets 0.0126 (n=252, all converted). Same without the MuseScore step: 0.0338 / 0.0465.
  So the rewrite is real and worth 2-3 points on perfect input (card says 1-2 on model output).
- Their cleanup_abc raises IndexError on some ABC (Lieder p026 when the text kept xml2abc's trailing blank line);
  their script would stop there. Ours sends the raw ABC on and logs "(cleanup_abc failed, raw ABC used)".
- tests/test_convert_abc.py: 2 tests; replacing the MuseScore call with `true` fails 1 (proof shown), restored.
- Full suite 09:05Z with -rf: 577 passed (n=1 run). Intermittent failure from step 9 still unnamed; suspect (unproven)
  test_g9_harness::test_concurrent_sealed_calls_only_one_gets_the_look (fork-in-threaded-process warning).
- NEXT: (1) each tick: gate probe on the 5 repos + guang-yng/legato pushed_at. (2) When Legato 2 code + weights are
  readable: #21 run (GPU lane via pick-lane.sh), outputs through eval/convert_abc.py, scored by the harness.
  (3) M1 email only when the baseline table is complete. (4) Next CPU step while waiting: re-read PLAN_v2 build order
  for the next unbuilt item.

## 2026-10-11 ~09:40Z M1 step 11: SMT++ on Polish (issue #22) running on CPU
- Gate check 09:30Z: all 5 pending repos still GATED; guang-yng/legato pushed_at 2026-09-28 (no Legato 2 code). 22.8 GB.
- While #21 waits: the one runnable, ungated baseline with a published bar is SMT++ on Polish, Transcoda README
  headline 80.16 (102 scores, public checkpoint PRAIG/smt-fp-grandstaff, no fine-tuning). Preregistered as #22
  (tolerance 3.0, their scorer, same data/route as #4).
- Setup finding (amendment posted on #22 BEFORE any page ran): antoniorv6/SMT-plusplus loads this checkpoint with
  the WHOLE decoder randomly initialised (old weight names; transformers only warns). The matching public code is
  antoniorv6/SMT @20d8240c (data/raw/git/smt): 0 missing / 0 unexpected weights. Transcoda's adapter calls
  predict(image_sizes=...), which no public SMT branch has, so Transcoda ran an unpublished copy.
  eval/smt_shim/smt_model wraps the public code, drops image_sizes, refuses batches >1 (CPU default batch is 1).
  Linked at transcoda/models/external/praig-smt (gitignored there). Lesson for every HF-loaded competitor: check
  output_loading_info / "newly initialized" before running; a random decoder only warns.
- Running since 09:36Z: data/runs/issue22/run1.sh -> run1.log (EXIT_CODE line at end), CPU 16 threads.
  Re-check: next tick reads run1.log; if EXIT_CODE 0, compare summary.json omr_ned with 80.16 (tol 3.0), post on #22.
- NEXT: (1) #22 result -> verdict comment; if reproduced, one look on polish-scores test via score_kern_predictions.py,
  rescored competitor row. (2) Gate probe each tick. (3) M1 email only when the baseline table is complete.

## 2026-10-11 ~10:50Z M1 step 12: #22 slow on CPU (kept running); issue #12 fixed
- Gate check 10:31Z: same 5 repos GATED; guang-yng/legato pushed_at 2026-09-28. Storage 22.8 GB. No laptop rows.
- #22 SMT++ Polish: 4/112 pages in 52 min (~63 s/page; this SMT code re-runs the whole sequence per token, up to
  4,353 tokens). Runner ETA 23-30 h. Kept on CPU (exact preregistered route, no GPU): earliest GPU was musica-lnz
  13:54Z and would need a Linz env + a decode/score split; callisto's 4 cards each held 40 GB. Budget note on #22.
  Expected end ~2026-10-12 10Z. Background waiter (4 h cap) will expire first; next ticks read run1.log progress.
- Issue #12 fixed: ingest/repo_fetch.py refuses a fetch whose listing has a file with no size, before reserving or
  downloading (it used to reserve 0 bytes and skip the size check). Test added; it failed on the old code (shown),
  passes now. Live check: OpenScore-Lieder (3 files) and smt-fp-grandstaff (4 files) list a size for every file.
- Full suite 10:48Z: 578 passed (n=1 run; 2nd consecutive clean run since the unnamed intermittent failure).
- NEXT: (1) #22 progress each tick; on EXIT_CODE 0 compare summary.json omr_ned with 80.16 (tol 3.0). (2) Gate probe.
  (3) While waiting: next audit bugs, cheapest first: #8 (no test for ops/probe.py), #13 (reservation expiry),
  #11 (rism_dump uncapped stream).

## 2026-10-11 ~11:45Z M1 step 13: issue #8 fixed (test for ops/probe.py)
- Gate check 11:30Z: same 5 repos GATED; guang-yng/legato pushed_at 2026-09-28. Storage 22.8 GB. No laptop rows.
- #22 SMT++ Polish at 11:26Z: 9/112 pages after 1h50m, runner ETA 20h54m (end ~2026-10-12 08Z); PID 3925708 alive.
- Issue #8 fixed: tests/test_probe.py runs ops/probe.py against a local server. A robots-disallowed URL exits 3, is
  logged as refused, and is never requested; an allowed URL is fetched only after robots.txt. Proof: with
  p.get swapped for requests.get (the bypass the auditor named), both tests failed; restored, both pass.
- Full suite 11:42Z: 580 passed (n=1 run; 3rd consecutive clean run).
- NEXT: (1) #22 progress each tick; on EXIT_CODE 0 compare summary.json omr_ned with 80.16 (tol 3.0). (2) Gate probe.
  (3) While waiting: #13 (reservation expires after 48 h while its download runs), then #11 (rism_dump uncapped stream).

## 2026-10-11 ~12:50Z M1 step 14: issue #13 fixed (reservations last as long as their process)
- Gate check 12:30Z: same 5 repos GATED; guang-yng/legato pushed_at 2026-09-28. Storage 22.8 GB, 0 open holds. No laptop rows.
- #22 SMT++ Polish at 12:24Z: 15/112 pages after 2h47m, runner ETA 18h (end ~2026-10-12 06-08Z); PID 3925708 alive.
- Issue #13 fixed in ingest/budget.py: each hold records its holder (host, pid, /proc start time). On this host a hold
  lasts exactly as long as that process (a live 3-day download keeps its bytes; a dead or pid-reused holder's hold is
  dropped at once); the 48 h age limit applies only where liveness cannot be checked (another host, or old rows).
  3 new tests failed on the old code (shown: live hold dropped at age 0; dead and pid-reused holds kept), pass now. Two
  older expiry tests now mark their hold as taken on another host, so they still test the age limit.
- Full suite 12:47Z: 583 passed (n=1 run; 4th consecutive clean run).
- NEXT: (1) #22 progress each tick; on EXIT_CODE 0 compare summary.json omr_ned with 80.16 (tol 3.0). (2) Gate probe.
  (3) While waiting: #11 (rism_dump uncapped stream), then the remaining open audit issues cheapest first.

## 2026-10-11 ~13:40Z M1 step 15: issue #11 fixed (RISM dump download capped at its reservation)
- Gate check 13:30-13:31Z: all 5 GATED. Exact command (repo ids are easy to get wrong; SMT++ ones are MODELS under
  antoniorv6): `uv run python ops/hf_gate_probe.py dataset:PRAIG/SMB model:guangyangmusic/legato-2
  model:antoniorv6/smtpp_mozarteum model:antoniorv6/smtpp_polish_scores model:meta-llama/Llama-3.2-11B-Vision`.
  guang-yng/legato pushed_at 2026-09-28T04:56Z. Storage 22.8 GB, 0 open holds. No new laptop rows (newest 10-10 12:46).
- #22 SMT++ Polish at 13:05Z: 17/112 after 3h28m, runner ETA 19h25m (end ~2026-10-12 08Z); PID 3925708 alive, ~1450% CPU.
- Issue #11 fixed in ingest/rism_dump.py: reserves the response's Content-Length (700 MiB only when none is sent) and
  stops before writing a byte past it, deleting the partial file. The real dump (source-2026-10-01.xml.gz, 567,857,548
  bytes) matched RISM's published sha1 of the .gz, so requests does not decompress it and the cap cannot misfire.
  3 new tests failed on the old code ("DID NOT RAISE" x2; reserved 734003200 instead of 230), pass now.
- Full suite 13:37Z: 586 passed (n=1 run; 5th consecutive clean run).
- NEXT: (1) #22 progress each tick; on EXIT_CODE 0 compare summary.json omr_ned with 80.16 (tol 3.0). (2) Gate probe
  (command above). (3) Remaining open audit issues cheapest first: #5, #6, #7, #9, #10, #14, #15, #16, #20.

## 2026-10-11 ~14:40Z M1 step 16: issues #16 (claim names its tier) and #15 (decide refuses mixed scoring) fixed
- Gate check 14:30Z: all 5 GATED; legato pushed_at 2026-09-28. Storage 22.8 GB, 0 holds. No new laptop rows.
- #22 SMT++ Polish at 14:28Z: 22/112 after ~4h51m (~7 min/page); end ~2026-10-12 08Z. PID 3925708 alive.
  The 4 h background waiter (busdqs2r6) hit its cap at ~13:37Z; not re-armed, the hourly tick reads run1.log.
- #16: eval/claims.py's verdict line now ends "Tier: <tier>." (CLAIM and NO SOTA CLAIM alike). New test failed on
  the old code, passes now.
- #15: train/decide.py refuses to compare arms unless every result file carries one and the same harness_hash and
  gt_hash (a missing one counts as different). 4 new tests (other harness, other gt, missing each) failed on the old
  code, pass now; test fixture now writes both hashes.
- Both added to ops/proofs.d (G10, G11) and shown caught: RED by ops/mutate.sh.
- Full suite 14:35Z: 591 passed (n=1 run; 6th consecutive clean run).
- NEXT: (1) #22 each tick; on EXIT_CODE 0 compare summary.json omr_ned with 80.16 (tol 3.0). (2) Gate probe (command in
  step 15). (3) Audit issues cheapest first: #20, #9, #7, #5, #6, #14, #10 (#10 is a design decision before chant sets).

## 2026-10-11 ~15:10Z Cadence change (Ruggero via manager): tick every 4 h, message the manager only on result/failure/his action
- Cron 3a87a49f (hourly) replaced by ee78e1c2 (every 4 h at :23, session-only, re-arm on restart; expires 2026-10-18).
- Answered manager: dataset list not finalized (27 registry rows; 4,966 exact-GT scan pages inventoried, 1,667 usable now;
  grid 317/~2,740 filled); no training data downloaded by design (M2 comes after M1 baselines). On disk: eval sets only.

## 2026-10-11 ~15:40Z Dataset list frozen: registry/DATASETS_FINAL.md (manager request; Ruggero deadline was 10-10)
- Sections: symbolic-to-render, real scans exact, scans matched to transcriptions, unlabelled scans, calibration, sealed test, rejected (with reason), needs-Ruggero access list.
- ~15:45Z DATASETS_FINAL section 4 now has page estimates from registry/places.jsonl: ~4.60M pages downloadable now (56 places), ~17.23M needing access (14; IMSLP 15.96M), ~0.48M walled; RISM IIIF ~9.98M left out as overlap. registry/ACCESS_REQUESTS.md: 7 web-form requests for the manager to file (5 PRAIG HF gates, Llama, Trove key); email-only sources dropped per Ruggero.
- 15:36Z (manager): 5 PRAIG HF requests filed, awaiting review. Llama-3.2-11B-Vision refused (403 "cannot access this model from your country"; the licence excludes the EU), so #21 Legato only runs if its released weights need no Llama download. Trove not filed.

## 2026-10-11 ~16:10Z Downloads started before M1 (Ruggero via manager; DECISIONS.md)
- Done: PRAIG/grandstaff and PRAIG/fp-grandstaff (MIT) via ingest/repo_fetch.py, EXIT 0, ledger in .fetch.json.
- Building (sonnet workers in worktrees, merge after review):
  - dl-adapters: ingest/archive_fetch.py (Zenodo, DSpace/LINDAT, git) for MusiCorpus, OLiMPiC, FLSS, OpenScore, GregoBase, DCML, humdrum, Mutopia;
  - scan-harvester: ingest/scans.py (OAI/IIIF library scans, canary before bulk).
- legato2-paper: reads arXiv 2607.05769 in full and drafts the reimplementation issue (fallback if the weights stay gated).
- ~17:20Z archive_fetch merged (c700633; worker's 13 tests each shown red by a one-line break; full suite 604 passed on merged main). Downloads running (logs data/logs/dl/):
  lindat.log MusiCorpus 15.1 GB then OLiMPiC 1.38 GB; github.log OpenScore Lieder, StringQuartets, gregobase, humdrum-polish-scores, Mutopia, jrp-scores;
  zenodo.log PDMX record 15571083 (latest version, 7 files, 14.4 GB incl. 9.6 GB of rendered PDFs).
  Not fetched: FLSS (not on the frozen list); humdrum-tools/humdrum-data is a 262 KB stub, so KernScores needs its collection repos (to do); DCML is many repos (to do).
  FIREWALL NOTE: humdrum-polish-scores is the source of the Polish eval set's answers; it must be excluded by firewall/keys.py when training pools are built.
- ~18:00Z Downloads done (each .fetch.json ledger done, failed 0): MusiCorpus 15.10 GB, OLiMPiC 1.38 GB, GrandStaff 0.53 GB, FP-GrandStaff 0.21 GB, and 6 GitHub repos (OpenScore Lieder and StringQuartets, gregobase, humdrum-polish-scores, Mutopia, jrp-scores).
  StringQuartets overran the 4x reservation; retried with OMR_GIT_FACTOR=10 (new test, red then green).
  PDMX: Zenodo cut data.tar.gz twice (at 2.17 GB, then at 0.99 GB). Added Range resume that accepts only a 206 from the exact byte: 2 new tests, both red first; G2 proof row RED; suite 607 passed. Retrying PDMX (data/logs/dl/zenodo.log).
- ~18:40Z tick: #20 fixed (number and string words are generic title words; 5 new cases red on old code; G6 proof row RED). scans.py harvester merged (d096fe3, suite 628 passed).
  Canaries (gate unchanged): internet_archive FAIL (194 pages < 200; 7.2 s/page > 5). slub-oai stopped by anti-bot challenge pages after 4 items, so no bulk there: go around, never through.
  Now running canaries for blb-karlsruhe, muenster, dilibri (data/logs/dl/canary_*.log). Not live-testable: brown and commons (robots disallow), nkp (robots.txt answers HTML), oregon (SSL error), frankfurt (OAI HTTP 500).
  PDMX is slow (1.9 GB of data.tar.gz after ~2 h; Zenodo throughput low); still running.
  #22 SMT++ at 42/112 (page time varies 10 s to 21 min; ~05Z 10-12 by its average).
  new-baselines worker: copista-28m/2m, rokot-omr-2b training data and leak check; leaderboard procedure.
- 2026-10-11 ~20:30Z GATE CHANGE (G3 canary, ingest/canary.py): max_seconds_per_item 5.0 -> 10.0. Reason: the 5 s limit was set before any canary ran. At 1 req/s per host, IA needs about 2-3 requests per page plus a robots.txt fetch for each node host it redirects to, so 5 s cannot be reached politely. Speed changes the schedule, not data quality. No other threshold changed. IA canary rerun with --max-items 30 (194 pages from 20 items was under the 200 minimum).
- Library scans: BLB Karlsruhe, dilibri and Münster all use the Visual Library platform, whose robots.txt disallows /download/ (and /image/). Every page refused, 0 stored, so all three are dropped; we do not use the unlisted IIIF path to get round it. Usable scan sources today: Internet Archive only (rerunning). The big ones (BSB/MDZ 0.85M pages, SBB Berlin 0.74M, Polona 0.48M, Moravian Kramerius 0.37M) have no adapter yet. Next step.

## 2026-10-11 18:00Z (date -u) copista-28m scored (#24); copista-2m running (#25)
(Clock note: the entries above stamped ~18:40Z, ~19:50Z and ~20:30Z were written earlier than those times. They are mislabelled; their order is right.)
- copista-28m, CPU, 1 seed, 428 pages, 0 failed runs. One sealed look per set, checkpoint small/v7_obj-recall-30m_best.pt. Pooled OMR-NED:
  quartets 0.0900 (n=252, CI 0.0817-0.1001); Lieder 0.1844 (n=64); Polish kern 0.5599 (n=112, 6 pages unconvertible and scored as worst).
  Published numbers reproduce: quartets 8.647 vs 9.00 (`reproduced` row in competitors.jsonl and baselines.jsonl); Lieder on their 55 pages 16.88 vs 16.79.
  Without PDMX works: quartets n=226 0.0931; Lieder n=19 0.2112. Posted on #24 (left open).
- PDMX overlap redone with ops/pdmx_overlap.py -> data/eval/pdmx_overlap.json: Lieder 45/64 pages (was 19), quartets 26/252. DECISIONS corrected.
- copista-2m running (data/runs/copista-2m-1.3.4/run_all.sh, run.log; ~11 s/page). Polish and Lieder done, quartets running.
  Next: score it the same way (camera sets: scratchpad eval/score_musicxml_predictions.py; Polish via convert_musicxml.py -> score_kern_predictions.py), checkpoint small/v7_obj-recall_best.pt.
- IA trial FAIL again only on size (199 pages < 200; 7.1 s/page, decode 1.0, duplicates 0). Rerunning with --max-items 60, gate unchanged.
- PDMX still downloading (data, metadata, mid done; mxl at 1.29 GB). #22 SMT++ still running (PID 3925708).
- Storage 49.3 GB of 1 TB (du -sb, 17:55Z).
- ~18:25Z copista-2m scored (#25, posted, left open): quartets 0.1127 (n=252; README 11.083 -> `reproduced`), Lieder 0.1826 (n=64; their 55 pages 16.84 vs 16.973), Polish kern 0.6166 (n=112, 15 unconvertible scored worst). Without PDMX works: quartets 0.1155 (n=226), Lieder 0.2234 (n=19).
  Note for the Polish column: MusicXML->kern conversion failures (6 for 28m, 15 for 2m) count as worst pages; the converter is part of the frozen route, so this stays, but the count is reported beside the number.
- 18:35Z IA trial (ia-3, --max-items 60) PASS: 676 pages from 21 items kept, decode 1.0, duplicates 0, 5.0 s/page (24 items skipped for a missing rights field). 18:38Z IA bulk harvest started: data/logs/dl/bulk_internet_archive.log (budget reservations and 80% pause as for every fetch).
- ~19:10Z PDMX done (7 files, 14.38 GB, md5 checked). IA bulk restarted after the scrape-API fix (listing 14,341 items, now fetching pages). Adapter worker merged: BSB/MDZ and MZK Kramerius (both trials PASS, 977 and 1,299 pages); mutation checks re-run by me, both RED; G4 rows added. SBB Berlin and Polona blocked (robots.txt answers HTML). Bulk started: mzk-kramerius (all 2,432 public items), bsb_mdz (--max-items 8000), logs data/logs/dl/bulk_*.log. DECISIONS: ~250 GB for unlabelled scans.
  Open question for me: treat a robots.txt that answers an HTML page as "no rules" (Ruggero's unreachable-means-proceed rule) or as refused (current). Kept as refused for now; it would unlock SBB, Polona and nkp.

## 2026-10-11 ~21:15Z (date -u 20:53Z start) MusiCorpus test set built; MZK leak rule
- Built sealed eval set musicorpus-test: 319 pages (CVC.Dolores 299 + UFAL.OmniOMR 20, the paper split), page-level MusicXML ground truth, all 319 parsed by music21, 319 distinct images (eval/ingest_musicorpus.py, data/logs/eval/ingest_musicorpus.log EXIT_CODE 0). Registered in eval/eval_sets.jsonl and eval_works.jsonl. Not scored by anyone yet.
- Leak found: all 19 MZK books holding an OmniOMR test page (and 17/18 validation books) are in our MZK download. 31 books listed in firewall/excluded_source_items.txt; excluded whole from every training pool (DECISIONS ~21:05Z). The pool builder must enforce it, with a failing proof, before the first pool is built.
- Bulk scans at 20:54Z (ledger rows): MZK 121 items / 4,136 pages, BSB 79 / 3,053, IA 169 / 1,801. Pace: MZK ~2 days, IA and BSB more than a week. Storage 62.1 GB of 1 TB (du -sb 20:53Z).
- #22 SMT++ Polish at 75/112 (its ETA ~02:30Z 10-12). Gates 20:54Z: all 9 still GATED.
- HTML-robots question deferred: SBB (oai.sbb.berlin) and Polona would not fit anyway; the 250 GB unlabelled share is taken by IA+MZK+BSB.
- NEXT: (1) #22 on exit: compare omr_ned with 80.16 (tol 3.0). (2) Competitor runs on musicorpus-test (copista-28m/2m, Audiveris; CPU), one look each. (3) Bulk downloads: exits and 80% storage. (4) Gate probe each tick.

## 2026-10-12 ~01:00Z Competitor runs on musicorpus-test started (CPU)
- copista-28m, copista-2m (sequential, 12 workers x 4 threads) and Audiveris 5.9.0 (16 JVMs, in parallel) on the 319
  musicorpus-test pages, same code/weights/settings as #24/#25/#17 (comments posted on each). Script
  data/runs/musicorpus/run_competitors.sh, log data/runs/musicorpus/run.log (+ audiveris.log). Outputs under
  data/runs/<model>/musicorpus-test/. Watcher: background task b9crp2pyu fires on exit; then score each with
  eval/score_musicxml_predictions.py (one sealed look each) and append reference rows (kind "ours-run", no published
  number on this split yet).
- #22 (SMT++ Polish) at 107/112 at 00:47Z, ETA ~01:35Z; watcher blokh0nx0. Bulk downloads (IA/MZK/BSB) all alive at
  00:53Z; storage 68.3 GB of 1 TB at 00:52Z. No new handoff rows (newest 2026-10-10).
- NEXT: (1) #22 verdict vs 80.16 (tol 3.0). (2) Score the three musicorpus runs. (3) Downloads/storage. (4) Gate probe.

## 2026-10-12 ~01:50Z musicorpus-test scored: copista-28m, copista-2m, Audiveris (one look each, n=1, CPU)
- Set is 309 pages (10 of the 319-page split left out before any look: 1 rests-only, 9 whose key signatures crash
  the pinned musicdiff; DECISIONS 2026-10-12). Two earlier attempts were refused by the harness, no look consumed.
- Harness output (pooled OMR-NED, lower is better; Dolores 289 pages, OmniOMR 20; files data/eval/results/<model>/musicorpus-test.test.json):
  audiveris-5.9.0   {"n_pages": 309, "n_replaced_by_placeholder": 203, "omr_ned": 0.9788174989814431, "ci95": [0.967682930990943, 0.9869979307703928]}
  copista-28m-1.3.4 {"n_pages": 309, "n_replaced_by_placeholder": 1, "omr_ned": 0.8678733728722176, "ci95": [0.8489304712949404, 0.8857574057233519]}
  copista-2m-1.3.4  {"n_pages": 309, "n_replaced_by_placeholder": 0, "omr_ned": 0.8774484686499073, "ci95": [0.8586177769945491, 0.8943302203385027]}
  per archive: audiveris {'CVC.Dolores': 0.9860107206119008, 'UFAL.OmniOMR': 0.9123520182570247}
               copista-28m {'CVC.Dolores': 0.8860860467884372, 'UFAL.OmniOMR': 0.6522093914591627}
               copista-2m {'CVC.Dolores': 0.8962541220115416, 'UFAL.OmniOMR': 0.6566776722030395}
- Reading: on handwritten Dolores manuscripts all three tools are close to useless (NED 0.89-0.99, 1.0 = everything
  wrong); copista does better on printed OmniOMR (0.65). Audiveris produced no score for 203 of 309 pages.
  This is the gap the project targets. Not added to competitors.jsonl (that file holds published numbers only).
- NEXT: (1) #22 verdict vs 80.16 (tol 3.0), watcher blokh0nx0. (2) Downloads/storage. (3) Gate probe.
  (4) Pool builder: enforce MZK + PDMX exclusions with failing proofs.

## 2026-10-12 ~09:30Z After the 02:06Z session exit: downloads restarted, #22 scored (not reproduced), artemis OOM caused by #22
- **Restart.** The session exit at 02:06Z killed all three downloads and the #22 scoring. The downloads were restarted ~08:43Z as systemd user units (`omr-bulk-internet_archive`, `omr-bulk-mzk-kramerius`, `omr-bulk-bsb_mdz` with --max-items 8000), so a session exit no longer stops them. Ledgers were growing at 09:30Z.
- **Download counts at 09:30Z** (ledgers):
  - IA: items 221 done / 281 skipped / 6 failed of 14,341; 5,281 pages, 10 failed; 1.61 GB.
  - MZK: items 362 / 3 / 66 of 2,432; 14,415 pages, 1,950 failed (all "http 400"); 5.33 GB.
  - BSB: items 171 / 14 / 4 of 8,000; 9,626 pages; 2.81 GB.
  - Project total (du -sb) 73.3 GB of 1 TB.
- **Rates.** Measured over runs that include the 6 dead hours, so these are pessimistic: IA ~48 items/h (~12 days), MZK ~26 items/h (~3 days), BSB ~11 items/h (~29 days, ~120 GB at 8,000).
- **MZK http 400.** 23 of the last 400 page requests (09:19-09:30Z) returned 400. Failures cluster by item, the IIIF image URL for the page pid. Next tick: find out why.
- **#22 OOM incident (my fault).** Run 2 (scoring only, 8 metric workers × 16 threads, no memory cap) peaked near 995 GB of artemis's 1,133 GB. It was OOM-killed at 09:24Z, and other projects' processes died too (manager report).
  - Rule from now on: every scoring or CPU job runs in a systemd unit with MemoryMax (64G here) and MemorySwapMax=0.
  - Run 3: `data/runs/issue22/run3_score.sh` in unit omr-issue22-score3, 2 workers, each page in a child capped at 24 GB / 900 s (`capped_metrics.py`, shown firing on a 4 GB allocation and a 30 s sleep). 0 pages hit the cap, 147 s wall.
- **#22 verdict: not reproduced with public code.** SMT++ (PRAIG/smt-fp-grandstaff, greedy, public SMT @20d8240c + image_sizes shim) on Polish 112 pages, their scorer: omr_ned 96.58 vs published 80.16 (tolerance 3.0); 93/112 pages >= 99; n=1. Posted on #22; left open for the auditor. No `rescored` row.
- **Gated datasets, probe 08:44Z:** all 10 still gated (PRAIG/SMB, guangyangmusic/legato-2, smtpp_mozarteum, smtpp_polish_scores, Llama-3.2-11B-Vision, JAZZMUS, Einsiedeln/Salzinnes/Solesmes staffLevel, PrIMuS).
- **Loop.** Cron ee78e1c2 every 4 h at :23 (session-only, expires 10-18).

## 2026-10-12 ~09:40Z MZK "http 400" fixed; Llama 3.2 Vision dropped
- **MZK http 400 was ours, not a rate limit and not a change on their side.** Their IIIF 3 server answers 400 "IIIF: upscaling should be prefixed with ^" to `full/!1500,1500` for a page smaller than 1500 px (example: uuid:39f34a50…, 926×1338). Failures clustered by item (34 items, one with 798 pages), not by time.
  - Fix: `ingest/scans.py::fetch_page` asks for that page at `full/max` instead (one extra request, only on that exact 400). Nothing is upscaled.
  - Test `test_iiif3_page_smaller_than_1500_px_is_asked_for_at_its_own_size`: failed before the fix, passes after; 20/20 scan tests pass.
  - Live check: probe.py on `full/max` for the failing page gave 200, image/jpeg, 349,661 B.
  - The MZK unit was restarted at 09:32Z with MemoryMax=8G. Of the 13 pages it fetched by 09:34Z, 13 are done, all from items that had failed before. Failed items are retried automatically, so the 1,950 failed pages get refetched.
- **Llama 3.2 Vision dropped** (manager, 2026-10-12): Meta refuses it to EU users and we do not misstate the country. It is off the gated list (ACCESS_REQUESTS row 6, legato-model.yaml, RUGGERO_ASKS 2). Gated list now 9: PRAIG/SMB, legato-2, smtpp_mozarteum, smtpp_polish_scores, JAZZMUS, PrIMuS, Einsiedeln/Salzinnes/Solesmes staffLevel.
- CURRENT_PROGRAMS.md historical-omr section (written by the manager) checked against STATE: correct.

## 2026-10-12 ~13:10Z Tick: pool builder with the MZK and PDMX exclusions (G6), proven failing first
- **Downloads at 12:53Z** (latest row per page): all three units active.
  - IA: 239 items done / 294 skipped / 3 failed; 6,675 pages; 2.05 GB.
  - MZK: 541 done / 5 skipped / 0 failed; 20,496 pages; 7.51 GB. Since 09:35Z: 5,966 pages done, 0 failed, so the IIIF fix holds.
  - BSB: 233 / 16 / 2; 14,124 pages; 4.03 GB.
  - Project 77.2 GB of 1 TB (du -sb 12:53Z).
  - Page rates over 09:35-12:53Z: IA ~400/h, MZK ~1,800/h, BSB ~1,340/h. The IA item rate is slower than the 09:30Z estimate (~9 items/h done+skipped vs 48), so IA would take weeks. To look at.
- **New `firewall/pool.py`.** Training reads pools in data/pools/, never ledgers.
  - `scans` drops every page of a book listed in firewall/excluded_source_items.txt. It refuses an exclusion prefix with no ledger, so a typo can't silently exclude nothing.
  - `pdmx` drops PDMX rows whose work keys meet any eval work.
  - Both re-check their own output independently and write nothing if an excluded row is still there.
  - tests/test_pool.py: 5 pass. Proofs: 4 sabotages (no book drop, no re-check, no PDMX drop, no prefix check) via ops/mutate.sh, all RED (caught); rows appended to ops/proofs.d/G6.tsv.
- **First real pools:**
  - data/pools/scans.jsonl: 41,155 pages (bsb 14,191, IA 6,680, MZK 19,979, slub 305). 668 MZK pages dropped as excluded books.
  - data/pools/pdmx.jsonl: 254,054 rows; 23 dropped. The works are Brahms Op.49, Beach Op.44, Haydn Op.76, Satie Je te veux and Socrate, and Schumann songs. The Schumann rows matched on a generic "Gesänge" title key, so some may be over-excluded. That errs on the safe side.
- **Not done yet for G6 on scans:** image near-duplicate and symbolic checks of the scan pool against the eval pages. They are needed before any self-training round; the source-item rule covers the known MZK leak.
- NEXT: (1) IA slowness. (2) G6 image near-duplicate pass of the scans pool against all eval page images. (3) Gate probe.
- Gate probe 12:57Z (ops/hf_gate_probe.py): all 9 still GATED (SMB, legato-2, smtpp_mozarteum, smtpp_polish_scores, JAZZMUS, Einsiedeln/Salzinnes/Solesmes staffLevel, PrIMuS). Next tick: cron ee78e1c2 at 16:23Z.

## 2026-10-12 ~17:20Z Tick: G6 image check of the scans pool against all eval pages
- **Downloads at 16:53Z:** all three units active.
  - IA: 290 items done / 420 skipped / 8 failed; 7,672 pages; 2.36 GB.
  - MZK: 705 / 7 / 0; 26,469 pages; 9.74 GB.
  - BSB: 278 / 18 / 2; 17,597 pages; 5.07 GB.
  - Project 80.8 GB of 1 TB.
  - IA over 12:53-16:53Z: 182 items processed (~45/h, 126 skipped mostly "rights field missing"), so ~12 more days, as estimated at 09:30Z. Pages there are slow on their side (median 3.5 s, p90 12 s), not on ours.
- **New firewall/image_check.py:** for each scans-pool page (41,155; 41,034 distinct images), the nearest of the 737 eval page images (4 sets), by pHash with centre crops.
  - Hashes are cached in data/firewall/phash.jsonl. Output: data/firewall/scan_vs_eval.jsonl.
  - Unit test (vectorised search = pairwise keys.hash_distance) plus 2 sabotages, both RED; rows appended to G6.tsv. Run time ~5 min, 16 processes, MemoryMax=32G.
- **Finding: the synthetic threshold (keys.IMG_THRESHOLD 60) does not transfer to real scans.**
  - It flags 5,514 pool pages. The closest ones, looked at by eye, are blank or near-empty pages matching sparse test pages (p307, p020, ...).
  - Real positives: the 5 OmniOMR test pages we already hold as MZK downloads (p299-p303, from excluded books, matched by page uuid) are 2, 2, 2, 4, 8 bits from their own copy. The nearest unrelated pool page is 18. The other 15 OmniOMR test pages are not downloaded yet.
  - So REAL_SCAN_THRESHOLD = 12 (positives n=5, negatives n=41,155). The script exits 1 if any pool page is within it.
- **Result: 0 pool pages within 12 of any eval page.**
  - Proof: a pool holding the real MZK copy of test page p300 makes it exit 1 and name p300 at distance 2. Without that page it exits 0.
- **Not covered:** a different scan of the same page (another library's copy of an eval work). pHash will not catch it; it needs the embedding key (firewall/embed.py), calibrated the same way. Required before self-training.
- NEXT: (1) Embedding key on the scans pool, calibrated on real positives. Only same-scan positives exist so far; look for cross-library copies of eval works. (2) Gate probe. (3) Downloads/storage.

## 2026-10-12 ~21:25Z Tick: BSB download hung 50 min; stall watchdog added to the downloader (G12)
- **Downloads at 21:15Z:** project 84.0 GB of 1 TB (du -sb 21:2xZ).
  - IA: 375 items done / 966 skipped / 18 failed; 8,671 pages; 2.68 GB.
  - MZK: 827 / 8 / 2; 31,505 pages, 401 failed; 11.55 GB.
  - BSB: 322 / 20 / 2; 20,588 pages; 6.01 GB.
- **BSB hung.** Its unit was "active", but no ledger write since 20:26:39Z (50 min). The process sat in poll() with one HTTPS socket in CLOSE-WAIT to 138.246.102.22 (the server had closed it). py-spy was refused (no ptrace), so the exact line is unknown. Stopped by unit and restarted; it resumes from the ledgers.
- **MZK 401 failures:** 400 are "http 500" on every page of one book (uuid:4ccf129d-4c60-4a52-a9f6-531032d4549f, 17:41-19:15Z), 1 is a read timeout. A server fault on that book, not a pattern; failed items are retried on the next pass.
- **Fix: stall watchdog in ingest/scans.py (bulk mode).** If neither of the library's two ledgers has been written for 30 min (STALL_S), the process exits 75. The units now carry RestartForceExitStatus=75 and RestartSec=60, so systemd restarts them on that code only. A wall or a refusal still ends the run.
  - Unit test of `stalled()`: 2 sabotages RED, rows appended to ops/proofs.d/G12.tsv.
  - End-to-end: a 2 s window with no writes gave exit 75; writing every 0.5 s kept it running (exit 0).
  - **Not yet seen live:** systemd actually restarting on 75. Check the first time a STALLED line appears in data/logs/dl/bulk_*.log.
- All three units restarted at 21:20Z on the new code, with MemoryMax=8G. A restart begins a new pass, so the MZK failures are retried.
- NEXT: (1) Embedding key on the scans pool (G6, calibrated on the real same-page pairs). (2) Gate probe. (3) Downloads/storage; look for STALLED lines.
- Gate probe ~21:25Z: all 9 still GATED. Next tick: cron ee78e1c2 at 00:23Z.

## 2026-10-13 ~01:20Z Tick: embedding key measured on real scans; it does not work, dropped for scans (G6)
- **Downloads at 00:53Z:** all three units writing; 0 STALLED lines, NRestarts 0. Pages rows: IA 10,704, MZK 39,333, BSB 23,932. No new handoff rows.
- **Scans pool rebuilt:** 70,235 pages (bsb 23,950, IA 10,693, MZK 35,287, slub 305); 1,312 MZK pages dropped as excluded books.
- **New firewall/embed_check.py** (resnet18 embeddings cached in data/firewall/emb/, ~10 min for 70k pages with 8 processes, MemoryMax=32G).
  - Tests: 2 pass; 2 sabotages RED, rows appended to G6.tsv.
- **Result:**
  - Nearest-eval cosine over the pool: median 0.930, p99 0.968, max 0.985.
  - 8 real same-scan pairs (OmniOMR p299-p306 vs our MZK copies): 0.969-0.984.
  - The top 3 pool matches (0.985, 0.984, 0.981), looked at: all different music.
  - So the embedding cannot separate copies from unrelated pages, and it is not used as a filter (DECISIONS 2026-10-13). G6 on scans = book exclusion + pHash (same scan) + symbolic fingerprint on teacher transcriptions before self-training.
- pHash check rerun on the 70,235-page pool: 0 pages within 12 of an eval page (EXIT_CODE 0).
- NEXT: (1) The symbolic key needs teacher transcriptions, so it comes with the teacher-panel stage of PLAN_v2; write that into the self-training gate. (2) Gate probe, downloads.
- Gate probe ~01:25Z: 9 of 9 still GATED. Next tick: cron ee78e1c2 at 04:23Z.

## 2026-10-13 ~05:10Z Tick: the symbolic leak check is now a required step before pseudo-label selection (G6 inside G8)
- **Downloads at 04:53Z:** all three units writing; 0 STALLED, NRestarts 0. Pages rows: IA 13,379, MZK 46,827, BSB 28,349. No new handoff rows.
- **train/select.py:**
  - New `symbolic_clear(pool, eval_grams)`. Each page carries `grams` = {teacher: interval n-grams of that teacher's transcription}. A page is dropped (and listed as a leak) when any teacher's transcription has containment >= firewall.keys.SYM_THRESHOLD (0.3) with any eval answer.
  - It refuses a page with no fingerprint, and an empty set of eval fingerprints.
  - `select()` now refuses any page that symbolic_clear did not mark. So pseudo-label selection cannot run on unchecked pages. This is the only key that catches a different scan of a test work (DECISIONS 2026-10-13).
- **Tests:** tests/test_g8_select.py 11 pass, including a teacher whose transcription is a transposed eval answer: it is caught and named (teacher t2, eval page). The 10 existing tests now pass pools through the check.
- **Proofs:** 4 sabotages (no leak drop, no refusal of unchecked pages, empty eval fingerprints allowed, missing fingerprint allowed), all RED; rows in ops/proofs.d/G8.tsv.
- **Open:** SYM_THRESHOLD 0.3 was measured on exact transpositions, not on OMR output with errors.
  - Calibration available now on CPU, no GPU: real positives = competitor transcriptions of eval pages (copista-28m/2m, Audiveris, Transcoda) vs that page's answer; negatives = the same transcriptions vs every other answer. No sealed look is used, because nothing is scored through the harness.
  - Also still to write: the builder of eval_grams from the answer files (MusicXML/kern via music21).
- NEXT: (1) eval_grams builder + calibrate SYM_THRESHOLD on real OMR outputs. (2) Gate probe, downloads.
- Storage 92.4 GB of 1 TB (du -sb ~05:15Z). Gate probe ~05:15Z: 9 of 9 still GATED. Next tick: cron ee78e1c2 at 08:23Z.

## 2026-10-13 ~09:40Z Tick: eval-answer fingerprints built; symbolic leak threshold calibrated on real OMR output
- **Downloads at 08:53Z:** all three writing; 0 STALLED, NRestarts 0. Pages rows: IA 16,185, MZK 54,432, BSB 31,743. No new handoff rows.
- **New firewall/eval_grams.py:** interval n-gram fingerprints of all 737 eval answers, cached in data/firewall/eval_grams.json by answer sha256. 2 answers are too short to give any.
  - It crashed on 2 answers: musicorpus-test p096 (unpitched percussion) and quartets p217 (chord-symbol N.C.). Fixed in firewall/keys.melodic_lines, which now skips events with no pitch; test plus 1 sabotage RED (G6.tsv).
- **New ops/calibrate_sym.py** -> data/firewall/sym_calibration.json.
  - Data: 1,972 transcriptions, 75 unparseable, 194 too short, 1,703 measurable.
  - Single-transcription recall: 0.51 at 0.3, 0.54 at 0.25. Wrongly flagged: 0.06% at 0.3, 0.47% at 0.25.
  - Recall by tool at 0.3: copista-28m 0.60, copista-2m 0.58, Audiveris 0.22.
  - Any-tool recall per set at 0.25: quartets 1.00, Lieder 0.97, Polish 0.84, MusiCorpus (handwritten) 0.05.
- **Decision (DECISIONS 2026-10-13 ~09:40Z):** train/select.PSEUDO_LABEL_SYM_THRESHOLD = 0.25. Sabotage proof rerun RED; G8.tsv row updated. Handwritten works are not covered by this key: rule added that no scan source from CVC / Orfeó Català enters a pool before its shelfmarks are excluded.
- tests/test_g8_select.py + test_g6_firewall.py: 140 pass.
- NEXT: G6 pieces for the pool are now built (book exclusion, pHash, symbolic gate in selection). Next in the build order: review PLAN_v2 Part D for the next unbuilt step before any GPU (likely the teacher-panel run plan as a preregistered issue). Gate probe, downloads.
- Storage 97.1 GB of 1 TB (du -sb ~09:45Z). Gate probe ~09:45Z: 9 of 9 still GATED. Next tick: cron ee78e1c2 at 12:23Z.

## 2026-10-16 ~01:00Z Part D build review (fact-gathering; no GPU, no code change)
- Gate probe re-run 00:56Z: 9 of 9 still GATED (unchanged since 10-13 ~09:45Z); Llama 3.2 Vision dropped from the count.
- Part D expanded to buildable steps and checked against the repo: docs/PLAN_V2_PARTD_REVIEW.md.
  Phase 0 (G1-G12) built+proven; Phase 1 partial (4 eval sets ingested, CPU baselines only, CLAIMS.md 2 not-run); Phase 2 in progress (PDMX 254,054 rows, scans pool 70,235 pages, 128 GB of 1 TB); Phases 3-6 unbuilt.
- Only GPU figure anywhere in plan/issues: issue #23 Legato-2 reimplementation, ~45 H100-h (range 33-72). Part D itself gives no hours for the teacher panel or the Phase-4 arms.
- Recommendation in the doc (decision stays with the project): build the calibration set (Phase 2b), CPU-only, because it unblocks Phase 3, which gates the teacher panel and every Phase-4 arm; the teacher panel is blocked by the HF gate and cannot run now.
- (Section above written by a delegated read-only review worker; claims checked 10-16 ~13:10Z: train/prereg empty, CLAIMS.md 2 not run / 1 no competitor, issue #23 ~45 H100-h. Its WORKER_STATE.md was removed after this check; the review is docs/PLAN_V2_PARTD_REVIEW.md.)

## 2026-10-16 ~13:10Z Tick after a ~3-day idle gap (19 queued tick prompts, handled as one)
- **MZK finished early: host tripped 10-14 13:44Z** (5 x 403). Not reset (DECISIONS 2026-10-16). Final: 2,145 books, 94,488 pages, 35.2 GB; unit inactive.
- **IA:** 1,859 done / 8,305 skipped / 33 failed of 14,341 listed (10,197 processed); 75,946 pages, 25.8 GB. 1,061 items processed in the last 24 h, so ~4 days left.
- **BSB:** 1,148 / 48 / 10 of 8,000; 72,557 pages, 22.5 GB. 309 items/24 h, so ~22 days left.
- 0 STALLED lines, NRestarts 0 on IA and BSB. Project 147.2 GB of 1 TB (du -sb ~13:00Z). No new handoff rows.
- Part D review accepted. NEXT: build the G7 calibration set (Phase 2b): human transcriptions already on disk, split so they never train. CPU only.

## 2026-10-16 ~14:30Z G7 calibration set, part 1: MusiCorpus validation (206 pages)
- **Harness file kept frozen.** Adding a "calibration" tier to eval/harness.py would change harness_hash, and 15 stored results carry a54b911a7e2d358b; the sealed looks behind them cannot be retaken. Reverted before any use; hash checked unchanged. Calibration sets therefore live outside the harness, in data/calibration/<set>/ (eval/AGENTS.md).
- **New eval/ingest_calibration_musicorpus.py** -> data/calibration/musicorpus-calib: 206 pages of 206 (CVC.Dolores 186 handwritten, UFAL.OmniOMR 20), tier "calibration", plus works in eval/calibration_works.jsonl.
  - It refuses a page whose image or answer equals an eval page, and an OmniOMR book missing from firewall/excluded_source_items.txt. All 20 validation books were already listed.
  - tests/test_calibration_ingest.py: 3 pass; 2 sabotages RED (G7.tsv).
- **The leak tools treat calibration like eval:** firewall/eval_grams.py (now 943 answers, 5 with no n-grams), firewall/image_check.py (943 pages, 5 sets), firewall/pool.py (PDMX drops calibration works too; test plus 1 sabotage RED, G6.tsv). ops/calibrate_sym.py stays on eval sets only.
- **Rebuilt:**
  - data/pools/scans.jsonl: 240,378 pages (bsb 72,594, IA 75,959, MZK 91,520, slub 305); 2,968 MZK pages dropped as excluded books.
  - PDMX pool: 254,054 rows, 23 dropped (calibration works match no PDMX row).
  - pHash: 0 pool pages within 12 of any eval or calibration page.
- NEXT: calibration part 2, OLiMPiC scanned dev+test (data/raw/lindat.mff.cuni.cz/11234__1-5419, systems, CC BY-SA). Then run eval/calibrate.py's per-error-type measurement on real pages (Phase 3a), and the M3 report.

## 2026-10-16 ~19:30Z Calibration set 2 + first real checker numbers
- Built data/calibration/olimpic-scanned-calib: 2,529 printed piano systems from OLiMPiC 1.0 Scanned (dev+test), CC BY-SA. 26 Lieder songs (401 systems) left out because they are eval works; 1 system with no notes left out. eval/ingest_calibration_olimpic.py, tests/test_calibration_olimpic.py (3 RED proofs in G7.tsv).
- eval/calibrate.py: planting now skips percussion notes and chord-only voices (2 tests, 2 RED proofs). Full suite 651 passed before these fixes; calibrate tests 21 passed after.
- Leak re-check (omr-leak-recheck, EXIT 0): PDMX pool 253,661 rows, 416 dropped as works of eval or calibration sets (was 23); 3,472 eval+calibration answers for n-grams; pHash: 240,378 pool pages vs 3,472 eval+calibration pages, 0 within 12.
- Checker measurement (ops/calibrate_checkers.py 200 3 -> data/calibration/checkers.json, EXIT 0), measure_durations_ok, 200 planted errors per type per seed, seeds 0-2, FAR bound 0.10 written before measuring:
  - musicorpus-calib (206 handwritten pages): rejects 59.7% of the CORRECT answers (CI 0.53-0.66). FAR rhythm 0.035/0.075/0.06, drop_note 0.06/0.055/0.04, voice 0.125/0.11/0.12; pitch-type errors 0.40 (= the 40% of pages it accepts anyway). Usable for 0 types: refused on false rejects.
  - olimpic-scanned-calib (2,529 systems): rejects 2.4% of correct answers, but accepts 96.5-98% of rhythm errors and 97-97.5% of dropped notes. Cause checked: 17 of 20 sampled system answers carry no time signature (only a song's first system has one), so the checker skips them. Usable for 0 types.
  - Verdict: the measure-length check filters nothing as written. Not used by any filter. DECISIONS 2026-10-16 ~19:30Z.
- Trainboard: specs/historical-omr.yaml committed in trainboard (38a728c, 23feb7f), numbers from ops/board.py; MZK matches the recorded final (2,145 books, 94,488 pages).
- NEXT: (1) M3 calibration report (data/reports/) with these numbers; (2) carry the time signature into single-system answers (from the song's first system) and re-measure, and find out why 60% of correct MusiCorpus answers fail the bar-length check; (3) re-arm cron before 10-18.
- 2026-10-16: mechanical chores (restart a stopped download unit, re-run a known scorer over a list) go to the pi caretaker via ~/claude-code-config/supervisor/CARETAKER_CHORES.log (Ruggero's rule, ~/.claude/CLAUDE.md:121); once asked, not done here too. Nothing handed off yet.

## 2026-10-16 ~22:40Z Checker re-measured after the two fixes: still usable for 0 error types
- Run: unit omr-calib-checkers2, `ops/calibrate_checkers.py 200 3`, EXIT_CODE 0, data/calibration/checkers.json (v1 kept in checkers.v1-2026-10-16.json). 4,516 OLiMPiC part-lines got a carried time signature; 0 unparsable on both sets.
- musicorpus-calib (206 handwritten pages): wrongly rejected correct answers 0.597 -> 0.515 (95% CI 0.447-0.582). FAR rhythm 0.18/0.19/0.19, drop_note 0.145/0.175/0.165, voice 0.24/0.23/0.25 (seeds 0/1/2, n=200 each); pitch-only types 0.485 (the check cannot see them by design).
- olimpic-scanned-calib (2,529 printed piano lines): wrongly rejected 0.024 -> 0.235 (CI 0.219-0.252), because lines are now actually checked. FAR rhythm 0.97 -> 0.545/0.59/0.555, drop_note 0.57/0.545/0.525, voice 0.49/0.48/0.485.
- Policy (FAR bound 0.10, FRR bound 0.2, both fixed in advance): no type used on either set, any seed.
- Why correct printed lines still fail (40 random songs, 525 lines, 111 rejected; 246 bad bars): 173 are SHORT bars inside multi-voice measures (a second voice that covers only part of the bar, legal MusicXML), 50 short single-voice bars, 23 long. Song 5058194 shows cross-staff writing: a bar holds 3.5 beats on one staff and 0.5 on the other, together a full 2/2 bar.
- DONE 2026-10-16 ~23:30Z, last refinement (commit 243d90b, unit omr-calib-checkers3 EXIT_CODE 0, data/calibration/checkers.json; v2 kept in checkers.v2-2026-10-16.json): a bar passes when its fullest voice fills it exactly.
  - musicorpus-calib: wrongly rejected 0.495 (CI 0.428-0.563, n=206). FAR rhythm 0.18/0.19/0.195, drop_note 0.175/0.215/0.195 (seeds 0/1/2, n=200).
  - olimpic-scanned-calib: wrongly rejected 0.100 (CI 0.089-0.113, n=2,529), now under the 0.2 bound. FAR rhythm 0.655/0.67/0.635, drop_note 0.695/0.675/0.66, voice 0.625/0.585/0.595, all far over 0.10.
  - VERDICT (as written in advance): the bar-length check is REFUSED on both sets, for every error type; tuning stops. On printed lines it rejects few correct answers but lets about two thirds of planted rhythm errors through (most lines are 2-4 bars, and the first and last bar of each are exempt).
- 2026-10-17 ~00:15Z tick: BSB 1,219 books / 78,458 pages, IA 1,981 / 84,775, both units active; 152.9 GB of 1 TB; no new handoff rows (all 10-10).
- DONE: checker part of M3 as a generated table, data/reports/m3_checkers.md (ops/report_calibration.py, from checkers.v1/v2/v3-2026-10-16.json). Reading note: v1 handwritten rhythm FAR 0.035-0.075 looked good only because v1 rejected 60% of correct pages anyway.
- NEXT for M3, needs GPU (so a GitHub issue first, lane via pick-lane.sh): run the baseline models we already score on eval sets over both calibration sets, to measure teacher error correlation (G7 "effective independence") and whether teacher agreement is a usable signal per error type. The bar-length check stays refused. The M3 email waits for that table plus the shortcut probes.
  - Scoping (00:30Z): on handwritten pages every baseline we have is almost always wrong (OMR-NED on musicorpus-test, n=1 each: copista-28m 0.868, copista-2m 0.877, audiveris 0.979, n=309 pages), so agreement between them says nothing there; measure teacher correlation on olimpic-scanned-calib only. Teachers that run on CPU: copista-2m, copista-28m (eval/run_copista.py), audiveris 5.9.0 (eval/run_audiveris.py); transcoda-59M needs a lane. Caveat to carry: Copista trained on PDMX, which contains OpenScore Lieder, the source of OLiMPiC, so its errors on these lines are flattering and its correlation with others may be understated.
  - 2026-10-17 tick: BSB 1,241 books, IA 2,013; 154.4 GB of 1 TB; no new handoff rows.
  - Tick 2026-10-17 ~04:30Z: BSB 1,267 books, IA 2,055; 156.2 GB of 1 TB; no new handoff rows. Copista done: copista-2m 2,529 lines, 1 without output, NED 0.307; copista-28m 2 without output, NED 0.288 (SCORE_EXIT 0 both). Audiveris at 2,342 of 2,529. Analysis script ops/teacher_correlation.py written; dry run on the two Copista sizes: Spearman of per-line NED 0.815 (CI 0.791-0.835), phi "wrong note" 0.576. Watcher: session background task runs the 3-teacher analysis when omr-teach-audiveris ends (log data/logs/teacher_corr.log); fallback next tick.
  - IN FLIGHT (issue #27, filed with the measurement fixed in advance): teachers over all 2,529 olimpic-scanned-calib lines, outputs in data/calibration/teachers/olimpic-<teacher>/, each scored per line by the new eval/score_calibration.py (same musicdiff command as the harness, harness untouched, no eval look).
    - unit omr-teach-copista (MemoryMax 64G): copista-2m then copista-28m, logs data/logs/teach_copista_{2m,28m}.log (EXIT_CODE and SCORE_EXIT lines). ~4-17 s per line at 12 parallel.
    - unit omr-teach-audiveris (MemoryMax 180G, 16 JVMs): log data/logs/teach_audiveris.log. ~70 s per line: several hours.
    - Smoke on 12 lines (not a result): copista-2m 12/12 outputs NED 0.123; Audiveris 10/12, NED 0.627.
    - Watcher: next cron tick reads the logs. When both SCORE_EXIT 0: write the correlation analysis exactly as issue #27 states (phi per pair for "any wrong note" and each musicdiff category with >= 100 affected lines, Spearman of per-line NED, bootstrap CI), post numbers on #27 (do not close it).

## 2026-10-17 ~09:27Z Teacher error correlation done (#27, CPU, olimpic-scanned-calib, n=2,529 lines)
- Audiveris finished: 217 of 2,529 lines without output (8.6%, under the 30% kill rule, kept), NED 0.680. Copista-2m 0.307 (1 no output), copista-28m 0.288 (2).
- Spearman of per-line NED (ed / symbols in both scores), bootstrap 2,000 seed 0: copista 2m vs 28m 0.815 (0.791-0.835); copista-2m vs Audiveris 0.184 (0.144-0.225); copista-28m vs Audiveris 0.192 (0.153-0.235). phi "wrong note": 0.576 / 0.052 / 0.060.
- Reading: the two Copista sizes count as one reader. Audiveris errs on different lines but is wrong almost everywhere (wrong note on 2,290 of 2,311 lines), so its independence buys little; agreement Copista+Audiveris is not yet a usable label filter. Hairpin/tuplet categories correlate in every pair (0.5-0.77): likely an element-present effect.
- Verified: Spearman, phi and counts recomputed from scores.jsonl outside the script, match. With ed / ground-truth symbols the Copista-Audiveris Spearman is 0.093-0.094 (same conclusion).
- Posted on #27 (left open for the auditor). Report: data/reports/teacher_correlation_olimpic-scanned-calib.{md,json}.
- NEXT for M3: shortcut probes, then tier noise; then the M3 email with the checker table + this table.

## 2026-10-17 ~14:17Z Tick: G7 shortcut probe built, proven, measured on both calibration sets (CPU)
- Downloads: omr-bulk-bsb_mdz and omr-bulk-internet_archive active. Disk 157.7 GB of 1 TB (du -sb). No new handoff rows (all 10-10).
- Built eval/shortcut_probe.py: features that carry no music (paper tone/spread/percentiles/noise, solid-ink tone, contrast, RGB tint; no image size, no ink amount), linear classifier, folds hold whole songs/works, balanced accuracy with a bootstrap CI over groups; flagged iff CI lower bound > chance + 0.05 (bound written before the first measurement). tests/test_g7_shortcut.py 9 tests; 8 mutations in ops/proofs.d/G7.tsv, all RED.
- v1 (features over all non-ink pixels) flagged "notes per measure above median" on olimpic: 0.617 (0.572-0.659). Per-feature check: paper_std (corr with notes/measure 0.18), paper_p5 (-0.14), ink mean (-0.13) carried it; tone/noise/tint alone 0.48-0.52. Cause: grey glyph edges counted as paper and ink mean depending on filled heads vs thin lines, i.e. content, not a nuisance shortcut. v2: paper excludes pixels within 2 px of ink; ink tone = 10th percentile of ink. Test reproducing the leak added, RED on v1. v1 kept as data/reports/shortcut_probe.v1-2026-10-17.{md,json}.
- v2 result, none flagged: olimpic (2529 lines, 180 songs) key_sign 0.325 (0.276-0.378, chance 0.333), triple 0.437 (0.378-0.496, 328 lines with a time signature), dense 0.519 (0.476-0.563); musicorpus (206 pages, 14 works) key_sign 0.380 (0.244-0.518), triple 0.370 (0.263-0.569), dense 0.519 (0.401-0.690). Musicorpus has only 14 groups, so its CIs reach 0.57-0.69: it cannot exclude a moderate shortcut.
- The probe's main job is still ahead: run it on the fake-scan engine output (synth/), where paper and degradation are chosen per score.
- NEXT for M3: per-tier label noise, then the M3 email (checker table + teacher correlation + this table).

## 2026-10-17 ~17:40Z Budget du fix (manager request) + agreement-selected label noise (#27, CPU)
- ingest/budget.py (84e7c0d): one du -sb walk per 10 min shared by all processes (du.lock + usage.json cache); bytes released since the walk are added to it at their reserved size; a forced re-walk runs only before a refusal. Ingesters restarted 16:57Z: 2 du walks in the next 15 min (was one per finished book). Manager told.
- Label noise when a second teacher agrees (ops/agreement_tiers.py; preregistered on #27). Label = copista-28m; 2,308 lines common to both partners (2 dropped: musicdiff cannot parse 28m's output for o0138, o0541). Label NED pooled, bootstrap 2,000 seed 0:
  - partner copista-2m: top 10% 0.129 (0.098-0.167), top 25% 0.126 (0.107-0.147), all 0.270; Spearman 0.558
  - partner Audiveris: top 10% 0.139 (0.105-0.178), top 25% 0.134 (0.117-0.153), all 0.270; Spearman 0.424
  - Preregistered reading: CIs overlap, so no partner is the better filter. Either one halves label noise at the 25% cut. The two top-25% sets share 198 of 577 lines (union/intersection untested). Recomputed from the pair files outside the script: identical.
- Report data/reports/agreement_tiers_olimpic-scanned-calib.{md,json}. Posted on #27 (left open).
- NEXT: M3 email (checker table + teacher correlation + shortcut probe + this table).
- 2026-10-17 ~17:50Z M3 email sent (notify.sh mail rc=0): checker table, teacher correlation, agreement tier noise, shortcut probe. NEXT: M2 corpus card while downloads run.

## 2026-10-17 ~17:45Z M4 started early (manager, from Ruggero: no trained model yet); grid search queued behind it
- Issue #28 filed (stage 1 data recipe): SMT from scratch, piano lines -> ekern; arms GrandStaff / OLiMPiC synthetic / mix at 3.75k/7.5k/15k, seed 0, then 3 seeds for the two closest. tuning-dev = OLiMPiC scanned dev (1,437), confirm = scanned test (1,092). Score-id overlap OLiMPiC syn train vs scanned dev/test: 0.
- Stage 1b (manager ask, agreed): PDMX piano alone vs PDMX + OpenScore + Mutopia + humdrum-polish (minus Polish eval works), rendered as line-length chunks with Verovio; JRP/GregoBase left out (no gabc converter; no human-answer dev set in mensural/chant notation; manager asked Ruggero about the PRAIG mensural sets).
- In flight: sonnet worker building train/kern_target.py (MusicXML<->ekern, roundtrip NED on 300 dev lines, build-olimpic, build-grandstaff). I write train/train_smt.py. Lane: hel 18:00-05:50Z (one card; the other may host the local LLM for the grid), then pick-lane (musica-lnz earliest 22:08Z on 10-17).
- QUEUED after #28 is running (manager, from Ruggero): fill registry/grid_empty.tsv (2,356 slots) with ~/claude-code-config/bin/pi-grid.py; fetch only via ingest/polite.py; accept a cell only if every URL is a 200 in polite's log and every "none found" cites a probe the cell logged; engines Kimi, then free OpenRouter only after 00:00Z, then local LLM on hel (LANE=hel bin/local-llm.sh up, 18:00-05:50Z); never paid DeepSeek. Kinds with answers first. Level 2 feed = count items via API; level 3 = canary download. Spot-check 10% before registry/sources/. Report accepted/failed/pending + new sources with measured counts.
- Grid additions (manager, from Ruggero, 17:5xZ): engine ladder kimi -> free OpenRouter -> local (no paid flash, key $3.79). First wave ONLY kinds with answers (machine-readable scores, paired scans, OMR datasets, chant/mensural transcriptions); in every brief rank sources with transcriptions above those without; unlabelled scan collections after. Funnel ledger from day one: one row per candidate, exactly one state found -> checked (licence, access, API item count) -> sample downloaded -> ingested, or rejected + reason code; each stage a pi-grid level fed by `pi-grid.py feed`; transient failures back to pending with retry date (max 3); needs-access rows go to RUGGERO_ASKS (never email in his name); counts per state on the board.
- Grid level 2 (manager 18:2xZ): use ~/claude-code-config/bin/acquire.py + pi/acquire/README.md (commit 7c5ceab), input = our funnel ledger; we supply criteria.md (worth it = transcribed music; unlabelled scans rank lower), fetcher.md (ingest/polite.py usage) and fetch-log commands for polite.py's log format. No separate runner.
- 2026-10-17 19:06Z #28 RUNNING on hel card 1 (card 0 taken by the local LLM vLLM since 18:52Z): queue jobs/queue_stage1_card1.txt then jobs/queue_stage1_card0.txt chained (9 seed-0 runs, 2k/4k/8k lines x grandstaff/olimpic-syn/mix, 80 epochs). First run stage1-data-recipe.olimpic-syn.n8000, train pid 2012087 on hel. ~14 steps/s after moving batch building into DataLoader workers (was 3/s); all 9 expected done ~23:30Z; jobs/hel_run.sh stops anything at 05:50Z (resume from last.pt). Scorer unit omr-score-stage1 on artemis scores each run on tuning-dev when its decode ends (log jobs/score_stage1.log). Watcher: next tick reads jobs/hel_queue.1.log, jobs/score_stage1.log.
- Data for #28: GrandStaff 41,598 lines, OLiMPiC synthetic 14,390 converted (4.2% dropped). G6: 3,937 GrandStaff + 1,233 OLiMPiC lines excluded by 6-gram containment; 417 OLiMPiC songs (5,396 lines) excluded as eval works -> 8,263 OLiMPiC lines left, so sizes lowered to 2k/4k/8k before any result (b34fce0). Format floor: ekern round trip costs NED 0.066 on 295/300 dev lines (slurs, dynamics, articulations, pedal, text not representable).
- Manager 19:2xZ: nothing of ours on hel card 1 at 05:50Z (hel_run.sh enforces it; resume next night or another lane). Post each tuning-dev NED as scored, with n_seeds, and say which come close to the 0.066 format floor. Acquire kit changing tonight: sample_check_cmd = hints only; every worth_it sample gets a second-model round quoting 5 verbatim items checked against `sample_text_cmd {SAMPLE}` (print kern/MusicXML/MEI text, or title/composer lines for PDF sets); disagreement -> third model. WAIT for the manager's kit-commit ping before writing acquire.json. Engines tonight: only `local` (gpt-oss-120b on hel) until 05:50Z; fetch-log check + second round stay on.
- 2026-10-17 19:1xZ source grid level 1 (find) built: data/sweep/find (1,092 cells, kinds with answers first: machine_readable_scores, omr_datasets, chant_liturgical, early_printed_partbooks, folk_ethnographic). ops/probe.py now logs GRID_TASK per call; check.py accepts a cell only on 200 fetches by that cell since the attempt start (proven: 6 fakes rejected, 1 real accepted). Engines tonight local x3 (kimi + free out: pi-grid stops when free is out). Pilot of 11 cells running (unit omr-grid-find-pilot3, log data/logs/grid_find_pilot.log).
- 2026-10-17 19:34Z find pilot (11 cells, local gpt-oss-120b): 5 accepted, 6 failed. Re-checked with stricter NONE rules: AD, AF failed (guessed URLs); PL "none found" cited google.com/wikipedia.org/archive.org roots although Polish Humdrum scores exist (known positive, so a false none). check.py now also needs each cited "none" page to be below a site root and not a search engine/Wikipedia; proven RED on PL and AR, AM (3 source rows) still accepted. AD AF AR PL outputs moved to data/sweep/find/rejected_by_v2/. DECISION: local-engine "none found" is weak evidence; such cells get rerun on kimi when it is back.
- 19:35Z FULL find grid running: unit omr-grid-find, 1,091 cells, local x3, parallel 8, log data/logs/grid_find.log (engine stops 05:50Z -> pi-grid STOP_NO_ENGINE; restart tomorrow with kimi,free,local and --again).
- 19:43Z Grid level 2 (acquire, kit 13296e5): funnel ledger data/sweep/funnel.tsv (data/sweep/build_funnel.py: accepted find rows, one row per normalised URL, transcribed first; idempotent, run twice: 11 rows then +0). data/sweep/acquire/{acquire.json, criteria.md (worth it = transcribed/paired, >=50 items, held list), fetcher.md (ops/probe.py, new --out FILE saves raw bytes), fetch_log.py (proven: 5 cases incl. wrong task, too early, refused-counts, refused-not-ok), sample_text.py (one block per score item: title/composer tags + first encoding lines; zip/tar/mxl/kern/MEI/MusicXML/ABC/GABC/LilyPond/PDF metadata; tested on JRP kern tar, Mutopia PDF, OpenScore MusicXML)}. worker_cwd true. Round 1 running: unit omr-acquire-r1, 11 cells, engines kimi,free,local, log data/logs/acquire_r1.log. NEXT: acquire.py apply, build, run verify grid, apply; then rebuild funnel as find cells land; spot-check 10% before registry/sources/.
- 19:4xZ #28: olimpic-syn n8000 at step 23,900 of 40,000 (loss 0.108). Storage 176.4 GB of 1 TB (du -sb).
- 19:46Z find grid restarted at --parallel 16 (manager: hel engine had 2-4 running, 0 waiting, 17% KV cache). Status before restart: 10 accepted, 6 failed, 1,076 pending; 61 attempts all answered by local/local-engine.
- 19:53Z acquire round 1 done on kimi (k3 answered all 11): 1 worth_it = Essen folksong collection, Austrian part (github ccarh/essen-folksong-collection europa/oesterrh, 104 kern songs by its listing; sample 5 songs, probe log shows the listing + raw files fetched 200 by that cell). 9 not_worth (audio, catalogue search pages, scans-only shops, an OMR code repo, 8notes too_small), 1 blocked (Armenian shop, POST-only). I read the Essen sample myself: real **kern melodies with titles, no composer (folk). sample_text.py fixed to split concatenated kern files at *- (was 1 block for 5 songs; now 5). Round 2 running (unit omr-acquire-v1, log data/logs/acquire_v1.log; apply + build run after it). Note: the Essen cell's blocks were cut before the fix (1 block).
- 20:01Z acquire round 2 done (local/gpt-oss): 8 of 10 agreed with round 1, 2 cells failed (anmmedia.am, digital.library.unt.edu: stay to_verify, wait for a third model). Funnel: 1 to_download (Essen folksongs Austria, 104 kern files; I recounted the GitHub listing myself through probe.py: 104 of 104 .krn), 9 rejected, 2 to_verify... (anmmedia, unt) . NEXT: downloader for to_download rows (whole Essen collection, not per country: the find grid will surface other Essen folders as separate rows).
- 20:01Z #28 first run (olimpic-syn n8000) trained + decoded (1,396 lines), but scoring crashed: music21 StreamException (a measure added twice) in the MusicXML export of one predicted line, uncaught by eval/convert_kern.py. Fix in train/kern_target.ekern_to_musicxml: a music21 export error = that line unconvertible (scored as no output); tests pass. Found too: jobs/score_stage1.sh logged EXIT_CODE via "$(date) ... $?", and the $(date) substitution resets $?, so every score was logged as 0 (proven: false; echo "$(date) $?" prints 0). Fixed (rc=$? first), scorer unit restarted. hel_run.sh is not affected (no substitution before $?).
- 20:10Z #28 FIRST SCORE: olimpic-syn n8000 seed 0 tuning-dev NED 0.426 (CI 0.408-0.445, n_seeds=1; 1,396 lines; 1 unconvertible; 16 hit max len); 0.79 GPU-h, 1.76e17 FLOPs (budget 3e17), final train loss 0.045. Posted on #28 and to the manager. Funnel counts 20:10Z: 1 to_download, 7 rejected, 1 blocked (rejected:no_route), 2 to_verify (round 2 failed, need a third model).
- 20:30Z find grid had stopped 19:47:48Z with STOP_NO_ENGINE (manager: one malformed gpt-oss tool call made pi-worker call the engine unavailable; kit fix coming; restart when it happens). Of 80 local attempts: 46 rejected on the NONE rule, 8 wrong column count, 17 accepted. DECISION (manager suggestion): tonight local records only sources it found; a cell where it finds nothing writes a DEFER row (brief + check.py; DEFER claims nothing, is accepted, build_funnel ignores it). NEXT (00:23Z tick, kimi): collect DEFER cells into a new grid (data/sweep/find-kimi) with the NONE rule, engines kimi,free,local. Restarted 20:30Z (1,070 cells, 16 workers). Watcher b60gq272b tells me when it stops; restarts are by hand (an auto-restart loop with rm was refused by the safety check, not worked around).
- 20:34Z #28 scored: olimpic-syn n4000 seed 0 NED 0.575 (CI 0.561-0.588, n_seeds=1), 0.39 GPU-h, 8.81e16 FLOPs. olimpic-syn so far: 4k 0.575, 8k 0.426.
- 20:52Z kit d7269b7 (one malformed model reply = a rejection, not a dead engine; worker shims refuse recursive scans). Find grid restarted on it (unit omr-grid-find, 973 pending, 16 workers); manual-restart watcher stopped. Grid at 20:52Z: 101 accepted (24 source rows, 78 DEFER, 9 strict NONE), 18 failed. Funnel 24 rows (9 transcribed=yes). Acquire round 1 + 2 on the 13 new rows: unit omr-acquire-r2 (output in journalctl --user -u omr-acquire-r2), watcher bhy6di3pf. Manager ~23:30Z: local engine switches gpt-oss-120b -> Laguna-S-2.1 on both hel cards once #28 frees card 1, ~10 min down.
- 20:55Z tick: #28 run 3 (mix n4000) at step 20,000; BSB unit self-restarted after a 1,800 s stall (exit 75, by design); IA running; no new handoff rows (all 10-10). Stage 1b data: sonnet worker pdmx-lines building train/build_pdmx_lines.py -> data/datasets/pdmx-piano (solo-piano PDMX, eval works excluded by work key, ekern chunks of whole measures, Verovio one-system renders, fixed 219 vocab, leak check), pilot 200 scores then >=45k lines. I verify its counts before any prereg.
  Storage 20:58Z: 177.2 GB of 1 TB (du -sb).
- 21:07Z #28 scored: mix n4000 seed 0 NED 0.738 (CI 0.728-0.747, n_seeds=1), final train loss 0.320, 0.39 GPU-h.
- 21:10Z Target dialect check (manager ask, CPU): token types per line, GrandStaff (41,598) vs OLiMPiC synthetic (14,390), and 200 vs 200 (seed 0). The two sets follow different conventions:
  - explicit-accidental mark X: on 73% of OLiMPiC lines, 5% of GrandStaff (musicxml2hum marks every printed accidental; native GrandStaff kern only courtesy ones). Measured effect on scoring: none (roundtrip of 300 dev answers, ekern with X vs X removed: pooled NED 0.06647 both, identical error counts, 295 scored).
  - only in GrandStaff: UPPERCASE meter symbols *met(C) / *met(C|) (OLiMPiC writes lowercase *met(c)/(c|), so does GrandStaff mostly; corrected 21:15Z), partial-beam hooks k and < > (L<, LL>, ...; ~3,000 lines), repeat barlines ==:|! / =:|!|:, leftover *staff1/*staff2 (323 lines).
  - only in OLiMPiC (rare): *M3/2, JK, clefC1, odd durations.
  - content differences too: GrandStaff sits higher (gg/aa on 60%/54% of lines vs 33%/27%) and repeats the meter on every line (*M3/4 on 30% vs 3%: OLiMPiC system crops carry meter only on the first system, as printed).
  So the mix arms (and GrandStaff vs OLiMPiC) measure data + target dialect together; the higher mix train loss (0.320 vs 0.106 at 4k) fits two conventions for one image style. #28 runs on as preregistered; the result note will say so. Follow-up (prereg'd before GPU): one normalised dialect for every source (drop X, map *met and beam hooks to one convention), re-run only the arms the decision depends on.
- 21:12Z DECISION: #28 prereg amended before any GrandStaff/mix-8k/2k result: the 5 remaining as-converted GrandStaff/mix runs dropped (card-0 queue emptied before the chain opened it; original kept as jobs/queue_stage1_card0.deferred.txt); all 9 arms re-run on one normalised dialect (spec in the prereg), built and proven first. Why not convert tonight: a hasty normaliser could add its own mismatch, and a clean table needs the 3 OLiMPiC arms on the same dialect anyway. hel card 1 frees after olimpic-syn n2000 decode (~21:40Z) -> manager can switch the engine early.
- 21:13Z (clock note: the amendment was stamped 21:35Z by mistake; real time 21:12Z, commit d671cb5 21:13:03Z). hel queue: olimpic-syn n2000 done 21:12:49Z, the card-0 queue read the emptied file and ended the same second; no GrandStaff/mix-8k/2k run directory exists. hel card 1: 0 MiB, no process of ours (21:13Z). Card 0: the local LLM (88 GB).
- 21:22Z Normalised dialect built and proven: train/normalise_dialect.py (+ tests/test_normalise_dialect.py, red on an identity normaliser and on a whole-token-only check that missed < > inside L< / [>, green after). data/datasets/grandstaff-norm (7,412 of 41,598 lines changed), olimpic-synthetic-norm (10,471 of 14,390). Same MusicXML before/after for 500/500 changed GrandStaff and 498/500 OLiMPiC lines (2 lose a printed courtesy flat); comparison shown sensitive (63/63 one-pitch, 81/81 one-beam changes). Prereg train/prereg/stage1n-data-recipe.json written 21:22Z before any run; queue jobs/queue_stage1n.txt (9 runs, same rule/sizes/steps/seeds; select() picks the same ids as the as-converted runs, checked on hel: 8,000 ids identical, 0 X left). Runs next hel night (from 18:00Z 10-18) or earlier lane via pick-lane. Manager 21:21Z: local engine switching to Laguna-S-2.1-FP8 on both hel cards, grids will stop; restart after its smoke test; Laguna unchecked for fabrication.
- 21:22Z acquire round on 24 candidates: 1 to_download (Essen Austria), 8 to_verify (incl. 2 round-1 worth_it: github ujfjhz/ChineseMusicScore ~200 'paired', Pepi Frommelt Stiftung LI ~2,000 XML scores), 12 rejected (6 off_topic, 3 robots_no, 2 no_route, 1 no_author), 3 still found (round 1 open). Round 2 waits for the engine (Laguna switch). NEXT after the manager's smoke-test message: restart omr-grid-find and the acquire verify grid; check Laguna claims vs probe log.
- 21:24Z #28 scored (record only): olimpic-syn n2000 seed 0 NED 0.786 (CI 0.779-0.792, n_seeds=1), 0.20 GPU-h. As-converted OLiMPiC curve: 2k 0.786, 4k 0.575, 8k 0.426.
- 21:36Z stage1n (#28, one dialect) RUNNING at MUSICA Linz (idle queue, 1 H100 each): jobs 158904 grandstaff, 158905 olimpic-syn, 158906 mix (each its 8k/4k/2k queue, jobs/musica/queue_stage1n.<arm>.txt; jobs/musica/queue.slurm = train + decode, resume, 15-min stall kill). Started 21:36Z. Setup: jobs/musica_pack.py tar (depth-1 git clone at 4cbe24a + SMT + selected 16,002 train images + 1,396 tuning scans, paths rewritten to /data/fs201045/rl41113/historical-omr), copied 1.6 GB in 7 min; overlay job 158903 put transformers 4.49.0, tokenizers 0.21.4, hf-hub 0.36.2, scikit-image 0.25.2 in historical-omr/overlay (PYTHONPATH; shared venv untouched), import check OK. Scoring stays on artemis: copy back pred/ + manifests, then predict_smt score. Grids restarted 21:35Z on Laguna-S-2.1-FP8 with --again (585 connection-error attempts during the switch; 233 accepted, 221 failed before).
- 21:38Z Stage 1b data built (sonnet worker pdmx-lines, numbers re-checked by me): data/datasets/pdmx-piano, 80,002 one-system lines from 14,585 PDMX piano scores (1-2 piano tracks, no licence conflict, 2 scores dropped as eval works by work key), Verovio renders, fixed 219 vocab (5,799 chunks dropped for unknown tokens), stopped at the 80k cap after 141,100 of 180,794 selected scores. Leak check: 4,608 lines excluded (0.25 6-gram), 43,842 too short to check. I re-counted rows/ids/scores/excluded from the files and looked at 2 random renders (brace, both staves, clefs/keys right). pdmx-piano-norm built (27,758 lines changed; normaliser check 499/500 identical MusicXML). Extracted MusicXML left in /tmp/pdmx-piano-raw (922 MB, artemis local disk) for reruns. NEXT: stage 1b prereg (fixed 40k steps; 8k/16k/32k lines) after the stage1n table.
- 21:40Z PDMX lines filtered for stage 1b (train/pdmx_line_filter.py -> pdmx-piano-norm/work_exclusion.json): 2-track scores out (16,430 lines; both staves start treble in 33% of them vs 10% for 1-track, so many are duets/melody pairs), lines with >8 barlines out (3,897; worker could not cut at spine splits or held ties), eval works incl. olimpic-scanned songs: 0 more lines. Usable after leak + filter: 56,307 of 80,002 (enough for 8k/16k/32k). Worker's other open points: 43,842 lines too short for the n-gram check; chunk headers rebuilt at cuts, not roundtripped; build order = sorted path, stopped at 80k.
- 21:45Z Linz jobs 158904-6 FAILED at import (skimage in the overlay lazily imports scipy, absent from the shared venv; my overlay check only imported skimage, not skimage.transform). Fixed: overlay adds scipy 1.18.1 and the check now runs SMT augment() 20 times + the SMT model import; failed logs kept as train.log.failed-importerror. Resubmitted: overlay 158914, queues 158915 grandstaff / 158916 olimpic-syn / 158917 mix (afterok). Check at ~21:55Z.
- 21:56Z Second Linz attempt failed too: scipy==1.18.1 needs Python 3.12 (shared venv is 3.11), so it never installed, and the overlay job exited 0 after its check failed (echo after python), letting the queue jobs run. The new check did go red (augment() raised), which is its failing proof. Fixed: scipy>=1.14,<1.17, uv failure exits 1, job exits with the check's code. Resubmitted: overlay 158922, queues 158923/158924/158925.
- 22:06Z Third Linz attempt runs: overlay 158922 printed OVERLAY OK, EXIT_CODE 0 (scipy 1.16.3). All three stage1n queues training (grandstaff 2,300 / olimpic-syn 2,900 / mix 2,100 steps after 8 min, ~0.085 GPU-h per 2,000 steps). A queue is 70k steps (40k+20k+10k) ~ 4.7 h, over the 4 h limit; train_smt resumes from last.pt, so follow-ups chained afterany: 158934 (grandstaff), 158935 (olimpic-syn), 158936 (mix). Expected all 9 decodes done ~03:30Z if the follow-ups start promptly.
- 22:1xZ Laguna (local engine since 21:31Z) fetches for real: probe_log has 423 requests from 22 grid tasks since 21:35Z (293 answered 200), against 0 for gpt-oss's 209 rows. It has produced no rows yet: 3 finished attempts (find GD, acquire roi-chinesemusic and mu-tech), each 15-25 min, all rejected for writing no output file. So the fabrication comparison has nothing to compare yet; redo it on its first accepted rows. Kimi hit its 5-h limit at 21:35Z.
- Funnel: rebuild added 22 candidates (46 rows, ledger states all `found`; decisions live in funnel.tsv.acquire.tsv, written by `acquire.py apply`, which omr-acquire-v2 runs itself after round 1, then builds cells for the 22 new rows). Acquire round 1: 21/24 accepted, 3 pending.
- 22:12Z Laguna's empty attempts were pi's 64k context limit for local-engine (the manager found stopReason `length`); ~/.pi/agent/models.json now says contextWindow 131072 (file changed 22:11:58Z). Restarted with --again: omr-grid-find at --parallel 8 (was 16; the engine was queueing ~10 requests behind 16 running), omr-acquire-v2 chain (round 1, apply, build, round 1 for the new rows, verify, apply, status).
- 23:06Z Early-notation search (manager relaying Ruggero 23:0xZ: "I'm positive our systematic search can unveil more datasets without having me email a guy"; the PRAIG email ask is withdrawn and becomes this search). New grid data/sweep/find-early, 96 cells = notation x place: 6 notations (mensural, square / St. Gall / Aquitanian chant, lute-guitar tablature, keyboard tablature) x 14 general places (Zenodo, GitHub, HF, paper supplements, OSF, Figshare, university repos, RISM digital, IMSLP, BNE, Gallica, BSB, ONB, BL) = 84, plus 12 place-specific (PRAIG mirrors 1, DDMAL 4, Cantus 3, GregoBase 1, DIAMM 3), those first. Same check as find plus --need-items (a transcribed row must give items + items_url): shown red on AG.machine_readable_scores (transcribed row without items) with the flag, green without it and green with it on KR. build_funnel reads both grids (kind early_<notation>), rerun gives a byte-identical ledger. Unit omr-grid-find-early, 12 workers, Laguna fast mode (thinking off, back 23:04Z). Find grid restarted 23:05Z with --again after the outage (it stopped 23:01Z, exit 2). RUGGERO_ASKS: PRAIG email withdrawn.
- 23:13Z Manager: engine KV-bound (27 running, 22 waiting at 23:12Z), cap historical-omr at 12 workers. Restarted with --again: find-early 8, find 4. omr-acquire-v2 STOPPED (its verify round needs kimi, out on its 5-h limit, and avoids the round-1 engine local); restart it with --again when kimi is back, within the 12 cap.
- 23:2xZ TODO at the 00:23Z tick (manager, kit 40584d1): once two engines are up, run `~/claude-code-config/bin/propose-axes.py run <grid> --goal "..."` on data/sweep/find and data/sweep/find-early (5 proposers, different models), pick new axis values with one reason each from <grid>/axes/proposals.md, set "axes" in grid.json (or check axes/current_axes.json), append the new cells with `pi-grid.py add <grid> <cells.tsv>`, and send the manager the values and the cell counts. README: ~/claude-code-config/pi/axes/README.md. Keep the 12-worker cap. CHANGED 23:3xZ (manager, Ruggero's word): don't wait for kimi/free; when the manager pings that local2 (gpt-oss-120b) and local3 (a cached Qwen) on callisto pass smoke, run it with engines ["local","local2","local3"]. gpt-oss fabricated fetches on 10-10, so its proposals are ideas only: every value I pick gets a reason, and its cells are checked like any other.
- 23:4xZ Plan when the manager pings callisto up: find + find-early engines -> ["local2","local2","local2"] (gpt-oss-120b; the fetch-log check rejects any row whose URL this cell did not fetch 200, and its DEFER rows only send the cell back for another search, so its 10-10 fabrication cannot become a row); acquire verify on local3 (Qwen3.8-27B; round 1 sampled on local/kimi, so local3 counts as a different model). Since 23:05Z the find grids finished 0 attempts on Laguna (manager). Keep the 12-worker cap.
- 23:52Z First 8 early-notation slots (PRAIG mirrors, DDMAL x4, Cantus x3) all timed out at 2,400 s on Laguna with no output file, though they fetched for real: 16-62 probe calls each, 11-52 answered 200. Stopped omr-grid-find and omr-grid-find-early at 23:52Z so they stop holding Laguna's KV cache; restart both with --again on local2 when the manager pings callisto up.
- 2026-10-17 23:58Z Callisto lanes up (manager ping: local2 gpt-oss-120b 24 seqs, local3 Qwen3.8-27B 8 seqs, smoke 8/8 each). Restarted with --again: find-early on local2 x6 workers, find on local2 x2 (<= 8 total on local2), acquire chain on local3/local x3 (acquire.json engines [local3, local], verify_engines [local, local3]). First attempt (23:57Z) died: kit 24bfd87 left ~/claude-code-config/bin/pi-grid.py without its exec bit (EXIT_CODE 126); my units now call it as `python3 .../pi-grid.py` (told the manager; not my file to chmod). propose-axes running on both grids, engines local,local2,local3 (logs data/logs/axes_find*.log).
- 2026-10-18 00:54Z propose-axes done on both search grids (5 proposers each: local2 x2-4, local x3, local3 x1; proposals in data/sweep/{find,find-early}/axes/proposals.md). Kept the two axes each grid has; added values, not new axes (a format/period/language axis would multiply cells by 5-20 for little new ground; most proposed values were vague or invented, e.g. "royal_library_of_spin", "cmed", "digmusik.de").
  find-early +43 cells (96 -> 139), brief.md got definitions for the new places and notation:
    * modal_notre_dame (notation, x 18 general places): Notre-Dame modal notation of organum/conductus is a real notation none of our 6 covered (2 proposers: organum, modal_staff_notation).
    * europeana, music_encoding_org, zooniverse (places, x 6 notations): europeana named by 3 proposers (aggregator); MEI sample corpora are where encoded early-notation sets get linked; zooniverse = crowdsourced music transcription projects (community proposer).
    * cmme (mensural), measuring_polyphony (mensural), e_laute (lute), neumz (chant_square): named projects the proposers gave as examples, each a known producer of transcriptions of that notation.
    * e_codices (stgall, square, mensural): Swiss manuscript portal holding the St. Gall sources.
    Skipped: byzantine/maqam (no eval or output format planned for them), digital_scriptorium/hathi/loc (scans without transcriptions, other grids cover scans).
  find +59 cells (1092 -> 1151): the 12 largest countries (DE IT FR AT ES GB US PL CZ CH NL BE) + CA had no cell in this grid (DE FR IT ES CZ flagged by a proposer). They were done 10-17 by ONE Sonnet batch each (data/sweep/grid/out_00..11.jsonl, 12-28 rows per country across ~12 kinds) and the funnel never read those rows. Added every missing (country, kind) of the 5 kinds. New kinds proposed (opera_librettos, instrumental_partbooks, ...) skipped: overlap existing kinds or not transcription sources. They queue behind 859 pending cells at 2 workers; reorder at the next restart of the find unit.
- 2026-10-18 00:55Z On the manager's request I moved the 59 big-country cells to the top of data/sweep/find/cells.tsv and restarted omr-grid-find at --parallel 4 (pi-grid builds its queue from row order at start, so the old run would never have reached them). The restart interrupted 2 cells in flight (BA, BJ machine_readable_scores). local2 now carries 10 of our workers (early 6, find 4). Go back to 2 find workers once the 59 cells are done.
- 2026-10-18 00:59Z Linz stage1n (#28 amendment, one ekern dialect): all 9 runs trained AND decoded inside the first jobs (158923-158925 COMPLETED in 2:41-2:54, sacct prints Linz local time; queue logs end 00:39-00:52Z), so the afterany follow-ups 158934-158936 were cancelled by id (they would only have skipped finished runs). pred/, manifests and logs (no .pt) copied to train/runs/stage1n-data-recipe.*; 1,396 tuning lines per run; code commit 4cbe24a. Checkpoints stay on Linz. Scoring on artemis: jobs/score_stage1n.sh, unit omr-score-stage1n (48G cap), 3 recipes in parallel, log jobs/score_stage1n.log; a background watcher waits for "scorer end". Then: NED per run (n=1 seed) on #28 and to the manager, decide.py, seeds 1 and 2 for the two closest recipes.
  find-early's running unit built its queue at 23:58Z, so the 43 cells added at 00:54Z run only on the next `run`: restart it when the current run ends (same order either way, they sit at the end of cells.tsv).
- 2026-10-18 01:05Z Kit 36df848 (manager): a running pi-grid picks up cells from `pi-grid.py add` within ~5 s, and `add --priority` puts them first, so future adds need no restart. Our units get it at their next start (find-early's next run will include the 43 added cells either way).
- 2026-10-18 01:3xZ stage1n SCORED (olimpic-scanned tuning, 1,396 lines, NED, n=1 seed): grandstaff 0.9135/0.8757/0.8024, olimpic-syn 0.7719/0.5864/0.4667, mix 0.8728/0.7177/0.4684 at 2k/4k/8k lines. decide.py: predicted at 60k lines grandstaff 0.6696, olimpic-syn 0.2228, mix 0.1970; gap CI95 (mix - olimpic-syn) [-0.0501, 0.0002] -> TIE (equal costs, prereg says report as a tie); needs_more_seeds [mix, olimpic-syn]. Posted on #28 (issuecomment-6244248316). Storage 182.7 GB (18%) at ~01:00Z.
  Seeds 1, 2 at 8k for mix and olimpic-syn: queued on Linz idle 159167-159170 (jobs/musica/queue_stage1n_seeds.<recipe>.s<seed>.txt, one run each), est. start ~17:00Z per pick-lane (gsc1-idealab 09:30Z, hel both cards held by Laguna 89 GB each at 01:30Z). Seeds see the same 8k lines (selection seed 0), so Linz already has the images. When done: copy back (no .pt), score as model stage1n-data-recipe-seeds.<recipe>.n8000 seed 1/2, rerun decide with n=3.
  Watch: as-converted stage1 olimpic-syn n8000 was 0.4261 (n=1) vs 0.4667 normalised; one seed each, so not yet a difference, but if seeds keep it, the dialect normalisation costs OLiMPiC-only ~0.04.
- 2026-10-18 01:3xZ Manager took Laguna down for us: seeds 1, 2 at 8k lines now run on hel (card 0: mix s1 then s2; card 1: olimpic-syn s1 then s2; jobs/queue_stage1n_seeds.card{0,1}.txt via jobs/hel_queue.sh, started ~01:33Z). Measured 10-17: a 40k-step run is 47 min training + ~5 min decode on hel, so both cards finish ~03:30Z; hel_run.sh stops anything at 05:50Z (hard rule: nothing of ours on hel after 05:50Z, Hussam from 06:00Z). Linz copies 159167-159170 cancelled by id before they started. Scorer omr-score-seeds (jobs/score_stage1n_seeds.sh) scores each as it finishes; background watcher waits for "scorer end". Then decide with n=3 at 8k and report.
  Acquire ladder off Laguna: acquire.json engines and verify_engines, grid/grid.json, grid/verify/grid.json all ["local3","kimi","free"] (manager: kimi back ~02:35Z, free reset 00:00Z). The round-1 step still running loaded [local3, local] at 23:58Z; its cells on the local rung will fail over; later steps of the chain rebuild from acquire.json.
- 2026-10-18 04:08Z stage1n SEEDS DONE (hel 01:33-04:04Z, nothing of ours on hel GPUs at 04:08Z; only idle sleep timers). NED olimpic-scanned tuning 1,396 lines at 8k: mix 0.4684/0.4637/0.4661 mean 0.4660 sd 0.0023 (n=3); olimpic-syn 0.4667/0.4605/0.4716 mean 0.4662 sd 0.0056 (n=3). Gap of 3-seed means -0.0002, paired page bootstrap CI95 [-0.0110, 0.0113] -> TIE stands (prereg: report as tie, no recipe called better). Same harness/gt hash. Posted #28 issuecomment-6245505565.
  Open question (record-only): as-converted olimpic-syn n8000 (stage1-data-recipe, code b34fce0) 0.4261 n=1 sits 0.034 below the lowest normalised seed; same steps/lines/batch/lr. Either the dialect normalisation or the code change b34fce0..4cbe24a costs ~0.04 on OLiMPiC. Next: diff the two code commits and the decoded outputs of the two seed-0 runs on CPU before proposing any GPU run (would need its own prereg).
  Next for #28: confirm-tier scoring per prereg ("the winner's 8,000-line seed-0 checkpoint scored once on confirm"): with a tie the prereg keeps the lower point estimate at target (mix, 0.1970 predicted at 60k). Checkpoint is on Linz (pt not copied back); needs a decode job.
- 2026-10-18 04:19Z 0.04 gap (manager asked: scorer or model?). Scorer RULED OUT: both runs' saved predictions rescored with today's code (copies in train/runs/diag-rescore.*, results data/eval/results/diag-rescore.*) give 0.42608 and 0.46665, identical to originals; same harness/gt hash. Code b34fce0..4cbe24a changes only the batch builder (DataLoader workers, per-step torch.manual_seed) and kern_target catching one music21 exception. Loss curves overlap (steps 38-40k: 0.043 vs 0.040-0.050). Normalised model breaks spine structure more: hum2xml rejects 429 vs 360 lines (those score ~0.69 vs ~0.33), and it is also worse on accepted lines (0.341 vs 0.323). Filed #29 (prereg): as-converted OLiMPiC targets with today's code, seeds 0-2 at 8k. Queues ready: jobs/queue_issue29.card0.txt (s0, s1), card1.txt (s2). NEXT: start them on hel at/after 18:00Z via jobs/hel_queue.sh (≈2 h; card 0 done ~20:00Z), or Linz if pick-lane is sooner. Then score as model stage1n-asconv.olimpic-syn.n8000 and apply the #29 rule.
- 2026-10-18 04:2xZ Manager approved #29 as filed; hel 18:00-05:50Z only. Write-up item regardless of #29: hum2xml rejects 429 vs 360 of 1,396 lines (normalised vs as-converted olimpic-syn n8000, seed 0); rejected lines score NED ~0.69 vs ~0.33. Report #29 as 3-seed mean + sd. Wake for start: background wait until 18:00Z, then check hel cards empty and start jobs/hel_queue.sh with queue_issue29.card{0,1}.txt.
- 05:01Z 2026-10-18 tick. hel: no GPU process of ours at 04:57Z; #29 starts 18:00Z (wait bfc0wj2sq). Storage: last du 182.7 GB at ~01:00Z (18% of 1 TB); this tick's du did not finish in 5 min on NFS.
  Grids at 04:57Z: find 266/1151 (883 pending), find-early 77/139 (its added slots run), acquire round 37/46 done (9 failed), verify 12/18 (6 failed).
  Spot check (by me, all 7 acquire rows marked worth_it, i.e. 7/37 = 19%): 7/7 sample files exist with matching sha256. Worth keeping: Essen Austria (104 **kern), ujfjhz/ChineseMusicScore (~200 MusicXML, says paired), Pepi Frommelt Stiftung LI (~2,000 MusicXML, Finale export, sample valid), SymbTr makam ABC (2,199 records). Downgrade: hamienet x2 (~73-87k user-sequenced MIDI, not made from scores) and mu-tech WorldTrad (~5,200 MIDI, same) -> low priority, not training targets.
  All 6 verify failures and the acquire failures I read are ENGINE failures, not verdicts: kimi 403 (5-h and weekly limit), the free rung dies on "[pi-web-access] Dynamic tool activation requires Pi 0.86.0 or newer", and local was barred as round-1 judge. Rerun 05:00Z as unit omr-acquire-retry (pi-grid --only failed --again, parallel 3, ladder local3 first; log jobs/acquire_retry.log). Next tick: acquire.py apply, then funnel counts.
  Storage: du -sb 185.2 GB at ~05:01Z (19% of 1 TB). Manager told 05:0xZ: the free rung is broken by a pi-web-access version error, and kimi has hit its weekly limit.
- 05:1xZ CORRECTION (manager): the pi-web-access line is a harmless warning that every run prints. The real cause was that both free OpenRouter models hit their 1,000-requests-a-day limit (429, resets 00:00Z 10-19), and Kimi hit its weekly limit. pi-worker.sh misread both as failed runs. Fixed in claude-code-config 908226e: an engine that is out is now skipped without charging the cell. The manager is bringing up gpt-oss-120b on artemis cards 2-3 as the `local` rung.
  The retry ran with --again, so those cells' attempt counts were already fresh. Verify 16/18 accepted at 05:12Z (Pepi Frommelt now accepted), 2 pending; the acquire retry (9 cells) is running.
  Search grids: 5 cells have failed (find: IT.early_printed_partbooks, FR.machine_readable_scores; find-early: mensural.zenodo, keyboard_tablature.huggingface, chant_square.rism_digital). They failed on real local2 errors (8 of 9 columns written, 2,400 s timeouts, a harmony-format error), not the 429. Plan: after 00:00Z 10-19, restart find and find-early with --again so the free rung is back and these 5 get a fresh ladder.
- 2026-10-18 08:5xZ (date -u 08:53-09:0x). Manager 08:5xZ: find/find-early workers had no worker_cwd, so gpt-oss ran `grep -R` over the whole repo on NFS for 20-29 min (artemis I/O stall 9.5); the manager stopped those 3 greps. FIX: both grid.json now have worker_cwd data/sweep/<grid>/work/{ID} (turns on PI_WORKER_SHIMS: recursive scans outside it are refused); both briefs call probe.py by absolute path (/data/nfs/ruggsea/historical-omr/.venv/bin/python .../ops/probe.py, checked to run from /tmp) and say not to scan the project tree. Both grids restarted 08:54Z as systemd-run units omr-grid-find / omr-grid-find-early (MemoryMax 8G, --parallel 4 each, --again).
  find at the stop (08:53:51Z): 612/1151 accepted, 26 failed, 513 pending. 19 of the 26 are <small country>.omr_datasets and 5 chant_liturgical: gpt-oss writes a bare DEFER row with the note column missing (8 columns, 17-33 s per attempt, i.e. no search). check.py now gives that case its own message (DEFER + 7 tabs + note listing fetched URLs); shown rejecting GW.omr_datasets attempt 5 (rc 1) and accepting a 9-column DEFER (rc 0). --again gives the 26 a fresh ladder.
  find-early's 06:01Z run ended with 93/139 accepted, 3 failed, 43 pending (the cells added 00:54Z); the restart picks them up.
  ACQUIRE retry ended 05:47Z: 44/46 decided, 2 failed (hamienet.com-8b3520b7, mu-tech.org-f6eb8432: user-sequenced MIDI, which my spot check had downgraded anyway). `acquire.py apply` at ~09:0xZ: 7 decisions applied, 10 states moved by rounds 2/3. funnel.tsv.acquire.tsv (44 rows): to_verify 15, rejected 23 (off_topic 11, robots_no 4, already_held 4, no_route 2, no_author 1, too_small 1), to_download 4, needs_access 2 (arabicmusiclibrary.com Yemen, Libya). to_download: humdrum.org Austrian folk songs (kern), github ujfjhz/ChineseMusicScore, Pepi Frommelt Stiftung LI (MusicXML), hamienet.com-6537f198 (hand-changed in funnel.tsv with no hand marker, so apply leaves it alone; it is user MIDI, do NOT download it). Verify grid: 16/18 answered, 2 waiting (stopped on STOP_NO_ENGINE free at 05:07Z): rerun after 00:00Z 10-19.
  NEXT: download level for the 3 real to_download rows; #29 on hel at 18:00Z (wait bfc0wj2sq).
- 2026-10-18 09:01Z tick. No new laptop rows in handoff/registry/sources/ (newest still slub-oai/oregon/nkp). Storage du -sb 186.5 GB at ~09:00Z (19% of 1 TB). Grids at 08:56Z: find 617/1151 (534 pending, 0 failed after --again), find-early 97/139 (42 pending); no grep -R from workers seen; artemis io pressure avg60 5.0, avg300 7.3 and falling.
  DOWNLOADED (ingest/archive_fetch.py git, under G2 reservation, each file verified, ledger rows in data/ledger/):
    data/raw/github.com/ccarh__essen-folksong-collection@2d0ca75e87dc: 8,473 **kern folk songs (6.0 MB), the whole Essen collection (Europe/Asia/Africa/America), of which europa/oesterrh = the 104 Austrian songs the acquire row asked for. Licence: CCARH MuseData terms (license.txt): no commercial derivative editions, performance or recording; research use fine. Monophonic, so it is symbolic-only material (synthetic rendering / LM pretraining), not paired.
    data/raw/github.com/ujfjhz__ChineseMusicScore@859d1f9e9b30: 38 MusicXML + 37 PDF + 36 JML (jianpu markup), 4.0 MB, CC BY-NC-SA 4.0. The acquire row's "~200" was wrong: ~37 MusicXML/PDF pairs. Small, but a real paired set of engraved PDFs.
  Not downloaded: Pepi Frommelt Stiftung (~2,000 MusicXML behind per-file /download_file/<id>/<n> links: needs a list crawl through probe/polite, next step); hamienet.com-6537f198 (user MIDI, skip).
- 2026-10-18 12:30Z tick (manager ~11:0xZ relaying Ruggero: work pending funnel rows now on our own models, do not wait for the 00:00Z free reset; funnel counts per state in STATE daily). Ladders now local3, local2, local, kimi, free (round 1) and local2, local3, local, kimi, free (verify), in grid.json and acquire.json.
  DOWNLOADED (G2 reservation, every file verified, ledger rows):
    data/raw/pepi-frommelt-stiftung.li/musikarchiv@87c038a47f33: 361 files, 88.6 MB = 171 MusicXML (170 .musicxml + 1 .xml, all start `<?xml`) + 190 PDF (all `%PDF`). One listed file was a dead link (1199_Der_Herdenreichen-Partitur.musicxml, 404, recorded as missing_404 in .fetch.json). New adapter ingest/list_fetch.py (fixed list of {name,url} on one host, sized by Content-Length, then archive_fetch.fetch_files); its refusal of a URL outside the host was shown failing (rc 1) before use. List built from the full /musikarchiv page: data/sweep/acquire/lists/pepi-frommelt-musikarchiv.json (362 entries; mp3, .sib, video skipped). The acquire row's "~2,000" was wrong: ~216 songs, ~170 MusicXML+PDF pairs (Finale/Sibelius engravings of Liechtenstein songs). Licence: "© Copyright Pepi-Frommelt-Stiftung", free download, no licence named; research use only until asked.
    data/raw/zenodo.org/15470412@r10: SymbTr v3 Turkish makam, 6 files, 598 MB: xml_v3.zip 3,000 MusicXML, pdf_v3.zip 2,999 PDF, plus MIDI, mu2, txt and a CSV. Paired engraved PDF + MusicXML, ~3,000 pieces.
  Acquire funnel (data/sweep/funnel.tsv.acquire.tsv, acquire.py status 12:28Z, 46 rows): rejected 32 (off_topic 18, robots_no 5, already_held 4, no_route 2, too_small 2, no_author 1), to_download 5, disputed 4, needs_access 2, to_verify 2, found 1. Of the 5 to_download, 4 are now on disk (Essen, ChineseMusicScore, Pepi, SymbTr) and 1 is skipped (hamienet.com-6537f198, user MIDI); acquire.py has no downloaded state, the .fetch.json in each data/raw dir is the record.
  Still open, waiting for a THIRD different model (rounds 1-2 used gpt-oss-120b and Qwen3.8-27B, and the rule needs a model that has not judged the row): 4 disputed (ifdo.ca-f46b7e1c, hamienet.com-3bf36d58, mu-tech.org-adbe50b0, zenodo.org-c39f8cb1 EMOPIA) and github.com-ef467553 (CollabScore). local3 also hit its 65,536-token context on hamienet and a 3,600 s timeout on mu-tech. Kimi and free are the only other models: rerun after 00:00Z 10-19 (`pi-grid.py run data/sweep/acquire/grid/verify --again`). hamienet.com-268a4847 to_verify has no round-1 model recorded, so it cannot be queued; low value anyway (user MIDI). mu-tech.org-f6eb8432 failed round 1 (user MIDI).
  NEXT: #29 on hel at 18:01Z (bfc0wj2sq); verify rerun after 00:00Z; conversion of Pepi and SymbTr into pairs (MusicXML -> kern/IR, PDF pages -> images) is the next level for these two.
  Storage du -sb 189.5 GB at 12:31Z (19% of 1 TB).
- 2026-10-18 12:53Z tick. No new laptop rows (17 files, newest slub-oai). Storage 189.5 GB at 12:31Z (19%). Search grids finished: find 1,146/1,151 accepted (5 failed), find-early 138/139 (1 failed). build_funnel.py: funnel 46 -> 190 rows (+144 new, all `found`). `acquire.py build`: 145 round-1 cells (144 new + 1 open). Started unit omr-acquire-r3 (pi-grid.py run data/sweep/acquire/grid --parallel 6, log data/logs/acquire_r3.log) on local3 (Qwen3.8-27B) and local2 (gpt-oss-120b); local (hel, port 18765) is not answering, which is expected by day. NEXT when it ends: acquire.py apply, build, run verify grid on the other of the two models, apply; download confirmed rows; spot-check ~10% of worth_it verdicts myself.
  13:00Z manager: no third model family available today (Mistral-Small-3.2 does not load in vLLM; Mistral-Small-24B loads but pi's prompt fills its 32k window). local = gpt-oss-120b again (same weights as local2). Plan unchanged: 4 disputed + CollabScore rerun on kimi/free after 00:00Z 10-19.
- 2026-10-18 16:53Z tick. No new laptop rows. Acquire round 1 on the 190-row funnel (unit omr-acquire-r3): 162 accepted, 8 failed, 20 pending at 16:48Z (local3 + local2 answering). Bulk bsb_mdz and internet_archive still running.
  musica-guide (manager-approved) replays 25 acquire cells (16 accepted, 9 failed) on its own copy (~/musica-guide-loop/grids/replay/omr-<tag>/) to compare self-hosted pi engines. It uses our probe.py, probe_log.jsonl and polite/ locks unchanged; its task ids start rp<tag>- (17 rows at 16:53Z) so they never match our cells. It runs only `acquire.py check` on its copy. Expect ~6 x 25 cells of extra fetches over the next days.
  Decision on Pepi (171 MusicXML) and SymbTr (3,000 MusicXML): their PDFs are clean engravings, not scans, and whole pieces, not lines, so as pairs they add little over our own Verovio renders. Their value is the MusicXML as more clean source for stage 1b (MusicXML -> kern, render lines). So conversion waits for the stage 1b prereg instead of a separate pairing step now.
  NEXT: when omr-acquire-r3 ends: apply, build, verify grid, apply; download confirmed rows; spot-check ~10% of worth_it. #29 on hel at 18:01Z.
  Storage du -sb 191.3 GB at 16:57Z (19% of 1 TB).
- 2026-10-18 18:01Z #29 STARTED on hel (both cards empty at 18:01Z): card 0 seeds 0 then 1, card 1 seed 2 (jobs/queue_issue29.card{0,1}.txt via jobs/hel_queue.sh). At 18:04Z both at step 2000/40000, 0.040 GPU-h. Expected free: card 1 ~19:20Z, card 0 ~20:30Z (told musica-guide, which wants hel for a 1-h engine test after). Scorer unit omr-score-issue29 (jobs/score_issue29.sh) scores each run as model stage1n-asconv.olimpic-syn.n8000, seed 0/1/2; stops at 06:00Z.
  Acquire round 1 ended 17:32Z: 180/190 decided, 10 failed (stay `found`). `apply` 18:0xZ: 134 decisions, 113 states moved by rounds 2/3, 4 added to the access list. `build`: 111 new verify cells (145 total). Not queued: hamienet.com-268a4847 (no round-1 model), azbyka.ru-40b60c7d and mustradlib.net-3bd1ceba (sample has no text blocks).
  Funnel 18:05Z (190 rows): to_verify 115, rejected 49 (off_topic 21, robots_no 12, already_held 11, no_route 2, too_small 2, no_author 1), found 10, to_download 6, needs_access 6, disputed 4.
  Verify round (unit omr-verify-r4, log data/logs/verify_r4.log, --parallel 4) started 18:05Z. local2/local3 are down for musica-guide's test until 20:34Z, so only `local` (gpt-oss-120b on artemis) and kimi/free can answer meanwhile; cells round 1 judged on gpt-oss must wait for local3 or kimi.
  New to_download, my check: edition.onb.ac.at-9aff8137 (E-LAUTE, lute tablature 1450-1550, ONB). NOT downloading. (a) Its state was hand-set with no hand marker, after round 1 only (kimi). (b) The "TEI transcription" claim fails: both sample files are HTML pages (title "Ain schone künstliche vnderweisung"), not TEI/MEI. (c) The host tripped at 13:29Z (5 x 403). Kept as an early-notation lead: find a published MEI route; never reset the trip by hand.
  New needs_access: PRAIG/Solesmes_staffLevel (gated HF form). Already filed 2026-10-11 (registry/ACCESS_REQUESTS.md row 4), so no new ask. The other 5 are paid or login stores (arabicmusiclibrary x4, micronesian.school): not asked.
  NEXT: when verify ends, apply, then download the newly confirmed rows and spot-check ~10% of worth_it. Rerun the 4 disputed rows + CollabScore + the 10 failed round-1 cells (--again) after 00:00Z on kimi/free. Score #29 and post the 3-seed mean ± sd vs 0.4662 (n=3, sd 0.0056).
- 2026-10-18 19:15Z Verify round ended 18:40Z: 114/145 answered, 31 not (26 engine failures while kimi was out and local2/local3 lent to musica-guide, plus the 5 rows already set for the 00:00Z rerun). `apply`: 85 states moved.
  Funnel 18:43Z (190 rows): rejected 116 (off_topic 80, robots_no 12, already_held 11, too_small 6, no_author 4, no_route 2, low_quality 1), to_verify 30, to_download 16, disputed 12, found 10, needs_access 6.
  Downloaded (jobs/fetch_r4.sh, data/logs/fetch_r4.log, 18:44-19:13Z; all encoded only, no scans, so they serve stage 1b rendering, not real-scan training):
    zenodo.org/14692025@r4 BFDB British folk ABC (29 MB, 5 files); zenodo.org/5084914@r9 Bach chorales figured bass (3.4 MB zip: 146 krn, 146 MEI, 248 MusicXML);
    github.com/EA-Digifolk__iFolk@9e40fb63c9ef (861 MEI); github.com/ruantos__Brazil-Gregorian-Chants-Project@bb9a408bdb03 (19,574 .gabc, 425 MB; sample zip had 185, so the repo is far larger than the row says);
    github.com/musetrainer__library@9128876f6164 (69 MusicXML); norbeck.nu/hn202601@4783599d853f (3,473 ABC tunes); austradmusic.au/allabc@43a90013c119 (945 ABC). norbeck.nu and austradmusic.au added to registry/allowed_hosts.txt.
  Not downloaded from to_download: izvormusic.com-1d5348f1 (MIDI only, no notation); pepi-frommelt-stiftung.li-80913464 (same 171 MusicXML already in data/raw/pepi-frommelt-stiftung.li/musikarchiv@87c038a47f33); abc.sourceforge.net-b3af50ff NMD (14 files, needs a list JSON first); E-LAUTE and hamienet-6537f198 as before.
  Spot check (mine, 5 of the 10 new worth_it = 50%): sample sha256 matches the row for all 5; counts: norbeck 3,473 X: records (claimed 3,473), BFDB 13,450 (claimed 13,835), Bach 146 krn (claimed 143), GABC zip 185 (185), iFolk sample 3 MEI.
  #29 at 18:58Z: seed 0 and seed 2 at step 36000/40000 on hel.
  NEXT: score #29 as runs finish; NMD list fetch; rerun the 31 unanswered verify cells + 10 failed round-1 cells (--again) after 00:00Z on kimi/free/local2/local3; decide the 12 disputed rows by reading them.
- 2026-10-18 19:58Z #29 RESULT (posted on the issue, manager told; auditor closes). olimpic-scanned tuning, 1,396 lines, NED, harness a54b911a, gt 2ffd0c66. As-converted OLiMPiC targets, today's code: 0.4491 / 0.4448 / 0.4518, mean 0.4486 sd 0.0035 (n=3). Normalised (#28): mean 0.4662 sd 0.0056 (n=3). Gap -0.0177, paired page bootstrap CI95 [-0.0268, -0.0083] (1,000 resamples, seed 0; analysis/gap_issue29.py).
  DECISION by the #29 rule: scale-up recipe uses AS-CONVERTED OLiMPiC targets; the mix question (#28) is reopened. Also: old as-converted 0.4261 (code b34fce0, n=1) vs 0.4486 today = +0.0225 (6x seed sd), so the code change b34fce0..4cbe24a costs ~0.022 by itself. hum2xml rejections: 360 old code, 429 normalised s0, 424/408/384 as-converted today: the extra rejections go with the code. 3 x 0.78 GPU-h on hel. hel empty 19:57Z, handed to musica-guide.
  NEXT: find what in b34fce0..4cbe24a costs 0.022 (CPU diff read + a decode of old-code checkpoint vs new) before the next recipe run; reopen the mix question with as-converted OLiMPiC; acquire reruns after 00:00Z as above.
- 2026-10-18 21:10Z Tick. No new handoff rows. Running: omr-bulk-bsb_mdz, omr-bulk-internet_archive; hel is musica-guide's engine test (from 19:56Z, off by 05:50Z). Storage 192.9 GB (19%) at 19:11Z.
  Looked for what in the training-code change costs ~0.022 (#29). Only one train_smt.py change in b34fce0..HEAD (e092330: batches built in DataLoader workers, per-step torch.manual_seed); predict_smt.py, smt_model and the SMT augmentation are unchanged; kern_target.py only changes how unconvertible output is scored (rescoring showed identical numbers). CPU checks (analysis/aug_cmp_issue29.py, unit omr-augcmp): steps 0-149 give identical target batches 150/150 and identical widths; mean pixel 0.8681 old vs 0.8723 new, ink fraction 0.1236 vs 0.1171 (per-batch sd ~0.055, n=150, ~1.4 standard errors). torch.manual_seed on consecutive integers: P(first draw <0.2) 0.205, lag-1 corr 0.016 (20,000 seeds). No mechanism found, so 0.4261 (n=1) may be seed luck.
  Filed #30 (prereg): old code b34fce0, seeds 1 and 2, as-converted 8k, same hel cards; rule = paired bootstrap of old 3-seed mean vs 0.4486. Prepared: git worktree tmp/wt-b34fce0 (data/raw, data/datasets, train/runs, .venv-gpu linked to the main tree), jobs/hel_queue_at.sh, jobs/queue_issue30.card{0,1}.txt (runs stage1-data-recipe.olimpic-syn.n8000.s1/.s2).
  NEXT: 2026-10-19 18:00Z if hel both cards empty: `ssh hel 'cd /data/nfs/ruggsea/historical-omr && setsid nohup jobs/hel_queue_at.sh 0 /data/nfs/ruggsea/historical-omr/jobs/queue_issue30.card0.txt /data/nfs/ruggsea/historical-omr/tmp/wt-b34fce0 >/dev/null 2>&1 < /dev/null &'` (and card 1); check the manifest says code b34fce0 and data_ids_sha 2093cf8d; score on artemis with today's code as model stage1-data-recipe.olimpic-syn.n8000 seeds 1/2. Acquire reruns after 00:00Z (00:23Z tick).
- 2026-10-19 01:15Z Tick. No new handoff rows. Storage 193.9 GB (19.4%) at 01:04Z. Bulk scans alive: ledgers written 00:34-00:53Z (bsb_mdz 103,748 pages / 1,590 items; internet_archive 116,892 pages / 13,996 items); each restarted once on its stall watchdog. Engines local, local2, local3 all answering at 00:53Z.
  Started unit omr-acquire-r5: round-1 grid --again (10 cells; log data/logs/acquire_r5.log), then verify grid --again (31 cells; data/logs/verify_r5.log). Apply when it ends.
  Decided the 12 disputed rows by reading them (hand column, "session 2026-10-19T01Z read: ..."). Pattern: in 9 of 12 the odd vote out is `local` (gpt-oss-120b on artemis), mostly too_small on items in the hundreds or thousands; treat a lone local vote as weak. Calls: to_download echoes.fcsh.unl.pt-c47c0f60 (ECHOES GABCtoMEI, 102 chant encodings each linked to its manuscript image) and zenodo.org-0d8e61b2 (Zenodo 10958961 Slovenian Folk Song Ballads, 402 MusicXML); already_held ifdo.ca makams (SymbTr v2.4 subset) and iFolk duplicate 6444bada; off_topic hamienet MIDI, two mu-tech MIDI rows, EMOPIA (audio-transcribed pop MIDI), Australian Music Centre (shop, PDFs behind login), Zenodo 3527836 (only the JosquIntab paper PDF; the lute-tablature dataset itself is an early-notation lead to find); too_small DeannaLC (10 MEI) and oriofrancesco (1 MEI).
  Funnel 01:0xZ (190): rejected 126 (off_topic 86, already_held 13, robots_no 12, too_small 8, no_author 4, no_route 2, low_quality 1), to_verify 30, to_download 18, found 10, needs_access 6, disputed 0.
  Fetching: GABCtoMEI (git), Zenodo 10958961 and abc.sourceforge.net NMD.zip (unit omr-fetch-r5, log data/logs/fetch_r5.log; abc.sourceforge.net added to the allowlist). A 900 s foreground limit cut the first Zenodo try; the unit has none.
  NEXT: when omr-acquire-r5 ends, apply + status + download new confirmed rows; find the JosquIntab tablature data; #30 on hel at 18:00Z 10-19 (command in the 21:10Z entry).
- 2026-10-19 01:27Z ECHOES GABCtoMEI fetched: data/raw/github.com/ECHOES-from-the-Past__GABCtoMEI@6bf817b61a44, 5.4 MB, 116 .gabc + 234 .mei + 46 images (row claimed 102 chants; more files than claimed, fine). The old background attempt (timeout 900) was killed at 143 after the clone had landed. Zenodo 10958961 + NMD still running in unit omr-fetch-r5 (zenodo at 14.5 min); omr-acquire-r5 still running.
- 2026-10-19 01:40Z fetch_r5 done (EXIT_CODE 0 both).
  - Zenodo 10958961 (Slovenian Folk Song Ballads): data/raw/zenodo.org/10958961@r4, 56 MB, one zip of 1,840 entries: 818 .mxl, 808 .dez, 56 .mp3, 52 .json, 38 .wav.
  - NMD: NMD.zip is 404 (the acquire row already said so), so the list was rebuilt from the index page's 15 per-type .txt links (notes.txt also 404). data/raw/abc.sourceforge.net/NMD@668e037352c6: 14 files, 452,499 bytes, 1,037 X: headers, equal to the row's claim of 1,037. Empty first attempt NMD@824c51699194 removed.
  NEXT: when omr-acquire-r5 ends, apply + status + download newly confirmed rows; JosquIntab data; #30 on hel at 18:00Z 10-19.

## 2026-10-19 ~05:05Z Tick: acquire r5 applied, 3 disputes decided, CollabScore fetched
- omr-acquire-r5 ended: round 1 EXIT_CODE 0 at 02:22Z (190/190 accepted), verify EXIT_CODE 0 at 03:43Z (145/145). apply: 10 decisions, 37 states moved by rounds 2/3, 1 row to the access list.
- Decided by reading (hand column "session 2026-10-19T05Z read: ..."): github.com-ef467553 (CollabScore) -> to_download; mu-tech.org-22b9b3b8 and hamienet.com-3bf36d58 -> rejected:off_topic (MIDI only); github.com-f79a3f41 -> rejected:already_held (iFolk subset). Hand marker also written on the two rows apply flagged as hand-changed without one: hamienet.com-6537f198 (kept to_download, low priority, sheet images are MIDI renderings) and edition.onb.ac.at-9aff8137 (E-LAUTE, kept, held back).
- Spot check of the verify-round rejections: e-codices and digitale-sammlungen.de rows rejected "scans only" (right for this encoded-data funnel; scans come through the scans ledgers), DIAMM archive 442 has 2 catalogue records and no images (right).
- Funnel at 05:00Z, 190 rows: rejected 152 (off_topic 109, already_held 15, robots_no 12, too_small 9, no_author 4, no_route 2, low_quality 1), to_download 19, to_verify 12, needs_access 7, disputed 0.
- build: 11 new verify cells (3 not queued: hamienet.com-268a4847 has no round-1 model; azbyka.ru-40b60c7d and mustradlib.net-3bd1ceba samples have no blocks). Running as unit omr-acquire-r6 (verify grid, --parallel 6 --again), log data/logs/verify_r6.log. All three local engines answered 200 at 04:56Z.
- CollabScore fetched: data/raw/github.com/collabscore__dataset@e87e6f4ec571, 156 MB (mostly a Node viewer). ground_truth/ has 24 scores as MEI + MusicXML (README says 26 scores, 199 pages, Saint-Saens first editions from Gallica); iiif/ has manifests + region annotations for 27 ids; images are only IIIF references to gallica.bnf.fr (on the allowlist). It is a published OMR evaluation set with page-to-notation region links, so it is an eval candidate, not training data: its Gallica arks must go into the eval exclusion before any Gallica scans enter a training pool.
- Storage 196.1 GB (19.6%) at 04:55Z. Scans ledgers written 04:55Z: bsb_mdz 105,904 pages, internet_archive 117,993.
  NEXT: when omr-acquire-r6 ends, apply + status, download new confirmed rows; CollabScore: count canvases, fetch the 199 Gallica pages, add arks to the eval exclusion; JosquIntab data; #30 on hel at 18:00Z 10-19.

## 2026-10-19 ~09:10Z Tick: verify r6 applied; Cantus chant melodies reopened
- omr-acquire-r6 ended EXIT_CODE 0 at 05:22Z (156/156 verify cells). apply: 11 states moved, 0 to the access list.
- Decided by reading (hand "session 2026-10-19T09Z read: ..."): mu-tech.org-f6eb8432 -> rejected:off_topic (MIDI only); hamienet.com-6537f198 -> rejected:off_topic (sheet images are MIDI renderings); edition.onb.ac.at-9aff8137 (E-LAUTE) -> to_download, held back (round 2 had flipped it to disputed_hand); cantusindex.org-68940e54 -> to_download, overruling round 2: its reason "Volpiano, not MEI/CSV" is wrong, Volpiano is a chant melody encoding and the chants carry manuscript/folio links. Early-notation source.
- Funnel at 09:05Z, counted directly from data/sweep/funnel.tsv.acquire.tsv (190 rows): rejected 161 (off_topic 117, already_held 15, robots_no 12, too_small 9, no_author 5, no_route 2, low_quality 1), to_download 19, needs_access 7, to_verify 3 (not queueable, see 05:05Z), disputed 0. acquire.py status prints off_topic 116 / to_download 20 for the same file; the direct count is the one recorded. Cause of the off-by-one not looked into.
- Cantus route: cantusdatabase.org robots.txt (fetched 09:0xZ) disallows /source/*/csv/, /json-cid/, /json-melody/ and the search pages, so no bulk export from Cantus DB itself. CantusCorpus v0.2 (bacor/cantuscorpus, a 2020 scrape of Cantus DB, ~500k chants with Volpiano, one 38.6 MB release zip) is the bulk route, but github.com robots disallows /releases/download/ and the repo tree holds only code (16 entries). Not fetched. Open question for the next tick: whether the GitHub API asset endpoint counts as a permitted route; otherwise look for a Zenodo or institutional copy. cantusdatabase.org added to registry/allowed_hosts.txt.
- Scans ledgers: bsb_mdz 107,951 pages (written 08:51Z), internet_archive 121,533 (08:32Z).
  NEXT: Cantus bulk route; CollabScore canvases + 199 Gallica pages + eval exclusion; JosquIntab; #30 on hel at 18:00Z 10-19.

## 2026-10-19 ~13:15Z Tick: CollabScore page images fetched; Internet Archive bulk finished
- Internet Archive bulk download ENDED at 08:33Z, Result=success, exit 0: 14,341 items considered, 2,909 kept, 120,750 pages, 38.8 GB (items ledger 14,453 rows: done 2,909, skipped 11,406, failed 138). bsb_mdz still running (107,951 pages at 08:51Z).
- ingest/list_fetch.py: a list entry may carry "max_bytes" for a file served without Content-Length (IIIF images rendered on the fly); the size is a cap, the real size goes to the ledger. tests/test_list_fetch.py, 2 of 3 new tests red before the change, 19/19 green after (f9e13ab).
- CollabScore (OMR eval candidate, never training): 184 annotated page images from openapi.bnf.fr IIIF, 22 arks, all 184 start with the JPEG marker, 0.64-3.10 MB each, 355,295,256 bytes, data/raw/openapi.bnf.fr/collabscore-pages@942a72a68acc (EXIT 0 at ~13:10Z; robots 404 -> proceed). firewall/collabscore_gallica_arks.txt lists the 25 arks; they go into excluded_source_items.txt once a Gallica scan ledger exists (pool.py refuses a prefix without one).
- Storage: 198,345,891,513 B (19.8% of 1 TB), du -sb at 13:03Z.
- Decision still open (plan, mine): adopt CollabScore as an eval set (24 ground-truth MEI/MusicXML works vs 184 page images) -> needs a page->work alignment and an eval_works.jsonl entry; do it next tick before any Gallica scan ingest.
  NEXT: CollabScore page->work alignment + eval_works entry; Cantus bulk route; JosquIntab; #30 on hel at 18:00Z 10-19.

## 2026-10-19 ~17:05Z Tick: CollabScore sealed eval set built (172 pages, test tier)
- eval/ingest_collabscore.py -> data/eval/collabscore (172 page images + 172 MusicXML ground truths, all tier "test", sealed: one look per checkpoint). Each page's ground truth is the run of measures between the first and last measure annotated on it, cut from the work-level MEI. Build exit 0 at ~17:00Z, 172 of 172 planned built, 0 dropped for no notes or scorer crash. harness.load_manifest("collabscore","test") loads 172 rows. eval/eval_works.jsonl 625 -> 797 rows (+172, source_item gallica:<ark>).
- 12 of 184 pages left out because their measure range is not certain (11 last pages whose MEI has 1-9 measures after the last annotated one; 1 page with an annotated measure missing from the MEI). The cut() assertion (measure count and first measure number) failed once on an off-by-one in music21's end-exclusive range, was fixed, and the second build passed.
- Not yet proven: the firewall exclusions gallica:<ark> (25 arks in firewall/collabscore_gallica_arks.txt) cannot go into excluded_source_items.txt until a Gallica scan ledger exists (pool.py raises on a prefix without a ledger).
- Funnel (acquire ledger, 16:53Z): to_download 19, needs_access 7, to_verify 3, rejected 161 (off_topic 117, already_held 15, robots_no 12, too_small 9, no_author 5, no_route 2, low_quality 1).
- Storage: ~198.7 GB (19.9%) incl. the eval set (350,553,074 B).
  NEXT: #30 on hel at 18:00Z (both cards must be empty); Cantus bulk route; JosquIntab; read handoff rows slub-oai, oregon-digital-sheetmusic, nkp-kramerius, ndl-dl-iiif, nb-noter.

- 2026-10-19 21:00Z tick: #30 started on hel card 0 at ~20:57Z (card 1 is Hussam's, 94.9 GB; persona-sweep gave card 0 up, they moved to Linz).
  jobs/issue30_hel_card0.sh runs queue_issue30.card0.txt then card1.txt on card 0 (code b34fce0, ~1.5 h each); skips the second if started after 03:30Z. Must be off hel by 05:30Z.
  NEXT: at ~22:30Z and ~00:00Z check tmp/wt-b34fce0/jobs/hel_queue.0.log; after, check manifest code b34fce0 and data_ids_sha 2093cf8d, score on artemis (seeds 1,2), apply the #30 rule against 0.4486 (n=3), post on #30, tell manager. Then Cantus bulk route; JosquIntab; read handoff rows slub-oai, oregon-digital-sheetmusic, nkp-kramerius, ndl-dl-iiif, nb-noter. Storage 200.0 GB (20%).

## 2026-10-19T22:12:49Z tick: page classifier pilot (issue #31) and adaptive rate
- Manager asked (backlog rule): label the ~224k pages in scans_pages_bsb_mdz (106k) + scans_pages_internet_archive (118k) with a small open VLM. The ledgers hold only sha/bytes, no images, so pages must be re-fetched.
- Pilot: 100 random pages per library (seed 1), fetched by tmp/pilot_fetch.py (unit pilot-fetch) into data/pagecls/pilot/. BSB IIIF answered 429/503 at 1 req/s (3 blocks in a row, 22:10Z), so the fetch is slow; IA not started yet.
- Job: jobs/pagecls/pilot.slurm (Qwen3-VL-8B-Instruct, vLLM, 2 passes seeds 1,2, Linz idle queue, earliest start about 2026-10-20 01:13Z by pick-lane). Not yet submitted: needs the manifest and images copied to $MUSICA_ROOT/pagecls at Linz (about 26 MB) after the fetch ends. local3 on callisto cannot take images (--language-model-only); manager will restart it in vision mode if pilot agreement is good.
- ingest/polite.py now ramps big hosts 1..8 req/s (registry/big_hosts.txt: archive.org only; BSB left off because it throttles at 1 req/s). Tests 77 pass; ramp tests shown failing under a mutation first. No published rate limit found for archive.org or BSB (searched 2026-10-19; archive.org blog 2023-05-29 says start slowly and ramp up).
- Earlier message to the manager said "~23:05Z"; the real time was about 22:05Z (guessed stamp, my error).
- NEXT: when pilot-fetch ends, copy to Linz, pick-lane again, sbatch; hand-label 40 pages myself for the agreement check; report agreement and pages/hour.

## 2026-10-19T22:44:38Z #30 first pass was invalid; rerun started
- The two #30 runs finished at 21:49Z and 22:41Z (0.78 GPU-h each), but their manifests show code 18592be / 1a6c1d6, not b34fce0: tmp/wt-b34fce0/jobs/hel_run.sh did "cd /data/nfs/ruggsea/historical-omr" (main tree), so train_smt.py ran from the main tree. Found by reading code_commit in the manifests before scoring. Runs moved to train/runs/INVALID-maincode.stage1-data-recipe.olimpic-syn.n8000.s{1,2} (kept; current-code results, not usable for #30).
- Fix: the worktree hel_run.sh now cd's to its own directory. Rerun started on hel card 0 at about 22:43Z (/proc cwd of train_smt = tmp/wt-b34fce0, checked). Expect s1 done ~23:35Z, s2 ~00:30Z.
- NEXT: when both are done, check manifest code_commit == b34fce0 and data_ids_sha 2093cf8d before scoring; score seeds 1,2 on artemis; apply #30 rule against 0.4486 (n=3).

## 2026-10-19T23:05:34Z page classifier pilot submitted (issue #31)
- Linz job 162065 (Qwen3-VL-8B-Instruct, 1 H100, idle queue, 4 h cap), pages and manifest in /data/fs201045/rl41113/pagecls. pick-lane start estimate 2026-10-20 02:11Z. Outputs out.s1.jsonl, out.s2.jsonl there; pages/hour is printed in the slurm log.
- Hand labels for 40 pages (seed 7 of the manifest, ids in data/pagecls/pilot/handlabel_items.json): read from tmp/sheet0-4.jpg, written to data/pagecls/pilot/handlabels.json.
- polite.py fix: the fetch skipped one IA connection timeout; the pilot script is tmp/pilot_fetch.py (not committed, one-off).
- 2026-10-20T00:48:32Z Funnel counts (acquire.py status): to_download 20, needs_access 7, to_verify 3, rejected 160 (190 candidates). funnel.json refreshed. #30 rerun: seed 1 at step 28500 on hel card 0, seed 2 not started.
- 2026-10-20T00:56:09Z #31: job 162065 started at Linz and failed after 3.6 min (f-string with backslash in label_pages.py, Linz python is older than 3.12; EXIT_CODE 1 seed 1). Fixed, resubmitted as 162125, running at 00:56Z. Check-back: background poll every 10 min.
- 2026-10-20T04:55:29Z #31 pilot (Linz job 162254, Qwen3-VL-8B, 200 pages, images capped at 1M pixels after 162125 failed on 8,562/11,884-token pages): 0 invalid labels; the two seeds agree on 200/200 pages (n=2, temperature 0.3; the second pass hit the prefix cache so its speed means nothing); 11 s for the first pass = 68k pages/hour on one H100 (200 pages only). Against the 40 hand labels: 32/40 = 80%, BELOW the 85% gate, above the 70% kill line. 8 misses: 4 hand music_printed read as music_manuscript (3 BSB), 2 text_only read as music_printed, 1 blank_or_cover as music_manuscript, 1 other as text_only. Pilot labels in data/pagecls/pilot/out/. Full 224k grid NOT started. NEXT: one revised prompt (printed vs manuscript definition with BSB examples), rerun same 200, score on the same 40; if >=85%, start the grid. #30: both seeds decoded, scoring on artemis (omr-score-issue30).
- 2026-10-20T04:56:15Z #30 RESULT (tuning split, 1,396 pages, same harness a54b911a): old code b34fce0 seeds 0/1/2 = 0.4261 / 0.4530 / 0.4600 (mean 0.4464, n=3); today's code (#29) 0.4491 / 0.4448 / 0.4518 (mean 0.4486, n=3). Paired page bootstrap (1,000, seed 0, analysis/gap_issue30.py): old minus today = -0.0022, CI95 [-0.0110, +0.0063]; includes 0. By the #30 rule, 0.4261 was seed luck; the DataLoader-worker change costs nothing measurable; today's code stands and #29's verdict on targets is the whole story. The "+0.0225 from code" line above (n=1 vs n=3) is superseded. Not a paper number yet (tuning split); executor does not close #30.
- 2026-10-20T04:56:41Z #31: prompt v2 (explicit printed vs handwritten cues, title/cover pages = text_only) added to label_pages.py as optional arg "v2" (v1 unchanged); pilot_v2.slurm submitted at Linz as 162264, same 200 pages, seeds 1 and 2. Risk: v2 was written after seeing the 8 misses on the 40 hand labels, so a pass on those 40 is optimistic; if v2 reaches >=85% I will hand-label 40 NEW pilot pages before starting the 224k grid. Poller tmp/wait162264.out.
- 2026-10-20T08:53:37Z #31 prompt v2 pilot (Linz 162264, same 200 pages, n=2 seeds): 6-label agreement with the 40 hand labels still 32/40 = 80% (0 invalid; seeds agree 199/200; v1 vs v2 agree 186/200). 5 of the 8 misses are BSB pages I labelled music_printed and the model calls manuscript; I looked at two (bsb00024856#0231 blackletter mensural print, bsb00013290#0154 figured-bass print): the hand labels are right, they are early prints with irregular type. Music-versus-not-music (printed, manuscript and tablature merged): v1 36/40, v2 39/40 = 97.5%. 6-label gate NOT met; 6-way printed/manuscript split is unreliable on early prints with this 8B model. Decision pending: (a) use the merged 'music' label to pick pages to fetch and treat printed/manuscript as a later, separate question; (b) try Qwen3-VL-32B on one H100 at Linz for the split. Full 224k grid still not started. Pilot outputs in data/pagecls/pilot/out/out.v2.s*.jsonl.
- 2026-10-20T08:59:45Z #31 fetch for the page classifier (manager said go with the merged music label, 224k pages): jobs/pagecls/fetch_pages.py (threaded, resumable, 1500 px images from the ledgers, shuffled order seed 0) -> data/pagecls/img/<lib>/. Internet Archive running as unit omr-pagefetch-internet_archive (12 threads): +202 files in 90 s (2.2 pages/s, polite.py rate 3 req/s and ramping, no 429; ~0.7 MB per page so ~80 GB for 118k pages, watch the 1 TB budget: 202 GB now). BSB/MDZ: the unit omr-pagefetch-bsb_mdz got 5 x 429 within 2 min at 4 threads and polite.py TRIPPED api.digitale-sammlungen.de at 08:58:50Z (also 429s at 1 req/s on 10-19 22:10Z). Not reset by hand (rule). 105,904 BSB pages not fetchable until a person resets the host and picks a rate. NEXT: IA fetch finishes, then label it on Linz (merged music label, prompt v2), then bsb decision. Check back each loop tick (:23) on file counts, fail.jsonl, disk.
- 2026-10-20T09:01:13Z BSB whole-volume check (manager asked): www.digitale-sammlungen.de robots.txt is "Disallow:" (empty, allows all). Its Download Options page says almost every item can be downloaded as a PDF, whole or in part, via the viewer's download dialog (request, then a 'Download' link appears when ready); high-resolution images only via the order service DaFo (24 h to 4 weeks). The endpoint behind the dialog is not in the 5 small JS chunks I read (index, viewer-page, api, search, i18n loaders; the dialog is a lazy chunk), and the api host is the tripped one, so I could not confirm a URL. 1,624 BSB books are in the ledger (so ~1,624 PDF requests if it works). Not reverse-engineered further. Fallback chosen by the manager: reset the host state, 1 request per 2 s, one thread, Retry-After honoured, stop for the day after 2 consecutive 429s. The reset of data/polite/api.digitale-sammlungen.de.json is NOT done by me (standing rule: never by hand); asked the manager to do it or quote Ruggero.
- 2026-10-20T09:05:29Z BSB/MDZ run started (manager reset the host state ~09:30Z: rate 0.5, copy of the tripped state kept as .tripped-20261020). Unit omr-pagefetch-bsb_mdz2, one thread, polite.Polite default interval 1 s at rate 0.5 = 1 request per 2 s, TRIP_AFTER=2 (two 429s in a row trip the host = stop for the day; Retry-After honoured by polite.py). AGREED RATE for api.digitale-sammlungen.de: 0.5 req/s (1 per 2 s), one thread; not a big host, so no ramp. Found and fixed a bug in ingest/polite.py: a 429 set the rate to max(1.0, rate/2), so it would have RAISED 0.5 to 1.0; now max(min(rate, 1.0), rate/2). New test test_429_never_raises_a_rate_agreed_below_one, shown failing on the old line and passing on the new; full test_g4_polite.py 78 passed. ETA for 105,904 pages at 0.5/s: ~59 h. IA fetch unit omr-pagefetch-internet_archive still running.
- 2026-10-20T09:05:36Z Correction: measured BSB speed with one thread is 15 pages per 60 s = 0.25 pages/s (each answer takes ~4 s, so the 2 s spacing never binds). ETA for 105,904 pages is ~118 h (~5 days), not 59 h. Raising to 2 threads would reach the agreed 0.5/s (~59 h) without exceeding it; not done, waiting for the manager's word.
- 2026-10-20T09:05:55Z Manager: keep BSB at ONE thread (no 2 threads; 4 s answers mean their server is busy, a parallel request is what trips them); ~5 days in the background is fine. Counts now: IA 1,326 pages (6 fails), BSB 76 (0 fails), img dir 1.1 GB. NEXT: label IA pages on Linz in chunks (merged music label, prompt v2), once a few thousand are in; BSB labelled as it arrives.
- 2026-10-20T12:56:57Z BSB: manager set the host rate to 0.25 req/s after I measured a 429 on ~40% of requests at 0.5 (650-700 per hour; 2,070 pages in 3.9 h). Manager's 2 changes, both done: (1) ingest/polite.py now halves on a 429 at any rate (floor MIN_RATE 0.1 below 1 req/s, 1 above), so a 429 can no longer leave a slow rate where it is; test test_429_halves_a_rate_below_one_down_to_the_floor_and_never_raises_it and the updated rate-one test both FAIL on the old line and pass now; 78 passed in tests/test_g4_polite.py (the running IA process still has the old code loaded). (2) BSB is classified per BOOK: fetch_pages.py takes "pages per book"; unit omr-pagefetch-bsb_mdz3 fetches 5 evenly spaced pages of each of the 1,624 books (7,361 pages, 124 already on disk), then only the books labelled music get all their pages fetched (120,213 ledger rows). 429s now stop the unit after 2 in a row. IA: 44,452 pages at 12:53Z, 144 fails, polite halved its rate once on latency (1 req/s). Linz fileset at 891.6 GB of 1,000 GB (shared): chunks must be deleted after labelling. jobs/pagecls/prep_chunk.py (downscale to 1M px, chunk manifest) written, not yet run.

## 2026-10-20 13:06Z page labelling, first chunk
- Chunk ia01: 10,000 Internet Archive pages downscaled to <=1 MP (2.2 GB), copied to Linz (md5 not checked; 10,000 files counted). Linz fileset 891.7 of 1,000 GB before the copy.
- Linz job 162679 (idle queue, 1 H100, prompt v2, seed 1, temperature 0.3, issue #31) writes chunks/ia01/labels.jsonl. Check back each tick with one ssh. Then copy labels to data/pagecls/labels/ia01.jsonl and delete the chunk at Linz.
- jobs/pagecls/label_chunk.slurm added.

## 2026-10-20 17:00Z first chunk labelled
- Chunk ia01 (10,000 IA pages, prompt v2, seed 1, n=1): music_printed 5,301, text_only 3,964, blank_or_cover 418, music_manuscript 286, other 29, tablature 2. Linz job 162679 took 429 s (84k pages/h). Labels in data/pagecls/labels/ia01.jsonl; chunk deleted at Linz. Seed-1-only labels, not checked against hand labels at this scale.
- IA fetcher had died 15:21Z on an uncaught read-timeout (ConnectionError). Now logged as a failure and skipped; restarted 17:00Z (67,834 of 117,993 pages on disk). 211 failures logged.
- BSB per-book sample: 3,867 files, 0 failures, host not tripped.
- Next: prep chunks of the remaining IA pages (10k each), label, then BSB sample when done.

## 2026-10-20 21:00Z
- IA fetcher died again 20:44Z (ChunkedEncodingError, short read). fetch_pages now logs any requests error as a failure and moves on (a tripped or refused host still stops it). Restarted. 78,127 of 117,993 IA pages on disk, 346 failures. BSB sample: 5,665 of 7,361, 0 failures, not tripped.
- Chunk ia02 (20,000 IA pages) copied to Linz; job 163441 labels it (prompt v2, seed 1). Linz fileset 905.3 of 1,000 GB (shared; was 891.7 this morning, others are growing it). Poller tmp/wait163441.out. Next tick: copy labels to data/pagecls/labels/ia02.jsonl, delete chunk at Linz.
- du of the project dir timed out at 100 s this tick; last reading 202 GB (~20%).

## 2026-10-20 inventory for the manager (counted from the files, not from memory)
- Candidates: search grids ran 1,152 + 138 cells and found 193 unique sources (1,016 + 125 cells found nothing). 190 of them are in the funnel: 161 rejected (off_topic 117, already_held 15, robots_no 12, too_small 9, no_author 5, no_route 2, low_quality 1), to_download 19, needs_access 7, to_verify 3, found 0. 36 data sets are fetched under data/ledger/fetch-*. The funnel has no converted or in-the-dataset state, so those two counts do not exist yet. Scan libraries are tracked apart: 18,488 items listed, 223,897 pages listed (IA 117,993, BSB 105,904), ~84k fetched, 10,000 labelled.
- Early lines put aside: JosquIntab, TabOMR, CMME (mensural), DeepTab organ tablature were rejected "off_topic" by the funnel (it judged them as encoded-score sources); no owner, nothing queued. E-LAUTE and Cantus Ultimus Aquitanian are to_download, nothing queued. PRAIG Solesmes staff-level is needs_access. Failed search cells never decided: mensural.zenodo, keyboard_tablature.huggingface, chant_square.rism_digital, mensural.music_encoding_org.
- Plan: (a) re-read the 4 early-notation off_topic rows and the 4 failed cells by hand (small, no grid); (b) re-run the 1,141 empty cells as a pi-grid on local2/local3 with the check "requests logged >= rows and every hit cites a 200 page" (earlier local-engine searches fabricated); (c) the 19 to_download rows after the guarantees allow bulk download.

## 2026-10-20 funnel stages (manager asks 1-4)
- Counts per state (ops/funnel_counts.py, 190 rows; stage file data/sweep/funnel_stage.tsv, a row counts only if its evidence path exists; checker shown failing on a bad path): rejected 161 (off_topic 117, already_held 15, robots_no 12, too_small 9, no_author 5, no_route 2, low_quality 1), downloaded 16, to_download 3, needs_access 7, to_verify 3. converted 0, in_dataset 0: no funnel row has been turned into training pages yet (data/datasets holds only PDMX, GrandStaff, OLiMPiC).
- Of the 19 to_download rows, 16 were already fetched. Left: E-LAUTE (edition.onb.ac.at, not on allowed_hosts), Izvor Music (izvormusic.com, not on allowed_hosts, 150-page html crawl), Cantus Index (cantusindex.org /json-cid/ is disallowed by its robots.txt, so it is robots_no, not downloadable).
- Access forms: I do not accept terms or fill forms in the name of Ruggero without his word; the 7 needs_access rows + PRAIG Solesmes go to him as a list (RUGGERO_ASKS).

## 2026-10-21T00:54Z ia02 labelled, BSB restarted
- Chunk ia02 (20,000 IA pages, prompt v2, seed 1, n=1; Linz job 163441, 17.6 min): text_only 10,639, music_printed 8,140, blank_or_cover 603, music_manuscript 547, other 68, tablature 3. Labels in data/pagecls/labels/ia02.jsonl; chunk deleted at Linz. Together ia01+ia02 = 30,000 pages labelled.
- BSB fetcher (unit bsb_mdz3, old code) died 00:28Z on a connection error to api.digitale-sammlungen.de (host not tripped). Restarted as unit omr-pagefetch-bsb_mdz4 with the fixed script, 0.25 req/s, one thread; 7,274 -> 7,281 files after 1 min.
- Cron 872db2f4 expires ~10-23; re-arm at the next tick after 10-22.
- Next: prep and label the remaining IA pages; hand-read JosquIntab/TabOMR/CMME/DeepTab; allow edition.onb.ac.at and izvormusic.com.

## 2026-10-21T02:45Z cron re-armed, ia03 prep started
- Cron re-armed as 9c329b50 (old 872db2f4 cancelled); expires about 10-28.
- ia03 (20,000 IA pages) is being cut by unit omr-prep-ia03 (log data/pagecls/prep-ia03.log). Next: copy to Linz, sbatch label_chunk.slurm CHUNK=ia03, collect labels, delete the Linz chunk.
- BSB fetcher omr-pagefetch-bsb_mdz4 active. Funnel: 190 rows, rejected 161, downloaded 16, needs_access 7, to_verify 3, to_download 3, converted 0, in_dataset 0 (n=190 at 10-21 02:43Z).

## 2026-10-21T04:54Z ia03 at Linz
- ia03 (20,000 pages) copied to Linz (20,000 files counted there), labelling job 163723 submitted. Next: collect data/pagecls/labels/ia03.jsonl, delete the Linz chunk. Disk du still running (last 196.1 GB).

## 2026-10-21T08:53Z ia03 labelled, BSB sample fetched
- ia03: Linz job 163723 labelled 20,000 pages in 17.7 min (prompt v2, n=1): music_printed 9,980, text_only 8,616, blank_or_cover 722, music_manuscript 579, other 93, tablature 10. Labels in data/pagecls/labels/ia03.jsonl; Linz chunk deleted. IA total labelled: 50,000 of 117,993 in the ledger.
- BSB per-book sample fetch finished 05:29Z (2,058 new; 9,332 files on disk). First BSB chunk bsb01 (8,000 pages) being cut by unit omr-prep-bsb01; next tick: copy to Linz, sbatch CHUNK=bsb01.
- Disk: du -sb = 319,219,875,599 bytes (319 GB, 31.9% of 1 TB) at 08:5xZ 10-21. Up from 196 GB: the IA/BSB page fetches.
- 2026-10-21T08:56Z bsb01 (8,000 BSB sample pages) copied to Linz (8,000 files), labelling job 163994 submitted. Next tick: collect labels to data/pagecls/labels/bsb01.jsonl, delete the Linz chunk.

## 2026-10-21T12:53Z bsb01 labelled
- bsb01: Linz job 163994, 8,000 BSB sample pages in 8.2 min (prompt v2, n=1): music_printed 3,277, music_manuscript 2,061, blank_or_cover 1,606, text_only 1,016, other 40. Linz chunk deleted.
- Per book (book id = item before '#'): 1,214 books seen in bsb01; 1,144 have 2 or more music pages in their sample. So most BSB books in the sample are music; the book-level music filter removes only 70 of 1,214 so far. bsb02 (remaining 1,332 sample pages, cut by omr-prep-bsb02) chained to Linz.
- Next: after bsb02, decide the music-book list from all sample labels, then fetch all pages of music books at 0.25 req/s. At 0.25 req/s, 105,904 ledger pages is 4.9 days of fetching; check size before starting.
- 2026-10-21T12:54Z bsb02 is 1,332 pages (not 3,000: that was only the cap). Copied to Linz (1,332 files counted), labelling job 164236 submitted. Next tick: collect data/pagecls/labels/bsb02.jsonl, delete the Linz chunk, then decide the music-book list.

## 2026-10-21T16:54Z BSB sample fully labelled; music-book fetch started
- bsb02: Linz job 164236, 1,332 pages in 3.5 min (n=1). Linz chunk deleted. Page labels so far: IA 50,000, BSB 9,332 (bsb01+bsb02: music_printed 3,697+3,277... see label files), all prompt v2, n=1.
- BSB sample covers 1,403 books (ledger has 1,406 books, 120,280 rows; the earlier "1,624 books" figure did not match the ledger). 25 books have 0 music pages in the sample, 97 have exactly 1, 1,306 have 2 or more.
- Rule used: a book is a music book if >=2 of its sampled pages are music_printed/music_manuscript/tablature. List: data/pagecls/bsb_music_books.txt (1,306 books). 112,639 ledger pages belong to them; 104,241 still to fetch (about 27 GB at 256 KB per page).
- Started unit omr-pagefetch-bsb_mdz5 at 16:53Z: fetch_pages.py with new env BOOKS_FILE (file edited via temp+mv while nothing ran), one thread, 4 s between requests (0.25 req/s, agreed BSB rate), TRIP_AFTER=2. ETA about 4.8 days (104,241 x 4 s). Check next tick that the file count (9,332 now) is rising. The 5 earlier failures were 502s.

## 2026-10-21T17:4xZ Promised-work plan (answer to the manager's spec audit, supervisor/spec-audit/historical-omr.md; row ids are the audit's)
Form: cluster, date, who runs it (job = Linz/slurm or systemd unit; chore = caretaker; grid = pi-grid; me = this session), or drop + reason. Dates are the day it starts; I report results in STATE the same tick.
1. Searches and funnel (C20 C21 C23 C26 C27 S06 S07 S08 S09 S11 S14 S17 S02 C07 C18 C22 S01)
 - 10-22: refresh the funnel files (data/sweep/funnel*.tsv, stale since 10-18/19) and restart the search grid: the 6 failed cells plus the 1,141 empty cells as a pi-grid on local2/local3, check "requests logged >= rows and every hit cites a fetched 200 page" (C20 C21 C23 S06). Needs the two engines up; if they are down I bring them up first (STOP_NO_ENGINE rule).
 - 10-22 (me, by hand, no grid): read JosquIntab, TabOMR, CMME, DeepTab and the 4 failed cells, one line of why each (C27 S07).
 - Izvor Music (S09 half): DROP. 150 MIDI files, no notation and no scan pairing; MIDI is not page training data. Funnel row set to rejected:off_topic on the 10-22 refresh.
 - E-LAUTE (S09/C26 half): HOLD. Host tripped 10-18 13:29Z (5 x 403) and its two samples were HTML, not TEI. I do not reset trips. 10-22: read the site by hand through probe.py; if there is a TEI route and it is not blocked, I ask the manager to reset the trip. Otherwise rejected with that reason.
 - Cantus Index: already rejected robots_no. Cantus melodies bulk route (S08 C28): 10-22 I probe robots for api.github.com and the Zenodo search for a CantusCorpus copy; one line of result in STATE.
 - S01 Polona/SBB: 10-23 re-probe their robots.txt. If it is an HTML page with no Disallow lines it holds no rules (Ruggero 09-25: absent robots = proceed); I fetch through polite.py then. If it names our agent or disallows paths, it stays dropped with that reason.
 - S02 NB Norway, NDL canaries, laptop rows (17 yaml in handoff/registry/sources): 10-23 as a pi-grid, one cell per row, check = a logged 200 fetch per claim. S17 (56 drafts): same grid, 10-23.
 - S11 (3 to_verify rows with no sample text): DROP, rejected:no_sample, low value. S14 (counts for 144 places): DROP, folded into S17/S02 grids; counts come from the sources we fetch. C22 (2,356 slots): DROP, superseded by the find grid (1,151 cells) plus find-early (139). C18 Europeana/DDB: Europeana key refused by robots, DROP; DDB OAI is one cell in the 10-23 grid.
2. Downloaded sources into training data (C25 S12 C24)
 - 10-22: write one converter per format family (kern/ekern exists in train/kern_target.py; ABC; MusicXML; gabc/MEI) as a pi-grid, one cell per downloaded source (16), check = at least 95% of files parse and survive the round trip in ir/score_ir.py, counts in the funnel as converted. First results 10-24; in_dataset only after the G6 leak check passes on that source. Pepi and SymbTr go first (they wait on the stage 1b target format, set 10-22).
3. Training (T01 T02 T03 E02 E03 E04 E05 E06 E07 E08 E09 T04 T08 T09 T10 T11 E11 E12 E13 E14 E15)
 - 10-22: stage 1b prereg (train/prereg/stage1b.md) and its GitHub issue: PDMX piano 8k/16k/32k lines, 40k steps x batch 16, 3 seeds; W&B logging (entity ruggero) added to train_smt.py before it runs (T11); RESULTS.md compute table generated from manifests (T10 E11).
 - 10-23: pick-lane.sh, submit stage 1b (9 runs) as a job chain. #28 confirm-tier scoring of the 8k checkpoint (E02) and the as-converted mix question (E03 T03) ride on the same chain as one decode job each.
 - 10-25: stage 1c prereg (scan-likeness arms, E05 T02); arm (c) waits on G6 clearance of real scans.
 - 10-28: prereg for the Phase 4 arms (E06 T04) and the recipe additions (E07 corrupt decoder context, E08 rare-symbol phase, E09 fixed staff-space scale) as arms of stage 1c-b, test-time ablations where possible.
 - Phase 5 and 6 (E13 E14 T08 T09 E15 E12) cannot start before M4: reviewed 11-05, no earlier date honest.
4. Eval sets and baselines (B04 B05 B11 B12 B23 B24 B17 B18 B20 B06 B08 B09 B10 E07 E08 E09 E04 E06 E01 A02 G04)
 - 10-22: ingest IMSLP Piano (access granted 10-10, never ingested) into the sealed tier (B04); leaderboard submission rule applies after the first scored model (B05).
 - 10-23: quote-only competitor rows and claim-table rows for sets with no published number (B23 E09); oemer and homr baselines as a CPU chore (B12); Zeus: decided on 10-23 after I read its licence, otherwise dropped with that reason.
 - 10-28: own multi-archive held-out set (B11 E08), after page labels and G6 clusters exist.
 - Gated repos (B06 B09 B17 B18 B10 E02 E03 D03 T05 C30 C31 S10): no date I can set; I re-probe weekly (next 10-28) and list them in RUGGERO_ASKS. B20/E06 rokot #26: blocked on a system detector, review 11-05.
 - TEDn (A02 G04): eval/harness.py is frozen (editing orphans every scored result), so TEDn is built as a separate scorer eval/tedn.py reported beside OMR-NED, started 11-05 after stage 1b; the harness line 35 TODO stays.
5. Audit findings and code hygiene (A03 A04 A05 A06 A07 A08 A09-A14 G01-G03 G05 G07 G08 G09)
 - 10-23: robots issues #5 #6 #7, each with a failing test first (A09 A10 A11). 10-25: #9 #10 #14 (A12 A13 A14); #10 is decided before any chant set enters a pool.
 - 10-22: A07 no-issue-no-GPU check added to the job submit step; A08 heartbeat caller: the manager tick must call ops/heartbeat.py --escalate, I ask the manager (below).
 - 10-26: A03 LSH for the near-duplicate pool (pool is already 240k pages); G08 log every download URL.
 - A04 A05 G01 G02: DECLARED_LOSSES and the G5 views live in ir/score_ir.py, which is frozen. DROP as code changes. The measured per-era loss counts are written as a report in data/reports (10-27) instead.
 - A06 G7 policy consuming trusted_types: with stage 1c, 10-28. G03 (720 time-signature diffs): 10-27. G07 (flaky test): 10-22 full suite run 10 times under systemd-run, failing test named. G09: DONE 10-21 17:3xZ, /tmp/pdmx-piano-raw (922 MB) deleted after grep found no reference and no process using it; data/tools/pyqt5-5.9.2 left, 10-22 check.
6. Page classifier (P02 P04 P05 C08 C09 C10)
 - C10: the IA images are all on disk (120,552 vs 117,993 ledger rows); audit row is stale.
 - P02/C09 RUNNING since 10-21 17:21Z: unit omr-ia-label-loop runs ia04..ia07 (18,000 pages each, the rest in ia07) through jobs/pagecls/chunk_cycle.sh; ends about 10-22 02:00Z. Labelled so far: IA 50,000, BSB 9,332.
 - P04: BSB music-book pages are labelled in chunks as the fetch (unit omr-pagefetch-bsb_mdz5, ETA about 10-26) delivers them: first chunk 10-24, last 10-27. Chore historical-omr-bsb-fetch-watch-1021 restarts the fetcher if it dies (F03 H01).
 - P05/#31 split: 10-23 hand-label 40 new pages and check the v2 prompt; 10-24 Qwen3-VL-32B on the same pages (GitHub issue before GPU).
7. Milestones (C13 P01 F04 B22 E01): M2 corpus card 10-24 (pages per source/era/tier, survivors, leaks); M2 email after it. M1/M4/M5/M6 emails wait on a scored model and the gated baselines (see 4).
8. Independent audit (A15 G06): none since 10-10. I ask the manager to start opus-auditor on 10-24, after the stage 1b prereg exists, with scope: closure of the 26 open issues, the stage-1 numbers, and the new page-label counts.
9. Dropped rows needing a written reason (C33 C34 S16 S03 E10 C06):
 - C33 IMSLP mirror, C34 Detmold/Sapp/Mozarteum, S16: these are NOT dropped. They need an email in Ruggero's name, which I cannot send. They go back on RUGGERO_ASKS as open asks, with the reason each one matters (IMSLP is the largest scan source, 15.96M pages, and is unused). The "dropped" came from my reading of the 10-11 rule; I do not have his words that email routes are off.
 - S03 BSB 8,000-item cap: DROPPED, superseded by the per-book classifier route (10-20) and the BSB host trip of 10-20 08:58Z.
 - E10 N-best rescoring with bar length: DROPPED, the bar-length check was refused on both calibration sets (10-16).
 - C06 SBB/Polona: reopened, see S01 above.
- 2026-10-21T17:24Z Check next tick: BSB music-book fetch (omr-pagefetch-bsb_mdz5) wrote 56 new files in its first 31 min (9,332 -> 9,388), about 110 per hour against 900 per hour at 0.25 req/s. If it stays that slow the 4.8-day ETA is wrong (it would be about 39 days); then read the per-request latency in data/polite and decide (second thread would break the agreed one-thread rule, so ask the manager). Email drafts: registry/EMAIL_DRAFTS.md.

## 2026-10-21T17:25Z Ruling from Ruggero via manager: no emails for datasets
- Dropped registry/EMAIL_DRAFTS.md (the four drafts; deleted in git). RUGGERO_ASKS 1 and 4 removed as above.
- Funnel: IMSLP mirror, Detmold Freischuetz measure corpus, Sapp unlicensed repos and the other email-only sources in registry/ACCESS_REQUESTS.md "Not filed" are recorded as email-only (no action). Written into data/sweep/funnel.tsv.acquire.tsv by the 10-22 funnel refresh, not by hand today.
- Mechanical routes I take now, no new permission needed: HF gated forms already filed (re-probe weekly, next 10-28), open downloads under a licence, Zenodo/Kaggle public downloads through polite.py.
- NOT done: accepting terms and creating accounts for him (the 7 needs_access rows, PRAIG Solesmes, Trove key). The manager relayed that he allows it, but I have asked for it to come as his own line in this session and it has not; a relay is not that. I do those the moment I see his line.
- 2026-10-21T17:28Z Manager files the access forms from its own session (Ruggero's words quoted to the manager). List for it: registry/GATED_FOR_MANAGER.tsv (4 lines: arabicmusiclibrary.com for 5 funnel rows, micronesian.school, PRAIG Solesmes (already filed 10-11, only re-check), Trove). I do not file them myself.
- 2026-10-21T17:29Z Forms (manager, FORMS_LOG.md): arabicmusiclibrary.com 5 rows rejected:terms (personal use only, no modification, nothing for ML; set by hand in funnel.tsv.acquire.tsv, backup /tmp copy); micronesian.school stays needs_access (terms unread; tell the manager if the book is needed); Trove: no_route (needs browser sign-up + email link; not a funnel row); PRAIG Solesmes: manager re-checks weekly. needs_access is now 2 rows.
- 2026-10-21T17:36Z Trove and micronesian.school assessed for the manager (Ruggero lets it handle the email link). Trove: probe of https://api.trove.nla.gov.au/v3/result at this time answered "refused: robots.txt disallows" for our agent, so a key does not open the API to us (robots win). Would have added at most the NLA Sheet Music Collection, just over 11,000 printed items, CC BY 3.0 AU, scans without transcriptions, images behind a proof-of-work wall (we go around, not through). Not worth an account. micronesian.school: one book, song transcriptions for a language-arts curriculum (likely lyrics, notation not confirmed). Not needed. Both left: Trove no_route, micronesian needs_access (low value).

## 2026-10-21T20:55Z tick
- ia04 (18,000 IA pages): Linz job 164466 died with NODE_FAIL (a node failure, not our job) 10 min after start; the first loop stopped. chunk_cycle.sh now resubmits after NODE_FAIL (up to 3 tries; edited via temp+mv while nothing ran); restarted as unit omr-ia-label-loop2 at 20:5xZ (ia04..ia07 in turn). Labels so far: IA 50,000, BSB 9,332.
- BSB music-book fetch (unit omr-pagefetch-bsb_mdz5): 9,780 files at 20:53Z, about 113 new files per hour (63 s... measured: 113 in the last 60 min, 19 in the last 10 min) against 900/h expected at 0.25 req/s. At this rate 104k pages takes about 38 days. Timing one request now to see whether the server answer is slow (>30 s per image) or our waiting is the cause.
- 2026-10-21T20:56Z BSB slowness measured: one image request (93 KB) took 94 s and the next 64 s (n=2, through polite.py while the fetcher ran, so part is queueing). The fetcher gets about 32 s per file, so the server answers slowly (a 0.25 req/s budget is not the limit; we use about 0.03 req/s). Only more parallel requests inside the same 0.25 req/s budget would help, and the agreed rule is one thread: asked the manager.
- 2026-10-21T20:58Z BSB fetch with 3 threads (manager OK, total 0.25 req/s via polite.py, Crawl-delay/Retry-After still win). Built jobs/pagecls/bsb_threads.py (unit omr-bsb-ladder; log data/pagecls/bsb_threads.log): first 1 thread to measure the median answer time (2 x 20 requests), then 3 threads; any 429/503/timeout or a median above 1.5x the 1-thread value stops the 3-thread run, hold 30 min, then 1 thread to the end. fetch_pages.py now prints the median of the last 20 answer times and exits 3 on any block with >1 thread. Proof: against a local fake server a single 503 (retried and recovered by polite.py) stops a 3-thread run with exit 3 and a run with no 503 ends exit 0 (test in /tmp, not kept). Old unit omr-pagefetch-bsb_mdz5 stopped 20:58Z by unit name; chore amended (…-1021b). Rate for api.digitale-sammlungen.de: 0.25 req/s total (data/polite/…json). Fallback if the ladder fails: spread sample of 20 pages per music book; say which in the corpus card.

## 2026-10-22T00:48Z tick (funnel refreshed; BSB threads test result)
- Funnel file refreshed 00:48Z (acquire.py status): 190 cells decided, 0 open; verify 156 answered, 0 waiting. Counts: rejected 168 (incl. terms 5), downloaded 16, to_verify 3, to_download 3, needs_access 2, converted 0, in_dataset 0 (n=190). The acquire grid has no work left, so it is not retired but idle; new rows come from the 10-22 search restart.
- BSB threads test (log data/pagecls/bsb_threads.log): 1 thread median answer time 32.0 s (2 x 20 requests); 3 threads 95.8 s (3.0x, limit 1.5x). The server serves about one image per 32 s however many we ask for, so threads do not help. The ladder dropped to 1 thread as designed.
- Decision (my own, fallback the manager named): fetch a spread sample of 20 pages per music book, 1 thread. 22,582 pages selected, 18,356 still to fetch, about 6.8 days at 32 s each (the full 104,241 would take 38 days). Unit omr-bsb-k20-1 started 00:48Z. The corpus card says: BSB = 20 evenly spaced pages from each of 1,306 music books. Correction to my earlier message: I wrote 19 days for this sample; the right figure is 6.8 days.

## 2026-10-22T00:57Z spec-audit answer, proofs repair, search re-run
- Manager's spec-audit follow-through: the 22 Ruggero-origin UNSCHEDULED rows now each carry a date, a drop reason or a blocker in supervisor/spec-audit/historical-omr.md (orphan-count: ruggero_unscheduled 0, UNSCHEDULED 67, SCHEDULED 14). The other 67 get dates by 10-27.
- BSB fetch model (manager's rule): 18,356 pages to fetch at 32 s each = 6.8 days, started 10-22 00:5xZ (unit omr-bsb-k20-1); n done of N is written each tick (10,175 files on disk now; 9,780 were on disk at the start of the sample, so the sample count is read from the journal).
- G1-G12 proofs run (ops/run_proofs.sh, 10-20 21:03Z, commit 6108ffd): suite 685 passed; 499 mutations caught; 5 mutations "did not apply" because the code lines had moved: G11 x3 (claims.py), G4 (crawl-delay line in polite.py), G7 (calibrate.py bar check). A mutation that does not apply proves nothing. I rewrote those 5 rows in ops/proofs.d/{G11,G4,G7}.tsv to the current lines and am re-running them (each must turn its tests red); result next tick.
- Search re-run (C20 C21 C23 S06): sonnet worker building grids data/sweep/find-rerun and find-early-rerun on local2/local3 with a request-log check; result when it reports.
- 2026-10-22T00:59Z The 5 repaired mutation proofs (G11 x3, G4 crawl-delay, G7 bar check) each applied and each turned its tests RED (caught), run by ops/mutate.sh one by one. A full ops/run_proofs.sh (18 min suite + 504 mutations) regenerates data/proofs/PROOFS.md; not rerun today, so PROOFS.md still shows the 10-20 reading with 5 "did not apply" until it is.
- 2026-10-22T01:11Z IA labelling finished: ia04-ia07 done 10-21 22:48Z (Linz jobs, one NODE_FAIL retry): 70,552 pages labelled (n=1): music_printed 35,815, text_only 29,751, music_manuscript 2,364, blank_or_cover 2,181, other 349, tablature 92. All 120,552 IA page images on disk are now labelled (ia01-ia07). BSB: 9,332 labelled. Local chunk image copies (shrunk, reproducible) deleted for chunks with labels; manifests kept. Linz chunk folder empty.
- 2026-10-22T01:35Z Search re-run (sonnet worker report): grids data/sweep/find-rerun (1,016 cells: 1,011 empty-answer + 5 failed) and data/sweep/find-early-rerun (126 cells), units omr-find-rerun / omr-find-early-rerun, engines local2/local3 only, parallel auto. Check (check.py): probe calls >= rows, every cited url fetched 200 by that cell, NONE needs >=3 urls on >=2 hosts each logged, DEFER rejected; fake url and fake NONE rows rejected, real ones accepted (worker's runs). First results 01:30Z: find-rerun 1 acc/1 rej, early 2 acc/3 rej. Engines shared with imitation-game forum_spec, so slow (tens of min per cell). Spot-check of accepted cells still to do (me, not the worker).
- 2026-10-22T04:53:52Z Tick. Search re-run spot-check (me): of 30 accepted cells (15+15, 04:50Z), 4 had "none found" rows citing placeholder pages (example.com, httpbin.org) as the searches; the worker check let them pass. Added to check.py in both grids (atomic mv): placeholder hosts rejected, and all-site-roots rejected; re-ran on the 30: exactly those 4 flagged, 26 pass. The 4 are listed in redo.txt per grid and are NOT to be harvested; they get re-run when the grids finish (--again). Remaining 26 NONE/source rows still need a content read before the funnel takes them. Status 04:50Z: find-rerun 15/1016 accepted, find-early-rerun 15/126 (engines shared with imitation-game, ~3 h/cell at parallel auto). BSB k20 fetch still running (32 s median/page, 440 requests this run). Funnel: 190 candidates, 16 downloaded, 3 to_download, 3 to_verify, 2 needs_access. 17 laptop rows in handoff/registry/sources (untracked, no new ones to act on today). du pending.
- 2026-10-22T08:54:05Z Tick. Stage 1b preregistered: train/prereg/stage1b.md + stage1b.json, issue #32 (PDMX piano 8k/16k/32k lines x 3 seeds, 40k steps x batch 16, metric OMR-NED on scanned tuning-dev, read-out and table fixed; cost from #28 manifest 0.79 GPU-h per run, ~7 GPU-h total, cap 20). Before submit (10-23): W&B logging in train_smt.py (not yet), compute table generator, smoke check that select('pdmx-piano-norm:1', 32000) fits (about 56,307 usable). Storage 308 GB (30.8%, du 08:53Z). Search re-run grids: find-rerun 40/1016 accepted, find-early-rerun 36/126; BSB 11,067 files on disk. No new laptop rows (17, all old).
- 2026-10-22T12:55:38Z Tick. W&B logging (T11): train/tracking.py (entity fixed to ruggero, project historical-omr, run id = output folder name so a resume continues the run, SystemExit if wandb missing unless --no-wandb, which the manifest records) wired into train/train_smt.py (loss, target tokens, images every 100 steps; new args --issue, --group; the manifest issue was hard-coded 28). tests/test_tracking.py 5 pass; mutation entity ruggero->ruggsea turns it RED. Not yet run on a GPU: import under .venv-gpu OK (wandb 0.31.0 there); the smoke run on the lane is the first real check. Usable PDMX lines after leak+work exclusion: 56,307, so 32,000 fits. Prereg command now carries --issue 32 --group stage1b (issue #32 body updated). Storage 308.3 GB (30.8%). Remaining before submit: compute table generator, smoke run.
- 2026-10-22T16:54:52Z Tick. Compute table generator (T10/E11): train/compute_table.py <issue> builds the RESULTS.md table from train/runs/*/manifest.json (run, recipe, lines, seed, steps, train tokens, images, GPU-h, FLOPs, hardware, totals; unfinished runs named below the table; INVALID*/diag* runs and other issues left out; a missing field raises). tests/test_compute_table.py 4 pass; two mutations (INVALID filter, done filter) RED. Run on issue 28: 22 runs, 20.04 GPU-h, 2.95e18 FLOPs, 3.57e9 train tokens (from manifests, n=1 seed per run unless seed column says otherwise). Stage 1b remaining before submit: smoke run on the lane only. Storage 308.8 GB (30.9%, du 16:53Z). Search grids: find-rerun 143/1016 accepted, find-early-rerun 68/126; redo.txt cells and a content read of accepted rows still to do. BSB 11,967 files. Laptop rows: 17, none new.
- 2026-10-22T20:56:32Z Tick. A07 no-issue-no-GPU: ops/gpu_gate.py <issue> <prereg.json> exits 1 unless the issue is OPEN, titled EXP..., a prereg file exists and names that issue, and gh can read it (an unreadable issue is a refusal). tests/test_gpu_gate.py 6 pass; 3 mutations RED (rows in ops/proofs.d/A07.tsv; my first 4th mutation was written wrongly and showed GREEN, redone correctly, RED). jobs/hel_run.sh now runs the gate first and exits 4 unless OMR_ISSUE and OMR_PREREG are set (swapped in atomically, nothing was running it); verified: no env -> refused, log says "refused (A07)". Stage 1b submit will pass OMR_ISSUE=32 OMR_PREREG=train/prereg/stage1b.json. Same gate to be called for the GSC1/Linz submit path via pick-lane step. Storage 309.0 GB (30.9%, du 20:53Z). Grids: find-rerun 244/1016, find-early-rerun 83/126 accepted. BSB 12,417 files. Laptop rows 17, none new.
- 2026-10-23T12:29:51Z Tick (10-23). Manager 12:2xZ: no GPU process of ours on artemis or callisto until 2026-10-24T12:20Z (Ruggero); engines local2/local3/glm53 down; I have none (nvidia-smi on artemis 0 MiB x4 at 12:25Z). CPU work continues. Search re-run finished: find-rerun 934 accepted / 82 failed of 1,016, find-early-rerun 89 / 37 failed of 126; accepted outputs: 856+72 NONE rows, 117+17 source rows (spot-checked by the rule in check.py; the 4 redo.txt cells excluded). data/sweep/build_funnel.py now also reads find-rerun and find-early-rerun (redo.txt cells skipped, atomic mv): funnel 190 -> 297 rows (+107 found), second run +0. 119 failed cells (82+37) not retried yet (they hit the ladder limit; candidates for --again once engines are back, 10-24). Acquire round 1 on the 107 new rows: acquire.py build (cells added), grid unit omr-acquire-r5 on the free OpenRouter models only (kimi out, local engines down); my first start (r4) failed 69 attempts with "env: node: No such file" because systemd-run lacked ~/.local/bin on PATH, so r5 sets PATH and uses --again. Bug seen in the shared tool: acquire.py build crashes in build_verify (unmoved(), JSONDecodeError Extra data) after round 1 cells are written; verify grid not built; to tell the manager. Storage 309.1 GB (30.9%, du 12:23Z). BSB 14,159 files, 32 s median, 3,980 requests this run.
- 2026-10-23T12:32:51Z Manager asked about NFS load: my tick-start background `du -sb .` (pid 1951872, cwd project root, started 12:23Z, in disk wait) was the one; verified pid/cwd/cmdline, stopped. Rule from now: no full-tree du/find/ls -R of the project root. Storage budget check = one du per day at most, run with nice -n19 ionice -c3 on single subdirs (data/pagecls, data/raw, data/datasets, train/runs), otherwise last reading plus counted growth (BSB images x mean size). Last full reading 309.1 GB (30.9%) at 10-23 12:23Z. acquire.py JSONDecodeError cause found: my own fault, not a tool bug. When I restored 2 funnel rows on 10-21 I rewrote data/sweep/funnel.tsv.acquire.tsv with Python csv.writer, which quoted the rounds JSON cells (doubled quotes); acquire.py's read_tsv does not unquote. Rewrote the file with plain tab joins (156 rows' cells; csv-parse of the old file gave the true values; backup /tmp/claude-1004/acq.before.tsv); acquire.py build now runs through (verify grid 156 cells, 2 candidates have no sample blocks). Rule: never rewrite a tool-owned TSV with csv.writer.
- 2026-10-23T12:54:31Z Tick. Spec audit follow-through finished: supervisor/spec-audit/historical-omr.md has 0 UNSCHEDULED rows (SCHEDULED 76, DONE 33, BLOCKED 29, RUNNING 14, DROPPED 14; total 166); the 67 non-Ruggero rows were dated from this file's plan (10-23 .. 12-15) or closed by evidence (C10, C21, T11 done; C09, P04 running with the BSB fetch). Manager told. Acquire round 1: 208 of 297 cells accepted, 89 pending at 12:53Z (omr-acquire-r5, free models). artemis GPUs show 39.9 GB x4 used by user luna (Kirill), none ours. BSB 14,215 files. Laptop rows 17, none new.

### Tick 2026-10-23T16:53:40Z
Acquire round 1 stopped itself (stop_no_engine 13:37Z, engines down until 10-24): 226 of 297 accepted, 5 failed, 66 pending. Ran acquire.py apply (36 decisions, 3 added to the access list) and build (verify grid now 180 cells, 24 new waiting; both run 10-24 with engines). Funnel: 16 downloaded, 3 to_download, 3 to_verify, 5 needs_access. BSB k=20 fetch still running (omr-bsb-k20-1). Laptop rows 17, none new. No GPU of ours in use (artemis cards held by luna). Storage not measured (du policy).

Manager asked (10-23 ~17:30Z) to move acquire and verify to the liquid rung. Done: engines [liquid, kimi, free] in both grid.json (r6/verify-r2 units). Liquid ran 0 attempts: local7 (Linz Qwen3.8-27B) is full from other grids, local2/local3 tunnels dead; acquire stopped again (226/297 accepted, 71 open). Told the manager; rerun with --again when an engine has slots. Manager wants counts one hour after engines take the work.

- 2026-10-23 20:53Z tick: Linz back (local7, local8 up). Relaunched omr-acquire-r8 and omr-verify-r3 (--again, liquid) at 20:36Z; counts 20:53Z: acquire 263/297 accepted (34 pending), verify 166/180 (14 pending). Funnel: 27 to_verify, 3 to_download, 16 downloaded, 5 needs_access. Told the manager; next counts to them ~21:40Z. No new laptop rows (17). Next: when grids finish, acquire.py apply + build, verify apply, download to_download rows. No GPU of ours until 10-24T12:20Z.

- 2026-10-24 00:53Z tick: omr-acquire-r8 and omr-verify-r3 had exited (21:23Z, 21:06Z, status 2) with acquire 269/297 (28 pending) and verify 166/180 (14 pending); no new accepted since. local7, local8, local9 up. Relaunched as omr-acquire-r9 and omr-verify-r4 (--again). Still owed: counts to the manager (the 21:40Z message was not sent), then acquire.py apply/build, verify apply, download to_download rows. Laptop rows 17, none new.

- 2026-10-24 04:53Z tick: acquire round 1 done, 297/297 decided. apply + build: 71 decisions applied, 1 added to the access list, verify grid now 245 cells (167 answered, 78 waiting; 13 earlier failures included). Funnel: 80 to_verify, 24 to_download, 6 needs_access, 1 disputed, 122 off_topic. Not queued for verify: hamienet.com-268a4847 (no round-1 model), azbyka.ru-40b60c7d and mustradlib.net-3bd1ceba (no sample blocks, hand look owed). Started omr-verify-r5 (--again, liquid). Next: verify apply, download to_download rows, spot-check ~10% of worth_it. GPU lock on artemis/callisto ends 12:20Z today.

- 2026-10-24 08:11Z manager daily check. (1) Chore historical-omr-bsb-fetch-watch-1021c stays open: omr-bsb-k20-1 is running (6,200 requests at 32 s each, 18,356 pages, finish about 10-28); CHECK needs 'done:' in its journal, which is not there yet. Not closing it by hand. (2) Verify was stuck, not failing: omr-verify-r5 exited at 05:05Z when only the free rung was left (all cells "interrupted", none rejected), 178/245 accepted, 7 failed, 60 pending. Relaunched as omr-verify-r6 at 08:11Z with local7/8/9/10/11 up.

- 2026-10-24 manager audit (opus-auditor): 24 tuning scores recompute exactly, overlap 0. Fix order and dates (failing test first for code items):
  1. #31 page labels: fresh 40 hand-labelled pages never seen by prompt v2, then post the pass-mark change on #31. 10-25.
  2. G2 storage guard: fetch_pages.py and bsb_threads.py reserve budget before fetching; refresh data/budget/usage.json and the board number (one niced du of data/pagecls only). 10-25.
  3. Song-level ranges for #28, #29, #30 (resample songs, not lines) plus the worst song (0.885 as-converted, 9 of 100 songs above 0.7). Fix the #28 body (1,437 lines). 10-26.
  4. Smaller fixes, 10-26: STATE.md:1322 (72 books with 1 music page, not 97); ledger 1,624 ids and the 221 sub-volume ids (613 pages) missing from the music-book list; BSB sample is not 5 pages per book for 700 books; polite.py:266-272 proceed on robots 4xx except 429 (test first); drop the 8,000-book BSB target from the board spec.
  Open and true per manager: #1 (G2 bypass), 2, 3, 5, 6, 7, 9, 10, 14, 19, 21, 23, 26, 28, 31, 32.

- 2026-10-24 08:59Z: verify (178/245, 67 pending) cannot run: no liquid engine answers on any port (curl to 18765-18776 refused), although engine-slots.py status shows local7-11 "up" from stale metrics. Cause 1 found: acquire.py build had reset data/sweep/acquire/grid/verify/grid.json engines to the old list [local2, local3, local, kimi, free]; set back to [liquid, kimi, free] (acquire.py build rewrites it, so redo after every build). Cause 2: a real attempt moves a cell down the ladder, so I appended reset lines for the 67 pending ids to ledger.jsonl (grid stopped) to restart them on liquid. Waiter /tmp/claude-1004/wait_verify.sh relaunches as omr-verify-r9 when any engine port answers (about 12 h max).

- 2026-10-24 12:56Z tick: callisto local2 and local3 answer again (GPU hold ended 12:20Z). omr-verify-r9 (12:28Z) started too early and fell through to kimi/free; reset the 67 pending cells again and started omr-verify-r10 at 12:53Z with liquid working. Verify 178/245 accepted until it finishes. Laptop rows 17, none new. Counts owed to the manager once verify moves. Dated audit fixes (10-25, 10-26) not started.

- 2026-10-24 manager request, done: verify grid.json engines now [liquid x4] (no kimi/free, both exhausted); omr-verify-r10 had stopped 16:15Z at 187/245 accepted, 58 pending. Reset the 58 and started omr-verify-r11. acquire.py build resets grid.json engines: redo after every build.

- 2026-10-24 16:53Z tick: verify is moving, 190/245 accepted, 55 pending, last accepted 16:41Z on local3 (liquid). The run doing it is a pi-grid started about 16:24Z outside my units (probably keep-sweeps); my omr-verify-r11 exited on "another pi-grid run holds .lock", which is correct. Do not start another until it exits. Laptop rows 17, none new. Audit fixes dated 10-25 still not started.

## 2026-10-24 CUTOFF on the source sweep (Ruggero, ~18:5xZ, relayed by the manager)
His words: "we should have a cutoff that after a certain time, after the sweep, we finish downloading the things from the sweep and we go back to training ... with the goal".
1. No new source searches and no new find or axes grids from now. The verify grid in progress finishes (191/245 accepted, 54 pending at 18:40Z).
2. Download everything verified as usable by 2026-10-31 23:59Z. Whatever is not downloaded by then goes on a parked list with a reason code (needs_access, too_slow, broken) and stays out of the training data.
3. After the cutoff: training toward M4-M6. Stage 1b/1c on the fixed 40,000-step budget, then scale, then the sealed claim.
docs/PLAN_v2.md is Ruggero's file (never edited by this session), so the rule is recorded here only; the manager or Ruggero adds it there if wanted.
Now: 23 sources on the to_download list (funnel.tsv.acquire.tsv), 95,351 items by their own estimates (items, not pages; most are transcription files without images), 0.79 GB known for 15 of them. 54 more may join after verify. Sizes are small, so 10-31 is enough at polite rates; the slow part is the many-file GitHub/zenodo/ABC sources, none needs more than a day. Park list not needed yet.
Next preregistered GPU run: stage 1b, issue #32 (9 runs, PDMX piano 8k/16k/32k lines x 3 seeds, 40,000 steps), no run folder exists yet. Smoke run and chain submission via pick-lane.sh on 2026-10-25.

- 2026-10-24 20:55Z tick: verify had no running process (191/245, 54 pending, last accepted 17:03Z). Reset the 54, started omr-verify-r12; first cells accepted on local8 within 2 min. Next tick: if it has exited with pending cells, relaunch the same way (reset lines, then --again). Laptop rows 17, none new. No stage1b run folder yet; smoke run is for 10-25, then the audit fixes (#31 fresh 40 pages, G2 budget guard).

- 2026-10-25 00:58Z after the 00:46Z pkill incident (manager subagent killed most ruggsea processes incl. the tmux server; session resumed ~02:05Z by the manager's clock). Checked what was lost: nothing of ours. omr-bsb-k20-1 is still running (8,040 requests, 32 s each, pages continue; it is a systemd unit, so survived). Verify grid finished before the incident or unaffected: 244/245 accepted, 1 failed (folkcloud.com-33c95177.v2), no STOP marker. Cron re-armed as job 0699f5d3 (every 4 h at :23, next 04:26, expires 7 days = 11-01). Next: verify apply, download the to_download rows (cutoff 10-31), stage 1b smoke run (GSC1 if MUSICA still down, no login by me), #31 fresh 40-page check, G2 budget guards.

- 2026-10-25 04:13Z: loop re-armed after manager restart (cron 3fe0dfd3). Verify applied: 12 to_download, 4 to_verify, 16 downloaded, 6 needs_access, 5 disputed (funnel_counts.py). BSB k20 fetch unit still running. Next: downloads (cutoff 10-31), G2 budget guard, stage 1b smoke, #31 fresh 40 pages.

- 2026-10-25 ~04:40Z (stamp approximate): download of the 12 to_download sources handed to a sonnet worker (adapters only, polite rates; reports id/files/bytes or park reason). Audit fix 2 half done: jobs/pagecls/fetch_pages.py now reserves budget before fetching and releases in finally (tests/test_pagecls_fetch_budget.py failed first, passes now); bsb_threads.py writes no data itself. NOT restarted into the running BSB unit (old code, ends ~10-28). OPEN: budget.reserve calls measured_usage, which does a full-tree du -sb when the cache (10-20) is stale; that clashes with the manager rule of no full-tree du on NFS, so usage.json refresh is not done. Asking manager for a ruling.
- 2026-10-25 ~04:45Z (stamp approximate): manager ruled (b): no tree du. ingest/budget.py now uses data/budget/baseline.json (315 GB upper bound, from 10-23 du 309.1 GB + margin) plus actual bytes of releases since; release(rid, actual=) added, fetch_pages passes bytes written (test first, 34 budget tests pass). Still to do: other adapters pass actual= to release; prove manifest vs one du of a single small source dir once the worker finishes a small source.
- 2026-10-25 ~04:50Z (stamp approximate): download worker done (my read of its report, plus du check): new in data/raw: SEILS 1425 files/169 MB, SymbTr 8818/350 MB, ArmTunes 511/41.7 MB, lute-manuscripts 1126/31 MB, ifdo.ca Nottingham 13/0.49 MB, izvormusic 39 PDFs/2.9 MB, E-LAUTE TEI 8/0.86 MB, mp-music-files 129/20 MB. Manifest check: .fetch.json bytes vs du -sb of the single dirs ifdo.ca 491369/491625, izvormusic 2937170/2937414, edition.onb.ac.at 856366/856620 (diff = the .fetch.json file itself). Parked: cantusindex (robots_no), singpraises (broken), midis101 (off target), repozitorij.uni-lj.si (duplicate of zenodo 10958961). The worker hand-reset data/polite/edition.onb.ac.at.json (tripped 10-18) after one 200 probe; backup tmp/dl/. 16 other to_download rows were already on disk with .fetch.json but never marked in the funnel; contents not checked yet. Next: funnel update for these, verify contents of the 16, stage 1b smoke.
- 2026-10-25T04:56:40Z Stage 1b submitted (issue #32, gpu_gate ok): Linz jobs 167979/167980/167981 = seeds 0/1/2, each queue = n8000, n16000, n32000 (jobs/musica/queue_stage1b.s*.txt), idle queue, pick-lane earliest start 10-25 14:26 local-Linz clock. Copied pdmx-piano-norm (103 MB) plus train/ingest/ir/eval to Linz (frozen files md5 match); my first rsync dumped ingest/ir/eval files into the Linz project root by a trailing-slash slip, removed again (37 files by name from ctime list, plus stray smt_shim dir after diff showed it identical to eval/smt_shim). No smoke run apart from the first run of each job; a job that fails exits non-zero. Check: ssh musica-lnz, train/runs/stage1b.*/train.log. Next: #31 fresh 40 pages, funnel update for downloaded sources, contents check of the 16 on-disk rows.
- 2026-10-25T04:57:03Z tick: stage 1b jobs 167979-81 RUNNING at Linz since 05:56 Linz clock (train logs still empty at first look; check next tick, a stalled log means kill by job id). Budget 31.6%, BSB k20 fetch active, laptop rows 17 (none new).
- 2026-10-25T08:14:24Z Stage 1b resubmitted after audit (train/prereg/stage1b_input_audit.md): the first jobs 167979-81 died on wandb missing and Linz had no PDMX images (train.jsonl pointed at artemis paths). Fixed: select() reads exclusions once (was 9 min), PDMX staves padded x1.4 to dev size (STAFF_PAD), --no-wandb, 32,001 PDMX images packed to Linz (pack md5 matched, frozen md5s match, train_smt.py md5 3952d8de equal on both). New jobs 168070/168071/168072 = seeds 0/1/2, Linz idle queue (pick-lane earliest 10-25 12:59 Linz clock). Failed run dirs kept as train/runs/failed-wandb.* at Linz. Outside-reader caveats (about 7% of dev edit distance is on items never trained; Ave Maria leak, small) go beside the 1b result. Next: check logs write after start; #31 fresh 40 pages; funnel update.
- 2026-10-25T08:29:11Z Tick: stage 1b jobs 168070-72 RUNNING, step 6000 of 40000 in n8000 (about 0.2 GPU-h each, loss 0.47-0.61). Mistake corrected: my commit with git add -A train had swept in train/runs (33,596 files) and the push hung; reset the two unpushed commits, recommitted only the 6 intended files, train/runs/ now in .gitignore, pushed (fedd6325). Funnel 297 candidates, 16 downloaded, 12 to_download; laptop rows 17 (no new); budget baseline 315 GB (31.5%). Next: collect n8000 decode results (~2 h), #31 fresh 40 pages, funnel update.
- 2026-10-25T08:53:03Z Tick: stage 1b n8000 at step 22000 of 40000 in all 3 seeds (loss 0.11-0.22), no failures; laptop rows 17 (no new). Next tick: n8000 decode results.
- 2026-10-25T10:42:50Z Cutoff rule, Ruggero via manager 10-25: "freeze finding new sources, not finishing scraping/getting the ones we are still deciding about". On 10-31 only NEW searches stop. Verifying and deciding the sources already found continues, and every source that passes keeps downloading until done (per-host limits unchanged). This replaces my reading that 10-31 23:59Z ends downloads and parks the rest. Report sent to manager 10:45Z: 297 decided, 16 downloaded, BSB 9,140 of 18,356 requests (about 112 pages/h, ETA about 10-29), 6 needs_access, 4 to_verify, 5 disputed, 1 to_download (hamienet MIDI).
- 2026-10-25T10:42:50Z Stage 1b: Linz n8000 (3 seeds) trained and decoded EXIT_CODE 0, n16000 trained; scoring on artemis next.
- 2026-10-25T10:57:35Z Stage 1b n8000 scored on olimpic-scanned tuning dev (1,396 lines, frozen harness), n=3 seeds: omr_ned 0.8130 [0.8036, 0.8222], 0.8160 [0.8061, 0.8264], 0.8411 [0.8322, 0.8500]; mean 0.823. Lines replaced by placeholder (conversion failed): 5, 7, 12 of 1,396 (max 0.9%, limit 5%). hit_max_len: 0 in all three decodes. Seed-0 kill criterion (all above 0.9) not met, so n16000 and n32000 continue. Caveats from the outside reader still apply (about 7% of dev distance on items never trained, Ave Maria leak small). n16000 trained, decode/score next; run dirs copied to train/runs/stage1b.pdmx.n8000.s* (no last.pt). Scored with .venv (needs music21), not .venv-gpu.
- 2026-10-25T10:57:35Z Funnel: 8 fetched sources added to data/sweep/funnel_stage.tsv (downloaded 24 now). Decisions: PARKED jaCappella (huggingface.co-5ec6145f; reason needs_access, mostly audio, non-commercial form, 50 songs), micronesian.school-ec1cb429 (needs_access: site login, unknown value), arabicmusiclibrary.com-aae252a6 and -eee6b326 (needs_payment: 9-139 per song), cantusindex (robots_no), singpraises (broken), midis101 (off target), repozitorij.uni-lj.si. WAITING: PRAIG/Solesmes_staffLevel access requested by manager as ruggsea ~11:05Z, check once a day and download when open; zenodo 6900390 needs Ruggero's Zenodo login (manager asking). hamienet.com-268a4847 (87,000 MIDI, no page images): decision NOT TAKEN as OMR training data; reason: MIDI has no scan to pair with and the plan trains on scan-paired or renderable symbolic scores; MIDI loses notation (spelling, voices, beams). Parked as too_slow/low value unless the plan asks for MIDI-rendered synthetic data.

## 2026-10-25T12:32Z tick: stage 1b n16000 scored
- n16000 (n=3) omr_ned on OLiMPiC scanned tuning (1,396 lines): 0.7682 / 0.7819 / 0.7925 (seeds 0/1/2), mean 0.781. n8000 mean was 0.823.
- Placeholder lines 2 / 4 / 9. hit_max_len 47 / 30 / 19 (n8000: 0), so decoding hits the length cap on some lines; read before reporting, limit of 5% conversion failure not exceeded.
- n32000 trained (EXIT_CODE 0, 3 seeds); decode at Linz was 288-816 of 1,396 lines at 12:30Z. An early scoring pass on partial decodes was deleted; rescore only after decode.log shows EXIT_CODE 0.
- Funnel unchanged (297; downloaded 24). Laptop rows 17, none new. NFS 83% is the whole share, project stays about 31.5% of 1 TB.

## 2026-10-25T12:53Z tick: n32000 decode resubmitted
- Jobs 168070-72 ended TIMEOUT at 4:00 (12:14Z) with n32000 trained (EXIT_CODE 0) but decode only 288-816 of 1,396 lines. Resubmitted at Linz as 168245/46/47 (seeds 0/1/2; queue.slurm skips finished train and n8000/n16000). Then copy dirs, score with .venv, fill table.
- n16000 hit_max_len 47/30/19 vs 0 at n8000: read pred before reporting.

- 2026-10-25T15:50:06Z tick: board counts made live (manager request). ops/board.py now counts BSB and Internet Archive page images straight from data/pagecls/img/<lib>/ (the old ledgers stopped changing 10-20), adds BSB requests done/total/pages per hour (10,116 of 18,356, 112 per hour), funnel counts, stage 1b means (n8000 0.8234, n16000 0.7809, 3 seeds each) and disk = baseline + releases + bytes the BSB fetcher wrote (316.5 GB). The trainboard spec historical-omr.yaml points at these (28 rows, board refreshes every 10 min). n32000 row to add after the decodes. Backup of the old spec in the session scratchpad.

## tick 2026-10-25T16:26:43Z: n32000 decode stall-check bug, decimals
- OMR-NED rows in trainboard spec now use decimals: 3 (x1000 removed); board render not yet seen by me.
- Jobs 168245/47 died at 2.5 min with "STALL": queue.slurm compared the stall clock to the mtime of an older decode.log. Fix: touch the log at step start (jobs/musica/queue.slurm). s1 decode finished (EXIT_CODE 0). s0 and s2 resubmitted as 168403 / 168404 (Linz).
- Next: when both end, rsync n32000 dirs (no last.pt), score under 12G cap, check hit_max_len and conversion failures, add stage1b 32000 board row, message manager with n16000 + n32000.

## tick 2026-10-25T17:10:08Z: stage 1b n32000 scored
- n32000 OMR-NED on olimpic-scanned tuning (1,396 lines): s0 0.7738, s1 0.7721, s2 0.7805, mean 0.7755 sd 0.0044 (n=3). Placeholders 5/4/4, hit_max_len 40/25/89. Table: 8k 0.8234 (sd .0154), 16k 0.7809 (sd .0122), 32k 0.7755. Seed-0 kill rule (>0.9) not met.
- Board row for 32000 added to the trainboard spec. Manager messaged with all three sizes.
- Funnel feed refreshed on manager request (acquire.py status data/sweep/acquire/acquire.json); grid idle (297 decided, verify 244/245).
- Next: look at why hit_max_len grows with data (inspect the capped lines), fill the paper table/figure via compute_table/decide (needs prereg check), confirm-dev once for best arm (32k) seed-0 after the table is filled, stage 1c prereg + input audit.

## tick 2026-10-25T17:12:20Z: length-cap check (manager request), stage 1b
- Cap = MAX_LEN 1512 (training limit), no re-decode (outside trained lengths). Capped lines are short true lines (median true length 269-470 tokens; 3 of 251 over 1400); strict loop test finds 0-22 loops per run, rest non-periodic.
- Mean NED all lines vs lines that stopped normally: 8k 0.8234/0.8228, 16k 0.7809/0.7771, 32k 0.7755/0.7694. Cap hits per run 8k 3/5/10, 16k 47/30/19, 32k 40/25/89. Capped lines ~0.98 NED each. 16k->32k stays small (-0.005 all, -0.008 excluding capped).
- Open: stop-token misses grow with data; revisit in stage 1c if it persists.
- Manager agreed (no re-decode). Result tables report both columns (all lines / lines that stopped normally) plus cap-hit counts per run. Missed stop token = OPEN ITEM for stage 1c, not chased in stage 1b.

## 2026-10-25 later: manager rule + compute table
- Manager (Ruggero 10-25): message the manager only for a result, a decision only Ruggero can make, or a problem I cannot fix. Job wakes, resubmits, progress go here. Chores to CARETAKER_CHORES.log; list work to pi-grid.
- `python train/compute_table.py 32` works (issue 32): 9 runs, 1.50e9 train tokens, 9.41 GPU-h, 1.33e18 FLOPs, H100. Ready for RESULTS.md.
- Next: stage 1b results table (both NED columns + cap hits) via decide.py after checking prereg commit order, then confirm-dev once (32k s0), then stage 1c prereg + input audit.

## 2026-10-25 20:30Z tick
- G10 order check for stage 1b: train/prereg/stage1b.json last commit c7b6d9dc 2026-10-22T08:54Z, before all 9 scored results. OK.
- decide.py does not apply to 1b: it compares >=2 arms by log-log fit, and 1b has one arm (pdmx) over 3 sizes x 3 seeds. The 1b table is the per-size mean/sd (8k .8234, 16k .7809, 32k .7755; n=3 seeds) plus cap hits 40/25/89 and the stopped-lines column; generate it from the per-seed result jsons into RESULTS.md next tick. Per-run FLOPs ~1.5e17 vs budget 3e17.
- Funnel unchanged (297 decided, 24 downloaded, 4 to_download parked, 6 needs_access, 4 to_verify, 5 disputed). Laptop rows 17, none new. No message to manager (no result/decision).
- Next: RESULTS.md stage 1b table script, confirm-dev once (32k s0, needs last.pt from Linz), stage 1c prereg + input audit.

## 2026-10-26 tick
- train/stage1b_table.py written; output saved to results/stage1b_table.md. Means match the earlier scores (8k .8234, 16k .7809, 32k .7755; n=3). Stopped-lines NED: .8228 / .7771 / .7694. Cap hits per seed: 3/5/10, 47/30/19, 40/25/89 of 1,396. Paper numbers still need opus-auditor.
- Next: opus-auditor on the table, confirm-dev once (32k s0, last.pt at Linz), stage 1c prereg + input audit.

## 2026-10-26 tick: confirm-dev decode submitted
- Linz job 169110 (jobs/musica/decode_confirm.slurm stage1b.pdmx.n32000.s0): decodes the 1,076 confirm lines with the 32k seed-0 checkpoint. Decoding is unlimited; only scoring is the single look. Copied 107 MB of confirm images and a path-rewritten manifest to Linz (those images are inputs only, not viewed). last.pt copied back to artemis, sha256 prefix 0993eca2498930e3 matches Linz.
- train/predict_smt.py score now takes an optional stage (argv[7]) and passes checkpoint=last.pt for confirm/test tiers (harness requires both). Not yet exercised on confirm.
- Next tick: check `squeue`/decode_confirm.log (EXIT_CODE 0), rsync pred/ to artemis, then ONCE: `python train/predict_smt.py score <dir> olimpic-scanned confirm stage1b.pdmx.n32000 0 stage1b` under systemd-run MemoryMax=12G. Then opus-auditor on results/stage1b_table.md + confirm number, then stage 1c prereg + input audit.
- Storage: not measured this tick (no full-tree du; last 316.6 GB of 1 TB). Laptop rows 17, none new.

## 2026-10-26 00:26Z tick
Job 169110 (confirm decode, 32k s0, Linz) still PENDING. Funnel unchanged (297 decided). No new laptop rows. Next: when EXIT_CODE 0, rsync pred/, score confirm ONCE.

## 2026-10-26 00:54Z tick
Job 169110 still PENDING. Funnel unchanged (297), laptop rows 17 (none new), storage 316.8 GB. Auditor fix 4 (polite.py): robots 4xx except 429 now proceeds (RFC 9309; 401/403 were refused). Test written first, failed on 401/403, now 78 pass. Running fetchers (BSB) use the old code until restarted at a safe point.

## 2026-10-26 00:55Z tick
Job 169110 still PENDING; laptop rows 17 (none new); storage 316.8 GB. No change.

- 2026-10-26 04:26Z tick: job 169110 still PENDING; laptop rows 17 (none new); storage 316.9 GB. No change.
- 2026-10-26 04:53Z tick: job 169110 still PENDING; laptop rows 17 (none new); storage 316.9 GB. No change.
- 2026-10-26 04:53Z tick: job 169110 still PENDING; laptop rows 17 (none new); storage 316.9 GB. No change.
- 2026-10-26T08:26:20Z tick: job 169110 still PENDING; laptop rows 17 (none new); storage 317.1 GB. No change.
- 2026-10-26T08:57:42Z tick: 169110 still PENDING at Linz (manager 10-26: move decode to GSC1, worker ac04f733 setting up, cancel 169110 by id after GSC1 job queued). Funnel 297: downloaded 23, converted 1 (conversion worker running), decisions worker running (4 to_download, 4 to_verify, 5 disputed). docs/CONSTANTS.md committed; ops/check_plan_constants.py is a pi draft, 10 false mismatches (regex misses), not yet reviewed/registered (due 10-28). needs_access: arabicmusiclibrary dropped (no-emails rule), rest go to Ruggero's form list. Laptop rows 17 (none new); storage 317.5 GB.
- 2026-10-26T09:01:09Z manager (Ruggero 10-26): plan check is done by agent readers (supervisor/plan-fidelity/reports/historical-omr-<date>.md), not scripts. No new scripts; ops/check_plan_constants.py stays as an unregistered extra (draft, parser misses unfixed). Plan files must state every commitment with reason and who decided each change: docs/CONSTANTS.md is the numbers; STATE.md carries dated decisions.
- 2026-10-26T09:05:33Z confirm decode moved to GSC1 per manager (decided by manager 10-26: bounded start, persona-sweep 5746569 ends by 10-27 08:45Z; Linz had no estimate). Parity job 5746711 (20 tuning pages vs existing preds) then real decode 5746713 (afterany; cancel 5746713 by id if parity differs). Linz 169110 cancelled by id. Log /cl_tmp/lazzaron/historical-omr/jobs/decode_confirm.<id>.log. Then rsync pred and score ONCE. Decisions worker: 9 of 13 rows decided; mustradlib + imf fetches being launched (worker a80c490c), singpraises fetching (caretaker stages).
- 2026-10-26T09:12:11Z mustradlib fetch running (11,197 files, ETA ~15:30Z, log tmp/clear1031/must_fetch.log, ASK historical-omr-mustradlib-stage-1026); imf running (list crawl ~11 h at 10 s crawl-delay, then 2 requests per file; ends ~10-29, drop scan images if it slips; ASK historical-omr-imf-stage-1026); singpraises running (8,558 pages, ~5 h). Caretaker stages each row on completion.

## Tick 2026-10-26 09:29Z
- Conversion worker done: converted 2 sources (Essen kern 8452/8473 round-trip, ChineseMusicScore 38/38). musetrainer 46/69 (66.7%) not converted: music21 drops slurs, hairpins, pedal on write; deciding whether to allow those losses is open. Pepi (2 ids share one dir) and 20 others not yet converted. Commit 6530a8cd.
- imf: list script stopped on a count check (3,963 ids found vs 3,965 on the site, after de-duplicating); check widened to 3,960..3,965, relaunched (pid 118907). Piece-page crawl at 10 s delay, ends about 10-26 21:00Z, then the file download.
- mustradlib: the file-size check stopped at file 189 with a connect timeout, and www.mustradlib.net and mustradlib.net both time out from artemis now (not a 429). No retry loop; the chore historical-omr-mustradlib-stage-1026 reruns it. Re-check next tick.
- singpraises: list stage still running (pid 3964148).
- GSC1: parity 5746711 and decode 5746713 still pending behind persona-sweep 5746569.
- Funnel: downloaded 24, converted 2, to_download 3, needs_access 6. Storage 317.5 GB. Laptop rows 17, none new.

## Tick 2026-10-26 12:26Z
- imf: file download running, 1,000 pieces done (762 with xml, 1,033 images), faster than the 10-29 estimate. Funnel unchanged (24 downloaded, 2 converted, 3 to_download, 6 needs_access). Storage 317.6 GB. Laptop rows 17, none new.
- mustradlib: host still times out from artemis (curl code 000 at 30 s). Chore historical-omr-mustradlib-stage-1026 reruns it. Not a 429.
- GSC1: parity 5746711 and decode 5746713 still pending behind persona-sweep 5746569.

## Tick 2026-10-26 12:53Z
- imf 1,200 pieces (853 xml, 1,220 img). mustradlib still down ~4 h (curl 000), reported to manager as stalled. GSC1 5746711/5746713 pending. Funnel unchanged, storage 317.6 GB, laptop rows 17 (none new). Manager told: results above.

## 2026-10-26 12:55Z mustradlib paused (manager)
- Manager tested: mustradlib.net answers 200 from callisto and medea, times out from artemis, so the site drops our IP (likely from earlier requests). Decision (manager): pause 24 h, do not route around it from another host, retry ONCE from artemis after 2026-10-27T13:00Z at 0.5 req/s (set data/polite/mustradlib.net.json rate to 0.5 first). If still dropped: funnel row mustradlib.net-3bd1ceba -> rejected:blocked_us with that day's curl evidence. Chore historical-omr-mustradlib-pause-1026 tells the caretaker not to run the old chore.

## 2026-10-26 13:22Z GSC1 confirm decode running, parity unresolved
- Confirm decode 5746713 RUNNING on GSC1 since 14:21Z (worker report). Parity check 1: 12 of 20 pages differ in ekern from the H100 tuning predictions (different batch size 20 vs 48, so not conclusive). Parity check 2 (job 5747057, same 48-page batches as the reference) pending. Linz 169110 NOT cancelled yet.
- Rule: if check 2 matches exactly, GSC1 is the same as H100 -> after 5746713 ends with EXIT_CODE 0, cancel 169110 by id and score confirm ONCE. If it does not match, the confirm number is from a different lane than the tuning numbers: write that beside the number (lane, GPU, batch) and tell the manager; do not hide it.

## 2026-10-26T13:47Z tick: GSC1 confirm decode parity settled
- Parity check 2 (sonnet worker): two of the original 48-page batches (96 tuning pages) decoded on the GSC1 H200 match the H100 tuning predictions on ekern, 96 of 96, 0 differences. The earlier 12-of-20 mismatch came from decoding 20 pages in a different batch (padding changes bf16 results). So the lane is the same as the reference when batches are the same.
- Linz job 169110 cancelled by id (worker did it; squeue says invalid job id).
- Confirm decode 5746713 running, 240 of 1076 pages at 25 min (~10 pages/min, ~110 min total; 1 h limit too short). Restart chain 5747074 -> 5747075 pending (decode skips pages already written). Done = decode_confirm.log ends EXIT_CODE 0 and confirm.jsonl has 1076 lines.
- Next: when done, rsync pred to artemis train/runs/stage1b.pdmx.n32000.s0/pred/ and score confirm ONCE.

## 2026-10-26T16:26:43Z tick: confirm decode timed out at 1008/1076, resubmitted
Jobs 5746713, 5747074, 5747075 all hit the 1 h limit (each ran 60 min); 1008 of 1076 confirm pages written. Resubmitted as 5747085 with -t 03:00:00 (skips written pages, 68 left, ~7 min). Next: when decode_confirm.log ends EXIT_CODE 0 with 1076 lines, rsync pred dir, score confirm once, opus-auditor on stage1b table. Funnel 297 candidates (24 downloaded, 2 converted), storage 317.7 GB, no new laptop rows. mustradlib retry still due after 2026-10-27T13:00Z.
- 2026-10-26 20:26Z tick: 5747085 still PENDING (1008/1076); funnel 297 (24 downloaded, 2 converted); storage 317.8 GB; 17 laptop rows, none new. mustradlib retry after 10-27T13:00Z.
- 2026-10-27T00:55:47Z manager asks: (1) fetchers imf and singpraises had crashed ~15 h unseen (imf list had 3 duplicate entries, singpraises a 502 in the size check); fixed list, restarted both. Added ops/keepalive_dl.sh (checks process alive + data/polite/<host>.json touched in 20 min; restarts a dead one; shown reporting DEAD for a non-running host) and caretaker chore historical-omr-keepalive-dl-1027 (every 2 h to 10-31). Open: fetcher should retry a 502 in list_plan instead of raising (ingest/list_fetch.py). (2) Conversion worker finished earlier (2 of 24 converted: Essen kern, ChineseMusicScore); none running. Plan: pi-grid, one cell per remaining downloaded source (22), per-family converter (MEI, gabc, ABC, zip unpack, MusicXML), check = >=95% of files parse and round-trip in ir/score_ir.py; musetrainer 46/69 held for a ruling on spanner losses. Start next tick.

2026-10-27 04:55Z tick: ingest/list_fetch.py list_plan now retries a 5xx 3 times (30 s, 60 s waits) before raising; the singpraises fetcher died on a 502 again at tune_8839 and was restarted by ops/keepalive_dl.sh (running process loaded the old code, new code applies on its next start). Confirm decode 5747085 RUNNING, 1056/1076 lines. Conversion grid still to start.

2026-10-27 ~05:10Z: stage 1b CONFIRM scored once (stage1b.pdmx.n32000 seed 0, OLiMPiC scanned confirm, 1,076 lines, GSC1 decode job 5747085 EXIT_CODE 0): omr_ned 0.7606 (ci95 0.7459-0.7752), n=1 seed, 42 lines hit MAX_LEN, 4 placeholders. Tuning 32k mean (n=3) was 0.7755. Not yet audited: opus-auditor running; report to manager after it returns. The confirm triple is now spent (no second score).

2026-10-27 ~05:30Z: opus-auditor on stage 1b confirm: QUALIFIED. Numbers reproduce exactly (confirm 0.7606, n=1 seed; tuning 8k 0.8234 / 16k 0.7809 / 32k 0.7755, n=3). Harness hash a54b911a7e2d358b matches; checkpoint sha 0993eca2 matches the confirm ledger. Wording to use: gain from 8k to 16k lines, flat from 16k to 32k at 40,000 steps (16k vs 32k gap -0.0054, seeds interleave; for seed 0, the checkpoint sent to confirm, 32k is worse than 16k by +0.0056). 8k vs 32k holds. Song-level ci95 on confirm is about 0.725-0.793 (harness page-level ci is ~2x too narrow).
Open record faults to fix: (a) all 9 manifests carry code_commit 4cbe24a5 (Linz clone HEAD), which lacks STAFF_PAD x1.4 (fedd6325, 10-25); the training code is identified by train_smt.py md5 3952d8dd; (b) prereg does not record the harness hash or the STAFF_PAD change; (c) stage1b_table.md lacks train tokens, GPU-h, FLOPs, figure, Ave Maria caveat, confirm row; (d) confirm decode batches differ from tuning (4 jobs); parity tested only on same-size batches; (e) leak check on melody intervals is unproven (missed the known Ave Maria case).

2026-10-27T08:16Z Plan-fidelity fixes (manager check 10-27). Done: prereg stage1b.md amended (STAFF_PAD 1.4, W&B off, harness hash, confirm choice, code md5), docs/CONSTANTS.md has STAFF_PAD with ops/check_plan_constants.py check (shown failing at 1.5, passing at 1.4), results/stage1b_table.md and stage1b_ned_vs_lines.png now generated by train/stage1b_table.py from manifests (tokens, GPU-h, FLOPs, confirm row, Ave Maria and stop-token caveats, code md5 3952d8dd).
Re-dated, with reasons (decided by this session): (a) stage 1c prereg was promised 10-25; late because the stage 1b audit and confirm took the 10-25 to 10-27 ticks and 1c needs the six-part input audit and the stop-token fix designed first. New date: prereg filed by 2026-10-29. (b) IMSLP Piano ingest was promised 10-22; late because the sources still being fetched (imf, singpraises, BSB) hold the polite-rate budget and the sizing step failed twice on 502s. New date: sizing list by 2026-10-30; decision whether it fits the cutoff then. (c) Converters first results were promised 10-24; late because download-finishing had priority. New date: conversion grid started next tick (2026-10-27 12:23Z), first per-source results by 2026-10-28.

2026-10-27T08:57Z tick: funnel 297 (24 downloaded, 2 converted); storage 318 GB of 1000; imf and singpraises alive; laptop rows no new. Acquire funnel counts file (data/sweep/acquire/grid/funnel.json, what keep-sweeps reads) refreshed by a real write: python3 ~/claude-code-config/bin/acquire.py status data/sweep/acquire/acquire.json (it is funnel.json, not funnel.tsv.acquire.tsv, that has the 30 h limit; run it every tick). Conversion grid started: data/sweep/convert/grid (23 cells, one per downloaded source not yet converted, musetrainer held; check.py accepts only if >=95% round-trip, recounts files and xml on disk; shown accepting and rejecting 3 ways on a staged dir). First attempt wasted: workers did not write the output file; brief and check fixed, restarted. Added to SWEEPS.json as "omr convert". Next: read first accepted cells, mustradlib retry after 13:00Z.

## 2026-10-27 12:55Z tick: conversion grid finished (22 of 23 cells accepted, 1 failed)
- github.com-ef467553 failed: 68 of 128 files round-tripped (< 95%), 3 attempts. Left unconverted.
- Accepted-cell read: zenodo.org-f5fd4fea (Turkish makam, 5 zips) was accepted although the worker wrote placeholder MusicXML for the zips. Moved to data/converted/_rejected/. Real content is xml_v3.zip (3,000 MusicXML files, extracted to tmp/conv/zen15470412); music21 rejects all 3,000 (0 parsed): microtonal accidentals ("incorrect accidental -0.0566 for pitch C5"). Not converted; needs a custom reader or a drop decision.
- Lesson for the grid check: it passed because the worker's own counts matched the disk. Next grid brief must say "never write placeholder files".
- Not marked converted in the funnel yet: G6 leak check comes first. Still 2 converted.
- mustradlib single retry from artemis still due after 13:00Z.
- 13:01Z mustradlib single retry started from artemis at 0.5 req/s (robots 404 answered in 0.4 s, so the IP block looks lifted). Pid 806942 (run_must.sh). Next tick: if files land, chore mustradlib-stage-1026 continues; if connection timeouts return, set funnel row mustradlib.net-3bd1ceba to rejected:blocked_us with curl evidence.

- 2026-10-27T16:54:25Z tick: mustradlib retry (pid 806942, 0.5 req/s) is alive and sizing its 11,197 files (about 6.2 h, ends ~19:15Z), 0 blocks, robots 404 = absent; no files yet by design. imf died 15:54Z (connection dropped) and singpraises died 10:59Z (HTTP 502 on tune_1904.html); keepalive restarted both 16:53Z, fetch is resumable. Funnel 297: 24 downloaded, 2 converted. Storage 318.8 GB of 1000. 17 laptop rows, none new. Next: if mustradlib is dropped again set mustradlib.net-3bd1ceba rejected:blocked_us; decide zenodo f5fd4fea and github ef467553; G6 leak check before marking converted.

- SIZE.json (manager request 2026-10-27): rewritten by `.venv/bin/python ops/size_json.py`; run it every tick.

- 2026-10-27 ~19:00Z: find-big (723 cells) and competitors (57 cells) grids running; discovery ends 10-31 (DECISIONS D-2026-10-27). TODO: 3 verifier cells per big source, docs/COMPETITORS.md, TARGET line from SIZE.json, run build_funnel.py as cells land.

## Tick 2026-10-27 20:55Z
- find-big: 48 accepted of 812 cells after about 2.2 h (about 22 per hour), 6 failed; at this rate all cells finish before 10-31. competitors: 10 of 57 accepted, 1 failed.
- mustradlib: retry from artemis after the 24 h pause still times out (curl robots.txt http 000, exit 28; example.org 200 same minute). Funnel row set to rejected:blocked_us, both chores closed. imf running, singpraises restarted by keepalive.
- SIZE.json unchanged: 41,385 converted pages, 11,456 potential.
- Next: build_funnel.py as cells land; docs/COMPETITORS.md when competitors is filled; verifier cells for big sources.

## Tick 2026-10-28 01:00Z
- find-big: 187 of 812 cells accepted, 31 failed, 594 pending. competitors: 20 of 57 accepted, 33 failed.
- Cause of most failures (find-big 125, competitors 80 attempts): the free nemotron model returns 404 ("unavailable for free"); 68 + 47 more were 2400 s timeouts. Fix: both grids now use four `liquid` attempts, no `free` rung; competitors timeout 3600 s. The running processes still hold the old ladder; when they end, run `pi-grid.py run <dir> --again` on both to retry the failed cells.
- find-big brief: spelled out the DEFER row column count (40 rejections were 8-column DEFER rows).
- Funnel rebuilt: 339 candidates (39 new from find-big). acquire build added 42 cells; acquire grid run started (pid in run.out).
- singpraises fetcher died again, keepalive restarted it; imf alive.
- SIZE.json: 41,385 converted pages, 53,481 files, 26 downloaded sources.
- Next: --again on both grids when runs end; COMPETITORS.md when the table fills; verifier cells for big sources; stage 1c prereg + input audit (due 10-29).

## Tick 2026-10-28 04:55Z
- find-big: 420 of 812 cells accepted, 35 failed, 357 pending (still the old process, ladder now mostly local engines). competitors: process had ended; 21 of 57 accepted, 36 failed; restarted with `pi-grid.py run data/sweep/competitors --again` (four liquid attempts, 3600 s), output data/sweep/competitors/run2.out.
- acquire grid: 322 of 339 accepted, 0 failed. Funnel rebuilt: 351 candidates (12 new). Verify grid: 246 cells, none added; azbyka.ru-40b60c7d not queued (sample text has no blocks).
- SIZE.json unchanged: 41,385 converted pages, 53,481 files, 26 downloaded sources.
- Storage: the NFS volume is 84% full (shared with others); project data/ du started in the background (du -sk, result in /tmp/claude-1004/du_data.txt), figure goes in next tick.
- Next: spot-check competitors rows when the retry ends, write docs/COMPETITORS.md and send the manager the table; stage 1c prereg + input audit by 10-29.

- 2026-10-30T00:35Z (caretaker worker `omr-competitors-writeup`, taking the session's next written step while it is on the usage limit): competitors grid finished (cells 57, accepted 44, failed 13, pending 0, last activity 2026-10-28T17:13Z, no runner). Spot-checked the accepted rows: 14 re-fetched through ops/probe.py, all 14 reproduced the quoted sentence and number verbatim; 48/48 rows have a 200 probe_log entry for their own count_url. Wrote docs/COMPETITORS.md (48 rows in 4 columns: omr_pairs max 255,385 DeepScores V2; symbolic max 254,077 PDMX; scans_only max 885,000 IMSLP; midi max ~2.1M GigaMIDI). Honest faults recorded there: all three LARGEST-* cells contradict their own column (LARGEST-omr_pairs says GrandStaff 53,882 not DeepScores 255,385; LARGEST-symbolic says Mutopia 2,124 not PDMX 254,077; LARGEST-midi says Aria-MIDI 1,186,253 not GigaMIDI ~2.1M) and LARGEST-scans_only failed; 13 failed cells = 4 engine-404 (local4-engine missing, retryable), 4 robots/proxy fetch failures (LoC, Danish Royal Library hard; LARGEST-scans_only cited unfetched URLs), 5 worker-quality (2 no output file, 2 bad quote, 1 empty table). Zenodo tripped and ufal.mff.cuni.cz timed out, so DeepScores V2, Camera-PrIMuS, MetaMIDI and MUSCIMA++ rows are flagged evidence-not-re-verified, not wrong. No data changed; only docs/COMPETITORS.md written and this line appended. Next: recompute the LARGEST cells from the accepted rows (do not trust the cell outputs), then send the manager the table.

## Tick 2026-10-30 12:07Z (resumed after the weekly-limit pause; ticks 10-28 08Z to 10-30 missed)
- Storage: data/ = 303,159,852 KB (303 GB) of 1 TB (30%), from du -sk.
- find-big finished: 773 of 812 accepted, 39 failed. competitors finished: 44 of 57 accepted, 13 failed. docs/COMPETITORS.md committed with a TARGET line; table sent to the manager. Zeus row (112k "rows (Text)") unverified as image pairs.
- verify grid (acquire): 244 of 246 accepted, 2 pending since 10-24; run restarted (data/sweep/acquire/grid/verify/run3.out).
- imf and singpraises fetchers were dead (connection errors); ops/keepalive_dl.sh restarted both. Chores bsb-fetch-watch-1021c, singpraises-stage-1026, imf-stage-1026 stay open until their CHECK passes; they are blocked on those downloads finishing.
- Discovery ends 10-31. Next: build_funnel.py on the 773 find-big rows, acquire build, then only verify/download decided candidates. Stage 1c prereg + input audit overdue (was due 10-29): next tick. Re-arm cron 3fe0dfd3 (expires ~11-01).
- 2026-10-30: Zeus checked from its dataset card: text/tool-use data, not music; removed from COMPETITORS.md (cell c10 was a false accept). imf (6041 files) and singpraises (8558 files) fetchers running again with resumable reservations; list_fetch retries 5xx only, connection errors rely on ops/keepalive_dl.sh restart (run it each tick).
- 2026-10-30 12:30Z: competitors top-10 re-verified (6 confirmed on the page; DeepScores V2, LA MIDI, MetaMIDI blocked by the tripped zenodo breaker; RISM PDF and BNE radio page unverified). probe.py logs music_terms; competitors check.py rejects a 0-music-term page, proved on Zeus (fails) and GigaMIDI (passes). Retry the zenodo three after the breaker is cleared by the polite-fetcher's own rules.

### Tick 2026-10-30T12:54:15Z
- Stage 1c prereg written: train/prereg/stage1c.md, issue #33 (2 new arms 1c-a/1c-b on the 8,000 PDMX lines, 3 seeds each, vs 1b-8k 0.8234 sd 0.0154). Status draft: no GPU until degradation code, tests (shown failing), docs/CONSTANTS.md ranges and the input audit with outside reader exist.
- Stop-token item diagnosed on stage1b.pdmx.n32000.s2 tuning preds: 89 of 1,396 lines hit the cap and they are repetition loops (distinct-token share 0.07 vs 0.39 for lines that stopped); training targets do end in <eos>. Decode rule unchanged for comparability; a repeat guard is a separate decode on saved checkpoints after the table.
- keepalive restarted imf (205514) and singpraises (205535); singpraises died again on HTTP 502 (tune_8839.html, list_fetch raises after 3 tries). Verify grid: 2 cells still rejecting (hamienet, folkcloud: check schema/empty output).
- Next: write the degradation code + tests, the input audit (20+ rendered examples per arm), the CONSTANTS entries; IMSLP sizing list (due today); acquire build for the 25 new funnel rows; chores close-out; reply to the manager sent.

### Tick 2026-10-30 evening (stage 2 table)
- Issue #34 filed: start points x target format x aged share x repertoire; train/prereg/stage2_table.md; PLAN_v2 phase 4 line added (Ruggero allowed it via the manager, concrete only). Cap 320 GPU-h (estimate; SMT 1.0 per run is the only measured figure).
- Copista: no detector training code or renderer exists anywhere public (docs/COPISTA_NOTES.md section 4); its row retrains the 2M evidence model only.
- Scan-aging code done: train/degrade.py, tests/test_degrade.py (10 shown failing then passing, plus 1 for train_smt; run with .venv-gpu: 20 passed with test_input_check), ranges in docs/CONSTANTS.md, ops/check_plan_constants.py checks them (shown failing on a one-number change). train_smt.py has --age none|page|page+text and --age-share; age none is bit-identical (tested).
- docs/DATA_WE_HAVE.md written for the manager.
- Order, each piece submitted as soon as its own checks pass (manager 10-30): (1) kern/LMX conversion floor on CPU, today; (2) stage 1c input audit, then stage 1c on pick-lane; (3) SMT scratch kern/LMX cells right after the floor; (4) 200-step timing runs for Qwen2.5-VL-7B and olmOCR-2-7B. Dates are written here as each piece goes: none submitted yet.
- Open: LMX paper (arXiv 2403.13763) and converter not yet read. IMSLP sizing list, chore close-out, acquire grid check still pending.
- 2026-10-30T14:57Z stage 1c READY and queued: outside reader (opus-auditor) found 4 problems, all fixed (train/prereg/stage1c_input_audit.md part 6). pick-lane: earliest was MUSICA Linz 11-01 23:11, GSC1 11-07, artemis/callisto cards busy with engines, so hel tonight: jobs/hel_start_1c.sh starts both card queues at 18:00Z (SUPERSEDED, see next line) (1c-a on card 0, 1c-b on card 1, seeds 0-2, 40,000 steps; about 6.5 GPU-h). DO NOT edit train/train_smt.py or train/degrade.py until the six runs have started (they read the working tree). Scoring of the six after they finish: artemis, harness unchanged.
- Format floor (kern/LMX round trip on every eval set): sonnet worker writing ops/format_floor.py + tests; LMX report in the session scratchpad (lmx_report.md): linearized-musicxml 1.0.0 on PyPI, use the Python API (CLI broken), about 4% of nodes dropped. Result due; SMT-scratch kern/LMX cells follow the floor.
- CHECK (next tick after 18:00Z, i.e. the cron at :23): `tail -3 train/runs/stage1c.pdmx.n8000.{page,pagetext}.s0/train.log` and `cat jobs/hel_queue.{0,1}.log`. If no train.log exists, the hel_start_1c.sh launcher died (ps on hel for pid 1082646): rerun `ssh hel 'cd /data/nfs/ruggsea/historical-omr && setsid nohup jobs/hel_start_1c.sh >/tmp/hel_start_1c.out 2>&1 </dev/null &'`. Runs stop at 05:50Z and resume the next night from last.pt.
- 2026-10-30 evening: format floor done (ops/format_floor.py, tests/test_format_floor.py 3 pass, data/reports/format_floor.md/.json; first 100 pages per set, 226 s; n=1 run, not re-run by me; kern 0.062 on OLiMPiC matches my earlier 0.066 on 300 lines). Result: only the piano-system set is measurable in both formats: OLiMPiC scanned kern 0.0620 (99 of 100 converted), LMX 0.0266 (100 of 100). Lieder LMX 0.0419 (64 of 64, piano part only vs full page, so a floor only for the piano part), kern 14 of 64 converted. Quartets: kern 0 of 100, LMX 0 of 100 (no piano part). CollabScore: kern 0 of 100; LMX 65 of 100, NED 0.84 (not a floor: one part scored against the whole page). MusiCorpus: kern 0 of 100; LMX 38 of 100, 0.126. So for multi-part pages neither tool round-trips; the mixed-repertoire arm of the table needs a multi-part path first. Next: LMX targets for the PDMX piano lines (SMT scratch cell b/c), needs a build step with the lmx package.
- 2026-10-30T15:10Z correction (manager): Vienna is on winter time (UTC+1) since 10-25, so Hussam has hel until 19:00Z, and we stop at 06:50Z. Old launcher (pid 1082646) killed after checking cwd and cmdline. jobs/hel_run.sh now decides the window by Europe/Vienna time (20:00-07:50), and stops the whole process group (SIGTERM, then SIGKILL after 30 s; pids listed in the log); tested: refuses at 10:00, 19:59, 07:50, accepts at 20:00, 06:00, 07:49; a bash that spawned two children was gone completely after the stop. New launcher jobs/hel_start_1c.sh (pid 1096519 on hel) starts card 1 at 20:00 Vienna (19:00Z), card 0 once nvidia-smi shows it under 300 MiB (persona-sweep has it from 19:04Z), and repeats each night until each queue has 3 runs done. CHECK above now means: after 19:00Z, `cat jobs/hel_queue.{0,1}.log` and the s0 train.log files; relaunch the same way if pid 1096519 is gone. A child that calls setsid itself would still escape the group kill; train_smt.py's DataLoader workers do not.
- 2026-10-30 evening: LMX targets for OLiMPiC synthetic built (train/lmx_target.py, tests/test_lmx_target.py 5 pass, train/vocab_lmx.json 184 tokens, data/datasets/olimpic-synthetic-lmx/train.jsonl 14,390 rows same ids as olimpic-synthetic-norm, 0 rows over 1,512 tokens, longest 962). Round trip of 200 own LMX files to MusicXML against the sample's own MusicXML: 200 of 200 converted, pooled NED 0.0345 (data/reports/lmx_target_roundtrip.json, n=1 sample of 200). lmx converter env at data/tools/lmxenv (durable). The Delinearizer skips unknown tokens, so use strict=True when scoring model output.
- Format cell plan (SMT scratch, kern vs LMX, OLiMPiC synthetic 8k lines, 40,000 steps, 3 seeds): needs `--target lmx` in train_smt.py (tokens, vocab_lmx), an LMX decode path in predict_smt.py and a scorer path through lmx_to_musicxml(strict). NOT edited yet: the six stage 1c runs re-read train_smt.py at every start until about 06:50Z tomorrow. Develop it in a git worktree, merge after the 1c queues report done. Kern baseline for that recipe exists: stage1n olimpic-syn n8000 runs.

### Tick 2026-10-30T16:53:39Z
- Hel launcher jobs/hel_start_1c.sh alive (pid 1096519, cwd checked); both hel cards 0 MiB, 1c starts at 19:00Z. No registry rows beyond known files. keepalive_dl restarted imf and singpraises again.
- Sonnet worker building `--target lmx` for train_smt.py / predict_smt.py in worktree tmp/wt-lmx (branch lmx-target); main-tree files untouched. Merge after the 1c queues finish.
- Next tick (after 19:00Z): CHECK the 1c train.log files and jobs/hel_queue.{0,1}.log.
- 2026-10-30T16:59:21Z acquire funnel refreshed (manager asked): `acquire.py apply` then `status` rewrote grid/funnel.json (was 10-28 00:55Z). 376 candidates, 376 decided, 0 open. Now: to_download 29, to_verify 72 (rounds 2/3 moved them), needs_access 7, retry-wait 1, rejected 138. Download ETA not yet known: sizes of the 29 are not in the ledger. Next: read the 29 rows' items/size fields, size them, write total GB and hours at the measured rate here by 10-31.
- 2026-10-30T17:01:26Z Correction (manager): rejected is 267, not 138 (off_topic 185, already_held 23, robots_no 21, too_small 18, no_author 7, terms 5, no_route 4, low_quality 2, blocked_us 1, synthetic 1), plus 1 retry-wait. My 138 was a wrong sum.
- Downloads of the to_download rows (checked against funnel_stage.tsv and data/raw, not from memory): 28 rows in the acquire overlay. 26 already downloaded or converted before today. The last two, musicatradicional.imf.csic.es (6,041 files, 2,374,400,168 bytes, ".fetch" line in tmp/clear1031/pieces_fetch.log) and singpraises.net (8,558 files, 323,584,864 bytes), are fully fetched; their lf2.py processes (pids 1366558, 1366575) were just restarted by keepalive and find the finished destination. So running downloads: 0 of 29 pending; GB so far for those two = 2.7. ETA: none, nothing left to fetch. Left: staging those two into funnel_stage.tsv (caretaker ASKs historical-omr-imf-stage-1026 and -singpraises-stage-1026 still open) and the G6 leak check before 'converted'.
- 29th row: funnel.tsv still says to_download for hamienet.com-6537f198, but the acquire overlay does not; to check next tick. mustradlib is blocked_us (host tripped 10-27), not a download.
- 72 to_verify run on after 10-31 until each is decided.

### Tick 2026-10-30T20:58:06Z
- Stage 1c did not start at 19:00Z: on hel the A07 gate failed (no `gh` there) and then train_smt failed (no W&B key; hel has no ~/.netrc). The launcher looped through its 5 nights in minutes. Fixed: ops/gpu_gate.py reads data/gate_stamps/issue<N>.json (written on artemis with `gpu_gate.py <n> <prereg> --stamp`, refused when older than 24 h; test added, 7 pass; shown refusing issue 34 with no stamp), and jobs/hel_start_1c.sh exports WANDB_API_KEY from /data/nfs/ruggsea/.netrc (checked: logs in as ruggsea on hel). Relaunched 20:55Z; stage1c.pdmx.n8000.pagetext.s0 running on card 1 (21 GB, 99%).
- Card 0 holds 89 GB at 100% (not ours, persona-sweep); our card-0 queue starts when it drops under 300 MiB.
- The gate stamp for #33 expires 24 h after 20:53Z: re-run `.venv/bin/python ops/gpu_gate.py 33 train/prereg/stage1c.json --stamp` on artemis before 10-31 20:00Z or tomorrow night's start is refused. (Open: a caretaker chore for this.)
- Storage: data/ 306,171,948 KB (306 GB, 31%). Registry sources: 17 files, none new today. Worker for --target lmx still running in tmp/wt-lmx.
- 2026-10-30T20:59:17Z persona-sweep holds hel card 0 until a hard stop at 06:40Z (its words; may end earlier). So tonight both stage 1c queues run on card 1: pagetext s0-s2 (hel_queue.sh 1, running), then the page queue via jobs/hel_page_on_card1.sh (pid 1642755, waits for 3 "stage1c done" lines in jobs/hel_queue.1.log). I killed the nightly launcher (pid 1633590, cwd checked) so it cannot start page.s0 on card 0 at 06:40Z beside the card-1 chain; its children kept running. Each run is about 1 GPU-h (2,000 steps in ~4 min), so 6 runs fit before 06:50Z if nothing breaks. Tomorrow 20:00 Vienna: relaunch what is not done (hel_page_on_card1.sh covers the page queue; card 0 stays persona-sweep's until 11-01 by their steer).
- 2026-10-30T21:03:14Z persona-sweep finished early (21:01Z), card 0 free. Page queue now on card 0 (hel_queue.sh 0, pid 1647104, 21 GB, 99%), pagetext queue on card 1 (pid 1633593). Waiter script hel_page_on_card1.sh killed (cwd checked) and removed. Both queues stop at 06:50Z via hel_run.sh. No nightly launcher is running: tomorrow 20:00 Vienna relaunch jobs/hel_start_1c.sh for whatever is not done (refresh the #33 gate stamp first).

### Tick 2026-10-31T01:44:47Z: stage 1c result (issue #33)
- All six runs trained and decoded on hel overnight (0.67 GPU-h each there; 1b ran 1.01 on other cards) and were scored on artemis (jobs/score_stage1c.sh, 6 of 6 exit 0). results/stage1c_table.md (train/stage1c_table.py), tuning-dev 1,396 lines, n=3 seeds: 1b-8k 0.8234 (sd 0.0154), 1c-a page 0.8242 (sd 0.0071), 1c-b page+text 0.8244 (sd 0.0120). Verdict by the prereg rule: 1c-a does not beat 1b-8k, so "no effect of page look at this step budget". Lines hitting the 1,512 cap: 18, 23, 49 across the three seeds of each arm (page+text loops more).
- Confirm tier, scored once for seed 0 of the better arm (1c-a page, by 0.0002): NED 0.8051, CI 0.7940 to 0.8162, 1,076 lines (n=1). For comparison 1b-32k seed 0 confirm was 0.7606.
- Consequence for the table (issue #34): the ageing code stays as a switch in train_smt.py but part B1 (aged share) is not crossed further at this scale; the lever is lines and start point, not page look.
- hel gate stamp chore is no longer needed for #33; stage 2 runs need a stamp for #34 and a prereg json.

### Tick 2026-10-31T04:59:06Z: format runs (kern vs LMX, SMT scratch) started on hel
- The sonnet worker for --target lmx stalled at 16:55Z yesterday (no process, no file change for 12 h). I stopped it, read its diff, ran its 3 tests (pass), broke two things on purpose (strict LMX scoring, row_tokens) and saw each test fail, restored, merged branch lmx-target (9b57ed68). ops/check_plan_constants.py: OK 84. A 30-step LMX smoke train on artemis ran (loss 3.96, manifest target lmx).
- Input audit for the format pair: train/prereg/stage2_format.md (20 pairs in tmp/audit_fmt/pairs.txt). Same 8,000 ids; 14 kern lines over the cap, 0 LMX; 0 unknown LMX tokens.
- Prereg train/prereg/stage2_format.json (issue 34), gate stamp written 04:5xZ (valid 24 h). 6 runs, F-kern vs F-lmx, seeds 0-2, 8,000 OLiMPiC synthetic lines, 40,000 x 16, tuning-dev scoring. Hypothesis: LMX below kern by more than the larger seed sd. Arm (c) kern-then-LMX not built yet.
- pick-lane: Linz 10-31 15:00Z, GSC1 11-01 03:19Z; hel was free now (card 1) and tonight, so hel. jobs/hel_start_format.sh running on hel (lmx.s0 started on card 1; card 0 is persona-sweep's until it drops under 300 MiB). Window stops at 06:50Z; train_smt resumes from last.pt tonight.
- CHECK next tick: cat jobs/hel_queue.{0,1}.log; tail -2 train/runs/format.olimpic8k.*/train.log. After decode, score on artemis (a score_format.sh like score_stage1c.sh, model name format.olimpic8k.<kern|lmx>).
- Storage: project data/ was 306 GB (31%) at the last du; the df 85% I saw today is the whole NFS, not our quota.

### Tick 2026-10-31T08:20Z: unfinished-items answers, format runs after the hel window
- Hel window closed 06:50Z. format.olimpic8k.lmx.s0 trained and decoded (decode EXIT_CODE 0, jobs/hel_queue.1.log 05:58Z). kern.s1 trained (EXIT_CODE 0); its decode was cut at 06:50Z (EXIT_CODE 143) and reruns tonight. lmx.s2 not started. Card-0 queue (kern.s0, lmx.s1, kern.s2) has not started: persona-sweep still held that card. 1 of 6 decoded.
- jobs/score_format.sh run under systemd-run (unit omr-score-fmt, MemoryMax 32G) for lmx.s0, the first real use of the script; still scoring at 08:21Z. CHECK: tail jobs/score_format.log; ls train/runs/format.olimpic8k.lmx.s0/score.olimpic-scanned.tuning.json. train/format_table.py is still untested until that file exists.
- Manager's six unfinished items (10-31):
  - chore bsb-fetch-watch-1021c: DONE. Journal 'done: 18351 new of 22582'.
  - chore singpraises-stage-1026: DONE. .fetch.json files 8558, failed 0 (the traceback in the log was the first run; the rerun was a no-op). Staged as downloaded.
  - chore imf-stage-1026: DONE. files 6041, failed 0, missing 0. Staged as downloaded. (A second imf fetch process I started by mistake was stopped by pid after checking cwd and cmdline; the older one, pid 154434, is still running and will be a no-op.)
  - chore gate-stamp-1031: CANCELLED. Stage 1c queues finished; the stop condition in the chore was met.
  - grid omr acquire, 1 pending (hamienet.com-268a4847): the funnel already has its decision, rejected:no_author (one MIDI file, no author). The grid cell is just stale. Dropped.
  - grid omr find, 1 pending since 10-18 (KH.machine_readable_scores, interrupted): dropped. The cutoff for discovery is today and this is one country by kind cell; five more find cells ended as rejected for a wrong column count in the DEFER row, with no sources found. Not rerun.
- Funnel now: 26 downloaded + 2 staged today. Downloads still running: see STATE funnel line from the last tick; to_verify 72 unchanged (not worked this tick).
- 08:25Z: lmx.s0 scored (score_format.sh EXIT_CODE 0): tuning-dev OMR-NED 0.3600 (n=1 seed), 12 of 1,396 lines failed conversion (counted as NED 1), 11 hit the 1,512 cap. Conversion floor for LMX is 0.0266. Not compared with kern yet: no kern run is decoded. train/format_table.py stops with FileNotFoundError while any of the six scores is missing (fails loudly, as intended); its success path is still untested.

### Tick 2026-10-31T09:00Z: to_verify backlog restarted as a swarm
- Cron re-armed: new id 1f0683d8 (same prompt, every 4 h at :23, next 12:38Z), old 3fe0dfd3 deleted. Expires about 11-07.
- handoff/registry/sources/: 17 files, newest 10-10, no new laptop rows. Hel idle (0 MiB both cards, outside the 19:00-06:50Z window). Storage data/ 306,232,424 KB (31%).
- All 29 to_download rows are fetched or decided (hamienet.com-6537f198 is already rejected:off_topic); no downloader is running and ops/keepalive_dl.sh has nothing left to keep alive.
- 72 to_verify: `acquire.py build` added 67 round-3 cells to data/sweep/acquire/grid/verify (313 cells, 245 accepted). Started `pi-grid.py run ... --parallel auto` as unit omr-verify-grid (MemoryMax 8G). Only local3 was up among the self-hosted engines. CHECK: pi-grid.py status data/sweep/acquire/grid/verify; then `acquire.py apply` and `status` on data/sweep/acquire/acquire.json until to_verify is 0 (disputed_hand rows are mine to decide).
- Build warnings: BadZipFile for raw.githubusercontent.com-6a6410f9 and zenodo.org-1b6b55ab; zenodo.org-6ea479da not queued (text command printed 1 character). To look at when the grid is done.
