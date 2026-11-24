# T0 result: reading long lines in two halves (SMT LMX 256k, three starts), 2026-11-24

Prereg: docs/reviews/t0_cut_prereg_1124.md (commit fea1a33a). Constants: ops/t0_constants.json (committed, e3a2cad6, before the 464 lines). Code: ops/t0_cut.py, ops/t0_decode.py, ops/t0_score.py (3cb5c381). Decode on artemis GPU 3 (about 10 min), scored with the frozen harness (hash 47ede4e5), 464 long tuning lines (gt_numsyms above 266); the other 932 lines keep their plain predictions.

VERDICT: no gain; K worse than P and the pasted strip also hurts, so K is only reported (prereg: 'C worse than P by more than 0.015: K is not interpretable').
NUMBERS (OMR-NED on the full tuning set, per start s0/s1/s2, mean of 3):
- P plain: 0.2708 / 0.2518 / 0.2419, mean 0.2548 (identical to the existing smt.matched.lmx.256k)
- C control (header strip pasted at the left of the uncut line): 0.3130 / 0.3039 / 0.2843, mean 0.3004 (+0.0456 over P)
- K cut at one barline, halves joined (401 of 464 lines cut; the 63 with no barline found use arm C's line): 0.3929 / 0.3769 / 0.3752, mean 0.3817 (+0.1269 over P)
- Mean per-line error (edits per true symbol) on the 464 lines: P 0.569, C 0.762, K 1.285.
K failures (no output after a half hit the length limit or did not start with 'measure'): s0 3, s1 4, s2 40 lines.

Meaning: models trained on whole lines at 256 px height do not read the half-line input better, whether cut or merely given a second header: the strip alone costs 0.046. This does not test the idea of training on pieces (the prereg limit: the models never saw half lines). By the prereg table this closes inference-time cutting for this recipe; length as a cause stays open only through training on pieces or higher resolution (S2, S4).
Deviation from the prereg: ink threshold pixel < 220 (the prereg did not name one; at 170 thin barlines were missed), chosen on the 20 tuning lines. 17 of 20 cuts were right by eye; 2 missed, 1 false cut on stems.
Ledger: scoring P, C, K for three starts added tuning-ledger rows (the selection count k grows by the scorings: 6 new rows for C and K, 3 for the P re-score).
