# Source registry — one YAML row per source (sources/<id>.yaml)

Every source is handled by one of a few generic adapters; a row is configuration, not code.

adapters:
  iiif        - IIIF Presentation manifests/collections (+ IIIF Image API for pixels)
  oai_pmh     - OAI-PMH ListRecords/ListIdentifiers with a music set or filter; records -> METS/IIIF/PDF links
  json_api    - generic paged JSON search API (Polona, NB Norway, Europeana, DDB, LoC, Kramerius, NDL ...)
  mediawiki   - MediaWiki API (IMSLP metadata, Wikimedia Commons categories)
  ia          - Internet Archive advancedsearch/scrape API + `ia download`
  repo        - git / Zenodo / Hugging Face / LINDAT dataset download (paired, symbolic, eval sets)
  mirror      - rsync mirror granted by the host (IMSLP)

row fields:
  id: short-slug
  name: human name
  url: landing page
  tier: scans | paired | symbolic | eval | calibration
  adapter: one of the above
  enumerate:            # how to list ONLY music items
    endpoint: ...       # exact URL
    params: {...}       # query/set/filter that selects notated music
    pagination: ...     # cursor/page/resumptionToken
    count_measured: N   # numFound/total returned by the live API
    count_query_date: YYYY-MM-DD
  item_to_images: ...   # how one record becomes page image URLs (manifest pattern, PDF link, ...)
  image_request: ...    # e.g. IIIF {id}/full/!1500,1500/0/gray.jpg
  metadata: {composer: path, title: path, date: path, work_id: path}
  rate_limit: "N req/s" + source of the number (stated / chosen conservatively)
  sample_request: exact URL that was fetched successfully
  sample_ok: true/false  # probed by us, with date
  walled: false | "description + route used instead"
  notes: ...
