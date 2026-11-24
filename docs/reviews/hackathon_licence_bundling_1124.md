# How to bundle the 22 sources by licence for the hackathon release (T208, written 2026-11-24T08:50Z)
Asked by Ruggero 2026-11-24 (via the Manager): "Hackathon: find the best way to aggregate all of the data licence wis[e]". So all 22 sources are placed, none is cut. I am not a lawyer: the sentences below are quoted from the licence files or pages, the rulings are Ruggero's. No email to anyone. Counts are lines of the 32,000-line real-source training set (src-mix-32k, data/datasets/src-mix-32k/mix_report.json); the earlier notes are hackathon_licences_1120.md and hackathon_dataset_link_1122.md.

## 1. Table of the 22 sources
Tier letters (corrected 11-24 after the cold audit, see section 6): A open (CC0, CC BY), B share-alike (CC BY-SA), C non-commercial, D custom terms, E unknown (nothing written).

| Source | Licence and where it is written | Lines | Tier |
|---|---|---|---|
| Brazil Gregorian Chants, GregoBase part (gregobase/gabc) | CC0. gregobase.selapa.net/?page_id=2: "All chant transcriptions are released under CC0 (a.k.a. Public Domain) license." The repository's own MIT file does not cover these files | 3,426 | A |
| Brazil Gregorian Chants, other folders | repository MIT file ("Copyright (c) 2025 Juan Oliveira"), but the 8 lines are probably third-party text | 8 | E (not shown to be ours to license) |
| humdrum-data: Cantopop corpus | CC BY 4.0, local LICENSE file in the repository | 217 | A |
| humdrum-data: Chopin first editions (Fryderyk Chopin Institute) | CC BY 4.0, LICENSE.txt: "License: https://creativecommons.org/licenses/by/4.0" | 193 | A |
| Debussy OMR Dataset | annotations and crops CC BY 4.0 (README); the dataset images come from Gallica, bnf.fr page (our 237 lines are renders of the MusicXML, not those scans): "La réutilisation non commerciale de ces contenus est libre et gratuite à condition de citer la source des contenus. La réutilisation commerciale de ces contenus est payante et fait l'objet d'une licence." | 237 | C (choice below) |
| MeasuringPolyphony (CC BY 3.0) and zenodo 5084914 (CC BY 4.0) | CC BY | 0 | A (not in the 32k set, so no lines) |
| austradmusic.au | CC BY-NC-SA 4.0 | 2,129 | C |
| zenodo 14692025 | CC BY-NC 4.0 | 3,435 | C |
| ChineseMusicScore | CC BY-NC-SA 4.0, LICENSE: "NonCommercial — You may not use the material for commercial purposes." | 145 | C |
| SEILSdataset | CC BY-NC-SA 4.0, LICENSE.txt | 6 | C |
| humdrum-data: NC repositories (craigsapp densmore, joplin, scarlatti, mozart, haydn (3 lines); benory 1520s) | CC BY-NC or BY-NC-SA 4.0, each repository's LICENSE; benory says to review individual scores | 263 | C |
| CoCoPops (Computational-Cognitive-Musicology-Lab, inside humdrum-data) | CC BY-NC 4.0, README Licence section: "Commercial use is not permitted without prior written permission from the authors." (first version of this note put it in E: wrong) | 360 | C |
| jaCappella (Hugging Face) | card: license "other", box "use this dataset for non-commercial use ONLY" | 0 | C |
| norbeck.nu abc | norbeck.nu/abc/AboutTunes.asp: all rights reserved, "May not be used for commercial purposes" | 3,435 | D |
| FUGA-ID, Folkoteca Galega | data under "FGRC Research Licence v1.0, which permits use for scientific research only" (README of the later GitHub version, raw.githubusercontent.com/hromerovelo/fuga-id/main/README.md). The Zenodo release we used (fuga-id-v1.0.0.zip) has no data licence in its README and its LICENSE is BSD-2 for the code, so for the file we hold the data licence is unstated; I apply the stricter later text | 3,434 | D |
| musicatradicional.imf.csic.es | home page: private, educational and research use without profit "provided that the data obtained is not altered or modified" | 2,114 | D (our conversion alters the data) |
| humdrum-data: CCARH MuseData (vivaldi, corelli) | LICENSE.txt: "MuseData files are made available only for the purpose of academic research" and "(3) ... this license does not authorize the use of the enclosed MuseData files in the production of derivative editions intended for commercial distribution" | 124 | D |
| openhymnal.org | no site-level licence; hymn by hymn | 764 | E |
| humdrum.org databases index | no licence statement; page warns "Due to copyright restrictions, not all of the following encoded..." | 3,434 | E |
| humdrum-data repositories with no licence file | no licence file; some files carry a copyright notice that restricts (below) | 2,637 | E (notice restricts for part) |
| abc.sourceforge NMD (Nottingham) | none on the pages (LICENSE file refused to our crawler by robots) | 2,646 | E |
| Ottoman-Sarki | none stated | 1,324 | E |
| Guqin-Dataset | none stated | 979 | E |
| iFolk (EA-Digifolk) | none stated | 688 | E |
| ArmTunes | none stated | 311 | E |
| fds-scores | none stated | 41 | E |
| SejongMusic | none stated | 10 | E |

Check of the sums: A 3,836 ; C 6,338 before benory moved out (5,978 + CoCoPops 360; haydn's 3 lines are inside the 263) ; D 9,107 ; E 12,482 (764 openhymnal + 11,718 none-stated or notice-restricted, including the 8 Brazil lines) ; Debussy 237 shown apart (kept with C until ruled) ; 3,836 + 6,338 + 9,107 + 237 + 12,482 = 32,000 (recomputed by the cold audit). Tier B (CC BY-SA alone) is empty: no source of the 22 uses it. Several C sources are BY-NC-SA, which carries a share-alike rule too (below).

## 2. Rules read from the licence texts
- CC BY 4.0 and CC0 allow copying and changing, also in a release under another licence, with credit for CC BY. Quote (CC BY 4.0, Cantopop LICENSE): "the Licensor hereby grants You a worldwide, royalty-free, non-sublicensable, non-exclusive, irrevocable license to ... reproduce and Share the Licensed Material, in whole or in part". Consequence: the data keeps its own licence and credit; it is not re-licensed to Apache-2.0.
- BY-NC-SA 4.0 (SEILS LICENSE.txt, Section 3(b)): "The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later, or a BY-NC-SA Compatible License." Consequence: a verbatim copy stays under the source licence (BY-NC-SA). The share-alike rule of 3(b) applies to adapted material that we share: our converted lines are probably adapted material, so they must be BY-NC-SA too. Either way they cannot sit under Apache-2.0 or MIT and cannot be commercial. Whether a model trained on them is such an "adaptation" is not settled in the text; I treat it as open.
- NonCommercial (same file): "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation." A free hackathon release is not commercial, but Apache-2.0 and MIT allow commercial use by anyone downstream, so a copy under those licences would give rights the source did not give.
- Custom terms (D): norbeck is "all rights reserved"; FGRC is "scientific research only"; the Spanish archive forbids altered data; MuseData forbids "teaching materials for commercial or non-commercial distribution". None allows a public copy. They stay link-only or in our own area.
- Per-file notices inside E (found by the audit, about 2,000 lines): Tasso 149 lines "All Rights Reserved"; liber-usualis 1,250 and bach 38 "Rights to all derivative electronic formats reserved" (Huron); shanahdt densmore 690 "Electronic Copyright 2000 David Huron"; Craig Sapp repositories. For these "none stated" is wrong: the notice restricts. They stay link-only; the tier is safe because it is the stricter one.
- Unknown (E): where nothing is written I say "unknown" and keep it link-only, as the Manager asked. Not written does not mean free to copy.
- Debussy, one reading: the 237 mix lines are engraved renders of the MusicXML annotations, not Gallica scans. By my own render rule (a render takes the tier of its source text) they are A (CC BY 4.0). Whether BnF's non-commercial reuse terms reach such renders is a legal judgement I cannot make; until Ruggero rules, I keep Debussy in C (the stricter), and the sums use C for it.
- Our rendering (images made from the music) is a new work but made from the source text; I treat it with the same tier as its source.

- BY-NC items (zenodo 14692025, benory, CoCoPops) are non-commercial only, not share-alike. In a mixed folder keep one licence file per source; never one licence file for the folder.

## 3. What each tier may hold, in a release with code under Apache-2.0 or MIT
| Tier | Lines (of 32,000) | Copy the data into the release | Derived lines and labels | Links only | CRASH / DHinfra rules |
|---|---|---|---|---|---|
| A open (CC0, CC BY) | 3,836 | yes, in a separate data folder with its own licence file and credits | yes, same licence and credit | not needed | allowed; open-licence data fits their baseline; shared group space is fine |
| B share-alike | 0 | would need a CC BY-SA data folder | same | - | describe the term first |
| C non-commercial | 6,326 (Debussy 237 kept with it until ruled) | no | no in the Apache/MIT part; yes as a separate BY-NC-SA folder that keeps the share-alike licence | yes | their policy asks that data with special terms is described first and may need prior approval; keep in our own project area, not in the shared group space |
| D custom terms | 9,107 | no | no | yes, to the source's own page | same as C, and the Spanish archive and FGRC may not allow altered copies at all |
| E unknown | 12,494 | no | no | link to the source page, no statement about its licence | describe as "licence not stated"; own area only |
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

## 6. Corrections after the cold audit of 11-24 (sonnet; full text ~/claude-code-config/supervisor/reviews/historical-omr-licence-audit-20261124.md)
Fixed above: CoCoPops moved from E to C (360 lines; C 6,338, E 12,482); haydn listed in the C row; FGRC quote now names its version; share-alike limited to what 3(b) says; per-file notices named for about 2,000 E lines; Debussy read as renders, held with C until ruled; BY-NC items marked NC not SA with one licence file per source. Option 2 and the recommendation do not change; ruling (c) now also covers notice-restricted lines (they stay link-only either way).
Not verified (the claims below rest on a web page I read once, or on no local licence text; no WebFetch was available to the auditor):
- web-only quotes: GregoBase CC0 page, norbeck.nu, musicatradicional.imf.csic.es, humdrum.org index, the Gallica terms on bnf.fr;
- no local licence text: zenodo 14692025, zenodo 5084914, austradmusic.au, NMD, the GitHub repositories with no licence file;
- legal readings, which are judgement: a model as an adaptation, a render inheriting its source's terms, Gallica reuse reaching renders, the EU research exception.
VERDICT: DRAFT, audited PASS WITH FIXES, fixes applied (22 of 22 sources placed; 3,836 of 32,000 lines clean to copy; rulings (a)-(c) are Ruggero's)

## 7. Recount corrections after the build and the second reader (11-24, see hackathon_release_recount_1124.md and hackathon_release_second_reader.md)
- The no-licence humdrum-data repositories hold 2,277 lines, not 2,637 (a typo; the E total 12,482 is right).
- Per-file notices cover only part of some repositories (files with the notice / files in the repository): Tasso 149/149, inventions 23/23, liber-usualis 39/39, bach-wtc 2/15, shanahdt densmore 74/690, liber-usualis-ddmal 0/1,211. The "about 2,000 lines" and the figures in section 2 (liber-usualis 1,250, bach 38, densmore 690) are withdrawn; the split rows are in release_build/table/sources.tsv. All stay link-only in tier E.
- CoCoPops is 327 lines; 33 lines come from the Star Wars Thematic Corpus (own readme, CC BY-NC 4.0). Tier C total unchanged, 6,338.
- austradmusic.au: licence CC BY-NC-SA 4.0 re-read on the site footer 2026-11-24T08:58Z (ops/probe.py), so it stays in C.

## 8. After the release cold audit (11-24): benory moves from C to E
All four benory scores used say "All Rights Reserved" and carry no licence line, so by the plain rule (nothing written, or a restricting notice) they are tier E, link-only, and data-nc/benory is removed. Current sums: A 3,836; C 6,326; D 9,107; E 12,494; Debussy 237; total 32,000. Where an earlier section says C 6,338 or E 12,482, this section replaces it. Debussy: the CC BY 4.0 label is for the dataset's labels; its hold in the non-commercial folder is an open legal ruling on Gallica terms. GregoBase CC0 re-read 2026-11-24T09:02:52Z (ops/probe.py, one request): the page says "All chant transcriptions are released under CC0 (a.k.a. Public Domain) license."
