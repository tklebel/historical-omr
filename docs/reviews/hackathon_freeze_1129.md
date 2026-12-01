# Hackathon demo freeze (row T80), 2026-12-01

Frozen on the pick: hero1.mix50 step 96,000, shown start 0, beam 8 + bar-sum rerank (DECISIONS.md, "08:00Z PICK"). The 11-29 interim demo (beat1.agepaper.s2) is superseded.

| piece | where | commit |
|---|---|---|
| Demo script, audited sentence and four notes verbatim | docs/DEMO.md | bd6e57b3 |
| Failure-class table, n beside each row (the two 50%-mix rows: 0.1525 greedy, 0.1316 rerank, n=3 each; homr 0.7.1 0.2016, n=1) | results/hackathon_failure_classes.md, generator ops/failure_classes.py | 9a70dd63 |
| Test beside the demo: `python ops/score_sample.py samples/olimpic_scanned_20_mix50` prints `OMR-NED 0.0997 on 20 lines` (950 edits over 9,531 symbols, the same as those 20 lines inside the full 0.1337 run) | samples/olimpic_scanned_20_mix50 | 9a70dd63 |
| The one trust check: a stranger runs `python ops/failure_classes.py`, which rebuilds the table from data/eval/results/<model>/olimpic-scanned.tuning.json; formula (sum of edit distances over sum of symbols) in docs/reviews/headline_from_pages.md | ops/failure_classes.py | 9a70dd63 |
| Demo page and offline copy, 15 cards, rebuilt by docs/demo_1201/REBUILD.sh | docs/demo_1201/ | 9a70dd63 |
| Rehearsed 3-minute run, outputs pasted, fresh decode byte-identical | docs/reviews/hackathon_demo_1126.md | 6708a115 |
| Fallback recording of steps 3 and 4 | docs/demo_1201/fallback_run.txt (copy data/demo/fallback_run.txt) | 9a70dd63 |
| Rerank code that produces the decode | ops/beam_nbest.py, ops/beam_rerank.py, train/beam_decode.py | 007da913 |

Not frozen, said on screen: six hand-picked cards; card o0625 not re-checked for this model; no screen recording; the 20-line sample is a development sample; the finder of the pool parse rate (docs/reviews/parse_rate.md, 136 of 200) is not the fp16 net of the page-level rows.

VERDICT: FROZEN
