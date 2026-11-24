# benory 1520s-project-scores: score-by-score check for the hackathon release (2026-11-24)
Repository: data/raw/github.com/benory__1520s-project-scores@7f1dec9bddd0 (checked out copy; no network). Its LICENSE.txt gives CC BY-NC 4.0 and ends: "Review individual digital scores (YEC/YEM reference records) for work-specific copyright notices and licenses." So each score used in the 32,000-line mix (data/datasets/src-mix-32k/train.jsonl) was opened and its !!! reference records read (YEC = electronic copyright, YEM = electronic copyright terms).

| Score (file in humdrum/Ric/) | Lines in mix | YEC record (exact) | YEM record | Result |
|---|---|---|---|---|
| Ric2031-Fecit_potentiam.krn (Richafort, Fecit potentiam) | 2 | !!!YEC: Copyright 2026 Benjamin Ory, All Rights Reserved | none | link-only |
| Ric2032-Sicut_locutus_est.krn (Richafort, Sicut locutus est) | 2 | !!!YEC: Copyright 2026 Benjamin Ory, All Rights Reserved | none | link-only |
| Ric2034-Salve_regina.krn (Richafort, Salve regina) | 5 | !!!YEC: Copyright 2026 Benjamin Ory, All Rights Reserved | none | link-only |
| Ric2036-Hoc_signum_crucis--Regensburg_2_3.krn (Richafort, Hoc signum crucis) | 3 | !!!YEC: Copyright 2026 Benjamin Ory, All Rights Reserved | none | link-only |

Reading: every one of the 4 scores carries its own "All Rights Reserved" notice. It conflicts with, or at least narrows, the repository-level CC BY-NC 4.0, and none has a YEM line granting a licence. By the rule of this check (a score with its own restriction or unclear terms goes link-only) no score is cleared. The 12 lines (2 + 2 + 5 + 3, counted from the mix rows) stay link-only; the tier stays C. In release_build the benory folder holds the repository LICENSE.txt, CREDITS.md, CHANGES.md and an empty lines.jsonl.

Not checked: the other 64 scores of humdrum/Ric and the other composers are not in the 32,000-line mix, so they are outside this check. This is a reading of the files by one reader, not a legal opinion.

SCORES: 4 checked of 4; 0 cleared, 4 link-only
VERDICT: no benory score may be copied; all 4 scores (12 mix lines) are link-only, each carries "Copyright 2026 Benjamin Ory, All Rights Reserved"
