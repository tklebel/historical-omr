# M3 calibration report: which automatic signals are trusted for what (2026-11-22)

Numbers copied by hand from data/reports/m3_checkers.md (checkers.json, 3 seeds, 200 planted errors per type), data/reports/teacher_correlation_olimpic-scanned-calib.md and data/reports/shortcut_probe.md, all dated 2026-10-17. Nothing re-measured today. Rule written before the first measurement: a checker may filter an error type only if the upper 95% bound of its false-accept rate is <= 0.1 and the upper 95% bound of its false-reject rate on correct answers is <= 0.2.

## 1. Checker: bar lengths add up to the time signature (measure_durations_ok)
This is the only automatic checker measured, on two sets (OLiMPiC scanned, MusiCorpus); no other checker has a measurement, so the title question is answered for this one checker only. Final rule (v3), share of planted errors it wrongly accepted:

| set (correct answers) | wrongly rejects correct | octave, accidental, tie, enharmonic, ornament, clef | rhythm | drop_note | voice |
|---|---|---|---|---|---|
| olimpic-scanned-calib (2,529) | 0.100 (0.089-0.113) | 0.95-0.955 | 0.635-0.670 | 0.660-0.695 | 0.585-0.625 |
| musicorpus-calib (206) | 0.495 (0.428-0.563) | 0.495-0.505 | 0.180-0.195 | 0.175-0.215 | 0.235-0.250 |

Trusted for: nothing. Every error type is refused on both sets (policy "refuse": false-accept upper bound above 0.1 everywhere; on musicorpus the false-reject upper bound 0.56 is also above 0.2). It cannot see octave, accidental, tie, enharmonic, clef or ornament errors at all (it accepts about 95% of them on OLiMPiC). The earlier rule versions do no better: v1 accepts 0.95-0.995 of planted errors on OLiMPiC (it rejects only 0.024 of correct answers); v2 accepts 0.48-0.82 and rejects 0.235 of correct answers.

## 2. Teachers (OLiMPiC scanned calibration set, 2,529 lines)
NED against the human answer: copista 2M 0.307, copista 28M 0.288, Audiveris 0.680 (217 lines with no output).
- copista 2M vs copista 28M: Spearman of per-line NED 0.815 (0.791-0.835); phi of error indicators 0.575-0.937 over 22 error categories (wrong note 0.576). Their per-line difficulty is shared, and their error indicators overlap partly (phi above). That shows shared difficulty and partial overlap of errors, not that the errors are the same ones. Treating the two as one teacher is a policy choice I make from this overlap; it is a reading, not a measurement.
- Audiveris vs either copista: Spearman 0.18-0.19; phi from 0.04 to 0.77 (wrong note 0.05-0.06, wrong key signature 0.05-0.06, crescendo/diminuendo 0.72-0.77). Much less correlated, but its own NED is 0.68 and 217 of 2,529 lines are empty.
Reading (not measured): for agreement tests I count copista 2M and 28M as one teacher, and I treat Audiveris as the one teacher whose errors are least tied to theirs. Audiveris' low correlation is partly an effect of its poor score (NED 0.68, 217 empty lines), so independence is not shown and its usefulness as a filter is not measured. Not measured: teachers on MusiCorpus.

## 3. Shortcuts (can paper tone, noise, ink tone, contrast or tint predict the answer?)
Six tests (key signature, triple time, dense measures on both sets, each predicted from five simple image statistics: paper tone, paper noise, ink tone, contrast, tint): none flagged. This covers only those three answer properties; it does not show there is no image shortcut (flag rule: lower 95% bound above chance + 0.05). Example: OLiMPiC key signature 0.325 (0.276-0.378) against chance 0.333. MusiCorpus has only 14 groups, so its intervals are wide (0.244-0.518 for key signature).

## 4. Not done
Per-tier label noise (the third item of G7) has no measurement. No checker other than measure_durations_ok was measured. Delivery: the plan says "emailed once"; a Claude session never emails Ruggero, so the Manager is told instead.

VERDICT: the one checker measured (bar lengths) is trusted for no error type; I count the two copista teachers as one and treat Audiveris as the least tied to them (readings, not measurements); no image shortcut found in the three properties tested; no other checker and no label noise per tier measured
