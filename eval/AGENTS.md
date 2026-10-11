# eval/
G9 frozen evaluation harness and G11 claim ledger. Tiers: tuning-dev, confirmation-dev, sealed test.
Do not: change scorer commit, converters or crop rules without bumping the harness hash; open the sealed
test except for a final candidate.

Competitor rows (competitors.jsonl, append-only, never edited): kind `reproduced` (our harness matched the published
number), `rescored` (published number came from another scorer: the competitor's own outputs scored by our harness,
valid only with an own-scorer reproduction verdict from own_scorer_verdict.py), `quoted` (number only).
Polish (`polish-scores`) is scored in kern: score_kern_predictions.py for kern-writing competitors. convert_kern.py
(kern -> MusicXML, hum2xml then converter21) is for kern competitors on MusicXML sets.
convert_abc.py (ABC -> MusicXML) is Legato's own route for ABC competitors (#21): their cleanup_abc + abc2xml 245 + MuseScore 3.6.2
on a private Xvfb (data/tools; see its docstring). On answer files it costs 0.0137 Lieder / 0.0126 Quartets pooled NED.
