# Terms of use for 7 walled hosts (2026-11-21)

Method: WebSearch to find the terms page, then one WebFetch per host on that page. Six of seven fetches returned HTTP 403 (not retried, no workaround). Only hymnary.org was readable. "NOT FOUND" means the page text could not be read, so no verbatim quote and no licence is claimed. The "search-engine summary" column is a paraphrase from WebSearch snippets, NOT verbatim and NOT verified; do not cite it as the terms.

| Host | Terms page URL (as fetched) | Fetch | Verbatim quote | Licence |
|---|---|---|---|---|
| cpdl.org | https://www.cpdl.org/wiki/index.php/ChoralWiki:CPDL | 403 | NOT FOUND | NOT FOUND |
| gallica.bnf.fr | https://gallica.bnf.fr/accueil/fr/html/conditions-dutilisation-de-gallica | 403 | NOT FOUND | NOT FOUND |
| hymnary.org | https://hymnary.org/copyright | OK | see below (nothing on automated access) | No open licence named; site content (c) Harry Plantinga; per-item notices govern |
| cudl.lib.cam.ac.uk | https://cudl.lib.cam.ac.uk/terms/ | 403 | NOT FOUND | NOT FOUND |
| nli.org.il | https://www.nli.org.il/en/at-your-service/terms-of-use | 403 | NOT FOUND | NOT FOUND |
| bndigital.bn.gov.br | https://bndigital.bn.gov.br/sobre-a-bndigital/politicas-de-digitalizacao/ (no dedicated terms page found) | 403 | NOT FOUND | NOT FOUND |
| musopen.org | https://musopen.org/tos/ | 403 | NOT FOUND | NOT FOUND |

## hymnary.org (read, https://hymnary.org/copyright)

(b) reuse of content, verbatim (the fetch tool returned these as quotes):
- "Hymnary.org website and special contents copyright 2007-present Harry Plantinga."
- "Some texts, tunes, images, and other resources are in the public domain and some are copyrighted with rights reserved."
- "Look for a copyright notice on each hymn tune, text, or other resource for more information on usage restrictions."

(a) automated download / text mining: the page says nothing. A separate ToS page was not found by search; the FAQ (https://hymnary.org/faq) was not fetched.

## Unreadable pages: search-engine summaries (paraphrase, unverified)

Source for all rows below: WebSearch result summaries, 2026-11-21. Not quotes. Confirm by reading the page by hand before relying on any of it.

- cpdl.org: summary says CPDL licence is GPL-based, public-domain works freely reusable, editions may carry their own copyright or CC licences, per-score licence must be checked. Other candidate pages: https://www.cpdl.org/wiki/index.php/ChoralWiki:Copyrights, https://www.cpdl.org/wiki/index.php/ChoralWiki:Public_Domain. Forum thread on academic use: http://forums.cpdl.org/phpBB3/viewtopic.php?t=7724.
- gallica.bnf.fr: summary says non-commercial reuse is free with credit "Source gallica.bnf.fr / Bibliothèque nationale de France"; commercial reuse needs a paid licence; metadata under Etalab; use of documents/OCR for AI and data mining is free only for non-profit academic research with attribution, other uses need authorisation and a licence. Most relevant to this project; needs a manual read. Also https://www.bnf.fr/fr/conditions-de-reutilisations-des-donnees-de-la-bnf.
- cudl.lib.cam.ac.uk: summary says much content is reusable where licensed, commercial use needs a University licence unless stated, collection-specific licences (e.g. Wordsworth notebooks CC BY-NC); item-level statements govern.
- nli.org.il: summary says no single site-wide licence; out-of-copyright, non-contract items stated as free to use; historical press collection non-commercial only with a ban on systematic downloading of a substantial part; manuscripts download/publication depends on originating library. Newspaper terms: https://www.nli.org.il/en/newspapers/terms-of-use.
- bndigital.bn.gov.br: summary says no consolidated terms-of-use page found; digitisation policy says only public-domain or rights-holder-authorised works are online; reproduction governed by Lei 9610/98.
- musopen.org: summary says ToS (dated 2008) does not warrant public-domain status and appears to grant personal non-commercial viewing; FAQ says public-domain works are free for any purpose but per-item status (especially recordings) must be checked.

## Follow-up needed

A human or an approved fetch route must read the six 403 pages (likely bot blocking). Gallica is the priority: its AI/data-mining clause decides whether bulk use is allowed.
