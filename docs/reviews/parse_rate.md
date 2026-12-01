# Parse rate on 200 pool scans (T117, issue #56), 2026-12-01

Stamp (date -u): 2026-12-01 about 09:00Z. CPU for the finder and the join, one card for the decode. No score: pool pages have no true score.

parsed 136 of 200

## What was run
- Pages: 200 pages drawn at random (python random.seed(1201), random.sample) from `data/pools/scans.jsonl` (332,788 whole scanned pages of three libraries; images in `data/store`, all 200 present). Drawn: Bavarian State Library 72, Internet Archive 71, Czech library Kramerius 57. Manifest: `/data/nfs/datasets/historical-omr/shared/demo_1201/pool200/manifest.jsonl`. The pool is every unlabelled scanned page, not only music pages.
- Page reader (`ops/page_reader.py`, branch exp/page-reader, commit d3f0bad8): homr finds the systems on the page (every system cut, whatever its staff count), our model reads each system, the systems are joined into one MusicXML per page.
- Model: hero1.mix50.s0 step 96,000 (weights md5 f2d997b6b00e0d05f9d744ca96b68309). Decode: greedy, as the page reader does; not the beam 8 + rerank of the talk.
- "Parsed" = at least one system found and read, and the joined MusicXML loads with music21 (the loader the scorer uses). It says the pipeline produced a valid file, not that the music is right.
- homr: version 0.7.1 from PyPI in a fresh environment (`/data/nfs/datasets/historical-omr/shared/demo_1201/pool200/homr-venv`); the staff net (segnet_308, 57 MB) was downloaded on 2026-12-01 from the homr release page, because no installed copy was known to me. The pagereader worker replied afterwards: their finder runs the fp16 segnet (HOMR_GPU=1, venv data/tmp_t37/venv) and only that copy is installed there, while mine ran the fp32 net on the CPU. The two can find slightly different systems, so the page-level SMB and Lieder rows and this pool count are not strictly the same finder; the pool count was not repeated with the fp16 net.
- Counts script: `ops/pool_parse_rate.py`; per-page rows: `docs/reviews/parse_rate_rows.json`.

## Result
| class | pages |
|---|---|
| parsed | 136 |
| homr finds no staff ("No staffs found") | 49 |
| homr finds no note heads or clefs | 12 |
| joined file does not load (division by zero in music21, 1 Bavarian page, 1 Kramerius page) | 2 |
| systems found but none converted to MusicXML | 1 |

By library, parsed of pages: Bavarian State Library 49 of 72, Internet Archive 42 of 71, Kramerius 45 of 57.

On the 136 parsed pages 660 systems were found (median 4 per page; 682 on the 139 pages where homr found any). 4 of the 682 systems ran to the length limit, 2 systems could not be converted. 4 parsed pages hold a system that ran to the length limit.

## What the failures are
I looked at every fifth failed page (12 pages as thumbnails). 11 are pages with no staff notation: running text, a table of contents, a publisher catalogue, a cover, a blank grey page, a ruled table. 1 is chant notation (square neumes on a four-line staff) with the text between the lines. So the 61 finder failures are mostly correct refusals on pages that hold no music, not misses on music pages. The other 64 failed or partly failed pages were not looked at one by one.

## Limits of this number
- 136 of 200 is not "136 pages read correctly": no page was compared with a true score, and the pool contains text pages on which homr may also find staves that are not there (not checked: the 136 were not inspected by eye).
- One draw of 200 pages, one model start, one decode run.
