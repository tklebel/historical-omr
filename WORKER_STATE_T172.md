# T172 refresh scan pool
Goal: data/pools/scans.jsonl lists every unlabelled page in data/store; excluded eval books -> data/pools/scans_excluded.jsonl; report docs/reviews/scan_pool_refresh_1124.md.
Done: ops/refresh_scan_pool.py written (ledger + store sidecars; --dry prints stats). Dry run in progress (log in scratchpad dry.log).
Next: real run (backup scans.jsonl.before-1124 is made by the script), eval-id check, report, commit own files only, push.
Finding: 31 uuids in eval manifests == 31 in firewall/excluded_source_items.txt.
