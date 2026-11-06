You fill ONE cell of a COMPETITORS table: the largest existing datasets of music, with real counts, for a project that wants to build the largest
dataset of historical music scores. Today is 2026-10-27.
CELL: {target}   (a named dataset to measure, or a column to search for its largest dataset)
Columns: omr_pairs = scanned or rendered score pages WITH a symbolic transcription (count page+transcription pairs; GrandStaff, OLiMPiC, DoReMi, DeepScores, PrIMuS/Camera-PrIMuS, MUSCIMA++, Capitan, ...);
symbolic = scores as data (count scores; PDMX, KernScores, OpenScore, Mutopia, CPDL, DCML, MuseScore-derived sets, ...); scans_only = score scans without transcription (count pages; IMSLP, national libraries, Internet Archive, RISM-linked digitisations, ...);
midi = MIDI files (reference column only; GigaMIDI, Lakh, Aria-MIDI, ...).
For a named dataset: find its official page or paper page and read the count, licence and year. For a column cell (starts with "LARGEST"): search with web_search for the biggest datasets in that column, report up to 5, each measured.
HOW: fetch every page you cite ONLY with
   /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py URL --max-bytes 6000
(robots-aware, logged under your cell; never curl, wget, requests or a browser; refused = accept). Print no more than about 2,000 characters of a page. At most 30 fetches.
Write a stub output file first. Never invent a number: count_quote is a sentence copied from count_url (which you fetched with a 200 answer) that states the count. If the page gives no count, say so in note and use the best fetched page (paper abstract page) that does.
OUTPUT: TSV at {OUT}, header exactly:
dataset	column	count	unit	licence	year	count_url	count_quote	note
count = integer; unit = pages | scores | pairs | files; licence as stated on a fetched page; year = release year.
{REJECTION}
