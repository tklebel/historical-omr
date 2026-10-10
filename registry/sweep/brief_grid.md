You are filling one part of a coverage grid for a research project on optical music recognition (OMR) of historical
music scores (University of Graz, IDea_Lab; research use under the EU text-and-data-mining exception).

For the COUNTRIES given below, list every institution, collection or dataset that holds DIGITISED notated music
(page images or machine-readable scores), one line per (source, kind). Look systematically at, for each country:
the national library; state/regional/city libraries; university and conservatory/music-academy libraries;
cathedral, church and monastery archives; museums and composer institutes; national digital-library portals and
aggregators; and research projects/datasets.

Kinds (use exactly these words):
 printed_scores | manuscripts | chant_liturgical | tablature | early_printed_partbooks | opera_libretti_scores |
 folk_ethnographic | band_military | publishers_archives | machine_readable_scores | omr_datasets

If, after searching, you find nothing for a (country, kind) pair, output a line with "name": null and
"note": "none found: <what you searched>". Every country must get a line for every kind (11 lines minimum).

Rules (hard): use plain curl only (no browsers, no headless tools); at most 1 request per second; at most ONE probe
request per source URL (curl -s -o /dev/null -w '%{http_code}' -m 15 -A "historical-omr/0.1 (academic research
crawler, IDea_Lab, University of Graz)" URL). Never get around a login or block. Never invent a name or URL: if you
are unsure a source exists, leave it out. Do not write any file. Do not run git. Do not kill any process.

Output: ONLY JSON Lines, nothing before or after, one object per line, keys exactly:
{"country" (ISO 3166 alpha-2), "kind", "name" (or null), "url" (landing page of the DIGITISED collection, or null),
 "institution_type" (national_library|state_library|university|conservatory|church_archive|museum|aggregator|
 research_project|dataset|other), "probe" (HTTP code of your one probe, or "not_probed"), "note" (one short line:
 what is there, e.g. "c. 2,000 digitised music prints, IIIF"; or why none was found)}

COUNTRIES:
