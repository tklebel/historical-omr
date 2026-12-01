# E5 verdict (prereg PREREG/20261201T0332Z-e5-reset-before-rerank.md; ledgered 03:23:01Z)

**Valid test, no gain (does not meet the rule).** Under recipe "round C beam 8, voice blocks of every hypothesis reset to the
bar start, #53 samebars selection on the reset bar lengths, then E2 frozen", at budget "CPU only", it scored
0.15585 / 0.15085 / 0.16925 on tuning (1,396 lines, n=3) vs matched baseline "E2 on the original #53 picks"
0.15924 / 0.15540 / 0.16833: mean difference -0.00234, 95% CI of the mean [-0.00597, +0.00065], starts disagree in sign
(s2 +0.00091), margin 0.005. SMB dev2 (909, n=3): -0.00038 [-0.00187, +0.00083].
Checks: same frozen E2 code and settings; only the selection differs (62/95/90 picks changed on tuning, 27/32/24 on SMB).
Cost: CPU only, minutes.
This does not show: that resetting inside the rerank is harmful (it is not: no-tuplet lines are not worse); only that once
E2 runs on the chosen hypothesis, re-selecting with reset bar lengths adds less than the margin. Recommendation: keep the
#53 rerank as is and apply the reset (E2) after it.
