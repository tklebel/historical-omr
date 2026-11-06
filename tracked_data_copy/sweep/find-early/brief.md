You are filling ONE cell of a source search for a research project on optical music recognition (OMR) of historical
music scores (University of Graz, IDea_Lab; research use under the EU text-and-data-mining exception).

CELL: notation {notation}, place {place}.

WHAT WE WANT: ground-truth datasets of early music notation: page, staff or line IMAGES paired with a HUMAN-CHECKED
TRANSCRIPTION of that notation (MEI, mensural kern / **mens, gabc, Volpiano, MusicXML, symbol-level annotations,
tablature codes, bounding boxes with classes). Made for OMR, for musicology, or for an edition.
Notations: mensural = white/black mensural notation (c. 1300-1650); chant_square = square (Solesmes-style) neumes;
chant_stgall = St. Gall (and other adiastematic) neumes; chant_aquitanian = Aquitanian neumes; lute_guitar_tablature =
lute, vihuela, guitar, theorbo tablature (French, Italian, German); keyboard_tablature = early keyboard tablature
(German organ tablature, Spanish cifra, intabulations).
modal_notre_dame = Notre-Dame / modal rhythmic notation of organum and conductus (c. 1170-1300), square notes in ligatures.
Places: praig_mirrors = public copies or derivatives of the PRAIG/Alicante sets (Capitan, Guatemala, BNE, Zaragoza,
SEILS), on any site; ddmal_mcgill = DDMAL / McGill (Cantus Ultimus, SIMSSA, Rodan, MEI corpora); cantus_ultimus =
CANTUS database and Cantus Ultimus; gregobase = GregoBase; diamm = DIAMM; paper_supplements = data linked from ISMIR,
WoRMS and DLfM papers (proceedings pages, their GitHub/Zenodo links); university_repositories = institutional data
repositories of universities; bne / gallica_bnf / bsb / onb / british_library = that national library's open-data,
digital-collection or dataset portals; the rest (zenodo, github, huggingface, osf, figshare, rism_digital, imslp) are
the site of that name. Added 2026-10-18: europeana, e_codices (e-codices.unifr.ch) and zooniverse (its music
transcription projects) are the site of that name; cmme = the Computerized Mensural Music Editing project and its
files; e_laute = the E-LAUTE lute tablature project (Vienna/Wuerzburg); measuring_polyphony = the Measuring Polyphony
project (mensural MEI); neumz = Neumz / the Solesmes-based chant platform; music_encoding_org = MEI sample
collections and corpora linked from music-encoding.org. Search only that place for this notation.

RANK: sets with images AND transcriptions first. A transcription-only corpus of this notation is the second kind worth
a row. Scans without any transcription only if nothing else exists, last.

HOW: search with your web_search tool. Then verify every source you report by fetching its page with this command,
from any directory (the ONLY way you may fetch anything):
   /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py URL --max-bytes 4000
You start in a scratch directory of your own; do not grep, find or ls -R the project tree.
It reads robots.txt, keeps 1 request/s per site and logs every call under your cell. Never use curl, wget, python
requests, web_fetch or a browser. Exit code 3 / "refused" = robots.txt forbids it: record it, do not try another path.
Never get around a login, captcha or block. Never invent a name, URL or number: a source you did not fetch with a 200
answer does not go in the file.

EVERY transcribed source must give: url = the page the data is DOWNLOADED from (record page, repository, release or
API listing), and items = how many transcribed items it holds (pages, staves, lines or files; say which in note),
read on a page you fetched, with that page as items_url. A transcribed row without items is rejected.

OUTPUT: write a TSV file to {OUT} (and nothing else) with this exact header line and tab-separated columns:
name	url	transcribed	format	access	licence	items	items_url	note
- transcribed: yes | no | unknown        format: e.g. MEI, mens-kern, gabc, Volpiano, MusicXML, symbol boxes, images-only
- access: download | api | iiif | oai_pmh | repo | html_only | on_request | none
- licence: as stated on the page, or unknown
- items: an integer you read on a page you fetched, or empty (never empty when transcribed is yes)
- items_url: the fetched URL where you read that number
- note: one short line: notation, images yes/no, what is transcribed, period, the paper it comes from if any
If after a real search you find NOTHING for this cell, write one row: name DEFER, every other column empty except note,
and in note list the URLs you fetched while searching, separated by " ; ". Do not write NONE.

{REJECTION}
