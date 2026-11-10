## Controls: unchanged eval answers of all OLiMPiC-scanned eval pages

| tier | lines converted | excluded (match) or dropped (cannot judge) | kept in the training set |
|---|---|---|---|
| tuning | 1367 | 1339 | 28 |
| confirm | 1055 | 1039 | 16 |

kept in the training set: 44 of 2422 unchanged eval lines

| reason bucket | lines |
|---|---|
| A: v1 judged (>= 20 grams), containment < 0.25 ; parts line/gt differ | 7 |
| A: v1 judged (>= 20 grams), containment < 0.25 ; same parts | 7 |
| B: fewer than 20 grams (18) ; same parts | 5 |
| B: fewer than 20 grams (16) ; same parts | 3 |
| B: fewer than 20 grams (15) ; same parts | 3 |
| B: fewer than 20 grams (11) ; parts line/gt differ | 3 |
| B: fewer than 20 grams (19) ; same parts | 2 |
| B: fewer than 20 grams (4) ; same parts | 2 |
| B: fewer than 20 grams (11) ; same parts | 2 |
| B: fewer than 20 grams (19) ; parts line/gt differ | 2 |
| B: fewer than 20 grams (12) ; parts line/gt differ | 2 |
| B: fewer than 20 grams (2) ; same parts | 1 |
| B: fewer than 20 grams (18) ; parts line/gt differ | 1 |
| B: fewer than 20 grams (14) ; same parts | 1 |
| B: fewer than 20 grams (17) ; same parts | 1 |
| B: fewer than 20 grams (12) ; same parts | 1 |
| B: fewer than 20 grams (7) ; same parts | 1 |

first 12 kept lines: page, tier, grams in line, grams of own eval page, shared, parts in line parse, parts in answer parse, bucket
- o0119 | tuning | 16 | 11 | 3 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0121 | tuning | 19 | 16 | 3 | 2 | 2 | B: fewer than 20 grams (19); v1b result 0.0
- o0123 | tuning | 15 | 14 | 1 | 2 | 2 | B: fewer than 20 grams (15); v1b result 0.0
- o0132 | tuning | 16 | 15 | 4 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0136 | tuning | 16 | 16 | 4 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0226 | tuning | 25 | 27 | 0 | 1 | 2 | A: v1 judged (>= 20 grams), containment < 0.25; v1b skips it ; 0 grams shared with its own page
- o0300 | tuning | 2 | 2 | 2 | 2 | 2 | B: fewer than 20 grams (2); v1b result 0.0
- o0316 | tuning | 18 | 12 | 4 | 1 | 2 | B: fewer than 20 grams (18); v1b result 0.0
- o0442 | tuning | 4 | 4 | 4 | 2 | 2 | B: fewer than 20 grams (4); v1b result 0.0
- o0481 | tuning | 42 | 44 | 8 | 2 | 2 | A: v1 judged (>= 20 grams), containment < 0.25; v1b skips it ; 8 of 44 own-page grams shared
- o0494 | tuning | 4 | 4 | 4 | 2 | 2 | B: fewer than 20 grams (4); v1b result 0.0
- o0716 | tuning | 18 | 21 | 8 | 2 | 2 | B: fewer than 20 grams (18); v1b result 0.0
