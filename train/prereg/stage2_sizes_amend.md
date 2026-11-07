# Stage 2 sizes, amendment: 4,000 lines instead of 14,390

Written 2026-11-07T22:47:21Z, before any 4,000-line run exists. Issue #34. Amends train/prereg/stage2_sizes.md.

## What happened
The 14,390 in the first prereg is the raw size of olimpic-synthetic-norm. train_smt.py drops the lines the leak check excludes, so only 8,219 lines are available for training (olimpic-synthetic-norm and -lmx). The 8 submitted 14,390-line jobs (4 formats x 2 queue files, in 185075-90) each stopped within seconds with "14390 lines asked, 8219 available" (first run of each file; the queue exits on the first failure); no GPU time was spent on them. The 8,000-line row is already at the pool ceiling, so a larger OLiMPiC size does not exist.
## Change
Sizes are 2,000 (unchanged, 12 runs submitted), 4,000 (new, 12 runs) and 8,000 (existing). Nested lines (selection seed 0). 4 formats x seeds 0,1,2, 40,000 steps x 16, Linz H100, same recipe and decode. Larger scale comes from the humdrum and abc source lines (16,021 usable) in later arms, not from this table.
## Reading
Unchanged from stage2_sizes.md. Budget about 1.3 H100-h x 12 = 16 H100-h (2,000-line runs measure about 0.7-0.8 H100-h, so less).
