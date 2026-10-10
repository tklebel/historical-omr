You are drafting rows for a source registry of a research project on optical music recognition (OMR) of historical
music scores (University of Graz, IDea_Lab; research use under the EU text-and-data-mining research exception).
TASK SCOPE: Aggregators and music-specific portals worldwide: Europeana, DDB, DPLA, HathiTrust, Internet Archive collections, WorldCat digital collections, IIIF registries, RISM digitised links, DIAMM, Cantus/Cantus Index, IMSLP, CPDL, Mutopia, KernScores/CCARH, OpenScore, PDMX, MuseScore public, Bach Digital, Beethoven-Haus, Mozarteum DME, Chopin Online/Polona, Detmold/Paderborn projects (Edirom, Freischuetz, Beethovens Werkstatt), Musescore/Noteflight-like public score sites, Wikimedia Commons sheet-music categories, Choral/church-music archives, band/military music archives.

Goal: list EVERY institution/collection/dataset in this scope that holds digitised notated music (printed or
manuscript, any era) or machine-readable scores, found by systematic search (catalogues of libraries, Wikipedia
"list of national libraries", re3data, IIIF registries, Europeana providers, institutional "digital collections"
pages), not from memory alone. Prefer breadth; 1 row per collection.

Already covered (do NOT repeat these hosts): see /data/nfs/ruggsea/historical-omr/registry/sweep/covered_hosts.txt

Network rules (hard): at most ONE probe request per host (curl -sI or a small API call), at most 1 request per
second overall, User-Agent "historical-omr/0.1 (academic research crawler, IDea_Lab, University of Graz)".
If robots.txt is reachable and disallows the path, do not fetch it. Never try to get around a login, captcha or
anti-bot wall: mark it walled and say which official route (API, IIIF, OAI-PMH, dump, bulk offer) exists instead.
No downloads of content. No browser automation (no playwright/selenium/headless browsers): plain curl only.
Write NOTHING to disk: print the JSON Lines to stdout as your final answer (no prose before or after).

Output: ONLY JSON Lines, one object per source, nothing else, with exactly these keys:
{"name","url","country","kind" (national_library|state_library|university|archive|museum|aggregator|music_portal|omr_dataset|symbolic_corpus|other),
 "content" (scans_printed|scans_manuscript|scans_both|symbolic|paired|unknown),
 "est_pages" (integer estimate of notated-music PAGES or null), "est_basis" (where the number comes from, quoted
 or 'guess'), "access" (iiif|oai_pmh|json_api|mediawiki|ia|repo|download|html_only|none),
 "access_url" (the machine route if any), "status" (usable_now|needs_access|walled|not_worth),
 "status_reason", "licence" (as stated or "unknown"), "evidence_url" (page where you saw the facts),
 "probe" (HTTP status of your one probe, or "not_probed")}
Never invent a number or URL: use null/"unknown" when unsure. Aim for 30-80 rows.
