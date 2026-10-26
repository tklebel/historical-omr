"""Add a 'downloaded' row to data/sweep/funnel_stage.tsv for a finished list_fetch/archive_fetch destination.
usage: python ops/oneoff/stage_row.py FUNNEL_ID DEST_DIR EXPECTED_FILES
Refuses unless DEST_DIR/.fetch.json says exactly EXPECTED_FILES done with 0 failed and the funnel row is in state to_download.
Idempotent (a second run is a no-op); atomic (temp file + rename)."""
import csv, json, os, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[2]
fid, dest, expected = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
meta = json.loads((dest / ".fetch.json").read_text())
assert meta["files"] == expected and meta["ledger"]["done"] == expected and meta["ledger"]["failed"] == 0, meta
states = {r["id"]: r["state"] for r in csv.DictReader(open(root / "data/sweep/funnel.tsv.acquire.tsv"), delimiter="\t")}
assert states.get(fid) == "to_download", (fid, states.get(fid))
evidence = str(dest.resolve().relative_to(root))
path = root / "data/sweep/funnel_stage.tsv"
rows = list(csv.reader(open(path), delimiter="\t"))
if any(r[0] == fid for r in rows[1:]):
    print("already staged", fid)
    sys.exit(0)
rows.append([fid, "downloaded", evidence])
fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".tmp")
with os.fdopen(fd, "w", newline="") as f:
    csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)
os.replace(tmp, path)
print("staged", fid, evidence)
