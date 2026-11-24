# Hackathon release layout, PLAN ONLY (written for D-2026-11-24-f; nothing is uploaded, nothing is built)
Rules in force: no upload anywhere (no Hugging Face); the NC folder never goes into the shared CRASH/DHinfra group space; no real-source model leaves our area until Ruggero rules (b); Debussy held with non-commercial; benory scores checked one by one before they enter the NC folder. Counts: docs/reviews/hackathon_licence_bundling_1124.md.

## Folders
```
release/
  LICENSE                    Apache-2.0 (code, configs, synthetic-line format models' small result files)
  README.md                  what is here, what is not, how to rebuild the lines yourself
  code/                      training, decoding, scoring scripts (ours, Apache-2.0); frozen scoring script copied as is
  format-study/              result tables of the four output formats (synthetic OLiMPiC lines), model cards
  data-open/                 tier A only, copied: 3,836 lines
    gregobase-cc0/           LICENSE = CC0 text; CREDITS.md (GregoBase, gregobase.selapa.net)
    cantopop-ccby/           LICENSE = CC BY 4.0 text; CREDITS.md (Jason Lee, UBC)
    chopin-ccby/             LICENSE = CC BY 4.0 text; CREDITS.md (Fryderyk Chopin Institute)
  data-nc/                   tier C, copied, OUTSIDE the Apache part: 6,338 lines (+ Debussy 237 held here)
    README-NC.md             "These folders are NOT Apache-2.0. Non-commercial. Share-alike where marked."
    <one folder per source>  its own LICENSE file (BY-NC, BY-NC-SA 4.0 or the source's own text), its own CREDITS.md,
                             and a CHANGES.md saying what we changed (we converted to LMX/kern lines)
    austradmusic/ zenodo-14692025/ chinesemusicscore/ seils/ cocopops/ starwars-thematic-corpus/ humdrum-nc-repos/ (densmore, joplin, scarlatti, mozart, haydn) debussy/   (benory removed 11-24: tier E, link-only)
  table/                     sources.tsv and sources.md (columns below); no data
  rebuild/                   scripts that fetch a linked source from its own page and build the lines on the user's side
```
Not in the release: real-source model files (open point b); tier D data (custom terms: link to the source page only); tier E data (link only).

## Folder rules
- One licence file per source folder, never one for a mixed folder. A folder never holds sources of two licences.
- Share-alike (BY-NC-SA sources: austradmusic, chinesemusicscore, seils, some humdrum NC repositories): our converted lines are probably adapted material (section 3(b)), so they carry BY-NC-SA 4.0 and say so in CHANGES.md. BY-NC sources (zenodo 14692025, cocopops, benory) carry BY-NC.
- benory: each score checked against the repository's own note ("review individual scores") before it is copied; scores that fail stay link-only. Debussy: held in data-nc with the line "our lines are renders of the MusicXML; whether BnF's non-commercial reuse terms reach renders is a legal judgement, not decided".
- Credit text per source taken from its own README or licence file; CC BY and CC0 credit lines checked against the file (no paraphrase).
- Placement: data-nc is built and kept in our own project area only. It is not copied into any shared CRASH/DHinfra group space, and not into the open data folder.

## Table columns (table/sources.tsv)
source_id, name, home_page_url, licence_label, licence_text_where_written (url or file path), quote (the sentence), lines_in_src_mix_32k, tier (A/C/D/E), what_the_release_holds (copied / copied-in-NC-folder / link-only), notice_note, verified_how (local file / web page read once / not verified), credit_line.
licence_label values: the licence name for A and C; "custom terms: see source page" for D; "licence not stated" for E; "notice restricts" where a per-file notice restricts (Tasso, liber-usualis, bach, shanahdt densmore, Craig Sapp lines); "mixed: see per-folder licence" for openhymnal.

## Steps (to do, in this order; none done)
1. Build the table from the bundling note and the per-source files (about 25 rows). Write by hand, check numbers against mix_report.json.
2. benory check, score by score. 3. Collect licence texts into the folders (copies of the local LICENSE files; for web-only sources save the page text and the date read). 4. Credit files. 5. A second reader checks every quote and the sums. 6. Ruggero reads the README and the table. 7. Only then, a copy step, run by the Manager (no session uploads).
Time: steps 1-5 need about one working day of a sonnet worker plus my check; they fit before the freeze of 11-29. The hackathon is 11-30; the prerecorded-output freeze is 11-29 (hackathon_plan_1111.md). I have no other written release date; the Manager should confirm the day the folder is shown or shared.

## Update 11-24 (cold audit of the build)
benory is tier E (all four scores 'All Rights Reserved'), no folder. Sums now: A 3,836, C 6,326, D 9,107, E 12,494, Debussy 237 = 32,000. Licence extracts are named LICENSE-NOTE.txt with the legal-code URL; open folders have CHANGES.md; GregoBase CC0 re-read 2026-11-24T09:02:52Z.

## Update 2026-11-24T09:37:01Z: scanned pages, machine transcriptions and models (Fable's reading, D-2026-11-24-h amendment, via the Manager; from memory, not web-checked)
- New folder plan (nothing built): release/scan-pages/ and release/scan-pages-nc/, with table/scan_pages.tsv. Columns: library, item_id, page, link, rights_string, who_set_the_mark (library, the Archive's scanning centre, uploader, unknown), library_terms_quote, tier, transcription_licence, transcription_label.
- A transcription is released with the licence of the page it comes from, not of the training set: a CC BY-SA or mixed training set does not make it share-alike (output comes from the scan). Public Domain Mark pages with the mark set by the library: transcription CC0, with library, identifier, page, link and the label "machine transcription, unchecked, model version". Internet Archive pages: the mark counts only where a library or the Archive's scanning centre set it (column who_set_the_mark); uploader-set marks are held. BY-NC-SA and BY-NC scans: transcription in the non-commercial folder under the same licence. MZK "public" is an access setting, not a licence: held until its written conditions are quoted; the 6,318 pages with no text are link-only. The Public Domain Mark is a label, not a licence.
- Models (correction from Fable): the reader weights are not automatically Apache-2.0. OLiMPiC data are CC BY-SA, so the reader weights are released under CC BY-SA 4.0 and the code under MIT, until the legal office says otherwise (Zeus itself is released CC BY-SA). Recall test once on the reader model (row T160).
- Checked 11-24: the 8,000 synthetic lines (data/datasets/scratch-v1c-train8000/train.jsonl) are all OLiMPiC synthetic lines (8,000 of 8,000 have an image path under olimpic-synthetic; ids samples/<score>/p<page>-s<system>): no PDMX score in them, so no PDMX licence class (no NC or ND). OLiMPiC data licence, data/raw/git/olimpic-icdar24/README.md line 124: "Datasets are available under CC BY-SA license." (list: OLiMPiC synthetic, OLiMPiC scanned, GrandStaff-LMX added files); line 130: "The trained Zeus model is available under CC BY-SA license". The underlying OpenScore Lieder terms were not read here. The lindat LICENSE file in data/raw is only the repository's deposit licence, not the data licence.

## Update (T174, Manager's conservative rule): Internet Archive scan pages in the open tier
Only the 590 items with a contributor or sponsor set count as library-set: 14,131 pages; without the 3,308 non-commercial ones (tier C), 10,823 pages, of which 1,406 carry a licence-grade mark (Public Domain Mark, CC0, CC public-domain dedication, CC BY 4.0) and 9,354 rest on a library statement or a NOT_IN_COPYRIGHT status flag (candidate, held until read). The 341 institutional-uploader items (5,559 pages) and the 100,024 uploader pages are held. Table columns for scan pages: library, item_id, page, link, rights_string, who_set_the_mark (contributor/sponsor, institutional uploader, uploader), library_terms_quote, tier, transcription_licence (none: no machine transcription exists). Full table: docs/reviews/scan_pages_tiers_1124.md.
