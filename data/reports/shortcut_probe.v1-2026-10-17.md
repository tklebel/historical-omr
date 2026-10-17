# Shortcut probe on the calibration sets

Can paper/ink tone, paper noise, contrast or tint predict a property of the answer, across groups? Flagged iff the 95% CI lower bound of balanced accuracy is above chance + 0.05.

| set | property | rows | groups | balanced acc (95% CI) | chance | flagged |
|---|---|---|---|---|---|---|
| olimpic-scanned-calib | key_sign | 2529 | 180 | 0.326 (0.263-0.397) | 0.333 | no |
| olimpic-scanned-calib | triple | 328 | 179 | 0.556 (0.497-0.610) | 0.500 | no |
| olimpic-scanned-calib | dense | 2529 | 180 | 0.617 (0.572-0.659) | 0.500 | YES |
| musicorpus-calib | key_sign | 206 | 14 | 0.352 (0.218-0.492) | 0.333 | no |
| musicorpus-calib | triple | 204 | 14 | 0.343 (0.243-0.564) | 0.500 | no |
| musicorpus-calib | dense | 206 | 14 | 0.481 (0.372-0.642) | 0.500 | no |
