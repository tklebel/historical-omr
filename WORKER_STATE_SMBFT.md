# SMBFT (T201) state
Goal: build data/datasets/smb-ft-lmx, smb-dev2-lmx from PRAIG SMB regions by docs/reviews/smb_split_1124.json (sha verified OK 11-24). Parquet = one row per PAGE (685), regions list with bbox in percent, kern, ekern.
Plan: ops/smb_lines.py: crop -> kern -> hum2xml (eval.convert_kern.convert; merge_parts for 2 spines) -> to_kern_mp (ekern) + LmxClient (lmx) -> filters as ops/render_lines.py label path; then chain leak checks (train/leak_check_lines.py, ops/leak_check_lines_v2/v1b/v1c --merge, firewall/leak_record.py). Report docs/reviews/smb_lines_1124.md.
Status: prototyping (step 1).
Status: both sets built (ft 950/1415, dev2 915/1271 regions kept; eyeball 10 crops OK). Next: leak chain per set (v1,v2,v1b,v1c,leak_record), work key check, report.
DONE 11-24: report written, committed, Manager messaged.
