# Final dataset list — frozen 2026-10-11

This is the list of what trains the model, what checks it, and what was rejected. It was frozen on 2026-10-11 from:
- `registry/sweep/ground_truth.jsonl` (50 rows);
- `registry/sources/*.yaml` (27 rows);
- `registry/group_*.jsonl`;
- `docs/PLAN_v2.md`.

A source may be added after the freeze only through a new dated section at the bottom of this file, with its reason.

**Not searched.** `registry/grid_empty.tsv` lists 2,356 country × kind slots with no source found. In 2,068 of them, the country was searched in general but that kind of source was never looked for specifically. A source in an unsearched slot is not on this list because nobody has looked for it yet. That is not a decision that it does not exist.

How to read the columns:
- **Pages.** For sources with transcriptions, this is the number of page images. For scan libraries, it is ITEMS (scores or volumes), as measured by each source's search API on 2026-10-10. The page count is unknown until download. "?" means not counted.
- **Exact.** "yes" means a human transcription of that very page image exists. "other ed." means a transcription exists, but of a different edition of the work, not this scan. "no" means nothing.
- **Access.** "now" means downloadable today without asking anyone. "access" means it needs a sign-up approval, an e-mail to the owner, or a dump. "none" means no download route was found.
- **Licence.** As read at the source. "not read" means nobody has read it yet. Each licence is re-read before download, and non-commercial licences are kept as non-commercial.

## 1. Training: clean symbolic scores (rendered to synthetic pages, then aged)

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| PDMX (MuseScore public-domain/CC scores) | ~250k scores (to recount) | rendered | now | not read |
| OpenScore Lieder + String Quartets corpora | 1,462 + 196 listed scores | rendered | now | CC0 |
| KernScores / Humdrum repos (incl. Polish Heritage) | ? | rendered | now | per collection |
| Mutopia | ? | rendered | now | not read |
| RISM incipits (monthly dump, 568 MB, downloaded) | incipits | rendered | now | not read |
| GregoBase gabc, CantusCorpus, Liber Usualis gabc | ? | rendered | now | not read |
| Josquin Research Project, DCML corpora | ? | rendered | now | varies |
| Existing synthetic sets: GrandStaff/Camera-GrandStaff, FP-GrandStaff (688 pages), OLiMPiC synthetic | 688 + ? | yes (synthetic) | now | MIT / MIT / CC BY-SA 4.0 |
| PrIMuS / Camera-PrIMuS | ? | yes (synthetic) | access (manual approval) | CC-BY-NC-4.0 |

## 2. Training: real scans with an exact transcription

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| MusiCorpus (minus its 319-page test split) | 1,309 | yes | now (15.1 GB zip) | CC BY-NC-SA 4.0 |
| PRAIG SMB, Sheet Music Benchmark (minus test) | 685 | yes | access (requested 2026-10-10, pending) | CC-BY-NC-4.0 |
| JAZZMUS real lead sheets | 163 | yes | access (manual approval) | CC-BY-NC-4.0 |
| AMNLT chant: Einsiedeln, Salzinnes, Solesmes | ? (staff-level) | yes | access (manual approval) | not shown |
| Cantus Ultimus / Neon Salzinnes MEI on IIIF | ? | yes | now (MEI download not yet confirmed) | not read |
| SEILS / Il Lauro Secco (mensural print) | 151 | yes | none (GT paper on Zenodo 3527868) | not stated |
| Capitan b59-850 (mensural manuscript) | 100 | yes | none | not stated |
| Guatemala choirbook OMR pages | 383 | yes | none | not stated |
| BNE printed polyphony books | 1,006 | yes | none | not stated |
| Zaragoza mensural manuscripts | 172 | yes | none | not stated |
| FMT-C / FMT-M (Fondo de Música Tradicional) | 86 + 205 | yes | none | not found |
| SMT++ Mozarteum pages | 101 | yes | access (on request) | not stated |

Rows with Access "none" are kept on the list. We e-mail the owners only through Ruggero (see the end of this file).

## 3. Training: real scans matched to an existing transcription of the same edition

These are aligned per system and kept only if the checker passes, as section 3 of the plan says.

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| OpenScore Lieder ↔ its IMSLP source scans | 576 scans (pages not counted) | yes, scan-level | access (IMSLP id→page lookup is disallowed by robots; needs a dump or IMSLP's permission) | CC0 |
| OpenScore String Quartets ↔ IMSLP scans | 174 scans | yes, scan-level | access (same) | CC0 |
| Freischütz Digital / Beethovens Werkstatt / DME (Edirom MEI) | ? | yes if zones exist (not seen) | access / now | not read |
| Lost Voices / Du Chemin, Gesualdo Online | ? | yes, not page-aligned | now | not read |
| KernScores, Guatemala symbolic corpus, Josquin | ? | other ed. | now | various / CC-BY-4.0 |

## 4. Training without labels: unlabelled real scans (machine transcriptions from a panel of existing OMR models, plus encoder pretraining)

These are page estimates, taken from `registry/places.jsonl` and built by `registry/build_places.py`. They are not downloaded or counted pages. For most places the estimate is the item count from the place's own API × the median page count of 3-10 sampled IIIF manifests; each row's basis says which. Pages that already have a transcription are subtracted (they are in sections 2-3). Dataset hosts are excluded (DeepScores v2 255,385 rendered pages; the HF IMSLP-piano set, 39,908 rows), because they are not library scans.

**Totals, 2026-10-11 (scan-only pages, rough estimates):**
- **Downloadable now: ~4.60M pages over 56 places with an estimate.**
- **Needs access: ~17.23M pages over 14 places.** 15.96M of these are IMSLP alone (its own published counter, not verified by us).
- **Walled to scripts (not used): ~0.48M pages over 15 places.**
- **Not added: RISM Digital Center IIIF, ~9.98M.** Its manifests mostly point at the same libraries' scans (BSB part-books among the 3 sampled), so adding it would double count. Its estimate also rests on a median of n=3 manifests.
- **Not estimated:** 83 downloadable-now, 70 needs-access and 79 walled places have no page estimate yet. So the totals are lower bounds on what exists.

The report of 2026-10-10 20:35Z said ~4.80M downloadable now. The difference (~0.2M) comes from removing the two dataset hosts above and from later registry corrections.

Largest 30 places (the rest of section 4's places hold ~0.36M downloadable now, ~0.05M needs-access and ~0.09M walled pages):

| Place (host) | Est. pages | Status | Basis |
|---|---|---|---|
| IMSLP (imslp.org) | 15,962,216 | needs_access | IMSLP's own published counter: 15,962,564+ pages over 886,291 scores (=18.0 pages/score, computed). Not independently verified: the PDFs are under /im |
| RISM Digital Center - IIIF manifests (iiif.rism.digital) | 9,976,092 | usable_now (overlap, not in total) | 1: RISM Online search API (Accept: application/ld+json) totalItems=88,284 for fq=has-iiif:true (all RISM sources total 1,631,160; has-digitization:tru |
| BSB / MDZ (Bavarian State Library) music (api.digitale-sammlungen.de) | 854,784 | usable_now | count = DDB provider facet for Bayerische Staatsbibliothek within objecttype 'Noten (Musik)' AND digitalisat:true (DDB-side count, not an MDZ count; M |
| SBB Berlin - Musiknoten set (digital.staatsbibliothek-berlin.de) | 741,735 | usable_now | count = completeListSize for OAI set 'musiknoten' (sets 'musik' 49647 and 'musikdrucke' 8941 also exist; 'musik' includes writings on music). pages =  |
| Polona (National Library of Poland) - Nuty (polona.pl) | 481,701 | usable_now | count = category facet 'Nuty' of the empty-query search (the search ignored all filter parameters I tried, so no filtered totalElements; facet value i |
| NB Norway (National Library) - noter (api.nb.no) | 458,607 | needs_access | count = page.totalElements with mediatype:noter AND digital:Ja (all noter incl. non-digital: 76627). pages = median canvases of 4 IIIF manifests (api. |
| e-rara (Swiss prints) (e-rara.ch) | 399,330 | needs_access | method 1: OAI-PMH set notated_music completeListSize=1377; 5 IIIF manifests (https://www.e-rara.ch/i3f/v20/<id>/manifest) have 16, 12, 431, 486, 290 c |
| Moravian Library Kramerius (kramerius.mzk.cz) | 370,874 | usable_now | 1: Kramerius v7 Solr API, model:sheetmusic numFound=7252; stats on count_page gives sum=370874 over the 7227 items that have a page count (25 missing; |
| Gallica (BnF) (gallica.bnf.fr) | 336,408 | walled | RISM lower bound (digitised RISM sources × median extent) |
| BLB Karlsruhe (digital.blb-karlsruhe.de) | 295,328 | usable_now | method 1: OAI-PMH set Musikalien completeListSize=13424; 5 IIIF manifests (https://digital.blb-karlsruhe.de/i3f/v20/<id>/manifest) have 32, 22, 60, 20 |
| SLUB Dresden - music set (digital.slub-dresden.de) | 284,976 | usable_now | count = completeListSize in the OAI resumptionToken for set 'music'. pages = median canvases of 5 IIIF manifests at https://iiif.slub-dresden.de/iiif/ |
| Wikimedia Commons: Category:Sheet music (+Musical manuscript (commons.wikimedia.org) | 248,348 | usable_now | 1: search API deepcategory:"Sheet music" totalhits=248348 files (the API warned "Deep category query returned too many categories. Only a subset of ca |
| DIAMM (medieval music images) (diamm.ac.uk) | 190,814 | needs_access | count = types.sources_with_images in the JSON search (4644 catalogued sources total). pages = median canvases of 5 IIIF v3 manifests (/sources/{pk}/ma |
| Herzogin Anna Amalia Bibliothek Digitale Sammlungen (Klassik (haab-digital.klassik-stiftung.de) | 154,284 | usable_now | 1: Goobi viewer collection API, DOCSTRCT 'MusicSupplies' (Musikalie) containedWorks=5934; manifests of 5 random items from that collection opened (10, |
| Czech Digital Library (Kramerius aggregator) - Moravian Libr (digitalniknihovna.cz) | 116,743 | usable_now | 1: Kramerius v7 search API of the Moravian Library (MZK) answers model:sheetmusic with numFound=7252; accessibility facet public=2432, private=4737; S |
| Internet Archive - subject 'sheet music' (texts) (archive.org) | 114,688 | usable_now | count x median imagecount. imagecount (from advancedsearch fl[]=imagecount) read for 146 of 300 items taken from id-sorted result pages 1, 40, 80; med |
| Europeana - music notation records with media (api.europeana.eu) | 91,362 | usable_now | count x median canvases in iiif.europeana.eu manifests of 10 records (5 from relevance ranks 100-900, 5 one each from BSB, Greek music library, Estens |
| Museo internazionale e biblioteca della musica, Bologna (Cat (bibliotecamusica.it) | 83,448 | usable_now | RISM lower bound (digitised RISM sources × median extent) |
| Landesarchiv Baden-Wuerttemberg - online finding aids (landesarchiv-bw.de) | 76,106 | needs_access | RISM lower bound (digitised RISM sources × median extent) |
| orka.bibliothek.uni-kassel.de (orka.bibliothek.uni-kassel.de) | 73,150 | usable_now | 1: Goobi viewer collection list shows 'Sheet music and music-related texts (950)' (DC:musikalien). IIIF manifests (/viewer/api/v1/records/<id>/manifes |
| F-TEMPO (Full-Text searching of Early Music Prints Online) (f-tempo.org) | 64,000 | usable_now | 2: the search interface (search.f-tempo.org) states 'content-based search to about 32,000 pages from just under 200 of these books [GB-Lbl]' and 'Sinc |
| University of Washington Libraries Digital Collections (CONT (cdm16786.contentdm.oclc.org) | 63,180 | usable_now | method 1: CONTENTdm search API with a broad any-word term: collection mm (Music Library Digital Scores) totalResults=260 compound objects, collection  |
| e-manuscripta (e-manuscripta.ch) | 55,518 | needs_access | method 1: OAI-PMH set noten completeListSize=1461; 5 IIIF manifests (https://www.e-manuscripta.ch/i3f/v20/<id>/manifest) have 12, 153, 728, 38, 15 can |
| Digital Library of the National Museum in Krakow (dLibra) (dlibra.mnk.pl) | 52,722 | walled | RISM lower bound (digitised RISM sources × median extent) |
| Kramerius, Jihoceska vedecka knihovna (South Bohemian Resear (kramerius.cbvk.cz) | 49,190 | usable_now | 1: Kramerius v7 Solr API, model:sheetmusic numFound=851; stats on count_page returns sum=49190 (min 2, max 862, mean 57.8); median of 5 sampled items  |
| Digital Bodleian (digital.bodleian.ox.ac.uk) | 40,000 | usable_now | 2: collection page What is the Score at the Bodleian says "Over 4,000 scores were digitized and described" (mid-Victorian sheet music, mostly piano);  |
| University of North Texas Digital Library - Music Collection (digital.library.unt.edu) | 37,995 | usable_now | 1: OAI-PMH ListRecords set collection:VRBR (Virtual Music Rare Book Room) returned 360 complete records (no resumptionToken), of which 255 have dc:typ |
| Memoria Digital de Catalunya (MDC/CSUC) (mdc.csuc.cat) | 37,416 | usable_now | method 1: CONTENTdm search API per music collection (broad-word query, so lower bounds): partiturBC (Partitures, Biblioteca de Catalunya) 605, musicat |
| TU Darmstadt ULB - Digitale Sammlungen, Musikalien (tudigit.ulb.tu-darmstadt.de) | 36,581 | usable_now | RISM lower bound (digitised RISM sources × median extent) |
| Bruckner Online (Oesterreichische Akademie der Wissenschafte (bruckner-online.at) | 36,500 | needs_access | 2: own-site statement, pages not items, no multiplication: "Musik-Handschriften 31.000 Farbdigitalisate in hoher Qualität von über 700 Autographen und |

Exact transcription: none for these pages. Licence: per item. Public-domain items only, filtered by each item's rights field before download. The item counts in the first version of this section (e.g. SLUB 17,811 OAI records) are in each row's basis above.

## 5. Never trains: calibration (measures our automatic checkers)

Per guarantee G7 of the plan, these sets are only used to measure the checkers.

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| OLiMPiC scanned (dev + test) | ? (systems) | yes | now | CC BY-SA 4.0 |
| OSSQ-OMR scans | ? | yes | none (not yet published) | CC0 source |
| CollabScore, Winterreise, BPSD, DDMAL MEI | ? | yes | not yet probed | not read |
| A held-out share of MusiCorpus and Polish Heritage pages | split at ingest | yes | — | as above |

## 6. Never trains: sealed test sets (scored once per model)

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| Polish scores (PRAIG 117 / btrkeks 112) | 112 on disk | yes | now (downloaded) | non-commercial form |
| OpenScore Lieder camera pages (Legato eval) | 64 | yes | downloaded | CC-BY-4.0 |
| OpenScore String Quartets camera pages | 252 | yes | downloaded | CC-BY-4.0 |
| IMSLP piano pages (Legato eval) | 32 | yes, but private | none (the answers are not public) | CC-BY-4.0 images |
| MusiCorpus test split | 319 | yes | now | CC BY-NC-SA 4.0 |
| SMB test split | part of 685 | yes | access | CC-BY-NC-4.0 |

## 7. Rejected

| Source | Why |
|---|---|
| AudioLabs measure boxes (940 pages) | Bar boxes only, no notes. |
| DeepScoresV2 (255,385 pages), DeepScores v1 | Symbol boxes on rendered pages. Not page transcriptions; our own renders cover the same ground. |
| DoReMi (6,400 pages) | Rendered, boxes. Same reason. |
| MUSCIMA++ (140 pages) | A symbol graph, not a score; modern handwriting with staff lines removed. |
| HOMUS, Capitan symbols, Universal Music Symbol Collection, Byzantine neume classification | Isolated symbols, not pages. |
| Baro single-stave | Source page returns 404; very small. |
| Beethoven-Haus archive, Bach digital | No transcription pairing; Bach digital is walled to scripts. |
| Neuma, Global Chant Database, Essen, The Session, When in Rome, ASAP, DadaGP | No page images. ASAP and DadaGP do not fit as notation sources either. |
| Jianpu sets, OrpheusNet, byzantine-chant-ocr | Different notation system; out of scope. |
| VWML, Hymnary, Finna, Library Hub, BASE, FBC | Walled to scripts; not going through anti-bot walls. |
| zzsi/openscore, zzsi/deep-scores-v2 mirrors | Duplicates of sources already listed. |
| btrkeks/transcoda zero-shot model repo | A model, not data (used only as a competitor). |

## Needs Ruggero (access only he can request)
- **"access" rows from manual-approval gates:** SMB, JAZZMUS, AMNLT and PrIMuS. The SMB request was filed on 2026-10-10 and is pending.
- **"none" rows:** an e-mail to the authors (PRAIG/Alicante for the mensural sets, IMF-CSIC for FMT, Mozarteum, ETH Library).
- **IMSLP:** joining the mirror program, or asking for a dump.
