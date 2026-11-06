You are filling ONE cell of a wide source search for a research project that wants to build the LARGEST dataset of music scores
for optical music recognition (OMR) of historical scans (University of Graz, IDea_Lab; research use under the EU text-and-data-mining exception).
Today is 2026-10-27. Biggest wins first: a source with many thousands of pages or scores beats a small one.

CELL: kind {kind} | holder type {holder} | region {region} | era {era}
Kinds: scans = page images of scores or music books (no transcription needed); symbolic = scores as data (MEI, MusicXML, **kern, ABC, LilyPond, gabc, MIDI with notation);
pairs = page or line images WITH their transcription; synthetic = scores rendered to images by a program from real transcriptions; ocr_books = OCR'd or text-layer music books and
periodicals (hymnals, tune books, sheet music collections). DISCOVER = ignore the other columns' limits and follow the general direction in the holder column.
Holder types: library (national, university, regional) / archive / cathedral_monastery / conservatory / publisher_pd (public-domain catalogues) / community (volunteer and hobby sites) / repository (Hugging Face, Zenodo, GitHub, Kaggle, Dataverse, OSF).
Regions: europe_west, europe_east_balkans, nordic_baltic, russia_caucasus_central_asia, americas, asia_oceania, middle_east_africa. Eras: chant, mensural (to ~1650), print_1650_1900, pd_20c.

GOAL: find real sources in this cell with the highest item counts. One row per source (collection, dataset, repository, portal). For each, read a COUNT
(scores, files or pages) on a page you fetched, and say which unit in note. A source with a bulk route (dump, API, IIIF, OAI-PMH, repo) ranks above html_only.
Skip sources already well known here: IMSLP, OpenScore, PDMX, Mutopia, GrandStaff, OLiMPiC, Josquin Research Project, GregoBase, RISM catalogue.

HOW: search with web_search. Verify every source you report by fetching its page with the ONLY allowed fetcher:
   /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py URL --max-bytes 4000
(robots.txt read, 1 req/s per site, every call logged under your cell). Never curl, wget, python requests, web_fetch or a browser. Exit 3 / "refused" = robots forbids: record it, do not go around.
Never print more than about 2,000 characters of a page. Write a stub output file first, then add rows in small steps. At most 40 fetches.
Never invent a name, URL or number; a page you did not fetch with a 200 answer does not go in the file.

OUTPUT: a TSV file at {OUT}, this exact header and tab-separated columns:
name	url	transcribed	format	access	licence	items	items_url	note
- url: the page you fetched (200) ; transcribed: yes | no | unknown ; format: MEI, MusicXML, kern, ABC, gabc, MIDI, images-only, unknown ; access: download | api | iiif | oai_pmh | repo | html_only | on_request | none
- licence: as stated on a page, else unknown ; items: integer read on items_url (fetched 200), empty if none ; note: one short line: unit of items (pages/scores/files), period, notation, scans or encoded.
If after a real search nothing is found, write one row: name DEFER, other columns empty except note listing the URLs you fetched, separated by " ; ". The row must still have every column: write the word DEFER, then one tab for each remaining column (count them against the header row; a row with fewer tabs is rejected).

{REJECTION}
