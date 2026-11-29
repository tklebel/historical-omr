# Sample: the same 20 scanned piano lines, predictions of start 2 of 3 (the median start)

- `images/`, `gt/`: identical to `../olimpic_scanned_20` (every 70th line of the OLiMPiC scanned tuning list, by id order: o0000, o0071, o0142 ... o1372; not hand-picked).
- `pred/`: what the SMT run `beat1.agepaper.s2` predicted (start 2 of the 3 scan-damage starts, the median one: tuning-dev 0.2379 against 0.2249 and 0.2405; MusicXML converted from its LMX output by train/lmx_target). The older folder `../olimpic_scanned_20` holds start 0 (the lowest of the three, 0.1344 on these lines): a different start gives a different number.
- Score it on a CPU: `python ops/score_sample.py samples/olimpic_scanned_20_s2`. Output: `OMR-NED 0.1959 on 20 lines`. The same 20 lines inside the full 1,396-line run of this start give 0.1959 too.
- How to read it: 20 lines of OLiMPiC scanned, one model start (start 2 of 3, median), harness (scoring-code) hash 47ede4e5f495926e, n = 20 lines: a sample, not comparable to the tuning-dev numbers (full tuning-dev of this start: 0.2379). Spread across the 20 lines: per-line NED from 0.003 to 0.841, median 0.059; bootstrap 95% interval of the pooled number over the lines 0.082 to 0.343.

Licence and source as in `../olimpic_scanned_20/README.md` (OLiMPiC, CC BY-SA; code MIT).
