Every web request goes through the project's robots-aware fetcher, run from anywhere with absolute paths:
  /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py "<url>"
prints one JSON line (status, final_url, content_type, bytes) and the first 4,000 characters of the page. For more text add --max-bytes N.
To SAVE a sample file (binary-safe, the raw body), use --out:
  /data/nfs/ruggsea/historical-omr/.venv/bin/python /data/nfs/ruggsea/historical-omr/ops/probe.py "<url>" --out <sample_dir>/<file>
It reads robots.txt first and exits 3 when it refuses (robots disallow, or a host that tripped on 403/429/503): accept that, do not reach the same URL another way. Exit 4 = network error. It keeps 1 request/s per host and logs every request under your task id; only logged requests count as evidence.
Prefer a small item: one score file, one zip member listing, an API page of a few records. For GitHub repositories use https://api.github.com/repos/OWNER/REPO/contents/PATH to list and https://raw.githubusercontent.com/OWNER/REPO/BRANCH/PATH for files. For a large archive, do not download it: find a listing of its members or a single file.
