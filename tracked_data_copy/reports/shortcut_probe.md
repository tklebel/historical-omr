# Shortcut probe on the calibration sets

Can paper/ink tone, paper noise, contrast or tint predict a property of the answer, across groups? Flagged iff the 95% CI lower bound of balanced accuracy is above chance + 0.05.

| set | property | rows | groups | balanced acc (95% CI) | chance | flagged |
|---|---|---|---|---|---|---|
| olimpic-scanned-calib | key_sign | 2529 | 180 | 0.325 (0.276-0.378) | 0.333 | no |
| olimpic-scanned-calib | triple | 328 | 179 | 0.437 (0.378-0.496) | 0.500 | no |
| olimpic-scanned-calib | dense | 2529 | 180 | 0.519 (0.476-0.563) | 0.500 | no |
| musicorpus-calib | key_sign | 206 | 14 | 0.380 (0.244-0.518) | 0.333 | no |
| musicorpus-calib | triple | 204 | 14 | 0.370 (0.263-0.569) | 0.500 | no |
| musicorpus-calib | dense | 206 | 14 | 0.519 (0.401-0.690) | 0.500 | no |
