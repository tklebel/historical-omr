# Sample: 20 scanned piano lines with answers and one model's predictions

- `images/`: 20 line pictures from the OLiMPiC scanned set (tuning part), every 70th line of the tuning list.
- `gt/`: the true score of each line (MusicXML).
- `pred/`: what the SMT `beat1.agepaper.s0` predicted for each line (MusicXML, converted from its LMX output).
- Score it on a CPU: `python ops/score_sample.py samples/olimpic_scanned_20`. Expected output: `OMR-NED 0.1344 on 20 lines` (about 3 seconds). The same 20 lines scored inside the full 1,396-line run of this model also give 0.1344; the full run's headline 0.2249 is over all lines, and these 20 are easier than average. It runs the same comparison as the frozen scoring code (musicdiff on MusicXML pairs, same NED formula) but writes no ledger row and is not a result.

Licence and source: OLiMPiC (Practical End-to-End Optical Music Recognition for Pianoform Music, ICDAR 2024), repository https://github.com/ufal/olimpic-icdar24 and dataset https://hdl.handle.net/11234/1-5419. The datasets, scanned set included, are under the CC BY-SA licence; the code is MIT. OLiMPiC is built from the OpenScore Lieder corpus (https://github.com/OpenScore/Lieder, CC0 scores), which must be cited with it. Because of CC BY-SA, this sample is under CC BY-SA too: keep the attribution and the same licence if you share it. The predictions are ours.
