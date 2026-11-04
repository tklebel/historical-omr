# STATE — historical-omr

Owner: Claude session in tmux window `historical-omr` on artemis. Reports to `ruggsea-fd` (manager). Brief: `docs/PLAN_v2.md`.
Records: STATE.md (this file), DECISIONS.md, LIMITATIONS.md, PAPER.md (rules/project-records.md). Older log: STATE_ARCHIVE.md (full file as of 2026-11-02).

## GOAL (Ruggero via manager, 2026-11-02: "very goal driven and results driven"; numbers as of 2026-11-02T18:30Z)
Deliver an OMR model that reads historical score scans and beats every reproduced competitor on every usable evaluation set, scored with the frozen harness (eval/harness.py hash a54b911a7e2d358b), and the training data built without new human labelling.
- Data now: 54,004 pages of converted MusicXML (measures / 24), 60,601 files, 31 sources (SIZE.json 2026-11-03T14:41Z; vgmusic and midis101 excluded as failing both round trips); none cleared for training: the first leak check was withdrawn after the audit (D-2026-11-03-k), rebuild running. 240k unlabelled scans, not yet used.
- Model now: none beats a competitor. Best from-scratch SMT, 8,000 OLiMPiC lines, OMR-NED on tuning-dev (lower is better, n=3, not audited): LMX 0.3440, kern then LMX 0.3596, kern+sep+LMX 0.3785, kern 0.4606.
Ends when: M5 (a model beats every reproduced baseline on confirmation-dev) and M6 (sealed test opened once, claim table generated and checked by opus-auditor). Stage 2 cap 320 GPU-h.

## Current step (2026-11-04T05:05Z)
Leak check closed for the converted sources (three audits; D-2026-11-03-k, -l; LIMITATIONS 11-03): 26 sources in_dataset, 5 duplicates, 2 round-trip failures, manual list 5 files. SIZE.json 14:41Z: 54,004 pages, 60,601 files, 31 sources (before exclusions). Training sets cleaned for tonight's runs (v2a merged exclusions, conservative).
Running (restart by rerunning; all resumable): format2 table DONE (all 9 runs scored 02:59Z; kern 0.4425 sd 0.0152, both 0.3766 sd 0.0108, kern-then-LMX 0.3564 sd 0.0035, LMX 0.3440 sd 0.0139 from 11-02; n=3, not audited; reported to the manager 05:00Z). A3 timing on hel (jobs/hel_start_memtime3.sh, --flop-steps 0 because FlopCounterMode OOM-ed): LoRA mb4 peak 30.4 GB, 13.5 s per step of 16 lines, so 7B rows cannot use 40,000 steps; decide the 7B step count after the run ends (stop 05:50Z). OLD notes: then jobs/hel_start_memtime.sh (started 00:54Z on hel, waits for the 7B copy from GSC1 (unit omr-pull7b, tmp/pull_7b_1104.sh, 12 MB/s) and for 'queue end'; runs the A3 200-step timing variants lora mb4, lora mb8, full none mb4 on card 0 under HEL_STOP_UTC=05:50, log jobs/hel_memtime.log) because GSC1 and MUSICA queues are 7-30 h long (pick-lane 00:53Z: Linz 11-05 08:50Z, GSC1 cs2 11-06 03:51Z; verify job 5760997 estimated 11-04 09:41Z); ~55 min each, ends about 04:30Z; scored with jobs/score_format2.sh on artemis (rerun after each decode, log jobs/score_format2.log); seed 0 so far: kern 0.4567, both see jobs log, n=1 each, not audited; card 0; the first start at 19:01Z was refused by the A07 gate (stamp older than 24 h), stamp refreshed 19:02Z and relaunched 19:04Z, kern.s0 training at ~15 steps/s, about 45 min per run plus decode; HEL_STOP_UTC 05:50, check jobs/hel_queue.0.log); PDMX leak check DONE 17:59Z (254,035 checked, 3,484 flagged, 396 work-key matches; LIMITATIONS); source grid data/sweep/find-1103 DONE (7 of 11 accepted, 4 failed); acquire rounds 1-3 on the 8 new rows applied 20:55Z (3 rejected already_held/robots_no, 4 verified: Jazz Lead Sheets, GOAT, GNS, Gamelan Sequencer one went low_quality; see acquire status) ( 6 new rows so far: Jazz Lead Sheets OMR (Zenodo 293), Wikifonia (6000, licence to check), GOAT guitar tab, 2 gamelan repos); GSC1: venv built (BUILD_OK), both 7B weights downloaded (Qwen2.5-VL-7B cc594898, olmOCR-2-7B e52d6f09), verify job failed on overlay PYTHONPATH (scipy), PYTHONPATH removed from vlm_train/verify sbatch, verify resubmitted as 5760997 (pending, Resources); then 200-step timing runs of A3/A3b via pick-lane.sh.
Hel booking told to persona-sweep 11-03 21:30Z: my card 0 until about 04:30Z 11-04; 11-04 night I need card 0 about 2-3 h from 19:00Z (A4 seed 0 kern + LMX, needs the A4 --init merge and a fresh gate stamp first), free after about 22:00Z; I never use card 1; free from 11-05 until my next need 11-06.
Next: 11-04 05:00Z run_proofs.sh + merge --init (train/train_smt_init.py) into train_smt.py + tmp/ cleanup (6.3 GB); off_topic re-judge (add scans_later state); M1 competitor plan; Part F table shape in PLAN; single funnel file; ricercar fetch; Linz env (manager 11-03); dedup applied at pool build. Storage: du data in unit omr-du-1104 (result data/logs/du_1104.txt); 308 GB at 00:58Z.
Blocked on: nothing from Ruggero. Cron 6f092d74 every 4 h (:23 plus :53 tick), re-arm about 11-09.
Newest records: DECISIONS D-2026-11-03-a..l; LIMITATIONS 2026-11-03 (leak check final recall, origin, uncatchable answers, failed conversions, old targets).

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

## Log (newest first; entries before 2026-11-01 are in STATE_ARCHIVE.md)

## 2026-11-02T18:30Z jaCappella and gangqinpu fetched after ACCESS GRANTED rows 
jaCappella (1,828 files, 4.0 GB) and gangqinpu (61 files, 1.8 GB) fetched after ACCESS GRANTED rows (Ruggero quotes 10-18 and 11-02); omr-conv-1102c converts them, omr-conv-1102b still on vgmusic then fuga. SIZE.json refreshed 18:24Z: 55,226 pages, 59,343 files, 31 sources (script fix: all data/converted/*/xml). micronesian.school: no account made (needs Ruggero's email); default reject login_required. Reboot rule: no multi-hour job exists; cite CURRENT_PROGRAMS 'Reboot rule' (e1992a4) in any future unit file. Check at 20:23Z: conv_1102b.log / conv_1102c.log ALL_DONE, rerun ops/size_json.py.

## 2026-11-02T18:10Z : grids -> liquid . Re-fetched the 3 clones
(manager asks): grids -> liquid (10 grid.json). Re-fetched the 3 clones the 4x reservation had deleted on 11-01 (Guqin 488 files, SejongMusic 261, fds-scores 724) plus Bach_chorale_FB 758 and zenodo 15864673 (fuga, 1.1 GB); 13 downloaded stages added (41 downloaded sources). humdrum-data clone is a list repo (22 txt), jianpu-omr-datasets has no MusicXML: both unsupported by the converter. omr-conv-1102b converts 12 new sources (vgmusic, fuga left at 17:48Z). Hand decisions: arabicmusiclibrary x2 paid, zenodo 6900390 needs_author_email, Solesmes retry 2026-11-09. jaCappella/gangqinpu NOT fetched: repo_fetch needs ACCESS GRANTED in a registry/sources row with Ruggero's quoted words; asked the manager. micronesian.school: no account created.

## 2026-11-02T16:40Z tick: no change. Nothing running; no new registry rows
tick: no change. Nothing running; no new registry rows; ricercar ASK still open, 0 fetched. Open asks with the manager/Ruggero unchanged. Hel is Hussam's until 20:00 Vienna; no GPU work queued.

## 2026-11-02T12:40Z tick: nothing running; no new registry rows; ricercar retry
tick: nothing running; no new registry rows; ricercar retry still with the caretaker (0 fetched at 12:37Z). No reply yet from the manager/Ruggero on the open asks (train.jsonl rebuild, 1-spine kern, C clefs, quarter tones, lyrics, multi-part definition).

## 2026-11-02T08:40Z tick: ricercar MEI fetch failed again ; retry handed
tick: ricercar MEI fetch failed again (web.archive.org refuses connections; 68 listed, 0 fetched); retry handed to the caretaker (ASK historical-omr-ricercar-retry-1102). Nothing else running; no new registry rows. Same asks open with the manager/Ruggero.

## 2026-11-02T04:40Z tick: nothing running except omr-ricercar . No new registry
tick: nothing running except omr-ricercar (list_fetch retry, web.archive.org answers again, 302 at 04:37Z). No new registry rows. Waiting on the manager/Ruggero: keep or rebuild olimpic train.jsonl, 1-spine kern, C clefs, quarter tones, lyrics, multi-part definition.

## 2026-11-02T00:55Z tick: arm kern-then-LMX scored, n=3: NED 0.3596 vs LMX
tick: arm (c) kern-then-LMX scored, n=3: NED 0.3596 (sd 0.0097; seeds 0.3488, 0.3675, 0.3627) vs LMX 0.3440 (n=3), kern 0.4606, both 0.3785; 129 failed conversions over 3 seeds vs 25 for LMX. Not opus-audited. Round trips rerun: multi-part 46 pairs, same 6 fail, 40 pass, three note numbers now in the JSONs; single-spine kern rerun done for 5 sources (5d86e302 29 files notes 0.966). Hel card 0 idle, queue ended.

## 2026-11-01T21:5 xZ : kern_target fixed . 388 of 14,390 olimpic-synthetic
(manager asked): kern_target fixed (longa, transpose, tremolo; c98bc887). 388 of 14,390 olimpic-synthetic train lines would change target; train.jsonl NOT rebuilt, decision with manager/Ruggero. Running: omr-rerun-single (5 sources, single-spine kern + round trip), omr-rt-mp-all (23 sources, three note numbers). Weak-source diagnosis finished (bd25f58c): 40 of 46 pairs pass, 6 excluded, docs/CONVERSION_EXCLUSIONS.tsv.

## 2026-11-01T20:40Z tick: arm kernlmx s0 trained and decoded ; s2
tick: arm (c) kernlmx s0 trained and decoded (hel card 0, loss 0.097 at step 40000); s2 trained, decoding 576/1396; s1 next on card 0. Card 1 still held by user tims. Scoring after s1 decode (about 22:00Z) via jobs/score_c.sh. Weak-source diagnosis worker still running. Report counts to manager at 20:23Z tick: sent below.

## 2026-11-01 evening : downloads of the unstaged rows: 7 GitHub
evening (manager relays of Ruggero, parallel work): downloads of the unstaged rows: 7 GitHub repos + fds-scores + HF jianpu done or running (logs data/logs/dl/sweep_1101*.log); vgmusic NES is 4,204 MIDI (not 31,806; chunked list_fetch running), ricercar Wayback has 68 of 172 MEI and web.archive.org refuses connections (retry loop). Six open rows decided by hand; DeepScoresV2 (81.7 GB, images only) rejected:synthetic; zenodo breaker reset (trip was 5 x 403 on a robots-disallowed /api path). Converter: ops/convert_sources.py (piano path) 54 kern / 40,479 LMX of 55,917; ops/convert_multipart.py (working definition in docs/MULTIPART.md, to be confirmed by Ruggero) 55,577 kern / 53,603 LMX of 55,766 (79 fail both); musicxml2hum segfaults came from notes with no <voice> (repaired in a temp copy). Skip check: 0 of 300 gave 2 spines. Round trip (ops/roundtrip_check.py, 50 per source): LMX pitch 0.984-1.000; kern weak on pepi (0.595), midis101, 6c86fc50, ef467553, SymbTr; causes not looked at. Open: is 1-spine kern a wanted target (Ruggero); out-of-vocab clefs (*clefC4, clef:C4 etc.) 24.5k kern / 18.7k LMX tokens; LMX vocab lacks quarter-tones and beats > 16. Limits from Ruggero: artemis net <= 15 MB/s, <= 24 CPU workers, MemoryMax per job, pressure avg60 <= 5. Nothing audited, nothing for the paper.

## 2026-11-01 17:40Z : 45 to_download = 29 already staged + 16
17:40Z (manager relay of Ruggero: do everything in parallel): 45 to_download = 29 already staged + 16 unstaged. Reused ingest/archive_fetch.py and repo_fetch.py (not a new grid) via tmp/dl_1101.sh: HF jianpu corpus done (98 MB), 7 GitHub repos in sequence (one host), logs data/logs/dl/sweep_1101*.log. Not started: vgmusic NES (31,806 MIDI, needs list), ricercar wayback, one Apps Script endpoint, zenodo.org-41db4ce1 (zenodo breaker tripped 10-30, hand reset needed). 6 open rows decided by hand in funnel.tsv.acquire.tsv (hand column set; backup in scratchpad): 0 to_verify, 0 disputed. SIZE.json 41,385 pages is a measure count, no kern/LMX text exists for these sources: the multi-part converter is the next build (parallel CPU workers per source). Report counts to manager at the 20:23Z tick; arm (c) check also then.

## 2026-11-01 08:37Z tick: hel idle until the night window; jobs/hel_start_c.sh is
08:37Z tick: hel idle (0 MiB both cards) until the night window; jobs/hel_start_c.sh is waiting there (3 processes) and starts the 3 plan-arm-(c) runs at 19:00Z (card 0: s0,s2; card 1: s1). Gate stamp 0.4 h old, valid to 08:20Z 11-02. Registry 17 files, no new rows. Nothing else runnable before 19:00Z without a GPU lane.

## 2026-11-01 ~10:50Z acquire grid straggler finished: 376 of 376 cells accepted
~10:50Z: acquire grid straggler finished: 376 of 376 cells accepted (the last one ran on a self-hosted engine, 08:30Z). Funnel now: to_download 45, needs_access 7, to_verify 5, disputed 1, retry-wait 1. The manager's two straggler grids are closed (acquire done, find closed by hand).

## 2026-11-01: two dated rows added to supervisor/spec-audit/historical-omr.md at the manager's
two dated rows added to supervisor/spec-audit/historical-omr.md at the manager's request (X01: where the 20,824 key-signature edits come from; X02: the 52 pages with no key element after conversion), both 2026-11-08, before any paper sentence on kern vs LMX.

## 2026-11-01 ~10:30Z key-signature question : kern converter swaps 5- and 6-flat
~10:30Z: key-signature question (manager): kern converter swaps 5- and 6-flat keys (64 pages where the model text was right), but patching the key on the 116 affected pages moves kern seed 0 from 0.4836 to 0.4834 (control reproduces 0.4836). Not an explanation of the kern-vs-LMX gap. 52 of the 116 pages have no key element in the converted XML (not examined). Written in stage2_input_audit.md section 7. Hel (c) runs start 19:00Z via jobs/hel_start_c.sh (both cards ours tonight).

## 2026-11-01 09:00Z manager's plan-fidelity review accepted: my arm was not the
09:00Z: manager's plan-fidelity review accepted: my arm (c) was not the plan's (c). Built the plan's (c) (--target kern-lmx, kern for steps 0-26,666 then LMX, 3 seeds, prereg stage2_format_c.md), kept kern+sep+LMX as an extra row, wrote train/prereg/stage2_input_audit.md (late: 9 runs ran before it) with an opus-auditor outside read (QUALIFIED: kern target lacks slurs/accidentals/articulations, costs about 0.02 NED of the 0.117 gap; 14/0/14/37 lines dropped per row; 20,824 key-signature edits in kern output vs 369 LMX, cause not investigated). Format table now has dropped-lines column and the LMX floor on rows scored on LMX. The 3 (c) runs go to hel tonight from 19:00Z via jobs/hel_start_c.sh (card 0: s0,s2; card 1: s1); no Slurm ids. Closed find grid by hand (data/sweep/find/CLOSED.txt: KH.machine_readable_scores accepted in find-rerun 10-22; the 5 failed cells are in find-rerun). Acquire grid straggler: rerun on, result next tick. IMSLP piano sizing list: new date 2026-11-04 (was due 10-30; sizing needs the polite-rate budget the imf/singpraises fetches hold). Open: amend stage2_table.md:34/:37 and docs/CONSTANTS.md with the stage-2 numbers.

## 2026-11-01 04:55Z arm kern-then-LMX scored : 0.3785 against LMX 0.3440 and
04:55Z: arm (c) kern-then-LMX scored (tuning-dev, 1,396 lines, n=3 seeds, NED lower is better): 0.3785 (sd 0.0079; 0.3745, 0.3734, 0.3875) against LMX 0.3440 (sd 0.0139) and kern 0.4606. Hypothesis rejected: both is 0.0345 worse than LMX, more than the larger sd. Failed conversions 45 (kern 5, LMX 25), 37 lines at the cap, 0.90 GPU-h per run, 2.2x target tokens. LMX stays the target. Not opus-audited. Table: results/stage2_format_table.md. hel card 1 idle. Verify grid finished 324 of 324 (local3/local15 up), apply moved 4 rows: to_verify 5, disputed 1, needs_access 7, retry-wait 1. Next: format rows at other start points (LMX), copista A2 retrain, timing runs.

## 2026-11-01 01:50Z manager's question answered: failed conversions are scored NED 1
01:50Z: manager's question answered: failed conversions are scored NED 1 (placeholder in eval/harness.py), all six scores cover 1,396 lines; sentence added to results/stage2_format_table.md. Arm (c) built: target 'both' = kern tokens, <sep>, LMX tokens (my reading of 'kern then LMX'), vocab_both.json (400 tokens), tests/test_target_both.py (3 tests, shown failing once), prereg train/prereg/stage2_format_both.{json,md}. 37 of 8,000 lines over the cap. 3 runs (seeds 0-2) queued on hel card 1 only (card 0 is the manager's gpt-oss swarm engine until 06:50Z); both.s0 training since 01:47Z. After decode: score with jobs/score_format.sh adapted for 'both', add the F-both row to the format table.

## 2026-11-01 02:00Z format comparison done, all 6 hel runs trained, decoded
02:00Z: format comparison done, all 6 hel runs trained, decoded and scored on tuning-dev (1,396 lines). Mean OMR-NED (n=3 seeds, lower is better): kern 0.4606 (sd 0.0202; 0.4836, 0.4458, 0.4523), LMX 0.3440 (sd 0.0139; 0.3600, 0.3374, 0.3347). Failed conversions 5 vs 25, lines at the length cap 33 vs 14. Not yet opus-audited, so no paper use. Confirm tier untouched. Next: arm (c) kern-then-LMX, format rows at other start points. hel idle at 00:40Z. data/ 293 GB (29%).
