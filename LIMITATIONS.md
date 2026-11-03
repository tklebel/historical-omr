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

## 2026-11-03: reported Stage 1b/1c and format-table runs saw 0.25-0.51% training lines that the rebuilt leak check flags
- Limit: the rebuilt line-level check (ops/leak_check_lines_v2.py, eval n-grams from every eval set incl. CollabScore) flags lines that the 11-02 runs selected: stage1b/1c PDMX n8000 38 of 8,000 (0.47%), n16000 61 (0.38%), n32000 130 (0.41%); olimpic-synthetic n8000 (kern, and the LMX and mix variants of the format table) 41 of 7,986-8,000 (0.51%); mix 20 (0.25%); grandstaff 21 (0.26%). Almost all are against the OLiMPiC calibration/confirm pages; CollabScore 1-3 lines; quartets 3, lieder 2 (n32000). 51 runs reproduced exactly (sha matches data_ids_sha). PDMX full-set check still running (resumable, ~2.5 h).
- Size: table in WORKER_STATE_G6B.md; per set data/datasets/<set>/leak_check_v2.json. From 2026-11-03 the new exclusions are merged into leak_check.json (v1 kept as leak_check.json.v1): olimpic +114 lines, pdmx-piano +253, grandstaff +90, so every run started after this reads the cleaned selection (the nine format2 runs tonight do).
- Why accepted: the old rows stay labelled "trained with 0.25-0.51% flagged lines" until retrained; the retraining is the format2 set (olimpic) and the Stage 2 rows; stage1b/1c are retrained only if a number from them enters the paper | Decided by: the session 2026-11-03 (manager request).
- Paper wording: "Stage 1 models saw at most 0.5% of training lines that overlap an evaluation page; later runs exclude them."
