You are measuring entries of a source registry for a research project on optical music recognition (OMR) of
historical music scores (University of Graz, IDea_Lab; research use under the EU text-and-data-mining exception).
For EACH of the places listed at the end (one JSON object per line), find out how many pages of digitised NOTATED
MUSIC (printed or handwritten scores, parts, music manuscripts; NOT books about music, libretti, recordings, letters,
watermarks, catalogue cards) the place holds, and whether we can get them by machine.

How to measure, best first (say which one you used in "est_method"):
 1. A live machine route (search API, OAI-PMH completeListSize, IIIF collection, JSON facet count, SRU numberOfRecords)
    filtered to notated music: read the item count it returns. Then open 3-5 item records/manifests and take the
    median number of page images per item. est_pages = count x median.
 2. A count of notated-music items or pages the institution states on its own site (quote the sentence and URL).
    If only items are stated, multiply by the median pages of 3-5 items you opened, or say "pages per item not read".
 3. If the "rism_sources" field is given and nothing better exists: est_pages = rism_sources x median pages of 3
    items you opened from the given url pattern; say "RISM-linked sources only, lower bound".
 If none works, est_pages = null and "est_method" says exactly why ("count pending: <reason>").
Never invent a number or a URL. A whole-library total (all books, all objects) is NOT a music count.

Status (one of): usable_now (open machine or plain HTTP route works without login) | needs_access (account, key,
licence agreement or mirror request needed - say which) | walled (anti-bot wall, 403 to plain requests, captcha; say
the official route around it: API, IIIF, OAI-PMH, data dump, bulk offer - and whether you confirmed that route) |
not_worth (no notated music, or fewer than ~200 pages, or duplicate of another place - say which).

Network rules (hard): plain curl only, no browsers or headless tools. At most 1 request per second to any host, at
most 12 requests per place. User-Agent: "historical-omr/0.1 (academic research crawler, IDea_Lab, University of
Graz)". Fetch /robots.txt of a host first; if it is reachable and disallows the path, do not fetch that path (say so).
If robots.txt is unreachable, proceed. Never try to get around a login, captcha or block. Download no content beyond
the small API answers/manifests needed to count. Do not kill any process. Do not run git. Write NOTHING to disk.

Output: ONLY JSON Lines, exactly one line per input place, in the input order, nothing before or after, keys:
{"host" (copy from input, unchanged), "name", "query_url" (the exact URL whose answer gave the count, or null),
 "count_items" (int or null), "count_query_date": "2026-10-10", "sample_items" (list of up to 5 item URLs/ids opened),
 "pages_per_item_median" (number or null), "est_pages" (int or null), "est_method" (method number + how, quoted
 numbers), "access" (iiif|oai_pmh|json_api|sru|mediawiki|ia|repo|download|html_only|none), "access_url",
 "status", "status_reason", "licence" (as stated, or "unknown"), "notes"}

Places:
