# PAPER (skeleton; numbers by hand from scripts, reviewed; nothing here is opus-audited yet)

## Status
Venue and deadline: not set. Results that exist: Stage 2 target-format table (SMT from scratch, 8,000 OLiMPiC lines, n=3). Running: converting 11-02 downloads. Not yet run: start-point and data-ratio comparison, 240k unlabelled scans, hero run, sealed test.

## The story
We build an OMR model for historical scores without new human labelling: symbolic scores from many open sources are rendered and degraded to look like scans, then a model is trained on them. We compare target formats (kern, LMX, kern then LMX) at small scale, then start points and data ratios, then scale up and use unlabelled scans. The claim is a score table against every reproduced competitor on every usable evaluation set, with the frozen harness.
What the paper does not claim: a win on any evaluation set yet; anything about quarter tones, lyrics or mensural meters; anything from numbers not audited.

## Ruggero's wishes and decisions
- 10-09: goal, beat every competitor on every usable set; research use under the EU text-and-data-mining exception.
- 11-02: results and goal driven ("very goal driven and results driven"); accept-clicks with his account are ours (D-2026-11-02-d).

## Data (status: results exist)
- 55,226 pages of converted MusicXML from 31 sources (measures / 24; SIZE.json 2026-11-02T18:24Z, n/a seeds). Evidence: SIZE.json. Does NOT show: that every page is usable for training (round trip leaves 6 pairs out).
- Round trip: 40 of 46 source/format pairs pass, 50 sampled files each. Evidence: data/converted/*/roundtrip_mp.json. Does NOT show: correctness beyond notes, measures and pitches (no lyrics, no layout).

## Target formats (status: results exist)
- OMR-NED on OLiMPiC scanned tuning-dev, 1,396 lines, 3 seeds: LMX 0.3440 (sd 0.0139), kern then LMX 0.3596 (sd 0.0097), kern+sep+LMX 0.3785 (sd 0.0079), kern 0.4606 (sd 0.0202). Evidence: train/format_table.py output, train/runs/format.olimpic8k.*. Does NOT show: the order at larger data sizes; a difference between LMX and kern then LMX (about one sd).

## Start points, data ratio, hero run (status: planned)
## Limitations: see LIMITATIONS.md
## Questions reviewers will ask
- Do converted sources leak into the evaluation sets? Planned: G6 leak check on staged data. Not covered: the imf and singpraises data until it runs.
- Is the metric fair to formats? Shown: failed conversions score NED 1 and are counted in every mean; conversion floors per format are in the table.

## Converter floor (added 2026-11-08, audit)
- Predictions are converted to music before scoring; a perfect kern prediction scores 0.0620 and a perfect LMX prediction 0.0266 (conversion floors, results/stage2_format_table.md), so up to about 0.035 of the kern-versus-LMX difference may come from the converter, not the model. State beside every format comparison.
