# LIMITATIONS (dated; each becomes paper wording)

## 2026-11-02: six source/format pairs left out of the kern and LMX totals
- Limit: kern for github.com-5d86e302, -91a782ab (SymbTr), -ef467553, midis101.com-ae23754c, and LMX for midis101.com-ae23754c and github.com-6c86fc50 fail the round trip and are excluded.
- Size: source MusicXML pages 262, 4,434, 1,499, 1,569 (midis101, both formats) and 451 (SIZE.json 2026-11-02, measures / 24). Evidence: docs/CONVERSION_EXCLUSIONS.tsv, data/converted/*/roundtrip_mp.json.
- Why accepted: pitch or note match below 0.98 (SymbTr quarter tones 0.887; midis101 54% of sampled files fail; collabscore repo is OMR output) | Decided by: session rule D-2026-11-02-c.
- Paper wording: "Sources whose conversion did not survive a back-conversion check (match below 0.98) were left out of the symbolic training text."

## 2026-11-02: quarter tones, mensural meters and lyrics are not in the target
- Limit: kern and LMX cannot spell microtonal accidentals, 6/1 and 9/1 meters, or lyrics; musicdiff counts lyrics as deletions (NED about 0.6 on Fauvel).
- Size: SymbTr 4,434 pages, Fauvel 451 pages. Evidence: docs/MULTIPART.md.
- Why accepted: vocabulary is fixed by the OLiMPiC-style target; Ruggero decides on extending it (open) | Decided by: open.
- Paper wording: "Our target format covers western notation without microtones, lyrics or mensural meters."

## 2026-11-02: sources not fetched or not usable
- Limit: arabicmusiclibrary.com (paid, 1,000+ items, 9 to 139 per song), zenodo 6900390 (about 155 GB listed, authors only), PRAIG/Solesmes_staffLevel (854 items, 737 MB, request pending), micronesian.school (login), ricercar MEI (68 files, web.archive.org refuses), danbinaerin.com (host not on the allowlist).
- Why accepted: paid, author-email-only, pending, login with personal email, and an unreachable mirror | Decided by: Ruggero 2026-11-02 via manager (paid, author email), session (others). Evidence: data/sweep/funnel.tsv.acquire.tsv.
- Paper wording: "A few collections could not be used because they are paid, restricted to their authors or behind a login."

## 2026-11-02: two downloaded repositories hold no usable scores
- Limit: humdrum-tools/humdrum-data is a list of 26,490 kern files in other repositories (22 list files cloned); m-july/jianpu-omr-datasets holds images and JSON, no MusicXML. Neither converts.
- Size: funnel estimated 26,490 and 1,088 items; 0 converted. Evidence: data/converted/github.com-0f536695/summary.json, github.com-0dafadb2/summary.json.
- Why accepted: not yet cloned from the list; the jianpu set needs its own converter | Decided by: session.
- Paper wording: "Numeric jianpu notation is not part of the training text."

## 2026-11-03: the nine first format runs used the old OLiMPiC kern targets (updated from the 11-02 entry)
- Limit: the 11-02 Stage 2 format rows (kern 0.4606, both 0.3785, kern-lmx 0.3596; n=3 each) were trained on the kern targets before the converter fix: 482 of 14,390 olimpic-synthetic lines (3.3%) differ from the rebuilt file (D-2026-11-03-a, correction D-2026-11-03-g). train.jsonl is rebuilt; the LMX row (0.3440) is unaffected (LMX targets identical on all 14,390 lines). Of the 482, about 99 lines had a dotted eighth, dotted quarter or dotted 32nd read as the plain note (D-2026-11-03-i); 36 lines still carry a non-dyadic duration outside the vocabulary (read as <unk>). The nine reruns (format2.*) replace these rows when they finish.
- Size: 482 lines. Evidence: data/datasets/olimpic-synthetic/train.jsonl{,.before_fix}, commit c98bc887.
- Why accepted: the old rows stay in the table labelled "old targets" until the reruns exist | Decided by: the session 2026-11-03.
- Paper wording: "The reported kern-based rows use targets rebuilt with the corrected converter; an earlier run with 3.3% of lines carrying a converter artefact is kept as a reference."

## 2026-11-02: format comparison is one data size, one model, tuning-dev only
- Limit: Stage 2 numbers are SMT from scratch on 8,000 lines, 3 seeds, scored once on OLiMPiC scanned tuning-dev (1,396 lines); not opus-audited; the confirmation tier is not yet scored.
- Paper wording: "The target-format comparison is run at a single small data size."

## 2026-11-02: jaCappella has kern only, gangqinpu not converted
- Limit: jaCappella (huggingface.co-5ec6145f) is 6-voice a cappella; 87 of 150 MusicXML files convert (63 unreadable), all to multi-part kern (85 ok, 2 musicxml2hum crashes), 0 to LMX because LMX needs a piano part ("No piano part found", 87 files). Round trip kern (n=50 sampled): notes 1.00, measures 1.00, pitch 1.00, rests 0.96. gangqinpu (huggingface.co-5e3151a8, Wayne42/gangqinpu) is 11 parquet files, no MusicXML: not converted.
- Size: jaCappella 14,464 measures in the first-pass summary; gangqinpu 0 pages. Evidence: data/converted/huggingface.co-5ec6145f/{summary_mp,roundtrip_mp}.json, data/converted/huggingface.co-5e3151a8/summary.json
- Why accepted: LMX is defined for piano; the parquet layout has no converter yet and the format (guqin tablature) is outside the stage 2 targets | Decided by: the session 2026-11-02T21:05Z
- Paper wording: "A cappella choral scores enter the kern training pool only; the LMX pool contains piano parts only. Guqin tablature is not covered."

## 2026-11-02: vgmusic excluded in both formats, fuga zenodo not converted
- Limit: vgmusic (MIDI transcriptions, 811 files with MusicXML) fails the round trip in both formats on a sample of 50: kern notes 0.96, LMX pitch 0.972 (rule: 0.98). It is out of every kern and LMX total. The fuga zenodo set (zenodo.org-c9e653af, 15864673@r4) is one zip plus one json, not unpacked: 0 files converted.
- Size: vgmusic kern 545 and LMX 400 files converted, none counted. Evidence: data/converted/vgmusic.com-ff09f139/roundtrip_mp.json, docs/CONVERSION_EXCLUSIONS.tsv
- Why accepted: the 0.98 rule from 11-01 applies to every source | Decided by: the session 2026-11-02T21:15Z
- Paper wording: "Game-music MIDI transcriptions were dropped because converting them to kern and LMX and back did not reproduce the notes at 0.98."

## 2026-11-03: failed conversions are scored as NED 1 and differ a lot between formats
- Limit: model output that cannot be turned back into MusicXML scores NED 1 for that line and stays in the mean. Failed lines summed over 3 seeds (each seed scores 1,396 lines): kern 5, LMX 25, kern then LMX 129, kern+sep+LMX 45. Seed 0 of kern-then-LMX: 22 failed lines, mostly LMX grammar errors (a suffix token such as fermata after a half note, a dangling prefix token); only the last third of the steps writes LMX, so the model has less practice with its syntax.
- Size: 129 of 4,188 lines for kern then LMX. Evidence: train/runs/format.olimpic8k.*/score.olimpic-scanned.tuning.json (conversion, n_failed_lines).
- Why accepted: failed lines are part of what the model produces; hiding them would favour the format that fails most | Decided by: the session 2026-11-03 (manager audit item 9).
- Paper wording: "Lines whose output could not be converted back to MusicXML count as errors of 1; kern then LMX produced 129 such lines in 4,188, LMX 25 and kern 5."

## 2026-11-03: the first leak check of converted scores was not sound; no converted source is cleared (opus-auditor, same day)
- Limit: the 8.0% exclusion (4,674 of 58,388 files) came from a check with four faults found by the audit: (1) data/firewall/eval_grams.json (16 Oct) has no CollabScore test pages, so 22 kept files of github.com-ef467553 (the CollabScore repo itself) and 2 humdrum files are CollabScore leaks; the 46 files of that source that were excluded were caught by accident; (2) 1,179 of 3,472 eval answers have under 20 interval n-grams and can never match (410 of 1,076 OLiMPiC confirm pages); (3) two scale-run OLiMPiC answers cause 42% of the exclusions and 62% of the Ottoman source is flagged by chance; (4) work-key matches are recorded but do not exclude: 7 kept dfdab85d files are Debussy works of OLiMPiC pages. Also: PDMX never got the n-gram check; voice order changes the n-grams (4% overlap on one Lieder page).
- Size: audit /tmp/claude-1004/audit_g6/ (recompute_*.jsonl, variants.json); until a rebuilt check passes the audit, all converted sources are 'converted', none 'in_dataset', and no job reads them.
- Why accepted: not accepted; this is the reason the sources stay out of training | Decided by: the session 2026-11-03 (D-2026-11-03-k).
- Paper wording: none yet; written after the rebuilt check passes the audit.

## 2026-11-03: the leak check flags some training lines of reported runs; most flags are not leaks (audit 2 corrected the first wording)
- Limit: the rebuilt line-level check flagged 0.25-0.51% of the lines the 11-02 runs selected (stage1b/1c PDMX n8000 38 of 8,000; n16000 61; n32000 130; olimpic-synthetic n8000 41 of ~8,000; mix 20; grandstaff 21). The second audit (opus-auditor, 15 flagged lines read against their eval page) found these are not the same music (longest shared interval-and-rhythm run 1-8 notes; chord-stack patterns), so they are mostly false positives of the check; they are NOT evidence that the runs trained on eval pieces, and "at most 0.5%" is not established because recall of the check on short fragments is low (see the recall entry). The v2 exclusions were nevertheless merged into each set's leak_check.json on 2026-11-03 (v1 kept as .v1): runs started after that (the nine format2 runs) select without them, which costs about 0.4% of lines and is conservative.
- Size: ops/leak_runs_v2.py must be run against leak_check.json.v1 to reproduce the 11-02 selections (done by the auditor for 4 runs: 38, 21, 41, 13 flagged lines).
- Why accepted: conservative exclusion costs 0.4% of lines | Decided by: the session 2026-11-03.
- Paper wording: "Training lines were screened against all evaluation pages by interval n-gram overlap; screening flagged about 0.4% of lines, which we removed for later runs."

## 2026-11-03: measured recall of the automatic leak rules on planted near-copies (opus-auditor, 140 eval answers, header removed, Wilson 95%)
- Limit: exact, transposed, respelled or reordered copies are caught 0.98 (0.94-0.99); rebarred 0.96; 5% of pitches moved 0.98; 10% of pitches moved 0.76 (0.68-0.82); re-voiced 0.79 (0.72-0.85), only 0.32 (0.18-0.51) on short pages; simplified 0.86; a grace note before every 4th note 0.41 (0.33-0.49); first 10% of the measures 0.56 (0.48-0.64), 0.18 on short pages; first 25% 0.84; first 50% 0.96. 43 real converted files are the same work as an eval page: rules caught 39 (0.91, 0.78-0.96), rules plus work keys 41 (0.95); the two misses (england1 and tune_abc_files MBe.20, both God Save the King variants) are excluded by hand (docs/MANUAL_LEAK_EXCLUSIONS.tsv). 34 eval answer files (54 manifest pages, mostly OLiMPiC and musicorpus) cannot be caught by any n-gram rule even as exact copies. A file holding a different page of an eval work is caught only through work keys (2 of 31 sources triggered them).
- Precision: containment 1 of 25 sampled hits was the same work, run 15 of 25, file_in_page 9 of 10, file_run 6 of 18, work key 2 of 2; second null sets (3 sources, 3,358 files) had 0 flags.
- Why accepted: n-gram screening cannot be complete; the claim in the paper is stated with this recall, not as 'no leak' | Decided by: the session 2026-11-03.
- Paper wording: "Training scores were screened against all evaluation pages by interval n-gram rules with a measured recall of 0.76 to 0.98 on altered copies (lower for fragments and re-voiced copies), plus title matching and a manual list; residual overlap of some arrangements cannot be excluded."

## 2026-11-03: 34 eval answer files (54 pages) are too short for any n-gram rule; checked by hash, excerpt window and origin id instead
- Limit: 34 answer files (OLiMPiC 21 calibration + 20 eval pages, MusiCorpus 13 pages) cannot be caught by any n-gram rule even as exact copies. ops/leak_nonngram.py searched all 62,372 candidate files of the 31 converted sources: exact, normalised and transposed content hashes 0 hits; excerpt window of 8 or more events 0 hits; origin id (OLiMPiC score ids, MusiCorpus file stems) in file names or headers 0 hits; no source in the funnel is OLiMPiC or MusiCorpus or a mirror (names, URLs, file names, sha). Work key covers 0 of 34 (OLiMPiC answers have no header; MusiCorpus titles are placeholders). Not coverable: 10 of the 34 (19 pages) have 1-7 events, where a window match cannot be told from chance (o0848, o1053, o1792, o0342, o0763, o0775, o1040, o1786, o2858, p020).
- Size: docs/UNCATCHABLE_EVAL.tsv, data/firewall/nonngram_hits.json, tests/test_leak_nonngram.py (8 pass; 4 fail with the window search disabled). Evidence not read: the OLiMPiC and MusiCorpus documentation (the OpenScore origin of OLiMPiC is recalled, not verified). A source added later is not covered by the provenance check.
- Why accepted: nothing else can be checked for a 1-7 event page | Decided by: the session 2026-11-03 (manager request).
- Paper wording: "Of 3,644 evaluation answer files, 34 (54 pages) are too short for any n-gram rule to catch even an exact copy. We searched all 62,372 converted candidate scores for them by content hash, transposed hash and excerpt window and found no match; 10 of the 34 (19 pages) have fewer than 8 events, where a match cannot be told from chance."

## 2026-11-03: the OLiMPiC songs are also in PDMX (as the OpenScore scores themselves) and as other editions
- Limit: OLiMPiC is built from OpenScore Lieder (Mayer et al. 2024, arXiv 2403.13763, Sec. 3, p.8; only that section read). PDMX (254,077 rows) holds 79 of the 180 OLiMPiC eval/calibration songs by MuseScore id, 136 PDMX scores are the same song by id or by title and composer (124 of 244 works). 72 of the 79 id-matches are not in the pool data/pools/pdmx.jsonl, none is in pdmx-piano-norm/train.jsonl, 7 are in the pool (6 flagged by the n-gram rules). Reported runs: the stage1b/1c PDMX selections contain 0 lines with the same MuseScore id; 2 (n8000, n16000) and 3 (n32000) lines of one score, Schubert 'Ave Maria' (QmWkvjEfXH43QWggnHznD6w7mDmBCuj8FeVmrnujs4Li1m), are the same song as OLiMPiC 6389103 in another key and arrangement (0.161 shared 6-grams, invisible to the n-gram rules): 0.025%, 0.0125% and 0.009% of the selected lines. Those lines are now excluded for later runs. CollabScore (github.com-dfdab85d) holds the same Debussy songs in a different edition; the Webern T405 file is from the same set as held-out lieder-camera pages (set-independence): excluded by hand. MusiCorpus (Dolores pages from Catalan archives + OmniOMR Brno pages, arXiv 2605.18436, partly read): Valls 'O sacrum convivium' is in PDMX and flagged; Theresienmesse matches by title only (0.013).
- Size: docs/EVAL_ORIGINS.md (read depth per source), data/firewall/olimpic_work_meta.tsv (244 works), tests/test_leak_origin.py (5; 3 fail with the matcher off). Not checked: IMSLP references of the 180 OLiMPiC songs; scans.jsonl has no titles; the Lindat dataset card (robots).
- Why accepted: other arrangements of a held-out song can only be found by title and composer, which is brittle (short titles, missing composer: 307 of 8,000 selected lines have none) | Decided by: the session 2026-11-03.
- Paper wording: "OLiMPiC derives from OpenScore Lieder, whose scores also appear in PDMX; we removed PDMX scores matching an evaluation song by identifier, and by title and composer, and screened the rest by interval n-grams. Other arrangements of an evaluation song may remain; in the Stage 1 training selections we found one such score (three lines or fewer per run, under 0.03%)."

## 2026-11-03: recall of the final leak rules (v2b), third audit; replaces the paper wording of the two earlier recall entries
- Limit: rules v2b + manual list (docs/MANUAL_LEAK_EXCLUSIONS.tsv, 5 files: england1, MBe.20, TJD.01, JJo.115, Webern T405) + title/composer work keys + the non-n-gram checks. Recall on planted copies of 140 eval answers (20 per eval set, header removed, Wilson 95%): exact/transposed/octave/respelled/reordered 0.98 (0.94-0.99); rebarred 0.94; 5% of pitches moved 0.96, 10% 0.90 (0.84-0.94); re-voiced 0.79 (0.71-0.85); simplified 0.84; first 75% 0.97, first 50% 0.96, first 25% 0.80, first 10% 0.54 (0.46-0.62); grace note before every 4th note 0.38 (0.30-0.46). On short pages (90% of OLiMPiC pages) re-voiced 0.32, first 10% 0.14, first 25% 0.25. Weighted by real pages per eval set (rough: 20 OLiMPiC pages): re-voiced 0.42, first 10% 0.28, simplified 0.68, rebarred 0.82, exact copies 0.99. Precision: 107 of 121 automatic exclusions read by hand were the same work or another arrangement (0.88, 0.82-0.93). Final result on the 31 converted sources (60,601 files): 125 excluded by rule before the manual list; 5 duplicate pairs dropped (docs/DUPLICATE_SOURCES.tsv); 26 sources in_dataset. Not covered: arrangements with ornamented or inner-voice melodies, any variant without a shared title or 10-note melodic stretch, polish-scores pages (no titles), PDMX (separate check, running).
- Size: audits in /tmp/claude-1004/audit_g6{,b,c}/ (recall.jsonl, excl.tsv, fn_hits.jsonl); docs/LEAK_RULES_V2B.md.
- Why accepted: n-gram screening cannot be complete; the claim states the measured recall | Decided by: the session 2026-11-03 after audit 3.
- Paper wording: "Training scores were screened against all evaluation pages by interval n-gram rules, title and composer matching and a manual list found by melody and title search. On planted copies of 140 evaluation answers the rules recovered 0.98 of exact or transposed copies, 0.79 of re-voiced copies, 0.54 of fragments covering the first tenth of a page and 0.38 of copies with added grace notes; recall is lower on short pages, which are 90% of OLiMPiC pages. Of 121 automatic exclusions inspected, 0.88 concerned the same work. Residual overlap of arranged or ornamented variants cannot be excluded."

## 2026-11-03: PDMX leak check result (rules v2b, full set), not audited on PDMX
- Limit: all 254,035 PDMX scores were streamed from mxl.tar.gz and checked with rules v2b + work keys (ops/leak_check_pdmx_v2.py, 2026-11-03 17:59Z): 250,551 kept; 3,484 flagged: run 2,419, containment 313, file_run 157, file_in_page 25, unparsable 570; 396 scores have a work-key match with an eval work (counted separately from the rule outcomes). The pool build excludes flagged, unparsable and work-key-matched scores. Precision of the rules on PDMX was not audited (on the converted sources 0.88; the run rule alone 22 of 31 in the third audit), so part of the 1.4% are false positives; recall is as in the final recall entry. The checker was OOM-killed twice (16 GB cap) and resumed; the first partial run (v2a, 45,601 scores) is kept as pdmx_leak_check_v2.v2a_partial.jsonl.
- Size: data/pools/pdmx_leak_check_v2.jsonl (one line per score), data/pools/pdmx_leak_check_v2.json (summary). Evidence: data/logs/leak_check_pdmx_v2_1103b.log.
- Why accepted: dropping 1.4% of PDMX is cheap compared with a leak | Decided by: the session 2026-11-03.
- Paper wording: "The PDMX piano pool was screened with the same rules; 3,484 of 254,035 scores (1.4%) were excluded, plus all scores sharing title and composer with an evaluation work."

## 2026-11-06: 7B compute table uses estimated FLOPs
- Limit: train_vlm runs with --flop-steps 0 because FlopCounterMode runs out of memory on a 140 GB H200 at micro-batch 4; FLOPs are estimated (6·N·train tokens + 2·N·forward tokens), not counted.
- Size: all 7B rows. Evidence: GSC1 job 5761689 log (train/runs/vlm.a3.kern.s0 before rerun).
- Why accepted: GPU-hours and tokens are logged exactly; the count is only a cross-check. Decided by: the session 2026-11-06.
- Paper wording: "FLOPs for the 7B models are estimated from parameter and token counts."

## 2026-11-06: 7B LoRA first attempt diverged (NaN), stop-at-first-NaN guard added
- Limit: the first three 7B runs (a3.kern, a3.lmx, a3b.kern, seed 0) had finite loss at step 1 and 10 but NaN by step 10-40 and for the next 1,300 steps (lr 2e-4, grad norm 9 at step 10); a NaN gradient was applied, which poisoned all weights. Cancelled at step ~1,340 (about 3.8 h each, 11 GPU-h lost). Evidence: train/runs/vlm.*.s0.nan1106 on GSC1.
- Fix: train_vlm.py now prints the micro-batch details and exits non-zero at the first non-finite loss or grad norm (no skipping, Manager 11-06). Cause of the first NaN not found; if skips recur the lr (2e-4) is the first suspect.
- Paper wording: "The first attempt diverged and was discarded."

## 2026-11-07: numbered (jianpu) and tablature notations are outside the training data
- Limit: the Chinese jianpu corpus (58,208 items), gangqinpu (18,786 guqin tablature items), jianpu-omr images and lute abctab csv (1,053 files) are downloaded or listed but not converted; the model is trained on staff notation only.
- Size: about 77,000 listed items (estimate from the finding step, not pages). Evidence: docs/NO_CONVERTER.tsv.
- Why accepted: no target format for them in the pipeline (kern or LMX); building one costs more than the staff-notation sources still unconverted. Decided by: the session 2026-11-07 (D-2026-11-07-e).
- Paper wording: "We train on staff notation; numbered notation (jianpu) and tablature are not covered."

## 2026-11-07: the line-level leak checks have only been tested on planted copies
- Limit: neither leak check on line-level training sets (v1 containment >= 0.25 of a line's interval 6-grams in one eval page, train/leak_check_lines.py; v2 run rules, ops/leak_check_lines_v2.py) has been tested on a real tune that is present both in the training data and in an eval set; both were shown failing only on planted copies (CollabScore page, short page, re-voiced copy, 11-03).
- Size: abc.sourceforge lines, 5,815 built, v1 excludes 120 (2.1%, containment 0.25 to 0.55, generic stepwise grams in 2 to 633 eval pages each, read 11-07), v2 excludes 0; the runs use v1. Evidence: data/datasets/src-abc.sourceforge.net-b3af50ff/leak_check.json, leak_check_v2.json; work-key checks (eval_work_key 0, leak_work_key 0) in build_report.json.
- Why accepted: no near-copy exists in this source (max v1 containment 0.55; a copied excerpt sits near 1.0); a real shared tune cannot be built without opening eval pages. Decided by: the Manager relay 2026-11-07 ("Use v1, the stricter one, and drop the 120 lines ... The runs count.").
- Paper wording: "Leakage between training lines and evaluation pages was checked by interval n-gram containment and run rules; both rules were validated on planted copies, not on naturally shared tunes."

## 2026-11-07: leak check v1 cannot judge short lines (humdrum-data lines)
- Limit: train/leak_check_lines.py compares interval 6-grams; 11,620 of the 14,585 humdrum-data lines (80%) are too short to check (train/leak_check_lines.py output "n_too_short_to_check"), so they pass unchecked. It excluded 316 lines (2.2%); v2 excluded 0.
- Size: github.com-0f536695 (45 humdrum repos), 2,855 scores. Evidence: data/logs/leaklines_hd.log. The file-level check (96 of 9,195 files, 25 by work key) ran before the build and applies to all lines.
- Why accepted: not yet decided as acceptable; recorded so no humdrum run is read as leak-free for short lines. Before any humdrum line enters a reported run, the Manager decides (drop short lines, or lower the n-gram length for short lines).
- Paper wording: "Lines too short for the n-gram check were checked only at file level."

## 2026-11-07 (follow-up to the short-line entry): 8,431 of 14,585 humdrum lines are dropped because no leak check can judge them
- Limit: lines shorter than 17 notes (8,431 of 14,585, 58%) cannot be checked against the eval sets with certainty (v1b null test: shorter stretches flag inverted and reversed lines as often as originals), so they are dropped, not trained on. Kept: 5,835 humdrum lines (v1 316 + v1b 3 + 8,431 unjudgeable dropped). Evidence: D-2026-11-07-j, data/logs/leak_v1b_hd.log.
- Why accepted: the Manager's ruling 11-07 (keep and check; lines it cannot judge are dropped and counted). Paper wording: "Training lines shorter than 17 notes were discarded because no leakage check could separate a copy from common melodic figures."

## 2026-11-08: Stage 2 size table (audit 11-08, cold opus audit via the Manager)
- Limit 1: the 8,000-line column mixes hardware and vocabulary until the Linz reruns land. LMX 8k is all H100; kern+sep+LMX 8k is all hel Blackwell; kern-then-LMX 8k seeds 0-2 hel, seeds 3-4 H100; the two hel rows used the 400-token vocabulary, not 407 as at 2,000 and 4,000 (D-2026-11-07-m footnoted only kern). Reruns on Linz H100 with 407 tokens: jobs 185413-16 (D-2026-11-08-a). Until they land the 8,000-line order is provisional.
- Limit 2: the ranking by size holds firmly only at 2,000 lines (kern-then-LMX best, p=0.018) and ties at 4,000. Kern-then-LMX and LMX seeds 3-4 were added after seeds 0-2 had been seen, and seed 4 of kern-then-LMX was resumed from step 8,000.
- Limit 3: the converter floors differ (kern 0.0620, LMX 0.0266), so up to about 0.035 of the kern-versus-LMX gap may come from the converter that turns predictions into scoreable music, not from the model.
- Limit 4: the four 7B fine-tunes (Qwen2.5-VL-7B, olmOCR-2-7B) have no valid score yet: decode ran out of memory at batch 16 (624 of 1,396 lines predicted, the rest counted NED 1). Resumed from the same checkpoint: 624 lines at batch 16 plus 772 at batch 4 (jobs 185421-24). They also train 2,000 steps against 40,000 for the SMT rows, so they are not like for like. Withdrawn numbers are kept in data/runs/_invalid_7b_oom_1108.
- Why accepted: recorded so no table cell is read without these. Paper wording: "Format rows at 8,000 lines were trained on two kinds of hardware and two vocabulary sizes before being rerun on one; the kern-to-LMX gap includes up to about 0.035 from the converter, whose floor differs by format (0.0620 against 0.0266)."

## 2026-11-08 (update to limit 4 above): 7B scores now valid, still n=1 and not like for like
- Limit: the four 7B fine-tunes (Qwen2.5-VL-7B, olmOCR-2-7B; kern and LMX) now have complete decodes (1,396 of 1,396; resumed: 624 lines at batch 16 plus 772 at batch 4, same checkpoint) and scores 0.3093 / 0.2385 / 0.2913 / 0.2414, one seed each, 2,000 LoRA steps against 40,000 for the SMT rows. Limits 1 and 4 of the entry above stand for the hel rows; the 8,000-line column is now all H100 (D-2026-11-08-a), with Linz means about 0.02 higher than the hel means for the two mixed formats (inside the seed sd).
- Why accepted: reported as n=1 with the step difference beside every number. Paper wording: "The 7B rows are one seed and 2,000 fine-tuning steps; they are not compared to the from-scratch rows without that."

## 2026-11-08: pretraining exposure of the two 7B base models (model cards read 11-08)
- Limit: Qwen2.5-VL-7B-Instruct: the model card has no section on pretraining data and does not mention music scores, OMR, OLiMPiC, OpenScore or IMSLP; it names datasets only as evaluation benchmarks (MMMU, DocVQA, ChartQA and others) and points to a blog and GitHub for more. Exposure to OLiMPiC, OpenScore Lieder or IMSLP: unknown. olmOCR-2-7B-1025: the card says "fine tuned from Qwen2.5-VL-7B-Instruct", SFT on olmOCR-mix-1025, RL (GRPO) on olmOCR-synthmix-1025 ("math equations, tables, and other tricky OCR cases"); no mention of music scores or the three datasets; so its exposure is unknown too and includes the Qwen2.5-VL unknown. I read the cards only, not the Qwen blog or the olmOCR-mix dataset cards.
- Why accepted: nothing to do; recorded so the 7B rows are not read as free of pretraining overlap with the eval sources. Paper wording: "Whether the 7B base models saw OLiMPiC, OpenScore Lieder or IMSLP pages in pretraining is unknown; their model cards do not say."

## 2026-11-08: decode batch size changes the 7B text but barely the score (measured)
- Limit: for Qwen2.5-VL-7B LMX seed 0, the first 624 pages decoded at batch 16 and again at batch 4 (Linz 185589, same checkpoint): 400 of 624 predictions are identical text, 224 differ (187 of them in length). Scoring the whole set decoded at batch 4 gives OMR-NED 0.2400 (n=1, 1,396 pages, 16 placeholders) against 0.2385 for the mixed decode (624 at batch 16 + 772 at batch 4): a difference of 0.0015. One model, one seed; the other three 7B rows were decoded the same mixed way and are not rechecked.
- Why accepted: the effect on the number is far below the seed sd of the SMT rows (about 0.01). Paper wording: "7B predictions were decoded in two batch sizes (16 and 4); re-decoding at one size moved the score of one model by 0.0015."

## 2026-11-08: assumed treble clef for the Essen folk songs
- Limit: the Essen kern files (humdrum.org-afb95972, 8,468 scores) have no clef line; the builder inserts *clefG2 for all of them. Melodies written in another clef or octave would be drawn in treble with ledger lines but labelled consistently with the picture, so the image and the target still agree; what is assumed is the notation convention, not the pitches. Evidence: raw file europa/deutschl/altdeu2 has no clef; build_report.json counts assumed_clef.
- Why accepted: Manager ruling 2026-11-08 (D-2026-11-08-d); 20 rendered lines checked by eye before counting. Paper wording: "Essen folk songs carry no clef in their source files; a treble clef was assumed."

## 2026-11-08: the third seed of the Qwen2.5-VL-7B LMX row fails on 23% of lines
- Limit (corrected 2026-11-08 after the cold audit): Qwen2.5-VL-7B fine-tuned with LoRA (2,000 steps, 8,000 OLiMPiC synthetic lines in LMX, about 6.4 H100-hours per run, lr 2e-4) scores OMR-NED 0.2772 (n=3, sd 0.0733; seeds 0.2385, 0.2314, 0.3617) on OLiMPiC scanned tuning-dev (1,396 lines, lower is better) against 0.3376 (n=5, sd 0.0123) for from-scratch SMT in LMX (40,000 steps, about 1.0 H100-hour per run, lr 1e-4). The difference is not distinguishable from seed noise (Welch p=0.29, Mann-Whitney p=0.57), and seed 2 is worse than every SMT seed. Seed 2 writes duration tokens outside the vocabulary (mostly '11th' for '16th') on 307 of 1,396 lines; 325 lines fail conversion and score NED 1 (seeds 0, 1: 16 and 10). Length cap: 7B seed 2 and seed 0 no line, seed 1 one line (o0369 at 4,096 tokens, a slur:start loop); SMT LMX seeds 0-2 have 15, 4 and 2 lines at the 1,512-token cap, all repetition loops. The 7B base models' pretraining exposure to the eval sources is unknown, and the SMT cannot emit out-of-vocabulary tokens while the 7B can. This is a dev number: tuning-dev was used for selection. A post-hoc remap of '11th' to '16th' was a diagnostic only and is not reported.
- Why accepted: reported with n=3, the sd, the compute (6.4 against 1.0 H100-hours per run), the failure counts and the p-values; no claim that the 7B row beats or loses to the SMT row. Paper wording: the sentence in PAPER.md section 7B versus SMT.

## 2026-11-08: Ricercar MEI files (172 critical editions, CESR Tours) are not in the data
- Limit: 68 MEI files were fetched through Wayback on 11-08 but the origin site's reachable robots.txt disallows /files/ for all agents. They sit in quarantine (data/quarantine/ricercar-croatia-mei@manual1108), unconverted and uncounted, pending Ruggero's ruling. The source contributes 0 pages to SIZE.json and to every run.
- Size: 68 files, 33,895,058 bytes (68 of the 172 editions the homepage claims). Evidence: routes_final.tsv in the quarantine folder; funnel_stage row rejected:origin_robots_disallow.
- Why accepted: a reachable disallow is always respected (global rule); Manager ruling 2026-11-08. Paper wording: "Sources whose robots.txt disallowed the download path were excluded, including copies held by a web archive."

## L-2026-11-09: 5,571 of 14,390 OLiMPiC synthetic lines and 43,842 of 80,002 PDMX lines were never leak-checked
- Size: too short for the interval 6-gram rule (fewer than 20 distinct grams). The v1b run-16 rule judged them on 11-09: olimpic 23 matches among the 8,219 usable lines (0.3%), 3,180 more cannot be judged; pdmx-piano-norm 57 matches, 37,774 cannot be judged.
- Evidence: leak_check.v1b_candidate.json in each set, data/logs/leak_v1b_candidates_1109.log.
- Paper sentence: "Short training lines (under 20 distinct interval 6-grams) were checked with a 16-interval run rule after the main experiments; 23 of 8,219 synthetic OLiMPiC lines matched an evaluation answer (0.3%); the reported 8,000-line rows were trained on the unfiltered set."

## L-2026-11-10: hit_max_len and decode batch are not like-for-like across model families
- Limit: Part G compares hit_max_len (counts of lines that ran to the generation cap) and compares the decode batch only within a model family (recorded, not compared, across families). SMT decodes to a cap of 1,512 LMX tokens (train/train_smt.py MAX_LEN) and the 7B to its own max_new_tokens; their counts measure different caps, and the decode batch (SMT 48, the BATCH constant in train/predict_smt.py line 24; 7B 4) differs by family. Within one family both are like for like.
- Evidence: eval/partg_verdict.py compares the counts as written; SMT-256k 10 against 7B 1 over three seeds (docs/reviews/partG_verdict_1110.md).
- Why accepted: the clause is a guard against a model that wins by truncating or looping; across families it is read beside the symbol ratio, not alone. Paper sentence: "Generation-cap hits are compared within a model family only; across families the cap differs (1,512 LMX tokens for SMT)."

## L-2026-11-10-b: IMSLP scans are not fetched from imslp.org
- Limit: imslp.org robots.txt disallows /images/, /wiki/Special:, /wiki/File:; the OLiMPiC real-scan training lines (SOTA step 1) can only come from the holding libraries of the same editions, so the number of usable real lines depends on how many of the 419 files resolve there (count pending, T58).
- Evidence: robots.txt read 2026-11-10 (HTTP 200); D-2026-11-10-a.
- Paper sentence: "We did not download scans from IMSLP, whose robots.txt disallows it; real scans were taken from the holding libraries where they serve the same edition."

## L-2026-11-10-c: the Part G selection gain over-counts k, and the 7B decode batch of seeds 1 and 2 is not logged
- Limit 1: the tuning ledger lists the 7B under two names (vlm.a3.lmx.lenient: the three original decodes rescored; vlm.a3.lmx.bs4: batch-4 re-decodes), so k = 5 although there are 4 distinct configurations (Zeus, 7B, SMT-40k, SMT-256k). Selection gain (incumbent seed sd x sqrt(2 ln k)) is 0.0361 at k = 5 and 0.0335 with 4. Over-counting k is the conservative side. Manager ruling 2026-11-10: no second marker value, role lines stay "oracle" only.
- Limit 2: the decode batch of the original 7B seed 1 and seed 2 runs is not in their logs; their batch-4 re-decodes (Linz 187257/187258) give decode text identical on all 1,396 lines and identical per-line edit distance (0 of 1,396 differ). Seed 0 was spliced (first 624 lines re-decoded at batch 4, 772 from the original run); a whole batch-4 decode (job 188063) replaces it.
- Paper sentence: "The 7B rows are three training seeds of one configuration decoded at batch 4; the selection correction counts every scored configuration, one of them twice, which makes the correction slightly larger."

## L-2026-11-10-d: arrangements of eval works that no barrier catches (no-dedup series)
- Limit: even with the leak chain and the composer-plus-title barrier, re-textured or re-voiced versions with a foreign title or no composer can enter the no-dedup pool. Measured (worker, unaudited, 221 eval works searched by title and by melody over the 182,842-score one-part pool): title search finds 4 works with 13 versions, the chain excludes lines of 3 of those 4 works and of none of the 7 Wiegenlied versions; melody search (looser than the chain, top 100 hand-checked) finds 27 true versions of 4 works (23 are the God Save the King tune without composer) and the chain catches 4 of 4 works; the barrier drops 15 scores (13 true versions) and misses the 23 untitled copies. Recall of both searches is unmeasured (translated titles). Separate chain gap: of 2,422 unchanged OLiMPiC-scanned eval answers run through the chain, 44 (1.8%) stay in the training set (14 judged by v1 with too little shared with their own page, 30 with fewer than 20 grams judged clean by v1b).
- Paper sentence: "Training lines were checked against evaluation answers by interval n-gram rules; arrangements of evaluation works with different titles may remain (we found 4 of 221 works with a verified other version in the pool, 13 versions by title and 27 by melody)."

## L-2026-11-10-e: 13 fragment lines of eval answers are not matched at line level by the leak gate v1c
- Limit: with the leak gate v1c (ops/leak_check_lines_v1c.py, score-level mode) all 180 eval works of the 2,422 unchanged OLiMPiC-scanned answers are caught at score level, but 13 pages stay as lines if taken alone: o0226 o0316 o1327 o1431 o1838 o1962 o1968 o1999 o2049 o2054 o2269 o2335 o2410. Each is a fragment (fewer notes than its answer page, longest shared interval run 4-15) and each belongs to a work caught through another page. They could enter a training set only as lines detached from their score. Shorter-run rules catch them but flag 30-90% of unrelated lines.
- Evidence: docs/reviews/leak_v1c_scorelevel_1110.md; ops/arrangement_probe/out/controls_report.md. Histogram rule null: 8 of 46,390 unrelated lines above 0.85 (max 0.90).
- Paper sentence: "Leakage was checked per line by interval rules and per score by dropping any score with a matched line; 13 of 2,422 evaluation lines are fragments that match only through other lines of their work, so they could enter only as lines detached from their score."

## L-2026-11-10-f: 128k rendered set: 23.8% of its lines come from the 2,038 scores with more than 22 systems
- Limit: the cap was raised from 22 to 36 to reach 128,000 usable lines (128,582). Scores with more than 22 systems (2,038 of 42,409; 1,585 with usable lines) give 30,590 of the 128,582 usable lines (23.8%); scores with more than 36 systems give 12,756 (9.9%); the 308 scores with 65 or more systems give 4,733 (3.7%). The set is therefore less diverse in scores than in lines: 31,284 distinct scores, up to 36 lines each.
- Evidence: docs/reviews/render_builder_timing_1110.md (last section), data/datasets/rendered-128k-lmx.
- Paper sentence: "The 128k-line rendered set uses 31,284 scores; 23.8% of its lines come from the 2,038 longest scores (more than 22 systems each), with at most 36 lines per score."

## L-2026-11-10-g: MuSViT weights: no licence tag on the Hugging Face card, CC BY-NC-SA 4.0 on the project page
- Limit: `PRAIG/musvit` (85M encoder, gated auto, downloaded 2026-11-10 to data/external/musvit) carries no licence tag on its Hugging Face card (library_name transformers, tags empty). The project page https://grfia.dlsi.ua.es/musvit/ is cited as CC BY-NC-SA 4.0 in docs/sota_data_plan.md (read by the plan worker; I have not re-read the page myself). The two disagree; we take the stricter reading: the model is non-commercial and share-alike for anything we release, and any model initialised from it inherits that licence. Overlap of its 9.7M IMSLP pretraining pages with our tuning-dev and test sets is not known and is a separate limit once the encoder is used.
- Decided by: the Manager under Ruggero's delegation (D-2026-11-10-h).
- Evidence: data/external/musvit/README.md (no licence field), docs/sota_data_plan.md.
- Paper sentence: "MuSViT weights are released without a licence tag; its project page states CC BY-NC-SA 4.0, which we apply: every model initialised from it is non-commercial and share-alike."
