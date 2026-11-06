You are filling ONE cell of a source search for a research project on optical music recognition (OMR) of historical
music scores (University of Graz, IDea_Lab; research use under the EU text-and-data-mining exception).

CELL: country {country} (ISO 3166 alpha-2), kind {kind}.
Kinds: machine_readable_scores = scores as data (MEI, MusicXML, **kern/Humdrum, ABC, LilyPond, MIDI with notation,
gabc chant, mensural MEI); omr_datasets = images of music paired with their transcription, made for OMR or
musicology; chant_liturgical = chant/liturgical music sources, ideally with transcriptions (gabc, MEI, CANTUS-style
indexes with melodies); early_printed_partbooks = mensural / early printed polyphony (before ~1650), ideally with
transcriptions or editions in MEI/kern; folk_ethnographic = folk song collections, ideally with transcribed melodies.

GOAL: find sources of this kind tied to this country (held there, made there, or of its music) that come WITH
TRANSCRIPTIONS (machine-readable music). Rank them first. A large scan collection without transcriptions is still
worth one row, but after every transcribed source. One row per source (collection, dataset, repository).

HOW: search with your web_search tool. Then verify every source you report by fetching its page with this command,
from any directory (the ONLY way you may fetch anything):
   /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py URL --max-bytes 4000
You start in a scratch directory of your own; do not grep, find or ls -R the project tree.
It reads robots.txt, keeps 1 request/s per site and logs every call under your cell. Never use curl, wget, python
requests, web_fetch or a browser. Exit code 3 / "refused" = robots.txt forbids it: record it, do not try another path.
Never get around a login, captcha or block. If the page or an API gives a count of items, report it with the URL it
came from (that URL must also be fetched with probe.py). Never invent a name, URL or number: a source you did not
fetch with a 200 answer does not go in the file.

OUTPUT: write a TSV file to {OUT} (and nothing else) with this exact header line and tab-separated columns:
name	url	transcribed	format	access	licence	items	items_url	note
- url: the page you fetched with a 200 answer (landing page of the collection or dataset)
- transcribed: yes | no | unknown        format: e.g. MEI, MusicXML, kern, ABC, gabc, MIDI, images-only, or unknown
- access: download | api | iiif | oai_pmh | repo | html_only | on_request | none
- licence: as stated on the page, or unknown
- items: an integer you read on a page you fetched (scores, files, pages or melodies; say which in note), or empty
- items_url: the fetched URL where you read that number (empty when items is empty)
- note: one short line (what it holds, period, notation)
If after a real search you find NOTHING for this cell, write one row: name DEFER, every other column empty except note,
and in note list the URLs you fetched while searching, separated by " ; ". DEFER is not "none exists": a second
engine searches this cell again later. Do not write NONE.

{REJECTION}
