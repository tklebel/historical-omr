# Stage 2 sizes, amendment: 4,000 lines instead of 14,390

Written 2026-11-07T22:47:21Z, before any 4,000-line run exists. Issue #34. Amends train/prereg/stage2_sizes.md.

## What happened
The 14,390 in the first prereg is the raw size of olimpic-synthetic-norm. train_smt.py drops the lines the leak check excludes, so only 8,219 lines are available for training (olimpic-synthetic-norm and -lmx). The 8 submitted 14,390-line jobs (4 formats x 2 queue files, in 185075-90) each stopped within seconds with "14390 lines asked, 8219 available" (first run of each file; the queue exits on the first failure); no GPU time was spent on them. The 8,000-line row is already at the pool ceiling, so a larger OLiMPiC size does not exist.
## Change
Sizes are 2,000 (unchanged, 12 runs submitted), 4,000 (new, 12 runs) and 8,000 (existing). Nested lines (selection seed 0). 4 formats x seeds 0,1,2, 40,000 steps x 16, Linz H100, same recipe and decode. Larger scale comes from the humdrum and abc source lines (16,021 usable) in later arms, not from this table.
## Reading
Unchanged from stage2_sizes.md. Budget about 1.3 H100-h x 12 = 16 H100-h (2,000-line runs measure about 0.7-0.8 H100-h, so less).

## Cells and nesting (added 2026-11-07, Manager question)
Cells: 8,000-line rows exist for all four formats (kern 3 old-vocab + 3 new-vocab seeds, kern-then-LMX n=5, LMX n=5, kern+sep+LMX n=3); 2,000 and 4,000 are queued for all four x seeds 0,1,2. No cell is missing. The 8,000-line kern reference is the 226-token rerun (0.4464, n=3). Hardware: 8,000-line rows mix hel Blackwell and Linz H100 (hwcheck pending, D-2026-11-07-b); the 2,000 and 4,000 rows are all Linz H100.
Nesting: train_smt.select() sorts the usable pool by id, shuffles it with random.Random(0) (selection seed fixed, independent of the training seed) and takes the first k lines, so 2,000 is the first 2,000 of 4,000 which is the first 4,000 of 8,000. olimpic-synthetic-norm and -lmx hold the same 14,390 ids (checked 2026-11-07, set equality) and use the same exclusion set, so the four formats see the same lines at each size. Checked on the data 2026-11-07 (Manager ask): the real excluded() and select() source of train/train_smt.py run without the torch imports, three selected id lists per recipe. Result: for olimpic-synthetic-norm and olimpic-synthetic-lmx, the 2,000 list equals the first 2,000 of the 4,000 list and the 4,000 list equals the first 4,000 of the 8,000 list; each list has no duplicate ids (2,000 / 4,000 / 8,000 distinct); the kern lists equal the LMX lists at every size. Control, shown failing: a re-shuffle with seed 1 does not contain the 2,000 list in its first 4,000 (False).
