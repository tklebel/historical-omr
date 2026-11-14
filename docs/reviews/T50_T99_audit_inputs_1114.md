# Audit inputs for T50 and T99 (2026-11-14T18:09:34Z, session-written, unaudited)

## T50 render builder (rendered-128k-lmx)
- Dataset: data/datasets/rendered-128k-lmx/ (train.jsonl 156,290 lines; musescore 77,284, verovio 79,006; 427 ekern-only rows), data/datasets/rendered-32k-lmx/ (32,000 lines).
- Report: data/datasets/rendered-128k-lmx/build_report.json (254,077 PDMX rows, 188,113 tracks ok, 140,434 duplicate arrangements dropped, 5,268 license/invalid, 2 eval works excluded, 42,409 scores processed, cap 36).
- Leak files in the same folder: leak_check*.json (several versions, including leak_check.before_scorecopy.json and leak_check.cap22.json): the reader should confirm which one train_smt.excluded() reads (leak_check.json).
- Builder: train/build_pdmx_lines.py, timing note docs/reviews/render_builder_timing_1110.md. Check on the row: 128,000 lines at least (passes). The 512k set named in the row is not built; the reader decides if the row is met without it.
## T99 catalogue listing
- Grid: data/sweep/catalogue-list-1112 (134 accepted+failed, pending 0) and data/sweep/catalogue-complete-1113 (304 cells, 293 accepted, 11 reran).
- Listing: ops/list_catalogue.py, ops/list_all.py; data/enumerations/summary.jsonl (297 lines, 203 catalogues, 0 errors; stops: cannot_step_url 98, no_new_ids 57, cap 22, http errors 25); unit omr-list-all ended exit 0.
- Denominator: FUNNEL_COMPLETENESS.json (379 catalogues, 22 enumerated, gaps_open 46, non_terminal 0), ops/catalogues.tsv. The row's check needs catalogs_enumerated_n above 3: 22.
- Known weak spot: 98 listings stopped on cannot_step_url (cursor/token paging) so their share is unknown.
