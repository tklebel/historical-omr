# WORKER_STATE_SRCLINES
Goal: train/build_source_lines.py (D-2026-11-07-e) + tests/test_build_source_lines.py.
Done: script written; 4 tests (unfixed copy fails 3, fixed passes 4). Uses kern_mp/*.ekern (plain musicxml2hum segfaults on abc files); 1- and 2-spine scores (flag --spines).
Next: smoke run abc.sourceforge.net-b3af50ff --max-scores 20 --workers 4 -> data/datasets/src-abc.sourceforge.net-b3af50ff; read 5 PNGs; commit own files by path.
