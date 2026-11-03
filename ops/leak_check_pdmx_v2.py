"""v2 leak check (same rules as ops/leak_check_sources.py, work keys included) on the 253,661 PDMX scores, streamed from
data/raw/zenodo.org/15571083@r4/mxl.tar.gz (not extracted on disk). Resumable: one jsonl line per checked member in
data/pools/pdmx_leak_check_v2.jsonl ([name, verdict|null|"unparsable", work keys]); the summary goes to data/pools/pdmx_leak_check_v2.json.
usage: python ops/leak_check_pdmx_v2.py [workers] [limit]
"""
import json
import os
import sys
import tarfile
import tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ops import leak_check_sources as lc  # noqa: E402

TAR = ROOT / "data" / "raw" / "zenodo.org" / "15571083@r4" / "mxl.tar.gz"
OUT = ROOT / "data" / "pools" / "pdmx_leak_check_v2.jsonl"
SUMMARY = ROOT / "data" / "pools" / "pdmx_leak_check_v2.json"


def one(args):
    name, blob = args
    import music21
    with tempfile.NamedTemporaryFile(suffix=".mxl", dir=os.environ.get("TMPDIR")) as f:
        f.write(blob); f.flush()
        try:
            v, keys = lc.check_score(music21.converter.parse(f.name))
        except Exception as e:  # noqa: BLE001  excluded and counted, as in the source check
            return [name, "unparsable", [], type(e).__name__]
    return [name, list(v) if v else None, keys]


def members(done: set, limit: int):
    n = 0
    with tarfile.open(TAR, "r|gz") as t:
        for m in t:
            if m.isfile() and m.name.endswith(".mxl") and m.name not in done:
                yield m.name, t.extractfile(m).read()
                n += 1
                if limit and n >= limit:
                    return


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    done = {json.loads(l)[0] for l in open(OUT)} if OUT.exists() else set()
    lc.load_eval()
    with Pool(workers) as pool, open(OUT, "a") as out:
        for i, r in enumerate(pool.imap_unordered(one, members(done, limit), chunksize=8)):
            out.write(json.dumps(r) + "\n")
            if i % 5000 == 0:
                out.flush()
    rows = [json.loads(l) for l in open(OUT)]
    c = Counter("unparsable" if r[1] == "unparsable" else (r[1][0] if r[1] else "kept") for r in rows)
    s = {"n_checked": len(rows), "by_outcome": dict(c), "n_with_work_key": sum(bool(r[2]) for r in rows), "rules": lc.leak_v2.RULES}
    tmp = SUMMARY.with_name(".pdmx_leak_check_v2.json.tmp"); tmp.write_text(json.dumps(s, indent=0)); os.replace(tmp, SUMMARY)
    print(s)
