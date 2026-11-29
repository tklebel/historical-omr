*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# The headline OMR-NED from the per-page columns (T214, 2026-11-29)

FORMULA: omr_ned = sum over pages of `ed` / sum over pages of `numsyms`, where `numsyms` is the score file's column "total numsyms (in both scores)" (symbols of the true score plus symbols of the predicted score, eval/harness.py `_ned`, lines 488-491; the per-page values are filled at lines 485-486 from efficient-musicdiff's output).

Check: for all 95 result files data/eval/results/*/olimpic-scanned.tuning.json that carry per-page rows, sum(ed)/sum(numsyms) equals the stored omr_ned to 1e-9 (0 of 95 differ). Example, S4 (beat1.vlm512): sum ed 143,538, sum numsyms 659,242, ratio 0.2177; sum gt_numsyms is 340,112.

Why the earlier tries did not match: sum ed / sum gt_numsyms divides by the true-score symbols only (0.422), and sum ed / (gt_numsyms + numsyms) counts the true score twice because numsyms already holds both scores (0.1436). Neither is the harness formula. The 50-line sums in the S4 batch note used only the edit-distance sums and are unaffected; with this formula the 50 lines are: use sum ed / sum numsyms over those pages (not computed here).
