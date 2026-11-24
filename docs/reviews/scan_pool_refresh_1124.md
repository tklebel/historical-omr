# Scan pool refresh (T172, 2026-11-24)

Status: DRAFT. Stamp (date -u, taken right before writing this file): 2026-11-24T09:53:33Z.
CPU only, no upload, no fetch. data/store and data/scans were only read.

## Cause
data/pools/scans.jsonl (written 2026-10-16 12:59) was older than the page ledgers it is built from (data/ledger/scans_pages_*, appended until 2026-10-20). The ledger already holds every page in the store. Nothing had to be mapped from manifests: each store image has a sidecar (data/store/xx/yy/<sha>.json) with library, item_id, page_index and rights, and every sidecar agrees with the ledger row of the same (library, item_id, page_index). Store-only pages (in a sidecar, not in the ledger): 0.

## Commands
```
systemd-run --user --scope -p MemoryMax=24G uv run python ops/refresh_scan_pool.py --dry   # stats only
systemd-run --user --scope -p MemoryMax=24G uv run python ops/refresh_scan_pool.py          # writes
.venv/bin/python ops/scan_pool_counts.py     # daily counts line, the normal way
```
New script: ops/refresh_scan_pool.py. It reads the ledgers and every image sidecar in data/store, drops every page of a book in firewall/excluded_source_items.txt into data/pools/scans_excluded.jsonl, checks that no excluded item id is left in the pool, checks that every sha file exists, refuses to write if any page is unmapped or any file is missing, and writes by temp file and rename. Old pool kept as data/pools/scans.jsonl.before-1124 (240,378 rows, copy with timestamp preserved). Also written: data/pools/scans_excluded.jsonl, data/pools/scans_refresh.stats.json, data/pools/scans.summary.json (same format as before plus a refreshed_by line). The old firewall/pool.py scans would also have produced this pool; the new script adds the sidecar cross-check and the excluded file.

## Rows per library
| library | before | after | added |
|---|---|---|---|
| bsb_mdz | 72,594 | 120,213 | +47,619 |
| internet_archive | 75,959 | 120,750 | +44,791 |
| mzk-kramerius | 91,520 | 91,520 | +0 |
| slub-oai | 305 | 305 | +0 |
| total | 240,378 | 332,788 | +92,410 |

Distinct sha in the pool: 330,536. Distinct sha excluded: 2,967. Together 333,503 = the 333,503 image files in data/store (count from the earlier report, scan_pages_release_1124.md; sidecar walk found no image sidecar outside the pool or the excluded file).
Files missing from store: 0 (os.path.exists on every sha of pool and excluded rows).
Unmapped pages (image in store without library, item or page index): 0. Sidecars whose sha256 differs from the file name or from the ledger: 0. Non-image or other-library sidecars skipped: 0.
Rows with the same sha as another row (same picture twice): 2,252.

## Excluded by book id
- 2,968 rows in data/pools/scans_excluded.jsonl, all mzk-kramerius, 29 books. Excluded by item_id against firewall/excluded_source_items.txt (31 books, MusiCorpus OmniOMR test and validation books; 2 of the 31 have no downloaded page).
- Check by book id (independent script, scratchpad chk.py): item ids of scans.jsonl that equal any token of the eval and calibration manifests (data/eval/*/manifest.jsonl, data/calibration/*/manifest.jsonl, eval/eval_works.jsonl, eval/calibration_works.jsonl): 0. Same check as substring for ids of 12 characters or more: 0. Item ids of the excluded list found in scans.jsonl: 0. The 31 MZK uuids in the eval manifests are exactly the 31 books of the excluded list (set comparison, no difference). Limit: the other eval sets (collabscore, openscore, polish, olimpic-scanned) name no library book in their manifests, only file names, composers or song numbers, so for them the id check can only show that no id appears; it cannot show that a book of another library holds the same work. Same-picture check: 3,644 image sha256 listed in those manifests, 0 equal to a pool sha.
- Gap 2,968 vs 2,967: 2,968 is rows, 2,967 is files. Two pages of book uuid:11ccf60d-cc2e-4843-806c-f647e910fa13 (page_index 3 and 30) are the same image (sha bec59be7...a5af), stored once.

## Rights strings of the pool (rows)
| rows | rights string as stored |
|---|---|
| 84,343 | `accessibility:public; licenses:public` |
| 79,181 | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/` |
| 71,203 | `https://creativecommons.org/publicdomain/mark/1.0/` |
| 41,918 | `https://creativecommons.org/licenses/by-nc-sa/4.0/` |
| 12,874 | `licenseurl=https://creativecommons.org/publicdomain/mark/1.0/` |
| 7,092 | `https://rightsstatements.org/vocab/NoC-NC/1.0/` |
| 6,333 | `possible-copyright-status=NOT_IN_COPYRIGHT` |
| 6,318 | `accessibility:public; licenses:` |
| 4,724 | `licenseurl=https://creativecommons.org/licenses/by-nc/4.0/` |
| 3,165 | `licenseurl=https://creativecommons.org/publicdomain/zero/1.0/` |
| 2,800 | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/ / rights=This work is in the public domain.` |
| 2,627 | `licenseurl=http://creativecommons.org/licenses/by-nc/3.0/` |
| 1,686 | `possible-copyright-status=Public domain. The Library considers that this work is no longer under copyright protection` |
| 1,508 | `licenseurl=http://creativecommons.org/licenses/publicdomain/` |
| 1,295 | `possible-copyright-status=Public Domain` |
| 861 | `licenseurl=http://creativecommons.org/publicdomain/zero/1.0/` |
| 858 | `accessibility:public; licenses:mzk_public-muo` |
| 794 | `licenseurl=http://creativecommons.org/licenses/by-nc/4.0/` |
| 756 | `licenseurl=https://creativecommons.org/licenses/by/4.0/` |
| 440 | `licenseurl=http://creativecommons.org/licenses/by/3.0/` |
| 350 | `licenseurl=http://creativecommons.org/publicdomain/mark/1.0/ / rights=Public domain. No restrictions on use.` |
| 305 | `Public Domain Mark 1.0 http://creativecommons.org/publicdomain/mark/1.0/ / Open Access http://purl.org/coar/access_right/c_abf2 / publicdomain / pdm` |
| 237 | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/3.0/` |
| 236 | `licenseurl=http://creativecommons.org/licenses/by/4.0/` |
| 223 | `licenseurl=https://creativecommons.org/licenses/by-sa/4.0/` |
| 131 | `licenseurl=http://creativecommons.org/licenses/by-nc/3.0/us/` |
| 102 | `licenseurl=http://creativecommons.org/licenses/by/3.0/ / rights=This book was printed in 1904, and is in the public domain with in the United States since it wa` |
| 84 | `possible-copyright-status=Public domain. The BHL considers that this work is no longer under copyright protection. / rights=The contributing institution believe` |
| 78 | `rights=Public Domain` |
| 72 | `licenseurl=http://creativecommons.org/licenses/by/3.0/us/` |
| 56 | `licenseurl=http://creativecommons.org/licenses/by/3.0/us/ / rights=GNU Free Document License` |
| 26 | `licenseurl=http://creativecommons.org/licenses/by-sa/3.0/` |
| 24 | `licenseurl=https://creativecommons.org/licenses/by-nc-sa/4.0/` |
| 22 | `possible-copyright-status=Public domain. Published 1923-1963 with notice but no evidence of copyright renewal found in Stanford Copyright Renewal Database. Cont` |
| 19 | `licenseurl=https://creativecommons.org/licenses/by-nc/4.0/ / rights=Commercial use of images is subject to service fees. We require that all images be credited ` |
| 18 | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/3.0/us/` |
| 9 | `licenseurl=http://creativecommons.org/licenses/by-sa/4.0/` |
| 6 | `licenseurl=http://creativecommons.org/publicdomain/zero/1.0/ / rights=NO COPYRIGHT - UNITED STATES  The organization that has made the Item available believes t` |
| 6 | `licenseurl=https://creativecommons.org/licenses/by/4.0/legalcode / rights=For questions or information about duplication, licensing, or copyright status for thi` |
| 3 | `licenseurl=http://creativecommons.org/licenses/by-nc-sa/4.0/` |
| 2 | `licenseurl=http://creativecommons.org/licenses/by/4.0/ / rights=Composer: Broove Transcription: Rudi Fiasco` |
| 1 | `rights=Public domain` |
| 1 | `licenseurl=https://creativecommons.org/publicdomain/mark/1.0/ / rights=I have decided to release these into the public domain.` |
| 1 | `accessibility:public; licenses:onsite-sheetmusic` |

Counts are rows, not files. Grouping by licence tier is not changed here (see scan_pages_release_1124.md section 4); the new pages add bsb_mdz rights rightsstatements NoC-NC 7,092 and more CC BY-NC-SA, and internet_archive rows with the strings above.

POOL: 332,788 rows; excluded 2,968; eval books in pool 0
VERDICT: DRAFT
