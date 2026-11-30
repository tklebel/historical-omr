SMB dev2, system (line) level evaluation set. Built 2026-11-30 by ops/build_smb_dev2_eval.py.

What it is: the dev2 half of the PRAIG Sheet Music Benchmark (SMB, pianoform pages, https://huggingface.co/datasets/PRAIG/SMB, arXiv 2506.10488),
cut to one image per system (staff pair). Image = the existing crop under data/datasets/smb-dev2-lmx/images (referenced, not copied).
Truth = the region kern of that system -> hum2xml -> MusicXML, one part with two staves, by the same call as ops/smb_lines.py (no lenient fallback);
a row is kept only if the ekern rebuilt from that MusicXML equals the ekern stored in smb-dev2-lmx/train.jsonl (all 909 do).
Tier "tuning", archive "smb-dev2", song = SMB work group (original_score minus trailing _<digits>, as data/firewall/smb_split_1124.json defines it).
source_filename = the SMB page file name; page_id = the smb-dev2-lmx row id with "/" written "__" (ends in -s<system index on the page>).
SYSTEM LEVEL: this is not the page-level SMB benchmark table; numbers on it are not comparable with published page-level SMB results.
Never train on it (D-2026-11-24-ak, D-2026-11-24-al: dev2 is the evaluation half; ft pages are not in it).

Licence: CC-BY-NC-4.0 (SMB card). Research use only, no redistribution of the pages, crops or derived truth.
Split file: data/firewall/smb_split_1124.json, file sha256 53ae951d52c227e0e7df16d90bf6690ac195bb101db3d899679482b5491ac703
(internal list hash 5853cda64856eab6303630438763c0b1ff5d9c98d6ddd6abfb9b19948152e8e7, checked by the build). manifest.jsonl sha256 bf188be4bb4fceb60307cd1e6c7bf7f15a1798c641a8303f3235534d744f54f5.

Counts: smb-dev2-lmx kept 915 systems from 226 dev2 pages (1271 regions; the rest was dropped by smb_lines.py, see its build_report.json).
This set: 909 rows, 205 pages, 48 songs. Drops here: 6 systems whose truth MusicXML is byte-identical to an earlier row (a repeated passage; the
harness refuses a repeated truth file; first row in id order kept). 0 drops for hum2xml failure or ekern mismatch.
2 rows have the same notes as an earlier row under different kern text; they carry "same_music_as" so the harness accepts them (same tier).
Load check: harness.load_manifest("smb-dev2","tuning") -> loaded 909 rows (shared-page and cross-tier checks included).

Floor (true MusicXML -> LMX -> MusicXML via train/lmxplus_target.py roundtrip worker, scored by ops/score_manifest.py): OMR-NED 0.0074337516 on 909 lines
(909 of 909 converted, 0 delinearizer errors; manifest scorer, no ledger row, not a result). OLiMPiC's LMX floor is 0.0318. SMB is lower, plausible for
clean engraved kern with few ornaments; it is not wildly different, so the truth path looks sound. Floor files: data/eval/smb-dev2/floor_lmx/.
Not verified: the hum2xml truth was not compared against the original SMB MusicXML (SMB ships kern only); crop correctness is inherited from smb_lines.py.
