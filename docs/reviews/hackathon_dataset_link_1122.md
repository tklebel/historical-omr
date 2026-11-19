# Dataset we can link for the hackathon (T79, written 2026-11-19T00:52:26Z)
Rule (Manager 11-19): only sources with a STATED PERMISSIVE licence (MIT, CC BY, BSD) are linked. Everything else is listed and not linked; whether unknown-licence or non-commercial sources may be linked in an Apache-2.0 or MIT release is Ruggero's decision (Manager row T208). Counts are lines in src-mix-32k (32,000 lines from 19 sources, data/datasets/src-mix-32k/mix_report.json); sources and licence reading in docs/reviews/hackathon_licences_1120.md. One reading per source, no second reader; cold audit pending.

## Linkable: 4,081 of 32,000 lines (12.8%)
| Source | Licence | Where read | Lines |
|---|---|---|---|
| Brazil Gregorian Chants Project (github ruantos, src-github.com-7e8f1aeb) | MIT | raw.githubusercontent.com/ruantos/Brazil-Gregorian-Chants-Project/main/LICENSE ("MIT License, Copyright (c) 2025 Juan Oliveira"; the text says "software", it is the repository licence) | 3,434 |
| Debussy OMR Dataset (github HugoSchtr, src-github.com-dfdab85d) | CC BY 4.0 | raw.githubusercontent.com/HugoSchtr/debussy-omr-dataset/main/LICENSE | 237 |
| Cantopop corpus (inside humdrum-data) | CC BY 4.0 | humdrum-data-repos/jasonleeubc__Cantopop-corpus/LICENSE (local clone) | 217 |
| Chopin first editions (inside humdrum-data, Fryderyk Chopin Institute) | CC BY 4.0 | humdrum-data-repos/pl-wnifc__humdrum-chopin-first-editions/LICENSE.txt: "License: https://creativecommons.org/licenses/by/4.0" | 193 |
Attribution is required for the three CC BY and the MIT notice must travel with the MIT source. Two more sources carry a permissive licence but have 0 lines in the 32k mix: MeasuringPolyphony mp-music-files (CC BY 3.0; funnel value, LICENSE page not re-read: raw LICENSE returned 404) and zenodo 5084914 (CC BY 4.0, record page read).

## Listed, NOT linked (not counted as clean; his decision)
- Non-commercial Creative Commons, 5,978 lines: austradmusic.au (CC BY-NC-SA 4.0, 2,129), zenodo 14692025 (CC BY-NC 4.0, 3,435), ChineseMusicScore (BY-NC-SA, 145), SEILSdataset (BY-NC-SA, 6), humdrum-data NC repositories (263).
- Custom or research-only terms, 9,107 lines: norbeck.nu (all rights reserved, non-commercial, 3,435), FUGA-ID Folkoteca Galega (FGRC Research Licence, science only, 3,434), musicatradicional.imf.csic.es (non-profit research, data not to be altered, 2,114), humdrum-data CCARH MuseData (124). jaCappella is non-commercial and has 0 lines.
- Various per item, 764 lines: openhymnal.org (no site-level licence).
- None stated, 12,070 lines: humdrum.org index 3,434, humdrum-data repositories without a licence 2,637, abc.sourceforge NMD 2,646, Ottoman-Sarki 1,324, Guqin 979, iFolk 688, ArmTunes 311, fds-scores 41, SejongMusic 10. Your 10-21 rule: not linked.
Check: 4,081 + 5,978 + 9,107 + 764 + 12,070 = 32,000.

## Models and code
MuSViT weights are CC BY-NC-SA 4.0 on the project page (T54 ruling pending): the demo may show it, we do not release it. Our own checkpoints were trained on lines of all groups above, so releasing them needs the same decision (Ruggero, T208).
Limits: one reader per source; the 4,081 count is lines of the 32k mix, not of the full built set (the permissive sources hold more usable lines in the full set: Brazil 4,979, Debussy 237).
VERDICT: PARTIAL (4 permissive source groups, 12.8% of the mix, ready to link; the rest waits for Ruggero)
