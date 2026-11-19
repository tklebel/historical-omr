# Dataset we can link for the hackathon (T79, rewritten 2026-11-19T00:56:17Z after the cold audit)
Rule (Manager 11-19): only sources with a STATED PERMISSIVE licence (MIT, CC BY, CC0, BSD) whose origin I could read are linked. Everything else is listed and not linked; whether unknown-licence or non-commercial sources may be linked in an Apache-2.0 or MIT release is Ruggero's decision (row T208). Counts are lines in src-mix-32k (32,000 lines from 19 sources, data/datasets/src-mix-32k/mix_report.json). Licence pages read through ops/probe.py (probe log task licence-1119-manual). One reader per source; cold audit of 5 sources done on sonnet 11-19 (reviews/historical-omr-licence-audit-20261119.md), this version answers its findings.

## Linkable: 3,836 of 32,000 lines (12.0%)
| Source | Licence | Where read | Lines |
|---|---|---|---|
| GregoBase transcriptions inside the Brazil Gregorian Chants repository (gregobase/gabc, 18,554 files; github ruantos) | CC0 (public domain) | gregobase.selapa.net/?page_id=2 (About, site-wide): "All chant transcriptions are released under CC0 (a.k.a. Public Domain) license." Origin documented in the repository itself: tools/scrape_chants.py requests gregobase.selapa.net/chant.php?id=N and download.php?id=N&format=gabc and names the files Title-Version; chants.csv lists them. Cold re-audit 11-19: 3,426 mix rows map to files in gregobase/gabc (build journal), 10 sampled ids exist on GregoBase with matching titles, 6 byte-identical, 4 differ by same-title siblings. Brazil's own MIT licence (raw LICENSE, "Copyright (c) 2025 Juan Oliveira") does not cover them | 3,426 |
| Cantopop corpus (inside humdrum-data) | CC BY 4.0 | humdrum-data-repos/jasonleeubc__Cantopop-corpus/LICENSE (local clone; audit confirmed it live) | 217 |
| Chopin first editions, Fryderyk Chopin Institute (inside humdrum-data) | CC BY 4.0 | fetched live 11-19: raw.githubusercontent.com/pl-wnifc/humdrum-chopin-first-editions/master/LICENSE.txt and /main/ (both 200): "License: https://creativecommons.org/licenses/by/4.0" | 193 |
Only 410 lines (Cantopop, Chopin) state their licence at their own source; 3,426 rest on GregoBase's site-wide CC0 statement. Attribution is required for CC BY.

## Moved out of the clean group since the first version
- Debussy OMR Dataset, 237 lines: the dataset author licenses the annotations and crops CC BY 4.0 (README License section), but the README says the manuscript images "originate from the Gallica digital library of the BnF". Gallica terms read on the BnF page https://www.bnf.fr/fr/portail-bnf-api-et-jeux-de-donnees: "La réutilisation non commerciale de ces contenus est libre et gratuite à condition de citer la source des contenus. La réutilisation commerciale de ces contenus est payante et fait l'objet d'une licence." The Gallica page itself (gallica.bnf.fr) was not fetched: that host is tripped, we do not reset it. So the images are free for non-commercial use with citation, and a commercial reuse needs a BnF licence: conditional, not counted clean.
- Brazil repository, other 8 lines: not counted. They are probably GregoBase-derived but not verified: 6 top-level gabc/ files are md5-identical to their gregobase/ twins, 2 laudate_dominum rows carry the same text with added font lines. Also, 111 top-level gabc/ files differ from their gregobase/ twins and the 2 laudate_dominum rows are edited: such edits would sit under the repository MIT licence, the transcription under CC0. The count uses only the 3,426 mapped files.

## Listed, NOT linked (his decision)
- Non-commercial Creative Commons, 5,978 lines: austradmusic.au (CC BY-NC-SA 4.0, 2,129), zenodo 14692025 (CC BY-NC 4.0, 3,435), ChineseMusicScore (BY-NC-SA, 145), SEILSdataset (BY-NC-SA, 6), humdrum-data NC repositories (263).
- Custom or research-only terms, 9,107 lines: norbeck.nu (all rights reserved, non-commercial, 3,435), FUGA-ID Folkoteca Galega (FGRC Research Licence, science only; its BSD-2 is the code, 3,434), musicatradicional.imf.csic.es (non-profit research, data not altered, 2,114), humdrum-data CCARH MuseData (124). jaCappella is non-commercial only (0 lines).
- Conditional, 237 lines: Debussy (above).
- Various per item, 764 lines: openhymnal.org (no site-level licence).
- None stated, 12,078 lines: humdrum.org index 3,434, humdrum-data repositories without a licence 2,637, abc.sourceforge NMD 2,646, Ottoman-Sarki 1,324, Guqin 979, iFolk 688, ArmTunes 311, fds-scores 41, SejongMusic 10, Brazil third-party folders 8.
Check: 3,836 + 5,978 + 9,107 + 237 + 764 + 12,078 = 32,000.

## Models and code
MuSViT weights are CC BY-NC-SA 4.0 on the project page (T54 ruling pending): the demo may show it, we do not release it. Our own checkpoints were trained on lines of all groups, so releasing them needs the same decision (T208).
Limits: one reader per source; the 3,836 is lines of the 32k mix, not of the full built set; the 3,426 rest on GregoBase's site-wide CC0 statement and the repository's scraper as documentation of origin; Gallica terms read on bnf.fr, not on gallica.bnf.fr.
VERDICT: PARTIAL (3,836 of 32,000 lines (12.0%) linkable, only 410 lines state their licence at their own source; 3,426 rest on GregoBase's site-wide CC0 statement; the rest waits for Ruggero)
