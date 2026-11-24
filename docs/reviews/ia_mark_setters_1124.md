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
