# Who set the rights mark on Internet Archive scan pages (2026-11-24)

Status: DRAFT. Read-only count over stored data. No request to the web was made for this part.

## 1. What is stored, and what is not

Each IA page has a sidecar json in data/store/<aa>/<bb>/<sha>.json and, for pool pages, a row in data/pools/scans.jsonl. Both carry one string "rights", built when the page was fetched from the item metadata. That string holds the licenseurl field, the possible-copyright-status field and the rights free-text field when the item had them (joined with " | "). The list files data/scans/internet_archive/items.jsonl hold only the item id. The enumeration data/enumerations/archive_org_sheet_music.jsonl holds creator, date, mediatype, title, licenseurl.

Fields NOT stored anywhere in the repository for IA items: contributor, scanningcentre, uploader, collection, sponsor. So for every item the answer to "who set the mark" from stored metadata alone is limited to what the rights string itself says. Per the brief I did not fetch item metadata: the fields above count as "metadata not stored" (all 2,876 items), and a top-15 list of contributors cannot be made (section 4 gives the 15 largest items instead).

## 2. Classification rule

Applied to the rights string of each page, in this order:
- library: the string names an institution as the one that holds the opinion or the terms: contains "The Library considers", "The BHL considers", "contributing institution", "organization that has made the Item available", "digicc@library.illinois.edu", "Newark Public Library" or "Middlebury College". The institution wrote that sentence in the item metadata, which shows a library or library partner entered the rights data.
- scanning centre: would need the scanningcentre field. None stored: 0.
- uploader: the string is written in the first person or credits a private person ("I have decided to release these into the public domain"; "Composer: Broove Transcription: Rudi Fiasco").
- unknown: everything else. This includes every bare licenseurl (for example the Public Domain Mark URL) and the bare possible-copyright-status values NOT_IN_COPYRIGHT and Public Domain, and unnamed free text such as "This work is in the public domain.". A bare mark does not show who clicked it. The bare possible-copyright-status field is mostly filled by partner libraries on IA, but the stored string does not say so, so I do not count it as library.

Pages counted: IA pool rows (75,959) plus store-only IA sidecars (43,755) = 119,714 pages, 2,876 distinct items (pool 1,887, store-only 1,004; 1,887 + 1,004 = 2,891, so 15 items have pages in both lists). Duplicate pages (same sha, 326 in the pool) are counted once per row.

## 3. Count per class and rights string

Columns: class | rights string (first 110 characters) | items | pool pages | store-only pages | pages.

| class | rights string | items | pool pages | store-only pages | pages |
|---|---|---|---|---|---|
| library | `possible-copyright-status=Public domain. The Library considers that this work is no longer under copyright pro` | 272 | 955 | 731 | 1686 |
| library | `possible-copyright-status=Public domain. The BHL considers that this work is no longer under copyright protect` | 1 | 84 | 0 | 84 |
| library | `possible-copyright-status=Public domain. Published 1923-1963 with notice but no evidence of copyright renewal ` | 1 | 22 | 0 | 22 |
| library | `licenseurl=https://creativecommons.org/licenses/by-nc/4.0/ / rights=Commercial use of images is subject to ser` | 1 | 19 | 0 | 19 |
| library | `licenseurl=https://creativecommons.org/licenses/by/4.0/legalcode / rights=For questions or information about d` | 1 | 6 | 0 | 6 |
| library | `licenseurl=http://creativecommons.org/publicdomain/zero/1.0/ / rights=NO COPYRIGHT - UNITED STATES  The organi` | 1 | 0 | 6 | 6 |
| unknown | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/` | 969 | 52636 | 26440 | 79076 |
| unknown | `licenseurl=https://creativecommons.org/publicdomain/mark/1.0/` | 518 | 6826 | 5993 | 12819 |
| unknown | `possible-copyright-status=NOT_IN_COPYRIGHT` | 75 | 1765 | 4506 | 6271 |
| unknown | `licenseurl=https://creativecommons.org/licenses/by-nc/4.0/` | 239 | 3248 | 1228 | 4476 |
| unknown | `licenseurl=https://creativecommons.org/publicdomain/zero/1.0/` | 342 | 1642 | 1523 | 3165 |
| unknown | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/ / rights=This work is in the public domain.` | 7 | 2800 | 0 | 2800 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc/3.0/` | 140 | 1585 | 722 | 2307 |
| unknown | `licenseurl=http://creativecommons.org/licenses/publicdomain/` | 51 | 828 | 528 | 1356 |
| unknown | `possible-copyright-status=Public Domain` | 5 | 432 | 859 | 1291 |
| unknown | `licenseurl=http://creativecommons.org/publicdomain/zero/1.0/` | 21 | 494 | 367 | 861 |
| unknown | `licenseurl=https://creativecommons.org/licenses/by/4.0/` | 94 | 555 | 199 | 754 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc/4.0/` | 41 | 553 | 154 | 707 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by/3.0/` | 9 | 432 | 8 | 440 |
| unknown | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/ / rights=Public domain. No restrictions on use.` | 26 | 350 | 0 | 350 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/3.0/` | 8 | 13 | 224 | 237 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by/4.0/` | 3 | 235 | 1 | 236 |
| unknown | `licenseurl=https://creativecommons.org/licenses/by-sa/4.0/` | 23 | 122 | 100 | 222 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc/3.0/us/` | 2 | 0 | 131 | 131 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by/3.0/ / rights=This book was printed in 1904, and is in the p` | 1 | 102 | 0 | 102 |
| unknown | `rights=Public Domain` | 1 | 78 | 0 | 78 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by/3.0/us/` | 1 | 72 | 0 | 72 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by/3.0/us/ / rights=GNU Free Document License` | 1 | 56 | 0 | 56 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-sa/3.0/` | 8 | 15 | 11 | 26 |
| unknown | `licenseurl=https://creativecommons.org/licenses/by-nc-sa/4.0/` | 5 | 9 | 15 | 24 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/3.0/us/` | 3 | 18 | 0 | 18 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-sa/4.0/` | 2 | 1 | 8 | 9 |
| unknown | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/4.0/` | 1 | 3 | 0 | 3 |
| unknown | `rights=Public domain` | 1 | 1 | 0 | 1 |
| uploader | `licenseurl=http://creativecommons.org/licenses/by/4.0/ / rights=Composer: Broove Transcription: Rudi Fiasco` | 1 | 2 | 0 | 2 |
| uploader | `licenseurl=https://creativecommons.org/publicdomain/mark/1.0/ / rights=I have decided to release these into th` | 1 | 0 | 1 | 1 |

Totals by class (pages; items): library 1,823 pages, 277 items; unknown 117,888 pages, 2,597 items; uploader 3 pages, 2 items; scanning centre 0.

Public Domain Mark only (both URL spellings, with or without free text): 79,076 + 12,819 + 2,800 + 350 = 95,045 pages, all class unknown except the 1 uploader page. None of them states a library.

## 4. Contributors

Not stored (section 1). Largest 15 items by pages, for orientation only (all of them hold exactly 400 pages, which looks like a per-item cap; they say nothing about who set the mark):
- 400 5552509
- 400 71D069C05BB0065064177CE8D29D96816AD42118171275F81B031D1C9F610708
- 400 AnnalesSultanorum1588BSB
- 400 BliedVaterRheinAufl21897
- 400 BoehmeVtLieder1895
- 400 Chapman52243
- 400 CrawfurdArchipelago18201
- 400 CrawfurdArchipelago18202
- 400 CrawfurdArchipelago18203
- 400 der-practische-vorbeter-baer
- 400 DerTeutscheMerkur178734
- 400 DerTeutscheMerkur178812
- 400 GadebuschLivlBiblio1777
- 400 GodeysV100JanJun1880
- 400 GodeysV101juldec1880

Weak hint, inferred and not used in the counts: 2,019 pool pages (1,668 store-only) have an identifier shaped like an IA-digitised library book (ending in four digits plus an underscore and four characters, or letters plus two digits plus a short suffix). That shape is typical of items scanned in IA's own digitisation workflow, so a scanning centre or library partner may have scanned them, but the stored data does not show it and an uploader can still have set the licence. Not evidence.

Scripts: tmp/terms/ia_marks.py, output tmp/terms/ia_marks.log, tmp/terms/ia_marks_table.txt.

MARKS: library 1823 pages; scanning centre 0 pages; uploader 3 pages; unknown 117888 pages
VERDICT: DRAFT

## 5. Second part: item metadata fetched (T174, 2026-11-24)

Fetched https://archive.org/metadata/<id> for all 2,876 items through ingest/polite.py (single process, no parallel workers; robots checked first; the shared archive.org budget). Full JSON per item in data/scans/internet_archive/meta/<id>.json (2,876 files, 0 non-200 answers, host never tripped). Before the start no other archive.org job was running (checked with ps; the data/polite state showed rate 3.0, not tripped). The client then cut its own rate to 1.0 req/s at 09:48Z because the median latency doubled, held it 30 min, and raised it back to 3.0 at 11:24Z. Achieved: 2,876 items in about 1 h 47 min, 0.44 items/s (one request at a time; latency, not the cap, set the speed). Fetch script ops/t174_fetch_ia_meta.py, log logs/t174.log, classifier ops/t174_marks2.py, output tmp/t174_marks2.out.

### Rule (applied in this order, per item; pages = stored pages of the item, 119,714 in all)
1. library: the metadata field contributor or sponsor is set (590 items), or the uploader account is an institutional address (domain .edu/.gov/.ac.xx, or local part starting library / music.library, for example music.library@utoronto.ca, library@mhnsw.au, library-webmaster@si.edu, libspec@uno.edu) and a mark is present (341 items).
2. scanning centre: scanningcenter set and neither contributor nor sponsor set.
3. uploader: a user account uploaded the item and a mark is in licenseurl / possible-copyright-status / rights, and rules 1 and 2 do not apply. IA lets the uploader set licenseurl; this is inferred from IA practice, the API does not name who set the field.
4. unknown: no mark or no uploader field.

### Result
| class | items | pages |
|---|---|---|
| library | 931 | 19,690 |
| scanning centre | 0 | 0 |
| uploader | 1,945 | 100,024 |
| unknown | 0 | 0 |

All 2,876 items carry a mark. Findings: 19 items have scanningcenter set (for example "il"), all 19 also have a contributor, so they count as library under rule 1. Of the library items, 590 have contributor or sponsor (260 contributor without sponsor; 330 have sponsor such as MSN); of these 235 carry a licenseurl and 355 carry only possible-copyright-status or rights. Uploader pages by uploader domain (largest): online.de 42,899; gmail.com 12,351; me.com 10,603; gmx.de 9,992; bellsouth.net 5,674; poetryhut.com 4,527. So about 84% of pages (100,024 of 119,714) sit on user-uploaded items whose Public Domain Mark / CC URL was most likely set by that user, not by a library; the earlier section 3 total of 95,045 Public Domain Mark pages was therefore mostly user-set.

Cautions: (a) contributor on IA names the institution that supplied the physical item; that the same institution set the rights field is likely (it is the source of the "The Library considers" sentences) but not proved by the API; (b) institutional uploader accounts (rule 1, second branch) are a judgement on the address, not a field IA labels; (c) the uploader class assumes the uploader chose the licenseurl.

### Five examples per class (item | pages | contributor | sponsor | scanningcenter | uploader | collection | mark)
library
- 1833duff56684montreal | 2 | - | - | - | music.library@utoronto.ca | canadiansheetmusic; facultyofmusic; toronto | licenseurl=https://creativecommons.org/publicdomain/mark/1.0/
- FlyToTheDesert40974 | 6 | - | - | - | library@mhnsw.au | slm-sheet-music-and-manuscripts; sydneylivingmuseums; patron-library-collection | licenseurl=http://creativecommons.org/licenses/by-nc/3.0/
- RobinAdair54046 | 3 | - | - | - | library@mhnsw.au | slm-sheet-music-and-manuscripts; ... | licenseurl=http://creativecommons.org/licenses/by-nc/4.0/
- anchors-aweigh-ver.-2 | 36 | - | - | - | libspec@uno.edu | uno-sheet-music; folkscanomy_sheetmusic; folkscanomy | licenseurl=https://creativecommons.org/publicdomain/mark/1.0/
- inmemoriamrevwle00mooniala | 252 | University of California Libraries | MSN | iala | scanner-james-hixon@archive.org | cdl; americana | possible-copyright-status=NOT_IN_COPYRIGHT

scanning centre: none (0 items). Items with scanningcenter set (19) all have a contributor, e.g. the University of Illinois Urbana-Champaign items: contributor and sponsor "University of Illinois Urbana-Champaign", scanningcenter "il", uploader jp@archive.org, possible-copyright-status=NOT_IN_COPYRIGHT.

uploader
- 0062AmosToriToVenusAndBack | 162 | - | - | - | brenwken@gmail.com | folkscanomy_sheetmusic; folkscanomy | licenseurl=http://creativecommons.org/publicdomain/mark/1.0/
- MolineOrganInstructor | 116 | - | - | - | smith.library.ny@gmail.com | reference | licenseurl=http://creativecommons.org/publicdomain/mark/1.0/
- bayanists-library-1954 | 18 | - | - | - | meskach@free.fr | folkscanomy_music; folkscanomy | licenseurl=https://creativecommons.org/publicdomain/mark/1.0/
- gracie-schottische-e.-m.-hall | 3 | - | - | - | joelhooks@me.com | folkscanomy_music; folkscanomy | licenseurl=http://creativecommons.org/publicdomain/mark/1.0/
- parke-hunters-waltz-parke-hunter | 8 | - | - | - | joelhooks@me.com | folkscanomy_music; folkscanomy | licenseurl=https://creativecommons.org/publicdomain/mark/1.0/

unknown: none (0 items).

MARKS2: library 19690 pages; scanning centre 0; uploader 100024; unknown 0; items fetched 2876 of 2876
VERDICT: DRAFT

Superseded: the MARKS line at the end of section 1 (unknown 117,888) was computed without the item metadata; section 5 (T174, MARKS2) is the final count from the fetched metadata of all 2,876 items. Limits: the institutional-uploader branch (341 items) is a judgement from the account address; a contributor shows who supplied the physical item, not who set the rights field; the uploader class assumes the uploader chose the licenseurl.
VERDICT: FINAL (counts from the 2,876 stored item metadata files; rule and judgement calls in section 5; awaits the Manager's cold audit)
