# Tiers of the unlabelled scan pages, after the T174 mark-setter count (2026-11-24; Manager's conservative rule; DRAFT)
Rule (Manager 11-24): for Internet Archive only the 590 items where a contributor or sponsor is set count as library-set for the open tier; the 341 institutional-uploader items (judged from the account address) are held until a field or page shows the institution set the rights; the 100,024 uploader-set pages are held. Page counts: ops/t174_marks2.py and tmp/t174_pagecount.json (pool plus store-only pages, 119,714 in all); BSB, SLUB and MZK counts are pool rows (docs/reviews/scan_pool_refresh_1124.md, 332,788 rows), which count a page once per row (2,252 rows share an image with another row). No machine transcription exists for any of these pages (D-2026-11-24-i). The 2,968 eval-set MZK rows are excluded from every list.

| Group | Pages | Tier | What sets it |
|---|---|---|---|
| BSB, rights statement Public Domain Mark 1.0 (library-set) | 71,203 | A (open) | MDZ FAQ: "may be copied, modified, distributed and performed, including for commercial purposes, without having to ask for permission" |
| SLUB, Public Domain Mark | 305 | A (candidate; SLUB's own terms page not found) | pool string only |
| IA, 590 items with contributor or sponsor set: licence-grade open mark (Public Domain Mark 1,046; CC0 6; CC public-domain dedication 116; CC BY 4.0 238) | 1,406 | A (open, attribution for CC BY) | licenseurl in the item metadata; set by the contributor/sponsor only as far as the metadata shows |
| IA, same 590 items: a library statement 'Public domain' / 'The Library considers ... no longer under copyright' / BHL (possible-copyright-status) | 3,083 | A candidate (a statement, not a licence; held until a page confirms) | possible-copyright-status |
| IA, same 590 items: possible-copyright-status NOT_IN_COPYRIGHT | 6,271 | A candidate (a status flag, not a licence; held until read) | possible-copyright-status |
| IA, same 590 items: other (GFDL-tagged CC BY 3.0 56; CC BY 4.0 with a contact note 6; rest) | 63 | held | unclear |
| IA, same 590 items: CC BY-NC 4.0 / 3.0 | 3,308 | C (non-commercial) | licenseurl |
| BSB, 'No copyright – non-commercial use only' (Google scans) | 49,010 | C | MDZ FAQ: "may be used for non-commercial purposes" |
| IA, 341 institutional-uploader items | 5,559 (PDM 2,059; CC BY 3,500) | held | address-based judgement |
| IA, uploader-set marks | 100,024 | held | the uploader chose the licenseurl |
| MZK (Moravian Library) | 91,520 | E (link-only) | 'public' is an access class; no reuse text read |
IA 590-item total 14,131 pages = 1,406 + 3,083 + 6,271 + 3,308 + 63. Conservative open-tier count for Internet Archive pages: the 590-item pages without the non-commercial ones, 10,823 pages, of which only 1,406 carry a licence-grade mark; the other 9,354 rest on a status field or a library statement and are 'A candidate' until read. BSB 'In Copyright' pages, if any, and the 29,302 earlier-counted BSB non-commercial figures are superseded by the refreshed pool numbers in scan_pool_refresh_1124.md.
Library terms: only BSB and BLB have a quotable reuse sentence (docs/reviews/library_terms_scans_1124.md); all others 'terms not read'; open-tier pages are tier by rights string, with no claim beyond the string.
VERDICT: DRAFT
