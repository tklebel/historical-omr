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

`eval/harness.py` bytes are part of harness_hash, and every scored result and claim is keyed on that hash. Do not edit it, not even a comment: any change orphans all results, and the sealed looks behind them cannot be retaken.

Calibration sets (G7) live in `data/calibration/<set>/`, outside the harness, so that no model can be scored on them:
- `ingest_calibration_musicorpus.py` builds them from the MusiCorpus validation split (206 pages).
- `ingest_calibration_olimpic.py` builds `olimpic-scanned-calib` from OLiMPiC 1.0 Scanned dev+test (2,529 piano systems, one system per image). OLiMPiC is made from OpenScore Lieder, like our Lieder eval set, so every song whose IMSLP file or work is an eval work is left out (26 songs, 401 systems).
- Their works go in `calibration_works.jsonl`.
- It refuses a page identical to an eval page, and an OmniOMR book missing from the excluded-books list.
- The leak tools (firewall/eval_grams.py, image_check.py, pool.py) treat calibration pages like eval pages: they never train.
