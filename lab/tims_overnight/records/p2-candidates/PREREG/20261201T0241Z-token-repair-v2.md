# PREREG: token-level repair v2 (P2 idea 3, second version; design chosen on SMB dev2)

**What changed vs PREREG/20261201T0224Z-token-repair.md (v1)**, chosen from the SMB dev2 breakdown of v1 (scripts/repair_breakdown.py;
SMB only): edit families that only lengthen a note (dot+, dur*2, and pairs of them) are dropped (SMB: about zero net effect, most of the
harm); a new family 'tupmix' adds 3in2 over a run of 2..6 consecutive notes/rests of different types whose plain durations sum to three
units of one note type (e.g. quarter+eighth). Families: dur/2, dot-, del, tup+3, tup+6, tup-, tupmix, and pairs of them.
Note: the v1 tuning result was seen before this design (v1 was pre-registered and is reported as is); v2's choices use SMB only.

**Hypothesis.** v2 at T chosen on SMB (same grid and rule as v1) lowers pooled OMR-NED on OLiMPiC tuning by more than 0.005 vs the
#53 samebars rerank (n=3), and by more than v1 (secondary: v2 − v1 paired, reported with CI; no margin claimed).
**Everything else** (selection rule, T grid and choice on SMB, metric, margin, baseline, starts, bootstrap, tuplet rule, bar-correctness
report, really tested): as the v1 prereg. Candidates: work/repair_v2 (scripts/gen_repair.py work/repair_v2 v2), scored by
scripts/repair_score.py, analysed by scripts/analyze_redecode.py token_repair_v2 "work/repair_v2/scored.{st}.{r}.sh*.jsonl".
**Cost.** ~10 GPU-min, ~10 CPU-min scoring.
