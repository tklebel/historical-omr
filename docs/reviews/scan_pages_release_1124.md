# Scanned music pages for release, as held and listed (2026-11-24)

Status: DRAFT. Read-only measurement for Ruggero's question ("the thousands of pages with no scansione yet, like we had 200k"). I read the question as: page images of music scores that we hold or have listed and that have no transcription yet, to be released as an unlabelled image collection. Nothing was uploaded or fetched except two terms-page requests (section 4). Scratch scripts and logs: /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p1.py, p1.log, p2.py, p3.py, p4.py, p5.py.

Each number says where it came from. "Not measured" means I did not measure it.

## Summary

- Pool file data/pools/scans.jsonl: 240,378 rows (bsb_mdz 72,594; internet_archive 75,959; mzk-kramerius 91,520; slub-oai 305), 239,174 distinct sha. Every distinct sha has a file in data/store: 239,174 of 239,174 present, 0 missing (os.stat on every sha, /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p1.py). Bytes of those files: 82,211,806,511 (82.2 GB).
- Surprise: data/store holds 333,503 page images (109,969,128,001 bytes). 94,329 of them (27,757,321,490 bytes) are not in scans.jsonl: bsb_mdz 47,607, internet_archive 43,755, mzk-kramerius 2,967 (/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p3.py, p4.py). scans.jsonl was last written 2026-10-16 12:59 (ls -l), so it is older than these downloads. The 2,967 MZK files carry the same rights string as pool pages but belong to books excluded from the pool as eval-set books (STATE_ARCHIVE.md:1022 says 2,968 dropped; I counted 2,967 files; the difference of 1 is not explained). Do not release those.
- So the pages we hold with no transcription: 240,378 rows in the pool (239,174 files), or 334,707 rows / 333,503 files if the 94,329 newer images are added (of which 2,967 should stay out).
- The image sets with labels are separate and small (section 1b).
- "200k": I cannot find any earlier note that counted 200k scan pages. The scan pool is 240,378. The only 200,000 in the notes is the size of rendered training sets of other systems (section 3).
- Tier by pool rows: A (open or public domain, free terms) 112,510 + 1,598 with attribution or share-alike conditions; C (non-commercial) 34,750; E (unknown terms) 91,520. Details in section 4.

## 1. Held on disk

### 1a. Pool pages (data/pools/scans.jsonl, files in data/store)

Source: /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p1.log. Presence checked for every sha, not a sample. Resolution and format come from a random sample of 300 files per library (PIL, seed 0): a sample, not all files. All 1,200 sampled files opened as JPEG. Sampled maximum side is 1,500 px in every library (the downloads were taken at reduced size, see DECISIONS.md:25 and the MZK image_url ending in !1500,1500).

| library | rows | items | distinct sha | duplicate rows (same sha) | files present | missing | bytes | width x height median (min to max), sample of 300 | format |
|---|---|---|---|---|---|---|---|---|---|
| bsb_mdz | 72,594 | 1,152 | 71,838 | 756 | 71,838 | 0 | 22,318,775,650 | 1151 x 1499 (w 870 to 1500, h 943 to 1500) | JPEG |
| internet_archive | 75,959 | 1,887 | 75,633 | 326 | 75,633 | 0 | 25,708,306,362 | 1065 x 1500 (w 823 to 1500, h 989 to 1500) | JPEG |
| mzk-kramerius | 91,520 | 2,117 | 91,398 | 122 | 91,398 | 0 | 34,119,387,759 | 1245 x 1500 (w 95 to 1500, h 794 to 1500) | JPEG |
| slub-oai | 305 | 5 | 305 | 0 | 305 | 0 | 65,336,740 | 1000 x 1283 (w 889 to 1000, h 825 to 1500) | JPEG |
| total | 240,378 | 5,161 | 239,174 | 1,204 | 239,174 | 0 | 82,211,806,511 | | |

Total of files present vs rows: 239,174 distinct files for 240,378 rows (1,204 rows point at a sha that another row already uses). Rows whose file exists: 240,378 of 240,378.

Rights strings with page (row) counts, from scans.jsonl:

- bsb_mdz: https://creativecommons.org/publicdomain/mark/1.0/ 43,292; https://creativecommons.org/licenses/by-nc-sa/4.0/ 29,302.
- mzk-kramerius: "accessibility:public; licenses:public" 84,343; "accessibility:public; licenses:" (no licence text) 6,318; "accessibility:public; licenses:mzk_public-muo" 858; "accessibility:public; licenses:onsite-sheetmusic" 1.
- slub-oai: "Public Domain Mark 1.0 ... | Open Access http://purl.org/coar/access_right/c_abf2 | publicdomain | pdm" 305.
- internet_archive (strings as stored, 75,959 rows; 33 distinct strings, the full list is in /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p1.log):
  - publicdomain/mark/1.0 (http and https): 52,636 + 6,826 = 59,462; the same URL with an added "rights=" free text: 350 + 2,800 = 3,150 (texts such as "Public domain. No restrictions on use." and "This work is in the public domain.").
  - publicdomain/zero/1.0 (CC0): 1,642 + 494 = 2,136.
  - licenses/publicdomain: 828.
  - possible-copyright-status: NOT_IN_COPYRIGHT 1,765; "Public domain. The Library considers ..." 955; "Public Domain" 432; BHL "no longer under copyright" 84; "Published 1923-1963 with notice but no evidence of copyright renewal" 22 (a US-law statement).
  - rights= only: "Public Domain" 78; "Public domain" 1.
  - CC BY (3.0, 3.0/us, 4.0, with some extra free-text): by/4.0 555 + 235 + 2 (with a composer/transcriber credit line); by/3.0 432 + 102 (text "printed in 1904") ; by/3.0/us 72 + 56 ("GNU Free Document License"); by/4.0/legalcode 6 (Middlebury contact text). By-SA: by-sa/4.0 122 + 1; by-sa/3.0 15.
  - CC BY-NC: by-nc/3.0 1,585; by-nc/4.0 553 + 3,248 = 3,801; by-nc/4.0 with "Commercial use of images is subject to service fees" (Newark Public Library) 19. CC BY-NC-SA: 4.0 9 + 3; 3.0 13 + 18.
  - Sums by my grouping (rule in section 4): 68,913 public-domain-type, 1,598 CC BY or BY-SA, 5,448 non-commercial = 75,959.

### 1b. Page images we hold that are NOT in scans.jsonl

Counted from files (os.scandir, /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p2.log, p3.py, p4.py, p5.py; manifests with wc -l).

Unlabelled and not in the pool (found only by scanning data/store sidecars):

| set | images | bytes | rights strings | note |
|---|---|---|---|---|
| bsb_mdz, store only | 47,607 (476 items) | 13,999,409,238 | PDM 27,905; CC BY-NC-SA 4.0 12,610; rightsstatements NoC-NC 7,092 | no transcription |
| internet_archive, store only | 43,755 (1,004 items) | 12,704,140,394 | PDM http 26,440, https 5,993; NOT_IN_COPYRIGHT 4,506; CC0 https 1,523; by-nc/4.0 1,228; "Public Domain" 859; others in /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/p5.json | no transcription |
| mzk-kramerius, store only | 2,967 (29 items) | 1,053,771,858 | "accessibility:public; licenses:public" 2,967 | pages of eval-set books, kept out of the pool on purpose; the OmniOMR test pages are among them (STATE_ARCHIVE.md:936). Not for release. |
| total | 94,329 | 27,757,321,490 | | no row of these has the same library, item and page as a pool row (0 matches); 19 of their 1,509 items also have pages in the pool. Resolution of these files: not measured. |

Labelled sets (have a transcription, so not "no transcription yet"):

| set | images | transcription | source of count |
|---|---|---|---|
| data/eval/collabscore | 172 pages | MusicXML (gt/) 172 | manifest.jsonl 172 lines, images/ 172 |
| data/eval/musicorpus-test | 309 pages | MusicXML 309 | manifest 309, images/ 309 |
| data/eval/openscore-lieder-camera | 64 pages, 192 image files (3 variants each) | MusicXML 64 | manifest 64, images/ 192 |
| data/eval/openscore-quartets-camera | 252 pages, 756 image files | MusicXML 252 | manifest 252, images/ 756 |
| data/eval/polish-scores | 112 pages, 336 image files | kern 112 | manifest 112, images/ 336 |
| data/eval/olimpic-scanned (manifest only; images in calibration) | 2,472 lines (tuning 1,396; confirm 1,076) | MusicXML | manifest 2,472 lines; images dir empty |
| data/calibration/olimpic-scanned-calib | 2,529 printed piano systems (lines, not pages) | MusicXML 2,529 | images/*.png 2,529, gt/ 2,529 |
| data/calibration/musicorpus-calib | 206 pages | MusicXML 206 | images 206, gt 206 |
| rendered datasets (made by us from symbolic scores, not scans) | grandstaff 41,598; pdmx-piano 80,984 png (80,002 train lines, 18 .tmp); rendered-128k-lmx 158,316 png (156,290 lines); rendered-32k-lmx 32,359 png (32,000 lines); smoke-grandstaff 2,000; arrangement-leak-probe 67 and -r2 105; 22 src-* sets, 5,815 / 5,501 / 21,289 / 29,966 / 20,949 / 65,957 / 15,979 / 8,178 and smaller (src-* totals are in SIZE.json pool.training) | each image has a train.jsonl line | p2.log image counts next to train_lines |

MusiCorpus, OLiMPiC (scanned) and the raw OMR dataset downloads under data/raw were not walked (shared disk); only the copies above were counted. Whether other labelled scan sets exist in data/raw: not measured.

## 2. Downloaded but not transcribed, versus scores with no scan

Source: SIZE.json (at 2026-11-22T12:47:28Z), blocks pool, other_units, converted_measured; data/sweep/funnel.tsv, funnel.tsv.acquire.tsv, funnel_stage.tsv.

(a) Page images held with no labels: section 1 (240,378 pool rows; 334,707 rows with the store-only images). SIZE.json pool.upstream.unlabelled_scan_pages = 240,378 (the same pool number).

(b) Symbolic scores held with no scan: SIZE.json converted_measured: 54,834 pages counting each measure once per score (94,019 pages if measures are counted in every file), 67,796 files, 27 sources. These are scores converted to MusicXML; the pages are computed from measures, they are not page images. Whether any of the 27 sources also has scans on disk: not measured. Also in SIZE.json pool.upstream: humdrum_claimed_files 26,490 (est. 16,424 pages), found_not_downloaded 3 sources (est. 822 pages), downloaded_not_converted 0.

(c) Scan items listed but not downloaded: SIZE.json other_units.scan_items = 74 rows, 1,416,285 items, 26 rows without an estimate (I count 25 rows with no number and one row with est_items 0, the MDZ Partbook-Viewer). Unit is items (books, manuscripts, albums), not pages: the funnel carries no page count for these. State in the funnel: all 74 are state "deferred:scans_pool", with reason scans_later (70) or scans_pool (4) in funnel.tsv.acquire.tsv (funnel.tsv itself no longer has a "deferred" state; its states are rejected 290, checked 75, in_dataset 22, converted 7). The reason text of the 11-07 decision (note column): real scan source kept for the unlabelled-scans step; the pool already holds 240,378 pages and no run uses it yet, so nothing is fetched before that step starts. Verdict for every row is not_worth. Licence is the funnel's licence column (blank means none recorded).

Columns: name | funnel id | est. items | reason | licence

| e-codices | e-codices.ch-3fc68910 | 937503 | scans_pool | scans_later | unknown |
| National Library of Australia – Music Collect | library.gov.au-2fdd8563 | 300000 | scans_pool | scans_later | unknown |
| Digitale Sammlungen (MDZ) – Munich Digitizati | digitale-sammlungen.de-358859c0 | 80593 | scans_pool | scans_later | unknown |
| Digital Library of Greek Music Archive (Unive | lib.uoi.gr-e2f906bd | 25000 | scans_pool | scans_later | unknown |
| Internet Archive - Sheet Music (subject: shee | archive.org-3333fd93 | 14430 | scans_pool | scans_later | unknown |
| Russian State Library – Music Scores Collecti | elibrary.rsl.ru-5effeabb | 13369 | scans_pool | scans_later | unknown |
| Digital National Library of Serbia | digitalna.nb.rs-139f5ad2 | 11000 | scans_pool | scans_later | unknown |
| St. Anthony's Greek Orthodox Monastery - Divi | stanthonysmonastery.org-719e69c9 | 6000 | scans_pool | scans_later | unknown |
| Internet Archive public domain scores | archive.org-db70957c | 5627 | scans_pool | scans_later | public domain |
| Archive.org Shape-note collection | archive.org-72a8a04f | 3197 | scans_pool | scans_later | unknown |
| CVC-MUSCIMA | huggingface.co-75e21e0f | 3140 | scans_pool | scans_later | unknown |
| Newberry Library Sheet Music Digital Collecti | archive.org-c5c76eb2 | 2938 | scans_pool | scans_later | public domain |
| Balkanika Bosnia archive | balkanika.nl-2ea1ddd2 | 2468 | scans_pool | scans_pool | unknown |
| Cantus Ultimus Square Notation | cantusindex.org-3de730d5 | 1953 | scans_pool | scans_later | Creative Commons CC BY-SA |
| Archive.org Russian Music Score Search | archive.org-04858b5f | 1574 | scans_pool | scans_later | unknown |
| Archive.org Russian music scores | archive.org-c1ebcf04 | 1208 | scans_pool | scans_later | unknown |
| Podlužánek | podluzanek.cz-937ba471 | 700 | scans_pool | scans_later | unknown |
| Tibetan Buddhist chant (Kaufmann) - Archive.o | archive.org-51ecc159 | 566 | scans_pool | scans_later | unknown |
| Great Australian folk songs (Internet Archive | archive.org-98ce9966 | 530 | scans_pool | scans_later | unknown |
| Cancionero Ecuador | es.scribd.com-6ea61701 | 500 | scans_pool | scans_later | unknown |
| Medieval chant for Swedish saints (Uppsala Un | www2.musik.uu.se-6137b0cd | 335 | scans_pool | scans_later | unknown |
| Edinburgh_Lute_Manuscript | archives.collections.ed.ac.uk-87b7fb67 | 320 | scans_pool | scans_later | unknown |
| Cologne Cathedral Library (HMML) – Leiblsche  | hmml.org-1a68dcff | 299 | scans_pool | scans_later | unknown |
| Leibl Collection (HMML) | hmml.org-d7efcac3 | 299 | scans_pool | scans_later | unknown |
| Stahl, Hand- und Hauszbuch Teil 2 (Gesangbuch | archive.org-06710271 | 280 | scans_pool | scans_later | Public Domain Mark 1.0 |
| Cuba canta su fe : cantoral nacional : Cathol | archive.org-9812c4bf | 277 | scans_pool | scans_later | unknown |
| KMJ Transcriptions - Manx songs and tunes | manxmusic.com-8b145f43 | 200 | scans_pool | scans_later | unknown |
| SAMRO Music Archive | samro.org.za-8acb2f2b | 200 | scans_pool | scans_later | unknown |
| Te Mau Himene (1995, 2021-digital) – Tahitian | singpraises.net-3272c144 | 199 | scans_pool | scans_later | unknown |
| El folklore musical uruguayo (Ayestarán) – In | archive.org-2d0a7670 | 188 | scans_pool | scans_later | Public Domain Mark 1.0 |
| Bulgarian folk music (Litova-Nikolova) | archive.org-0bf047f6 | 158 | scans_pool | scans_later | unknown |
| Repositorio Musical de Azuero | libreriamusicalfolkpa.com-8e44027d | 147 | scans_pool | scans_later | unknown |
| Repositorio Digital de Música Típica y Folcló | up-rid.up.ac.pa-1c3307b1 | 147 | scans_pool | scans_later | unknown |
| Manx national songs, with English words, sele | archive.org-fccc7592 | 145 | scans_pool | scans_later | public domain |
| Kyrgyz Folk Pieces (Zataevich) | musicaneo.com-fdff2998 | 125 | scans_pool | scans_later | unknown |
| BuzAr MCMFS | buzar.mk-98c98d0a | 109 | scans_pool | scans_later | unknown |
| UGCC Music Resources | ugccmusic.com-ae37eb5f | 85 | scans_pool | scans_later | unknown |
| UCNS - Choir Recordings and Scores | ucns-holyfamily.org-a86def3b | 82 | scans_pool | scans_later | unknown |
| Traditional songs from the Cayman Islands | archive.org-a907821b | 77 | scans_pool | scans_later | unknown |
| Dubyaga. Songs and Dances of Moldova for Baya | archive.org-b586a442 | 55 | scans_pool | scans_later | unknown |
| Chansons cambodgiennes (Angkor Database) | angkordatabase.asia-e42b1b0e | 54 | scans_pool | scans_later | unknown |
| Chansons cambodgiennes (Angkor Database) | cdn.angkordatabase.asia-c30b2229 | 54 | scans_pool | scans_pool | unknown |
| UCLA Library Digital Collections – Music Book | digital.library.ucla.edu-8d5f3d50 | 51 | scans_pool | scans_later | public domain |
| Free-scores Bosnia sheet music | free-scores.com-3370334f | 42 | scans_pool | scans_later | unknown |
| Tongan music (Moyle 1987) | archive.org-97d424dc | 31 | scans_pool | scans_later | unknown |
| Music of Western Sahara (Archive.org) | archive.org-8d296597 | 28 | scans_pool | scans_later | unknown |
| Boletín Musical 1837 – Sedici | sedici.unlp.edu.ar-bb08e670 | 1 | scans_pool | scans_later | unknown |
| Musiques et danses afro-caraïbes : Martinique | archive.org-a5d5921d | 1 | scans_pool | scans_later | unknown |
| Partbook-Viewer (MDZ) | digitale-sammlungen.de-423b3930 | 0 | scans_pool | scans_later | unknown |
| Department of Music at the Austrian National  | onb.ac.at-23aaf731 | none | scans_pool | scans_later | unknown |
| Free-scores Pitcairn Islands search | free-scores.com-2a6240f2 | none | scans_pool | scans_later | unknown |
| 8notes – Pakistani Sheet Music | 8notes.com-9b5475f0 | none | scans_pool | scans_later | unknown |
| Folk Songs of Barbados | annas-archive.is-047dc452 | none | scans_pool | scans_later | unknown |
| Skolmusik PA Åland | axsmf.sangochmusik.fi-6e79169e | none | scans_pool | scans_later | unknown |
| Azbyka Kliros | azbyka.ru-40b60c7d | none | scans_pool | scans_later | unknown |
| Biblioteca Montserrat Digital Library | bibliotecademontserrat.cat-450b8696 | none | scans_pool | scans_later | unknown |
| Colecciones Digitales del ICP – Partituras Mu | coleccionesicp.pr.gov-6ff2afe8 | none | scans_pool | scans_later | unknown |
| CCP e-Library | culturalcenter.gov.ph-69db5a7d | none | scans_pool | scans_later | unknown |
| Digital Image Archive of Medieval Music (DIAM | diamm.ac.uk-85713e5e | none | scans_pool | scans_later | unknown |
| e-codices – Virtual Manuscript Library of Swi | e-codices.ch-aeceb8db | none | scans_pool | scans_later | unknown |
| Free-scores | free-scores.com-04eb17b0 | none | scans_pool | scans_later | unknown |
| Llibre Vermell de Montserrat (Various) | imslp.org-99ea91e4 | none | scans_pool | scans_later | CC BY-SA 4.0 |
| Kramerius Digital Library (National Library o | kramerius.nkp.cz-0e4a698b | none | scans_pool | scans_later | unknown |
| WebFolk Bulgaria | musicart.imbm.bas.bg-80a9e936 | none | scans_pool | scans_later | unknown |
| Austrian Books Online (ONB) | onb.ac.at-a5408ae6 | none | scans_pool | scans_later | unknown |
| Cantus Planus Austria | cantusplanus.at-c3f6b812 | none | scans_pool | scans_later | unknown |
| Digital archive of Slovenian folk songs | gni.zrc-sazu.si-8c9cbbc5 | none | scans_pool | scans_later | unknown |
| Μεγάλη Μουσική Βιβλιοθήκη της Ελλάδος | mmb.org.gr-64273adb | none | scans_pool | scans_later | unknown |
| British Library - Music Manuscripts | bl.libguides.com-068f2f96 | none | scans_pool | scans_later | unknown |
| BnF - Partitions (Bibliothèque nationale de F | bnf.fr-b3df41b5 | none | scans_pool | scans_later | unknown |
| Biblioteca del Conservatorio di Musica Giusep | diamm.ac.uk-f4ad34ea | none | scans_pool | scans_later | unknown |
| National and University Library in Zagreb | en.wikipedia.org-5d66ac36 | none | scans_pool | scans_later | CC BY-SA |
| Oh Phnom Penh Notation | d.dccam.org-f26bc05c | none | scans_pool | scans_pool | unknown |
| DIaMM Mus.Hs.18832/1-2 | diamm.ac.uk-9aea0aed | none | scans_pool | scans_pool | unknown |

Libraries in data/scans listed but with no page in the pool: blb-karlsruhe, dilibri, muenster, 20 listed item ids each (items.jsonl line counts). STATE_ARCHIVE.md:825: all three use the Visual Library platform whose robots.txt disallows /download/ and /image/; every page refused, 0 stored. Listed items not in the pool for the four held libraries (items.jsonl lines minus pool items): bsb_mdz 8,000 listed (the cap, DECISIONS.md:87) vs 1,152 pool items; internet_archive 14,341 vs 1,887; mzk-kramerius 2,432 vs 2,117; slub-oai 25 vs 5. The store holds more items than the pool (section 1b), so these differences overstate what is missing; items in the store but outside the pool: 476 bsb_mdz, 1,004 internet_archive, 29 mzk-kramerius. Pages for listed-not-held items: not measured (the lists carry ids only). Earlier estimates in the notes, not measured by me: unlabelled library scans about 4.60M pages (DECISIONS.md:25); BSB/MDZ 0.85M, SBB Berlin 0.74M, Polona 0.48M, Moravian Kramerius 0.37M pages (STATE_ARCHIVE.md:825).

### IMSLP list (T46)

Source: data/olimpic-imslp/library_resolution_b.tsv (419 files), refs.tsv (1,095 score rows, 419 distinct files), docs/reviews/imslp_library_count_1110.md. Nothing fetched. No IMSLP page image is held: the T58b work was counting only (imslp_library_count_1110.md line 3). Pages = sum of the imslp_page_count column over the files: 4,286 (417 files have a count; Hamburg D-Hs and Neil Hawes have none).

Per-file IMSLP licence column (what the table stored, IMSLP's statement, not the library's terms): "Public Domain" 218; "Public Domain mrg]" 152; blank 45; "Public Domain - Non-PD EU" 2 (one with mrg]); "Public Domain - See notes on copyright status for urtext editions" 1; "Creative Commons Attribution-NonCommercial 4.0 - Non-PD US" 1.

Landing library per file (source_library column; libraries with 4 or more files; files / scores / IMSLP pages), with the robots outcome from imslp_library_count_1110.md and the state column. The library's own terms are not recorded for any of these unless stated:

| library (host) | files | scores | pages | robots and state (T58b, 11-10) |
|---|---|---|---|---|
| Sibley Music Library (sibleydigitalscores.lib.rochester.edu) | 69 | 179 | 1,103 | landing robots Disallow /files/ /api/: all 69 refused |
| BnF Gallica (gallica.bnf.fr) | 45 | 47 | 377 | host tripped 2026-11-09, robots unreadable; not touched |
| Bayerische Staatsbibliothek (digitale-sammlungen.de search URLs) | 32 | 155 | 495 | not asked (Manager instruction 11-10) |
| HathiTrust | 13 | 54 | 315 | not asked (Manager instruction) |
| Badische Landesbibliothek Karlsruhe | 11 | 15 | 61 | /id/ disallowed, IIIF manifest allowed; 11 unconfirmed (volume vs single song) |
| Library of Congress (loc.gov) | 10 | 10 | 54 | host tripped 2026-11-09; not touched |
| Bonn ULB | 6 | 26 | 83 | /download/ disallowed, manifest allowed; 3 resolved, 3 unconfirmed |
| Acervo Casa do Choro + Casa do Choro | 11 | 11 | 34 | robots allowed except /profiles/; link is a PDF, not requested |
| National Library of Australia | 6 (+1 "NLA") | 6 (+1) | 41 (+8) | not asked |
| Biblioteca Digital Hispanica (BNE) | 6 | 9 | 72 | Disallow / : refused |
| Staatsbibliothek zu Berlin | 5 | 18 | 50 | manifest path disallowed: 4 refused, 1 not asked |
| Universitat Kassel | 4 | 8 | 18 | pdf/search disallowed, manifest allowed; 4 unconfirmed |
| British Library | 4 | 10 | 15 | not asked (Manager instruction) |
| Harvard Loeb | 1 | 6 | 15 | Disallow / : refused |
| uploaders, unnamed and all other single-file libraries (remainder: 419 minus 224 files, 1,095 minus 555 scores, 4,286 minus 2,741 pages; includes Unknown 41, no library 46, TJ Busse 19, uploader 12, Morel 8) | 195 | 540 | 1,545 | no library link or an uploader name: not asked |

Totals over all 419 files: 1,095 scores, 4,286 pages. State classes (class column): not_asked 256, refused 80, tripped 55, unconfirmed 24, resolved 4. Robots column: unreachable 302, disallowed 80, allowed 37. The last row is the remainder computed from the totals, not summed row by row; per-library figures for it are in the TSV.

## 3. Where "200k" comes from

Searched with grep -n -i for 200k, 200,000, 200 000, 240,378, 240k, unlabelled/unlabeled in STATE.md, STATE_ARCHIVE.md, DECISIONS.md, LIMITATIONS.md, docs/*.md, docs/reviews/*.md, handoff/*.md and handoff/*.txt. "200 000" and "200k": no hit anywhere. Hits that count something:

| file:line | what it counts |
|---|---|
| docs/sota_data_plan.md:8 | "trained on rendered scores only, 200,000 to 310,000 pages. We train on 8,000 lines." Other systems' rendered training pages, not scans |
| docs/sota_data_plan.md:24 | Transcoda: 310,554 rendered training pages (PDMX 174,345 files; GrandStaff 40,859) |
| docs/sota_data_plan.md:79 | "Transcoda: about 200,000 pages, two epochs"; "Our 240,378 pages are 2.5% of what MuSViT used" (MuSViT 9.7M IMSLP pages) |
| docs/sota_data_plan.md:77, 125, 135, 166 | the pool: 240,378 scans (BSB 72,594; IA 75,959; MZK 91,520; SLUB 305) |
| STATE.md:8 | "240k unlabelled scans, not yet used" |
| STATE.md:19 | pool 240,378 pages by library; T116 scan_pool_counts |
| STATE_ARCHIVE.md:1022, 1030 | pool 240,378 pages; 2,968 MZK pages dropped as excluded books; pHash of 240,378 pool pages against 3,472 eval+calibration pages |
| STATE_ARCHIVE.md:960, 918 | earlier pool sizes: 70,235 (10-16) and 41,155 |
| STATE_ARCHIVE.md:1384 | "pool is already 240k pages" |
| docs/DATA_WE_HAVE.md:24, 34, 70 | 240,378 rows, per library; it says "I did not re-check that every image file is present in data/store" (now checked: all present, section 1) |
| docs/EVAL_ORIGINS.md:82 | scans.jsonl 240,378 rows, no work key |
| docs/PLAN_V2_PARTD_REVIEW.md:48 | pool 70,235 pages at 10-16 |
| DECISIONS.md:25 | "unlabelled library scans (~4.60M estimated pages)" (estimate of all listed library scans) |
| DECISIONS.md:361, 363 | "the 240,378-page pool is unused"; "the scans step needs more sources than the 240k pool" |
| docs/reviews/plan_fable_20261109.md:124 | "240k unlabelled scans unused" |
| handoff/PLAN_v1.md:19 | "Self-training on ~20M unlabelled pages" (a plan figure) |
| STATE_ARCHIVE.md:1030 | also: PDMX pool 253,661 rows (symbolic scores, not scans) |

Honest reading: no earlier note counted 200k scan pages. The nearest numbers are the pool of 240,378 scan pages and, in the SOTA notes, "about 200,000" rendered pages used by Transcoda. Ruggero's "200k" most likely means the 240,378-page pool (inferred, not documented). The store now holds 334,707 rows of unlabelled pages (section 1b), so the figure that matches the disk today is higher than 240k.

## 4. Terms for redistribution of the scans

Rule used for tiers: A = public domain mark, CC0 or an explicit public-domain statement (A1 = CC BY or BY-SA: free, with attribution or share-alike conditions); C = any non-commercial string (NC, NC-SA, NoC-NC); E = no reuse terms read, no licence text, link-only. A rights string on a page is what the library or uploader published with the item. I did not read any library terms page except as listed below.

Terms pages requested this session (one polite request each through ops/probe.py, GRID_TASK=scanrelease-1124, logged in data/polite/probe_log.jsonl):
- https://archive.org/about/terms.php: HTTP 200, redirected to https://archive.org/about/terms, body was a 2,046-byte JavaScript shell ("Javascript is required for this site"). Terms text NOT read.
- https://www.digitale-sammlungen.de/en/terms-of-use: HTTP 404 (I guessed the URL; no second guess made). BSB terms NOT read.
- MZK, SLUB, BLB, dilibri and Muenster terms pages: not requested (no URL recorded in the repository).
- gallica.bnf.fr, cudl, bndigital, nli, loc.gov: not requested (breakers tripped).

| library | terms recorded in the repository (source, date) | tier |
|---|---|---|
| bsb_mdz | Only the per-page rights strings in scans.jsonl and the sidecars: 43,292 pool pages (27,905 store-only) Public Domain Mark; 29,302 (12,610 store-only) CC BY-NC-SA 4.0; 7,092 store-only NoC-NC (rightsstatements.org/vocab/NoC-NC/1.0). BSB terms page: not read (404 on my guess). DECISIONS.md:51 (2026-10-11): NC scans are usable for research; this is about our use, not redistribution. | PDM pages A; NC-SA and NoC-NC pages C |
| internet_archive | Per-page rights strings (section 1a). IA terms page not readable (JavaScript). IA rights are set per item by the uploader or contributing library; a mark or CC string on the item is what we have. | A0 68,913; A1 1,598; C 5,448 (pool) |
| mzk-kramerius | Item field "accessibility:public; licenses:public" (84,343 pool pages); "licenses:" empty (6,318); "licenses:mzk_public-muo" (858, DATA_WE_HAVE.md:30); "licenses:onsite-sheetmusic" (1, the name says on-site only: exclude). "public" is the access class of the Kramerius record, not a reuse licence; no Moravian Library reuse text is recorded. | E (all 91,520) |
| slub-oai | Rights string: Public Domain Mark 1.0 | Open Access (coar c_abf2). SLUB terms page not read. | A (305) |
| blb-karlsruhe, dilibri, muenster | no pages held; the Visual Library hosts' robots.txt disallows /download/ and /image/ (STATE_ARCHIVE.md:825); no rights strings stored (items.jsonl has ids only) | E (0 pages) |
| Gallica (BnF) | Quote already in docs/reviews/hackathon_dataset_link_1122.md:13, from https://www.bnf.fr/fr/portail-bnf-api-et-jeux-de-donnees: "La reutilisation non commerciale de ces contenus est libre et gratuite a condition de citer la source des contenus. La reutilisation commerciale de ces contenus est payante et fait l'objet d'une licence." (accents removed here). The Gallica terms page itself returned 403 on 2026-11-21 (walled_hosts_terms_1121.md:8); a search-engine summary (unverified, not a quote) says AI and data-mining use is free only for non-profit academic research. | C (non-commercial, with citation); no Gallica page is held |
| IMSLP libraries (Sibley, Bonn, SBB Berlin, Kassel, BL, LoC, Harvard, BLB, BSB, others) | Only the per-file IMSLP licence column (mostly "Public Domain"; IMSLP's statement about the file, not the holding library's terms) and robots outcomes (section 2). Library terms: not read for Sibley, Bonn, SBB Berlin, Kassel, BL, LoC, Harvard, HathiTrust, BSB, BLB, Casa do Choro, NLA. Sibley, Harvard, BNE and SBB Berlin robots refuse the file paths. No images held. | E |

Public Domain Mark pages whose library has a terms page that adds conditions: none recorded in the repository for bsb_mdz, internet_archive or slub-oai (their terms pages were not read, so a condition may exist). In the held set the only case with a recorded extra condition is Internet Archive items from the Newark Public Library, whose rights text says "Commercial use of images is subject to service fees" with a CC BY-NC string (19 pool pages, already counted as C). For Gallica the extra condition is the quote above (no Gallica page is held).

Tier totals (pool rows; store-only images in brackets; pages listed are items or IMSLP pages, section 2):

| tier | pages held, pool rows | pages held, store-only extra | pages listed, not held |
|---|---|---|---|
| A (PDM, CC0, public-domain statement) | 112,510 (bsb 43,292; IA 68,913; slub 305) | 68,859 (bsb 27,905; IA 40,954) | not measured as pages; the 74 deferred rows are 1,416,285 items with licences mostly blank (tier unknown) |
| A1 (CC BY, BY-SA: attribution or share-alike) | 1,598 (IA) | 327 (IA) | not measured |
| C (non-commercial) | 34,750 (bsb 29,302; IA 5,448) | 22,176 (bsb 19,702; IA 2,474) | Gallica: 0 held; IMSLP-landing Gallica 45 files, 377 pages (listed, E until terms read) |
| E (no terms read or no licence) | 91,520 (all mzk) | 2,967 (mzk, excluded books: do not release) | IMSLP 4,286 pages in 419 files; the 74 deferred rows; blb, dilibri, muenster 20 items each |
| total | 240,378 | 94,329 | |

## Table: library by library

Median resolution and bytes are for pool pages (store-only images: bytes in section 1b, resolution not measured). Pages listed not held: items for the four held libraries (pages not measured).

| library | pages held (files present) | bytes | median resolution (w x h) | rights string(s) | tier | pages listed not held |
|---|---|---|---|---|---|---|
| bsb_mdz | 71,838 files for 72,594 rows (+47,607 store-only) | 22,318,775,650 (+13,999,409,238) | 1151 x 1499 | PDM 43,292; CC BY-NC-SA 4.0 29,302 (+ NoC-NC 7,092 store-only) | A 43,292; C 29,302 | 8,000 items listed minus 1,152 held; pages not measured; BSB total est. 0.85M pages (STATE_ARCHIVE.md:825, not measured) |
| internet_archive | 75,633 files for 75,959 rows (+43,755 store-only) | 25,708,306,362 (+12,704,140,394) | 1065 x 1500 | PDM, CC0, PD statements 68,913; CC BY / BY-SA 1,598; NC 5,448 | A 68,913; A1 1,598; C 5,448 | 14,341 items listed minus 1,887 held; pages not measured |
| mzk-kramerius | 91,398 files for 91,520 rows (+2,967 store-only, excluded books) | 34,119,387,759 (+1,053,771,858) | 1245 x 1500 | accessibility:public; licenses: public 84,343 / empty 6,318 / mzk_public-muo 858 / onsite-sheetmusic 1 | E | 2,432 items listed minus 2,117 held; Kramerius total est. 0.37M pages (not measured) |
| slub-oai | 305 | 65,336,740 | 1000 x 1283 | Public Domain Mark 1.0, Open Access | A | 25 items listed minus 5 held |
| blb-karlsruhe, dilibri, muenster | 0 | 0 | n/a | none stored | E | 20 items each, robots refuse download |
| Gallica | 0 | 0 | n/a | see section 4 | C | 45 IMSLP files, 377 pages (not fetched) |
| IMSLP libraries (419 files) | 0 | 0 | n/a | IMSLP licence column, mostly "Public Domain" | E | 4,286 pages in 419 files |
| 74 deferred scan rows (other libraries) | 0 | 0 | n/a | funnel licence column, mostly blank | E | 1,416,285 items (26 rows no estimate), pages not measured |
| total | 239,174 files for 240,378 rows (+94,329 store-only) | 82,211,806,511 (+27,757,321,490) | | | | |

VERDICT: DRAFT

Not measured:
- resolution and format of the 94,329 store-only images; resolution of non-sampled pool files (300 per library were sampled);
- pages (as against items) for every listed-not-held library and for the 74 deferred rows;
- whether any of the 27 symbolic sources also has scans on disk; labelled scan sets inside data/raw;
- terms of every library except the rights strings stored per page and the Gallica quote (IA page is JavaScript, BSB URL guess returned 404, MZK, SLUB, BLB, dilibri, Muenster, IMSLP holding libraries not requested);
- the unexplained difference of 1 between 2,968 (STATE_ARCHIVE.md:1022) and 2,967 excluded MZK files in the store;
- why scans.jsonl (last written 2026-10-16 12:59) is older than 94,329 store images, and whether those have been de-duplicated or near-duplicate checked against the eval sets (the pHash check at STATE_ARCHIVE.md:1030 covered the 240,378 pool pages only).

## Note added 2026-11-24 (Manager): no machine transcription of the scanned pages exists
The unlabelled scan pages are released, if at all, as images only (tiers as agreed). No machine transcription of them exists as release material: T163 (200 pages, 272 of 699 lines accepted by the filter) read 88 of 100 sampled accepted lines as wrong, so the ablation stopped by its preregistered kill rule (D-2026-11-24-i). Pool numbers in this report are superseded by docs/reviews/scan_pool_refresh_1124.md (332,788 rows; 2,968 eval-set rows excluded).
