"""Convert downloaded funnel sources to MusicXML (the stored truth of ir/score_ir.py) and check each file.
usage: python train/convert_sources.py <id> [--cap N]      sources listed in SOURCES below.
Per file: parse (music21; kern via converter21) -> write data/converted/<id>/xml/<relpath>.musicxml -> re-read the written
file -> ir.diff of the two IRs must be empty ("round-tripped"). Writes data/converted/<id>/report.json
(files_in, parsed, round_tripped, failures by reason). data/raw is never modified. Re-running skips nothing: it rewrites."""
import argparse
import json
import signal
import sys
import tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import music21 as m21  # noqa: E402
from ir import score_ir as ir  # noqa: E402

SOURCES = {  # id -> (raw dir, extensions)
    "humdrum.org-afb95972": ("data/raw/github.com/ccarh__essen-folksong-collection@2d0ca75e87dc", {".krn"}),
    "github.com-53b7663d": ("data/raw/github.com/ujfjhz__ChineseMusicScore@859d1f9e9b30", {".musicxml"}),
    "github.com-5d86e302": ("data/raw/github.com/musetrainer__library@9128876f6164", {".mxl"}),
}
TIMEOUT = 120


def _alarm(sig, frm):
    raise TimeoutError(f"> {TIMEOUT}s")


def convert_one(args):
    src, rel, out_dir = args
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(TIMEOUT)
    stage = "parse"
    try:
        if src.suffix == ".krn":
            import converter21
            converter21.register()
            score = m21.converter.parse(str(src), format="humdrum")
        else:
            score = m21.converter.parse(str(src), format="musicxml")
        before = ir.from_score(score)
        stage = "write"
        out = out_dir / "xml" / (rel.replace("/", "__") + ".musicxml")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        score.write("musicxml", fp=str(tmp), makeNotation=False)
        tmp.rename(out)
        stage = "roundtrip"
        d = ir.diff(before, ir.from_score(m21.converter.parse(str(out), format="musicxml")), ignore=ir.DECLARED_LOSSES["musicxml"])
        return rel, "ok" if not d else "diff", dict(d)
    except Exception as e:
        return rel, f"{stage}_error", f"{type(e).__name__}: {str(e)[:100]}"
    finally:
        signal.alarm(0)


def convert_source(sid, raw_dir, exts, cap=None, workers=4):
    out_dir = ROOT / "data/converted" / sid
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in (ROOT / raw_dir).rglob("*") if p.suffix.lower() in exts and p.is_file())
    if cap:
        files = files[:cap]
    report = {"id": sid, "raw_dir": raw_dir, "files_in": len(files), "parsed": None, "round_tripped": None, "status": "running"}
    (out_dir / "report.json").write_text(json.dumps(report, indent=1))
    jobs = [(p, str(p.relative_to(ROOT / raw_dir)), out_dir) for p in files]
    res = Counter()
    failures = []
    with Pool(workers) as pool:
        for rel, status, detail in pool.imap_unordered(convert_one, jobs, chunksize=4):
            res[status] += 1
            if status != "ok":
                failures.append({"file": rel, "status": status, "detail": detail})
    parsed = res["ok"] + res["diff"] + res["roundtrip_error"] + res["write_error"]
    report.update(parsed=parsed, round_tripped=res["ok"], by_status=dict(res), status="done",
                  failures=sorted(failures, key=lambda f: f["file"])[:200])
    tmp = out_dir / "report.json.tmp"
    tmp.write_text(json.dumps(report, indent=1))
    tmp.rename(out_dir / "report.json")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--cap", type=int)
    a = ap.parse_args()
    raw, exts = SOURCES[a.id]
    r = convert_source(a.id, raw, exts, a.cap)
    print({k: r[k] for k in ("id", "files_in", "parsed", "round_tripped", "by_status")})
