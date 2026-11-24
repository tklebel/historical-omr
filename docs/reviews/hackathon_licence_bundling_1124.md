# How to bundle the 22 sources by licence for the hackathon release (T208, written 2026-11-24T08:50Z)
Asked by Ruggero 2026-11-24 (via the Manager): "Hackathon: find the best way to aggregate all of the data licence wis[e]". So all 22 sources are placed, none is cut. I am not a lawyer: the sentences below are quoted from the licence files or pages, the rulings are Ruggero's. No email to anyone. Counts are lines of the 32,000-line real-source training set (src-mix-32k, data/datasets/src-mix-32k/mix_report.json); the earlier notes are hackathon_licences_1120.md and hackathon_dataset_link_1122.md.

## 1. Table of the 22 sources
Tier letters: A open (CC0, CC BY), B share-alike (CC BY-SA), C non-commercial, D custom terms, E unknown (nothing written).

| Source | Licence and where it is written | Lines | Tier |
|---|---|---|---|
| Brazil Gregorian Chants, GregoBase part (gregobase/gabc) | CC0. gregobase.selapa.net/?page_id=2: "All chant transcriptions are released under CC0 (a.k.a. Public Domain) license." The repository's own MIT file does not cover these files | 3,426 | A |
| Brazil Gregorian Chants, other folders | repository MIT file ("Copyright (c) 2025 Juan Oliveira"), but the 8 lines are probably third-party text | 8 | E (not shown to be ours to license) |
| humdrum-data: Cantopop corpus | CC BY 4.0, local LICENSE file in the repository | 217 | A |
| humdrum-data: Chopin first editions (Fryderyk Chopin Institute) | CC BY 4.0, LICENSE.txt: "License: https://creativecommons.org/licenses/by/4.0" | 193 | A |
| Debussy OMR Dataset | annotations and crops CC BY 4.0 (README); images come from Gallica, bnf.fr page: "La réutilisation non commerciale de ces contenus est libre et gratuite à condition de citer la source des contenus. La réutilisation commerciale de ces contenus est payante et fait l'objet d'une licence." | 237 | A for labels, C for images |
| MeasuringPolyphony (CC BY 3.0) and zenodo 5084914 (CC BY 4.0) | CC BY | 0 | A (not in the 32k set, so no lines) |
| austradmusic.au | CC BY-NC-SA 4.0 | 2,129 | C |
| zenodo 14692025 | CC BY-NC 4.0 | 3,435 | C |
| ChineseMusicScore | CC BY-NC-SA 4.0, LICENSE: "NonCommercial — You may not use the material for commercial purposes." | 145 | C |
| SEILSdataset | CC BY-NC-SA 4.0, LICENSE.txt | 6 | C |
| humdrum-data: NC repositories (craigsapp densmore, joplin, scarlatti, mozart; benory 1520s) | CC BY-NC or BY-NC-SA 4.0, each repository's LICENSE | 263 | C |
| jaCappella (Hugging Face) | card: license "other", box "use this dataset for non-commercial use ONLY" | 0 | C |
| norbeck.nu abc | norbeck.nu/abc/AboutTunes.asp: all rights reserved, "May not be used for commercial purposes" | 3,435 | D |
| FUGA-ID, Folkoteca Galega | data under "FGRC Research Licence v1.0, which permits use for scientific research only" (README); BSD-2 covers only the code | 3,434 | D |
| musicatradicional.imf.csic.es | home page: private, educational and research use without profit "provided that the data obtained is not altered or modified" | 2,114 | D (our conversion alters the data) |
| humdrum-data: CCARH MuseData (vivaldi, corelli) | LICENSE.txt: "MuseData files are made available only for the purpose of academic research" and "(3) ... this license does not authorize the use of the enclosed MuseData files in the production of derivative editions intended for commercial distribution" | 124 | D |
| openhymnal.org | no site-level licence; hymn by hymn | 764 | E |
| humdrum.org databases index | none stated; page warns "Due to copyright restrictions, not all of the following encoded..." | 3,434 | E |
| humdrum-data repositories with no licence file | none | 2,637 | E |
| abc.sourceforge NMD (Nottingham) | none on the pages (LICENSE file refused to our crawler by robots) | 2,646 | E |
| Ottoman-Sarki | none stated | 1,324 | E |
| Guqin-Dataset | none stated | 979 | E |
| iFolk (EA-Digifolk) | none stated | 688 | E |
| ArmTunes | none stated | 311 | E |
| fds-scores | none stated | 41 | E |
| SejongMusic | none stated | 10 | E |

Check of the sums: A 3,836 (+ 237 Debussy labels) ; C 5,978 ; D 9,107 ; E 764 + 12,078 (this includes the 8 Brazil lines) ; Debussy 237 ; 3,836 + 5,978 + 9,107 + 237 + 764 + 12,078 = 32,000. Tier B (CC BY-SA alone) is empty: no source of the 22 uses it. Several C sources are BY-NC-SA, which carries a share-alike rule too (below).

## 2. Rules read from the licence texts
- CC BY 4.0 and CC0 allow copying and changing, also in a release under another licence, with credit for CC BY. Quote (CC BY 4.0, Cantopop LICENSE): "the Licensor hereby grants You a worldwide, royalty-free, non-sublicensable, non-exclusive, irrevocable license to ... reproduce and Share the Licensed Material, in whole or in part". Consequence: the data keeps its own licence and credit; it is not re-licensed to Apache-2.0.
- BY-NC-SA 4.0 (SEILS LICENSE.txt, Section 3(b)): "The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later, or a BY-NC-SA Compatible License." Consequence: any copy or changed copy (our converted lines, probably) of these sources must itself be BY-NC-SA, so it cannot sit under Apache-2.0 or MIT, and it cannot be commercial. Whether a model trained on them is such an "adaptation" is not settled in the text; I treat it as open.
- NonCommercial (same file): "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation." A free hackathon release is not commercial, but Apache-2.0 and MIT allow commercial use by anyone downstream, so a copy under those licences would give rights the source did not give.
- Custom terms (D): norbeck is "all rights reserved"; FGRC is "scientific research only"; the Spanish archive forbids altered data; MuseData forbids "teaching materials for commercial or non-commercial distribution". None allows a public copy. They stay link-only or in our own area.
- Unknown (E): where nothing is written I say "unknown" and keep it link-only, as the Manager asked. Not written does not mean free to copy.
- Our rendering (images made from the music) is a new work but made from the source text; I treat it with the same tier as its source.

## 3. What each tier may hold, in a release with code under Apache-2.0 or MIT
| Tier | Lines (of 32,000) | Copy the data into the release | Derived lines and labels | Links only | CRASH / DHinfra rules |
|---|---|---|---|---|---|
| A open (CC0, CC BY) | 3,836 (+237 Debussy labels) | yes, in a separate data folder with its own licence file and credits | yes, same licence and credit | not needed | allowed; open-licence data fits their baseline; shared group space is fine |
| B share-alike | 0 | would need a CC BY-SA data folder | same | - | describe the term first |
| C non-commercial | 5,978 | no | no in the Apache/MIT part; yes as a separate BY-NC-SA folder that keeps the share-alike licence | yes | their policy asks that data with special terms is described first and may need prior approval; keep in our own project area, not in the shared group space |
| D custom terms | 9,107 | no | no | yes, to the source's own page | same as C, and the Spanish archive and FGRC may not allow altered copies at all |
| E unknown | 12,842 | no | no | link to the source page, no statement about its licence | describe as "licence not stated"; own area only |
The Test project on DHinfra needs none of this: the smoke job reads only synthetic OLiMPiC lines (recipe scratch-v1c-train8000). So the Test request carries no third-party data and no licence question, as Ruggero wanted.

## 4. Which tier feeds which model (my plan)
- The format study for the hackathon (all four output formats, F2 at 8,000 lines and F3 at 256,000 steps) trains on synthetic OLiMPiC lines only. OLiMPiC code is MIT; these models need no tier. They can be released under Apache-2.0 with the code.
- The real-source training (src-mix-32k, not yet run) uses A, C, D, E lines together. The saved model from it is then not clean. Choice below.
- MuSViT weights are CC BY-NC-SA 4.0: shown in the demo, never released by us.
- A real-source model trained on tier A only would have 3,836 lines (12.0%); it is the only version that could carry Apache-2.0.

## 5. Three options
1. Open tier only (strict). Release: code (Apache-2.0), tier A data copied with its own licence, per-source table. All other sources: link plus a script that rebuilds the lines on the user's side. Real-source model: trained on tier A only (3,836 lines) for the release; a bigger one stays internal. Consequence: clean for anyone, but the real-source part is small (12%).
2. Tiered release (recommended). Same as 1, plus: tier C lines in a separate folder or link under BY-NC-SA with the share-alike rule stated, tier D and E link-only with the "unknown" label, the table published. Saved models: the format-study models (synthetic) under Apache-2.0; the real-source model released as research-only with the list of tiers it saw, or not released. Consequence: uses all 22 sources in the story (as Ruggero asked), keeps each source's own terms, nothing unknown is copied. The open question is whether a trained model counts as a copy of NC-SA data; if that is unclear it stays research-only.
3. Everything in our own area, research exception only (EU text-and-data-mining for research, 2026-10-09). Release: code and the table only; no data copied, no real-source model. Consequence: no licence risk at all, but the hackathon gets no dataset to download, and the other teams cannot reproduce the real-source run.

Recommendation: option 2. It follows his words (aggregate all the data, licence by licence), copies only what is written as free, and says "unknown" without guessing. Decisions for Ruggero: (a) may tier C (non-commercial) lines be shared in a separate BY-NC-SA folder at all; (b) is the real-source model released as research-only, or kept internal; (c) may "unknown" sources be linked in the table (the Manager's earlier rule says link-only).
Limits: one reader per source, no lawyer; Gallica terms read on bnf.fr, not gallica.bnf.fr (host walled); the line counts are of the 32k mix, not of the full built set (92,024 usable lines); the two equal 3,434 counts for humdrum.org and humdrum-data are as recorded in the 11-19 notes and were not recounted today.
VERDICT: DRAFT (22 of 22 sources placed in a tier; 3,836 of 32,000 lines are clean to copy; rulings (a)-(c) are Ruggero's)
