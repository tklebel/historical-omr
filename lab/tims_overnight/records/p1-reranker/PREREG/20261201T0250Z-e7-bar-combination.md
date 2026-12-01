# E7: bar-level combination over the five-system pool (non-learned rules)

Written before any E7 compute. Line-level pool reranking (E4a) reaches 0.1131 tuning (salt p1) / 0.0904 SMB; the line-level pool
oracle is 0.0726. Within a line, different candidates are right in different bars; combining bars may beat any single candidate.

## Construction (frozen)
Skeleton per line = the line-level pick (primary: E4a nested+MBR out-of-fold pick, salt p1; SMB: E4a trained on all tuning).
Donors = pool candidates (unique LMX strings of the five beam-8 lists) with the skeleton's bar count and the same multiset of
key/time tokens (key:fifths:*, beats:*, beat-type:*) as the skeleton. LMX is split into bars at each 'measure' token.
Bar validity of a donor's bar b: the #53 rule for that bar (every staff length = time-signature length, or the pool's expected
length E; bar 0 may be a shorter pickup if its staves agree), from the donor's stored bar table.
Support of a bar string at position b = number of beam entries (over the 40 beam slots of the five systems) whose candidate is a
donor and has that string at b.
- B1 (repair only): for each bar b where the skeleton's bar is invalid, replace it with the valid option of highest support
  (ties: the option from the donor with the lowest pool index); if no valid option exists, keep the skeleton's bar.
- B2 (vote): for each bar b, among the valid options (all options if none is valid) take the highest support; ties prefer the
  skeleton's own bar, then the lowest pool index.
Recombined LMX -> MusicXML with the project converter -> pinned scorer (efficient-musicdiff 646bef94) vs the truth.
Secondary: B1 and B2 with the medoid5 pick as skeleton (fully non-learned chain).

## Hypothesis (falsifiable)
B1 (primary) lowers pooled OMR-NED vs its own skeleton (E4a picks) by more than 0.005 on tuning (paired song bootstrap 2,000,
CI excludes zero), with tuplet-free lines not worse, and SMB in the same direction.

## Checks
Re-scoring the unchanged skeleton through the same convert+score path must reproduce the stored edits on every line where no
bar is replaced (exact).

## Cost
CPU: about 2,305 lines x 4 variants converted and scored (est. < 10 min on 64 workers).
