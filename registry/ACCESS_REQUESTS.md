# Access requests to file — 2026-10-11

Ruggero's rule, relayed by the manager on 2026-10-11:
- Web forms only: HF gated forms, Zenodo request forms, web forms and click-throughs.
- Never an e-mail sent as him. Sources that can only be requested by e-mail are marked "dropped: email only".

The manager submits the forms. Requests already filed and pending are left out:
- PRAIG/SMB;
- antoniorv6/smtpp_polish_scores;
- antoniorv6/smtpp_mozarteum;
- guangyangmusic/legato-2.

Each form's fields were read from the HF API's `cardData.extra_gated_fields`, fetched through ops/probe.py at 2026-10-11 ~15:33Z. Each status was read with ops/hf_gate_probe.py at 15:34Z.

## To file

| # | Dataset (what it is) | How | Form fields | Text for each field | Status 15:34Z |
|---|---|---|---|---|---|
| 1 | `PRAIG/JAZZMUS`: 163 real scanned jazz lead sheets with exact transcriptions. Training. CC-BY-NC-4.0 | HF gated form (manual approval): https://huggingface.co/datasets/PRAIG/JAZZMUS → "Request access" | Affiliation (text) | Affiliation: `University of Graz, IDea_Lab (non-commercial research on optical music recognition of historical scores)` | FILED 2026-10-11 15:36Z by the manager (Affiliation: "University of Graz, IDea_Lab (non-commercial research)"); awaiting review |
| 2 | `PRAIG/Einsiedeln_staffLevel`: Gregorian chant manuscript staves (Einsiedeln) with transcriptions. Training | HF gated form: https://huggingface.co/datasets/PRAIG/Einsiedeln_staffLevel | Affiliation (text) | same as #1 | FILED 2026-10-11 15:36Z by the manager (Affiliation: "University of Graz, IDea_Lab (non-commercial research)"); awaiting review |
| 3 | `PRAIG/Salzinnes_staffLevel`: chant staves from the Salzinnes antiphonal. Training | HF gated form: https://huggingface.co/datasets/PRAIG/Salzinnes_staffLevel | Affiliation (text) | same as #1 | FILED 2026-10-11 15:36Z by the manager (Affiliation: "University of Graz, IDea_Lab (non-commercial research)"); awaiting review |
| 4 | `PRAIG/Solesmes_staffLevel`: chant staves (Solesmes). Training | HF gated form: https://huggingface.co/datasets/PRAIG/Solesmes_staffLevel | Affiliation (text) | same as #1 | FILED 2026-10-11 15:36Z by the manager (Affiliation: "University of Graz, IDea_Lab (non-commercial research)"); awaiting review |
| 5 | `PRAIG/PrIMuS`: ~87k rendered single staves with transcriptions (synthetic). Training. CC-BY-NC-4.0 | HF gated form: https://huggingface.co/datasets/PRAIG/PrIMuS | Affiliation (text) | same as #1 | FILED 2026-10-11 15:36Z by the manager (Affiliation: "University of Graz, IDea_Lab (non-commercial research)"); awaiting review |
| 6 | `meta-llama/Llama-3.2-11B-Vision`: the base model under the Legato OMR model. Needed only if we run or fine-tune Legato ourselves | HF gated form: https://huggingface.co/meta-llama/Llama-3.2-11B-Vision | First Name; Last Name; Date of birth (date picker); Country; Affiliation; Job title (one of Student / Research Graduate / AI researcher / AI developer/engineer / Reporter / Other); geo (filled automatically from the submitting IP); checkbox accepting the Llama 3.2 Community License and the Meta Privacy Policy | First/Last Name, Date of birth: Ruggero's (the manager has them). Country: `Austria`. Affiliation: `University of Graz`. Job title: `AI researcher` (or `Research Graduate`, Ruggero's choice). Checkbox: tick | DROPPED 2026-10-12 (manager): Meta refuses Llama 3.2 Vision to EU users and we do not misstate the country; off the gated list. REFUSED 15:36Z: "403 You cannot access this model from your country". The Llama 3.2 multimodal licence excludes people based in the EU. Not worked around. Consequence: Legato runs only if its released weights are self-contained, with no Llama download |
| 7 | Trove API key (National Library of Australia): needed to count and list Australian sheet-music scans. Low priority | Web form: a registered Trove account, then an API key application. Instructions: https://trove.nla.gov.au/about/create-something/using-api (fetched 200 at 15:3xZ; the form's own fields not read) | Not read (behind a login) | Use: `Non-commercial research: counting and listing digitised public-domain sheet music for optical music recognition research (University of Graz)` | NOT FILED: needs a new account verified by e-mail; low priority |

The PRAIG forms ask only for Affiliation. None of the seven forms has a purpose field, so no justification text is needed beyond the field texts above.

## Not filed

| Dataset | Why |
|---|---|
| IMSLP bulk PDFs (~16M pages; the largest single source) | Dropped: email only. IMSLP:Mirroring (read 2026-10-11 through the imslp.org API, robots-allowed) is a scheme for hosting a public IMSLP mirror, not a download route. It asks for a 24/7 data-centre server with a static IP, at least 100 GB, ssh and web servers, and an e-mail to User:Feldmahler with the server address and ssh credentials. No web form. |
| Europeana API key | Its sign-up page (pro.europeana.eu) refuses our client (robots.txt 403), so the form was not read. The public demo key covers counting; a key is not needed yet. |
| SEILS / Il Lauro Secco (151 mensural pages) | Zenodo 3527868 is open but holds only the paper. The registry lists a git route for the data. No form exists; to be rechecked as an open download. |
| Capitan, Guatemala choirbook OMR set, BNE polyphony books, Zaragoza manuscripts (PRAIG/Alicante mensural sets) | Dropped: email only. |
| FMT-C / FMT-M (IMF-CSIC) | Dropped: email only. |
| e-rara, e-manuscripta (ETH Library; ~455k pages) | Dropped: email only (robots.txt allows only search engines). |
| DIAMM (~191k pages) | A site account exists, but bulk use behind the login is not offered. Dropped: email only. |
| Freischütz Digital / Weber edition, Digital Mozart Edition | Dropped: email only. |
| OSSQ-OMR (string-quartet scans) | Not yet published (HF API 401). Nothing to request. |
| NB Norway noter (~459k pages) | 97 of 100 sampled items are viewable only from Norwegian IPs. No form grants that. Dropped. |
| Other needs-access libraries in `registry/places.jsonl` (Bruckner Online, Utrecht, ThULB Jena, OSZK, Besançon, ...) | Each would need a permission e-mail. Dropped: email only. |
