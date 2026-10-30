# Conversion floor (first 100 pages per set; correct answer through the format and back, scored against itself)

Pooled NED = sum ed / sum numsyms over scored pages (musicdiff --ml_training_evaluation). Failed pages are not in the NED.

| set | format | tried | converted | scored | failed | pooled NED | failure reasons |
|---|---|---|---|---|---|---|---|
| olimpic-scanned | kern | 100 | 99 | 99 | 1 | 0.0620 | to kern: 1 kern spines x1 |
| olimpic-scanned | lmx | 100 | 100 | 100 | 0 | 0.0266 | - |
| openscore-lieder-camera | kern | 64 | 14 | 14 | 50 | 0.9960 | from kern: converter21 fallback wrote split files, no single output x49; to kern: musicxml2hum failed (empty output) x1 |
| openscore-lieder-camera | lmx | 64 | 64 | 64 | 0 | 0.0419 | - |
| openscore-quartets-camera | kern | 100 | 0 | 0 | 100 | n/a | from kern: converter21 fallback wrote split files, no single output x100 |
| openscore-quartets-camera | lmx | 100 | 0 | 0 | 100 | n/a | lmx: Exception: No piano part found: x100 |
| collabscore | kern | 100 | 0 | 0 | 100 | n/a | to kern: musicxml2hum failed (empty output) x100 |
| collabscore | lmx | 100 | 65 | 65 | 35 | 0.8427 | lmx: Exception: 3 parts, none identified as piano x10; lmx: Exception: No piano part found: x18; lmx: Exception: 5 parts, none identified as piano x7 |
| musicorpus-test | kern | 100 | 0 | 0 | 100 | n/a | to kern: musicxml2hum failed (empty output) x58; from kern: converter21 fallback wrote split files, no single output x19; to kern: musicxml2hum failed (terminate called after throwing an instance of 'st) x23 |
| musicorpus-test | lmx | 100 | 38 | 38 | 62 | 0.1260 | lmx: Exception: No piano part found: x52; lmx: AssertionError: Token 'staff:4' not in the vocabulary x10 |
