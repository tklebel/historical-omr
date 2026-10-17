# M3 calibration report: automatic checkers

Errors planted per type per seed: 200; seeds [0, 1, 2]. A checker may filter an error type only if the upper 95% bound of its false-accept rate is <= 0.1 AND the upper 95% bound of its false-reject rate on correct answers is <= 0.2 (both written before the first measurement).

Rule versions of `measure_durations_ok` (bar lengths add up to the time signature):

- v1: every bar of every voice must fill the time signature, except the part's first and last bar
- v2: v1, plus: first and last bar of each excerpt exempt (bar numbers restart); OLiMPiC lines carry their song's time signature
- v3: v2, plus: a second voice may cover part of the bar; the fullest voice must fill it exactly

## musicorpus-calib

| version | answers | wrongly rejected correct answers (95% CI) | octave | accidental | rhythm | tie | drop_note | enharmonic | voice | clef | ornament | types used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 206 | 0.597 (0.529-0.662) | 0.400 | 0.400 | 0.035-0.075 | 0.400 | 0.040-0.060 | 0.400 | 0.110-0.125 | 0.390 | 0.400 | none |
| v2 | 206 | 0.515 (0.447-0.582) | 0.485 | 0.485 | 0.180-0.190 | 0.485 | 0.145-0.175 | 0.485 | 0.230-0.250 | 0.475 | 0.485 | none |
| v3 | 206 | 0.495 (0.428-0.563) | 0.505 | 0.505 | 0.180-0.195 | 0.505 | 0.175-0.215 | 0.505 | 0.235-0.250 | 0.495 | 0.505 | none |

## olimpic-scanned-calib

| version | answers | wrongly rejected correct answers (95% CI) | octave | accidental | rhythm | tie | drop_note | enharmonic | voice | clef | ornament | types used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 2529 | 0.024 (0.019-0.031) | 0.995 | 0.995 | 0.965-0.980 | 0.995 | 0.970-0.975 | 0.995 | 0.950-0.955 | 0.995 | 0.995 | none |
| v2 | 2529 | 0.235 (0.219-0.252) | 0.815 | 0.815 | 0.545-0.590 | 0.815 | 0.525-0.570 | 0.815 | 0.480-0.490 | 0.820 | 0.815 | none |
| v3 | 2529 | 0.100 (0.089-0.113) | 0.950 | 0.950 | 0.635-0.670 | 0.950 | 0.660-0.695 | 0.950 | 0.585-0.625 | 0.955 | 0.950 | none |

Error-type columns: share of planted errors the checker accepted (false-accept rate), range over seeds.
