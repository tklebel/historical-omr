# registry/
One YAML row per source in `sources/<id>.yaml` (schema: SCHEMA.md). A row is configuration for one of
seven generic adapters (iiif, oai_pmh, json_api, mediawiki, ia, repo, mirror) — never a bespoke scraper.
`group_*.jsonl` and `sources_checked.jsonl` are the scouted candidates (copied from handoff/, 2026-10-10).
A row enters the crawl only with `sample_ok: true` from a live request and a passed canary (G3).
