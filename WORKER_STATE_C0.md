# WORKER_STATE C0 (T187), 2026-11-24
Done: pick, cut, teacher, sample (script ops/c0_copista.py; steps pick|cut|teacher|sample). Not done: reading (others do it).
- pages.json sha256 3fcb79382b800990ae71c4a7789503609a5f025ebf846fdb1cdff2c4ce239b32 (600 pages in draw order, batches 100+50x4 per library; batch 0 = first 200; written before any page was opened)
- cut: 200 pages (3 failed detector/unreadable), 818 system crops, 101 kept after line filter (bsb_mdz 30, internet_archive 71); first 100 kept: bsb 30, ia 70. Batch 2+ not needed.
- teacher: copista-28m on first 100 kept only (the other kept crop not run), 100/100 rc 0, MusicXML for all; wall s per crop median 7.35 (min 5.6, max 14.0), 12 workers x 4 threads, machine load ~80.
- sample: data/c0-copista/sample/NNN.png (001-100), index.tsv, summary.txt, author20.txt (Random(2).sample(range(1,101),20)).
Notes: lxml not installed, summaries use xml.etree. Draw order = bsb first within a batch, so first-100 kept is 30 bsb / 70 ia as drawn (no interleaving, per prereg wording).
Paths: data/c0-copista/work/{pages.json,cut.jsonl,kept.json,crops/,copista/}
