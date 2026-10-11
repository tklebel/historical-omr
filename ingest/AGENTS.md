# ingest/
Fetching and storing. G1 content-addressed store + stage ledger, G2 storage budget with reservations,
G4 politeness controller, G3 canary gates, the adapters (scans.py: unlabelled page images from library OAI/IIIF/API endpoints, `python ingest/scans.py <library_id> canary|bulk`; set OMR_DATA to the main data/ when running from a worktree). Every network request goes through the
politeness controller; every byte written to data/ goes through a budget reservation.
Do not: write bulk data outside data/, bypass the allowlist, tight-retry a host after 403/429.
