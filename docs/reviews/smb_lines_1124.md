SMBFT: ft 739 lines from 205 pages/47 works; dev2 915 lines from 205 pages/59 works; dropped 821; leak hits ft 211 dev2 164

T201, 2026-11-24. CPU only (cores 332-347, 4 threads). Script: `ops/smb_lines.py`. Outputs: `data/datasets/smb-ft-lmx/`, `data/datasets/smb-dev2-lmx/` (each: images/, train.jsonl, build_report.json, LICENCE.txt, leak_check*.json, leak_excluded_ids.txt, journal.jsonl) and the two small leak-file dirs `data/datasets/smb-ft/`, `smb-dev2/` (see 4). Split file not changed; its sha256 field equals sha256 of json.dumps([ft_pages, dev2_pages]) (MEASURED at start, 5853cda6...).

## What the numbers mean
- ft: 243 pages / 57 works, 1,415 regions -> 950 built lines (47 works) -> 211 leak hits removed -> 739 lines from 205 pages, 47 works. (MEASURED)
- dev2: 226 pages / 64 works, 1,271 regions -> 915 built lines from 205 pages, 59 works. 164 of them hit the leak check; they stay in train.jsonl (dev2 is an evaluation side) and are listed in `leak_excluded_ids.txt`; 751 are clean. (MEASURED)
- "dropped 821" = regions lost before the leak check: ft 465 + dev2 356. Leak removal comes on top for ft (211).

## 1. Region to rows (READ + MEASURED)
- The parquet has ONE ROW PER PAGE (685 rows, same order as metadata.jsonl; checked: region raw text equal on all 685). `bytes` = the page PNG (size equals original_width x original_height). `regions` = list of systems with bbox in percent of the page, `raw`, `kern`, `ekern`. The split pages are all page_texture Pianoform (checked per page).
- Image of a line = page crop by the region bbox (RGB PNG). Eyeballed 10 random crops (5 ft, 5 dev2 mixed, montage seen): each shows exactly one system with both staves; crop 7 (beethoven sonata13_1 p2 s0) carries a few notes of the neighbouring systems at the top and bottom edge (bbox slightly tall). 10 of 10 usable.
- Label: region kern -> two spines get `*part1 *part1 / *staff2 *staff1` -> hum2xml (eval/convert_kern.py, only hum2xml accepted, no lenient converter21 fallback) -> `kern_target.merge_parts` (one part, two staves, as the OLiMPiC ground truth) -> ekern by `ops/convert_multipart.to_kern_mp` and LMX by `convert_multipart.LmxClient`. This is the path of render_lines.py / rendered-128k-lmx (MusicXML -> musicxml2hum -> ekern, Linearizer -> LMX), run on hum2xml output because SMB has no MusicXML. The SMB `ekern` column (different token format, `4@EE`) is not used.
- Row fields as olimpic-synthetic-lmx: id, score, image, ekern, lmx, lmx_tokens; extra: page, bbox. id `smb/<composer>/<work>/<page>-s<k>`; `score` = `<composer>_<work>` (the work, so grouped by work).

## 2. Drops (MEASURED, counts from build_report.json)
Same filters as the label path of render_lines.py (kern conversion, LMX failure or token outside vocab_lmx, ekern token outside vocab_bekern_v2, length), plus one round-trip check of mine: note-token count and bar count of the ekern read back from the MusicXML must equal those of the ekern read straight from the region kern (`=-` start bar ignored).

| reason | ft | dev2 |
|---|---|---|
| round trip: note/bar counts differ | 263 | 239 |
| LMX linearizer AssertionError | 116 | 70 |
| no kern in region | 44 | 30 |
| musicxml2hum crashed (signal, range_check) | 36 | 9 |
| not two spines (3 spines) | 1 | 6 |
| kern unreadable by our ekern reader | 3 | 1 |
| LMX token outside vocabulary | 1 | 1 |
| ekern token outside vocabulary | 1 | 0 |
| total dropped | 465 | 356 |
| kept | 950 | 915 |

Cause of the round-trip drops, one case traced (INFERRED for the rest): a region that opens with a voice split (`*^` -> 3 spines) gives hum2xml three parts, `merge_parts` keeps two, so 14 of 82 notes were lost; the check drops it correctly. Not traced: the cause of the 116 / 70 LMX AssertionErrors (probably voice/backup structure the Linearizer rejects; same error type exists in the PDMX builds). Consequence: the kept lines are biased to systems with at most one voice per staff, so dev2 is easier than the full SMB; say so wherever dev2 numbers are quoted. I did not try to repair the converter (kern_target.py is shared; not touched).
Not applied: the minimum-note threshold of render_lines (note_threshold.json); max aspect 16 and length caps applied, 0 hits except the ones above. Longest LMX line: ft 814 tokens, dev2 475 (cap 1,510).

Lines per work: in `build_report.json` -> `lines_per_work` (ft 47 works with lines of 57; dev2 59 of 64). The works with no line are works whose every region was dropped.

## 3. Leak check (MEASURED; project tools, chain of ops/chain_render_lines.sh minus the build)
Run per side: `train/leak_check_lines.py` (v1, interval 6-gram containment >= 0.25 against 3,472 eval answers), `ops/leak_check_lines_v2.py --merge`, `ops/leak_check_lines_v1b.py --merge`, `ops/leak_check_lines_v1c.py --merge`, `firewall/leak_record.py` (versions recorded). The answers cover olimpic-scanned (tuning and calib, 2,529), musicorpus (515), openscore-quartets (252), polish-scores (112), openscore-lieder (64). Confirm and sealed OLiMPiC pages were not opened by me; whether they are inside eval_grams.json is the firewall's business (the file has only the `olimpic-scanned-calib` prefix for OLiMPiC).

| | ft | dev2 |
|---|---|---|
| lines checked | 950 | 915 |
| hits in total (leak_check.json "excluded") | 211 | 164 |
| of which v1 | 173 | 118 |
| v2 added | 2 | 0 |
| matched eval set: openscore-quartets-camera | 78 | 63 |
| olimpic-scanned-calib | 48 | 28 |
| musicorpus-test / -calib | 24 / 11 | 15 / 1 |
| polish-scores | 12 | 11 |
| v1b/v1c matches or unjudgeable (too short to judge) | 38 | 46 |
| unparsable | 0 | 0 |

- ft: the 211 lines are removed when training (train_smt.select reads leak_check.json; verified: `select('smb-ft-lmx:1', 700)` returns 700 rows, no excluded id) and are listed in `smb-ft-lmx/leak_excluded_ids.txt`. 739 remain.
- dev2: kept, listed the same way. Whether 164 hits are real or the 0.25 containment threshold on short repetitive piano lines (Alberti bass, scales) is NOT checked: most hits point at openscore-quartets and OLiMPiC calibration pages, which have no work in common with a Beethoven sonata by title, so many are probably false matches (INFERRED). Nobody has looked at the hit pairs.
- Not run: work-key check by composer and title (the line rows carry no title; `work_exclusion.json` is OLiMPiC specific).
- The 8 highest-hit works of ft: beethoven sonata21_1 (37 lines), sonata02_1 (13), haydn sonata03_4 / sonata29_3 (12 each), mozart sonata15_1 (12).

## 4. How to use
- Recipe name: `smb-ft-lmx:<weight>`. `train_smt.select` strips `-lmx` and reads the leak file of `smb-ft`, so I added `data/datasets/smb-ft/leak_check.json` and `smb-dev2/leak_check.json` (copies of the leak files of the -lmx dirs, with a README line). Verified: `select('smb-ft-lmx:1', 700)` and `select('smb-dev2-lmx:1', 700)` both return rows.
- Lines are real scans, not rendered: images are page crops with their own noise; STAFF_PAD / degrade options do not apply (not tested in a training run; no training done).
- Licence: cc-by-nc-4.0 (README of PRAIG/SMB: `license: cc-by-nc-4.0`), research use only; LICENCE.txt in each dir. Keep both sets out of any released data. Gated dataset (extra_gated_fields: Affiliation).

## Not done
No training, no GPU, no job. No eval-set scoring. Hit pairs not inspected. dev2 not leak-filtered (kept whole by design). Roundtrip loss on voice-split regions not repaired.
