Published rate limits for the 20 largest queue hosts, sonnet agent (audited on sonnet), 2026-11-13; robots.txt lines read through WebFetch summaries, not raw. Result: no host publishes a limit in requests per second; big_hosts.txt unchanged.

# Published rate limits per host (checked 2026-11-13, WebFetch/WebSearch, max 4 calls per host)

Confidence: high = quoted from the host's own file/page; low = third-party or inferred; none = nothing found.
robots.txt fetched through WebFetch (summarised by a small model; Crawl-delay lines quoted as returned).

| host | quoted limit | url | confidence |
|---|---|---|---|
| archive.org | none found. robots.txt has no Crawl-delay ("Welcome to the Internet Archive!", Disallow /control/ /report/). Search "archive.org API rate limit requests per minute documented developer": only a generic 429 page ("You've reached the limit for the number of requests that can be made in a short period of time. Please wait a moment and try again.") with no number. developers page /developers/internet-archive-api.html was 404. | https://archive.org/robots.txt | none |
| api.nb.no | none found. robots.txt 404; api.nb.no root is a Swagger UI with no limit text; search for rate limit/terms found nothing. | https://api.nb.no/robots.txt (404) | none |
| api.repository.cam.ac.uk | none found. robots.txt fetched, no Crawl-delay line (reported as 404/no lines; unavailable per RFC 9309). | https://api.repository.cam.ac.uk/robots.txt | none |
| dar.bibalex.org | none found. robots.txt 404. | https://dar.bibalex.org/robots.txt | none |
| digital-collections.princeton.edu | none found. robots.txt no Crawl-delay; search for Figgy/DPUL rate policy found nothing. | https://digital-collections.princeton.edu/robots.txt | none |
| dspace.mit.edu | none found. robots.txt no Crawl-delay; DSpace rate-limit search found only community threads. | https://dspace.mit.edu/robots.txt | none |
| era.ed.ac.uk | none found. robots.txt no Crawl-delay. | https://era.ed.ac.uk/robots.txt | none |
| huggingface.co | "Anonymous user (per IP address) | API 500 | Resolvers 3,000 | Pages 100"; "All quotas are calculated over 5-minute fixed windows." (Free user: 1,000 / 5,000 / 200). Page says "Here are the current rate limits (in September '25)"; anonymous/free values "subject to change". | https://huggingface.co/docs/hub/rate-limits | high |
| imslp.org | "Crawl-delay: 2" in group "User-agent: *" | https://imslp.org/robots.txt | high (line quoted; group confirmed in second fetch) |
| manus.iccu.sbn.it | none found. robots.txt allows everything, no Crawl-delay. | https://manus.iccu.sbn.it/robots.txt | none |
| oai.bnportugal.gov.pt | none found. robots.txt 404. | https://oai.bnportugal.gov.pt/robots.txt (404) | none |
| openresearch-repository.anu.edu.au | none found. robots.txt no Crawl-delay. | https://openresearch-repository.anu.edu.au/robots.txt | none |
| polona2.pl / polona.pl | none found. polona.pl/robots.txt returned only the title "Polona" (JS app, no rules readable); search for API limits/terms found only generic National Library conditions of use with nothing on automated access. | https://polona.pl/robots.txt | none |
| raw.githubusercontent.com | none published for raw. Search: GitHub changelog 2025-05-08 says new unauthenticated limits cover "downloading files from raw.githubusercontent.com" but states no number in the retrieved text; 60/hour appears only in secondary sources. | https://github.blog/changelog/2025-05-08-updated-rate-limits-for-unauthenticated-requests/ | low (no number) |
| api.github.com | "The primary rate limit for unauthenticated requests is 60 requests per hour." Secondary: "No more than 100 concurrent requests are allowed."; "No more than 900 points per minute are allowed for REST API endpoints."; "no more than 80 content-generating requests per minute", "no more than 500 content-generating requests per hour". | https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api | high |
| rism.online | "Crawl-delay: 5" under the default group (also SemrushBot 60, AhrefsBot 30). GPTBot, ClaudeBot, MJ12bot, PerplexityBot barred from the whole site. | https://rism.online/robots.txt | high (line from summary of fetched file; the User-agent: * group stated by the fetcher) |
| sbc.org.pl | none found. robots.txt has no Crawl-delay (Disallow on /Content/*/zip*, /Content/*/download*, dlibra search paths; Amazonbot blocked). | https://sbc.org.pl/robots.txt | none |
| utheses-gateway.univie.ac.at | none found. robots.txt 404. | https://utheses-gateway.univie.ac.at/robots.txt (404) | none |
| www.digitale-sammlungen.de | none found. robots.txt has `User-Agent: *` with empty Disallow, no Crawl-delay. Search for API terms/limits (German) returned nothing about BSB. | https://www.digitale-sammlungen.de/robots.txt | none |
| www.liederenbank.nl | "Crawl-Delay: 30" under `User-Agent: *` | https://www.liederenbank.nl/robots.txt | high |
| www.nl.go.kr | none found. robots.txt no Crawl-delay. | https://www.nl.go.kr/robots.txt | none |

Queries run besides robots.txt: archive.org API rate limit; api.nb.no rate limit terms; BSB digitale-sammlungen API Nutzungsbedingungen; Polona API rate limit; raw.githubusercontent rate limit; DSpace rate limit (cam/mit/ed, one shared search); Princeton Figgy/IIIF rate limit (one search). Hosts with 404 robots.txt count as unavailable (proceed per project rule).
