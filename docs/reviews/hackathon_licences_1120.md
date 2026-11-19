# Licences of the 22 sources in the training data, for the hackathon release (T78, written 2026-11-19T00:50:28Z)
Rule (Manager 11-18): sources with no stated licence stay out of what we link; a licence-clean count is the rows with a stated licence compatible with the release (code under Apache-2.0 or MIT). Whether "unknown" may be linked is Ruggero's call. Method: 6 funnel rows already carried a licence; the other 16 were read by a swarm (grid data/sweep/licence-1119, check re-fetches the evidence page and the quote), and I read every result; the cells the swarm failed or got refused I read myself with ops/probe.py (probe log task licence-1119-manual). A licence is "none stated" only when the pages named in the grid output show none.

| Source (funnel id) | Stated licence | Evidence | Lines in src-mix-32k (of 32,000) |
|---|---|---|---|
| github.com-7e8f1aeb Brazil Gregorian Chants | MIT | funnel | 3,434 |
| github.com-dfdab85d Debussy OMR Dataset | CC BY 4.0 | funnel | 237 |
| zenodo.org-c9e653af FUGA-ID (Folkoteca Galega) | BSD 2-Clause on the record "Code and Folkoteca Galega Dataset" (the record is a software release; whether it covers the data files is not stated separately) | zenodo.org/records/15864673 record page (the API is robots-refused) | 3,434 |
| github.com-6c86fc50 MeasuringPolyphony | CC BY 3.0 | funnel | 0 (not in the mix) |
| zenodo.org-27836d9a | CC BY 4.0 | zenodo.org/records/5084914 | 0 (not in the mix) |
| austradmusic.au | CC BY-NC-SA 4.0 | funnel | 2,129 |
| github.com-53b7663d ChineseMusicScore | CC BY-NC-SA 4.0 | raw LICENSE, quote re-fetched by the check | 145 |
| github.com-212e032d SEILSdataset | CC BY-NC-SA 4.0 | raw LICENSE.txt, checked | 6 |
| zenodo.org-ea238335 | CC BY-NC 4.0 | zenodo.org/records/14692025 | 3,435 |
| norbeck.nu abc | all rights reserved; "May not be used for commercial purposes" | norbeck.nu/abc/AboutTunes.asp, checked | 3,435 |
| musicatradicional.imf.csic.es (Fondo de Música Tradicional) | custom: protected work; private, educational and research use without profit permitted "provided that the data obtained is not altered or modified"; cite the source | home page text, read by me | 2,114 |
| openhymnal.org | "various" (funnel; per hymn, not read here) | funnel | 764 |
| huggingface jaCappella | "other" (funnel; not read here) | funnel | 0 (not in the mix) |
| humdrum.org databases index | none stated; page warns "Due to copyright restrictions, not all of the following encoded..." | humdrum.org/Humdrum/Music824/databases.index.html, read by me | 3,434 |
| github.com-0f536695 humdrum-data | none at repository level: a meta-repository whose files carry per-submodule licences in their repository-license records | README read by me | 3,434 |
| abc.sourceforge NMD | none found on the pages; the swarm was refused (robots) on the LICENSE file | abc.sourceforge.net/NMD/ home page, read by me | 2,646 |
| raw.githubusercontent iFolk (EA-Digifolk) | none stated (README fetched, LICENSE files 404) | grid, checked | 688 |
| github.com-afb37bd6 ArmTunes | none stated | grid, checked | 311 |
| github.com-147c4360 SejongMusic | none stated (LICENSE 404 on main and master, README without licence) | read by me | 10 |
| github.com-562a7839 Ottoman-Sarki | none stated | grid, checked | 1,324 |
| github.com-abbf86d6 Guqin-Dataset | none stated | grid, checked | 979 |
| raw.githubusercontent fds-scores | none stated | grid, checked | 41 |

Counts (22 sources; lines in src-mix-32k, which sum to 32,000):
- Permissive stated licence (MIT, CC BY 3.0/4.0, BSD-2): 5 sources, 7,105 mix lines (usable lines of these in the full built set: 12,566).
- Non-commercial Creative Commons: 4 sources, 5,715 lines. Linkable as a dataset under its own terms; not part of an Apache-2.0 or MIT release.
- Custom or all-rights-reserved with research use: 2 sources, 5,549 lines (norbeck, musicatradicional; the second forbids altering the data, which our conversion does).
- "Various" or "other" not read: 2 sources, 764 lines.
- None stated: 9 sources, 12,867 lines.
Code, checkpoints and weights (SMT, MuSViT, Zeus, our own checkpoints): not covered here; MuSViT is CC BY-NC-SA 4.0 on its project page (T54 ruling pending), so it cannot be in an Apache/MIT release.
Limits: n=1 reading per source, no second reader; the two "various/other" rows need their own reading before they count; the swarm workers were self-hosted gpt-oss-120b.
VERDICT: PARTIAL (5 of 22 sources with a permissive stated licence; 9 with none stated; the others need Ruggero's ruling or further reading)

## Corrections after the Manager's rules of 11-19 (read 2026-11-19T00:52:26Z; probe log task licence-1119-manual)
- FUGA-ID (zenodo.org-c9e653af): the BSD-2 licence is for the source code only. The README Licence section (raw.githubusercontent.com/hromerovelo/fuga-id/main/README.md) says all contents of the Folkoteca Galega Research Corpus, including scores, are under the "FGRC Research Licence v1.0, which permits use for scientific research only". So the data licence is stated, custom, research-only: not permissive, not linked (3,434 mix lines move out of the permissive group).
- humdrum-data (github.com-0f536695) is a meta-repository of 44 repositories with their own licences, read from the local clones (data/raw/github.com/humdrum-data-repos@20261107/<repo>/LICENSE*). Of its 3,434 mix lines: CC BY 4.0 410 (jasonleeubc Cantopop-corpus 217, pl-wnifc humdrum-chopin-first-editions 193, Fryderyk Chopin Institute), CC BY-NC or BY-NC-SA 4.0 263 (craigsapp densmore, joplin, scarlatti, mozart, others; benory 1520s), CCARH MuseData licence (restricted) 124 (vivaldi, corelli), no licence file or statement 2,637.
- jaCappella: Hugging Face card says license "other" and a checkbox "use this dataset for non-commercial use ONLY" (huggingface.co/datasets/jaCappella/jaCappella): non-commercial, 0 mix lines.
- openhymnal.org: no site-level licence statement; the pages mention public-domain arrangements hymn by hymn: none stated at source level, not linked (764 lines).

## Second correction, after the cold audit (11-19): the linkable count is now 3,836 of 32,000 (see hackathon_dataset_link_1122.md). The Brazil MIT licence does not cover the gregobase/ folder (3,426 lines): GregoBase states CC0 for its transcriptions (origin documented by tools/scrape_chants.py in the repository) (gregobase.selapa.net/?page_id=2); Debussy images come from Gallica (BnF: non-commercial reuse free with citation, commercial reuse by licence), so Debussy is conditional; Brazil's other 8 lines are third-party (jgabc, Solesmes). Earlier figures 7,105 and 4,081 are withdrawn.
