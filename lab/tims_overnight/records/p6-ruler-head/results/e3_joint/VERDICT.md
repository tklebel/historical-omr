# E3 verdict: x-consistency rerank with the E1 models' own heads

**Valid (negative).** Recipe: E1 models (40k steps from scratch, starts 0 and 1), beam-8 n-best on tuning and SMB, the #53 samebars
rerank with tie-break logp - w*C, x^ from each model's own in-training head; w* = 0.25 per arm (chosen on SMB).
H3a (ruler arm): tuning 0.3737 vs #53 0.3738 (n=2): difference -0.0000, interval [-0.0006, +0.0004], starts disagree (+0.0004, -0.0005);
margin 0.005 not met. With P7's voice-block reset: -0.0000 [-0.0005, +0.0004].
H3b (ctrl arm, stop-gradient head): -0.0001 [-0.0011, +0.0007]; with reset +0.0000. No difference between arms.
Numbers: ruler/results.md, ctrl/results.md (scripts/xrerank.py); reset arms in */reset/reset_arms.md; system view in system/reset_arms.md.

Checks: w = 0 is #53 on the same files; every hypothesis has x^; C separates samebars candidates on 82-96% of lines (ruler).
x^ on scans (results/e3_joint/xdiag.jsonl): ruler heads 10-15% decreasing x^ between consecutive later-onset notes, chord mates 15-20 px
apart; ctrl heads 25-33%, 34-43 px. The ruler heads are coherent, yet the rerank is flat (as in E4/E5 with the reset).

System view (prereg: reported, not a decision; ruler + #53 (+ x) vs ctrl + #53): tuning -0.0044 [-0.0133, +0.0053] without reset,
+0.0031 [-0.0058, +0.0127] with reset (starts disagree); SMB -0.0359 [-0.0543, -0.0220] without, -0.0289 [-0.0474, -0.0144] with reset
(both starts). Same picture as E1's greedy: a clear SMB difference in favour of the ruler models, none on tuning.

Rhythm: the x term only breaks ties inside one bar-validity level, so the wrong-length bar share of the picks is unchanged (results.md).

Cost: hydra beam-8 decodes (2 H200 x ~1.4 h with greedy and teacher forcing), pippi CPU scoring ~5 min.

This does not show: anything about longer-trained models (E4/E5 cover round C at 256k + fine-tune).
