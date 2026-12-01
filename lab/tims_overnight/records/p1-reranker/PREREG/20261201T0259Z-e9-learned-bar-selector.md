# E9: learned bar-level selector over the five-system pool

Written before any E9 model/label compute. Done before this prereg (design checks only): truth MusicXML of tuning and SMB
linearised to LMX with the lmx package; the E4a skeleton has the truth's bar count on 1,391 / 1,396 tuning lines; token distance
to truth correlates only moderately with pinned edits (within-line Spearman ~0.6), hence the label below uses the pinned scorer.
E7's crude support rule did not help on top of E4a (B1 +0.0029 tuning; tuplet-free -0.0073, tuplet lines worse).

## Construction
Skeleton = E4a nested+MBR pick of the same fold salt (tuning) / trained on all tuning (SMB). Donors and per-bar options as E7
(same bar count, same key/time tokens, scorer bar table aligned). Group = (line, bar position); options = unique bar strings.
Label (tuning training rows only, lines whose truth LMX has the skeleton's bar count): marginal pinned cost
c(o) = ed(truth LMX with bar b replaced by o) - ed(truth LMX unchanged), both through the project converter and the pinned
scorer against the truth MusicXML.
Features (truth-free): support over the 40 beam slots, donor count, support rank and share; is the skeleton's bar; #53 validity
of the option (any/all donors) and of the skeleton's bar; forced log-probs of the option's tokens under each of the five models
(from its highest-support donor: sum, per-token mean, min) and minus the group max; token statistics of the option minus the
group median; support-weighted token distance to the other options; flags: option equals the bar of each system's samebars pick,
of the medoid5 pick; group size, bar index, line bar count.
Selector: LightGBM pairwise objective within groups (pair weight |c_i - c_j|), fixed config pair_small (no inner selection),
trained on the outer training-fold songs (same song folds as E4a, salts p1 primary, p1b, p1c reported). Per group pick
argmax; recombine; score the whole line with the pinned scorer.

## Hypothesis (falsifiable)
The learned selector lowers pooled OMR-NED vs its own skeleton by more than 0.005 on tuning (salt mean; same sign over salts;
CI excludes zero for salt p1), tuplet-free lines not worse, SMB (selector trained on all tuning) in the same direction.

## Also reported
Bar oracle (per group the option with the lowest label, recombined and scored) as the ceiling of bar selection over this pool.

## Checks
Truth LMX unchanged round-trip scores are the per-line LMX floor (should average near the reported LMX floor 0.032).
Song folds asserted.

## Cost
Labels: about 1,396 lines x (options per line, est. 20-60) conversions + pinned scores (est. 10-20 min, 96 workers);
selector minutes; final scoring of 4 variants x ~1,400 lines.
