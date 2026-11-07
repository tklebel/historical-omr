"""Convert a downloaded source to kern (ekern, train/kern_target) and LMX (train/lmx_target vocabulary), one row per input file.

usage: .venv/bin/python ops/convert_sources.py <source id> [--workers 2] [--retry-failed] [--sources-from-funnel] [--multipart]
Input MusicXML = data/converted/<id>/xml/*.musicxml (made earlier from ABC, GABC, MEI, MIDI, zips ...; never modified).
If a source has none, raw files (.musicxml .mxl .krn .mei .abc .mid) are converted with music21 into that xml/ dir first.
A source with nothing convertible is reported "unsupported" with its raw extension counts; nothing is invented.
Output under data/converted/<id>/: kern/<name>.ekern, lmx/<name>.lmx, results.jsonl (one row per input), summary.json.
  kern  = train/kern_target.musicxml_to_ekern_or_reason (piano system, exactly 2 **kern spines; the reason is kept as reported).
          If the xml came from a raw .krn, kern is made from that .krn as is (humdrum_to_ekern), without the musicxml2hum round trip.
  LMX   = lmx Linearizer on the piano part (same part choice as ops/format_floor.lmx_worker), run in data/tools/lmxenv.
n_tokens: kern = train_smt.tokens (bekern), lmx = whitespace tokens. n_measures = count of <measure> in the xml (all parts, as ops/size_json.py).
Resumable: inputs already in results.jsonl are skipped (failures too, unless --retry-failed). Outputs are written tmp + rename.
Row status: ok (both formats), kern_only, lmx_only, failed, unreadable."""
import argparse
import csv
import hashlib
import json
import os
import re
import select
import subprocess
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
TIMEOUT = 120
MEASURE = re.compile(rb"<measure[ >]")
RAW_EXTS = {".krn", ".musicxml", ".mxl", ".mei", ".abc", ".mid", ".midi"}


def reason_of(e):
    return f"{type(e).__name__}: {str(e)[:80]}".replace("\n", " ")


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def bekern_tokens(ekern):  # copy of train/train_smt.tokens (that module imports torch)
    out = []
    for i, line in enumerate(l for l in ekern.strip("\n").split("\n") if not l.startswith("**")):
        if i:
            out.append("<b>")
        for j, field in enumerate(line.split("\t")):
            if j:
                out.append("<t>")
            for k, note in enumerate(field.split(" ")):
                if k:
                    out.append("<s>")
                parts = note.split("·")
                if parts[0].startswith("="):
                    parts[0] = "=" + parts[0][1:].lstrip("0123456789")
                out.extend(p for p in parts if p)
    return out


# ---- LMX: long-lived worker inside the lmx venv (python lmx is not installed in .venv) ----
def lmx_worker_main():
    import io
    import xml.etree.ElementTree as ET
    from lmx.linearization.Linearizer import Linearizer
    from lmx.symbolic.MxlFile import MxlFile
    reply, sys.stdout = sys.stdout, sys.stderr  # the lmx package may print; replies go on the real stdout only
    for line in sys.stdin:
        job = json.loads(line)
        try:
            mxl = MxlFile(ET.parse(job["src"]))
            try:
                part = mxl.get_piano_part()
            except AttributeError:  # no instrument-name: same rule as ops/format_floor.lmx_worker
                parts = mxl.tree.findall("part")
                if len(parts) != 1:
                    raise Exception(f"{len(parts)} parts, none identified as piano")
                part = parts[0]
            lin = Linearizer(errout=io.StringIO())
            lin.process_part(part)
            tmp = job["dst"] + ".tmp"
            Path(tmp).parent.mkdir(parents=True, exist_ok=True)
            Path(tmp).write_text(" ".join(lin.output_tokens) + "\n")
            os.replace(tmp, job["dst"])
            out = {"ok": True, "n_tokens": len(lin.output_tokens)}
        except Exception as e:
            out = {"ok": False, "reason": "lmx: " + reason_of(e)}
        reply.write(json.dumps(out) + "\n")
        reply.flush()


class LmxClient:
    def __init__(self):
        self.p = None

    def run(self, src, dst):
        if self.p is None or self.p.poll() is not None:
            self.p = subprocess.Popen([LMX_PYTHON, str(Path(__file__).resolve()), "--lmx-worker"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        try:
            self.p.stdin.write(json.dumps({"src": str(src), "dst": str(dst)}) + "\n")
            self.p.stdin.flush()
            if not select.select([self.p.stdout], [], [], TIMEOUT)[0]:
                raise TimeoutError
            line = self.p.stdout.readline()
            if not line:
                raise EOFError
            return json.loads(line)
        except (TimeoutError, EOFError, BrokenPipeError) as e:
            self.p.kill()
            self.p.wait()
            self.p = None
            return {"ok": False, "reason": "lmx: timeout" if isinstance(e, TimeoutError) else "lmx: worker died"}


# ---- kern ----
ONE_STAFF = re.compile(rb"<staves>\s*[2-9]")


def to_kern(xml_path, krn_path, data):
    """-> (ok, ekern text or reason)."""
    from train import kern_target as kt
    if not krn_path and len(re.findall(rb"<score-part[ >]", data)) == 1 and not ONE_STAFF.search(data):
        # kern_target needs exactly 2 **kern spines; one part with one staff gives 1, so musicxml2hum is not run (it segfaults on
        # some of these files and every crash costs a second in apport). Checked afterwards: no row with kern_ok has this shape.
        return False, "kern: not run, 1 part with 1 staff cannot give 2 kern spines"
    try:
        if krn_path:
            return True, kt.humdrum_to_ekern(Path(krn_path).read_text(errors="replace"))
        text, why = kt.musicxml_to_ekern_or_reason(xml_path)
        return (True, text) if text is not None else (False, "kern: " + why)
    except subprocess.TimeoutExpired:
        return False, "kern: timeout"
    except kt.Unconvertible as e:
        return False, "kern: " + str(e)
    except Exception as e:
        return False, "kern: crash " + reason_of(e)


def raw_to_musicxml(src, dst):
    """music21 route for sources without any MusicXML yet. Raises on failure."""
    import signal
    import music21 as m21

    def timeout(*_):
        raise TimeoutError(f"> {TIMEOUT}s")
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(TIMEOUT)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix == ".krn":
        import converter21
        converter21.register()
    try:
        score = m21.converter.parse(str(src))
        if isinstance(score, m21.stream.Opus):
            raise ValueError(f"{len(score.scores)} tunes in one file, not split")
        tmp = dst.with_name(dst.name + ".tmp")
        score.write("musicxml", fp=str(tmp), makeNotation=False)
        tmp.replace(dst)
    finally:
        signal.alarm(0)


_client = None


def convert_one(job):
    """job: dict(xml, raw, krn, key, out). Never raises: any failure is the row."""
    global _client
    _client = _client or LmxClient()
    xml = Path(job["xml"])
    row = {"input": job["name"], "route": job["route"]}
    try:
        if job["raw"]:
            row["raw"] = job["raw"]
            if not xml.exists():
                raw_to_musicxml(Path(job["raw"]), xml)
        data = xml.read_bytes()
    except Exception as e:
        return {**row, "status": "unreadable", "reason": reason_of(e)}
    row["sha256"] = hashlib.sha256(data).hexdigest()
    row["n_measures"] = len(MEASURE.findall(data))
    if job["krn"]:
        row["krn_sha256"] = hashlib.sha256(Path(job["krn"]).read_bytes()).hexdigest() if Path(job["krn"]).exists() else None
    out = Path(job["out"])
    kern_ok, kern = to_kern(xml, job["krn"] if job["krn"] and Path(job["krn"]).exists() else None, data)
    if kern_ok:
        write_atomic(out / "kern" / (job["key"] + ".ekern"), kern)
    lmx = _client.run(xml, out / "lmx" / (job["key"] + ".lmx"))
    row.update(kern_ok=kern_ok, kern_tokens=len(bekern_tokens(kern)) if kern_ok else None, kern_reason=None if kern_ok else kern,
               lmx_ok=lmx["ok"], lmx_tokens=lmx.get("n_tokens"), lmx_reason=lmx.get("reason"))
    row["status"] = {(True, True): "ok", (True, False): "kern_only", (False, True): "lmx_only", (False, False): "failed"}[(kern_ok, lmx["ok"])]
    row["reason"] = "; ".join(r for r in (row["kern_reason"], row["lmx_reason"]) if r) or None
    return row


# ---- one source ----
def load_rows(path):
    rows = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                rows[r["input"]] = r
            except (json.JSONDecodeError, KeyError):  # a torn last line from a crash: that input is redone
                pass
    return rows


def is_musicxml_text(p):  # a plain .xml counts only if it says it is a MusicXML score
    if p.suffix.lower() != ".xml":
        return False
    with open(p, "rb") as f:
        head = f.read(2048)
    return b"<score-partwise" in head or b"<score-timewise" in head or b"score-partwise.dtd" in head


def list_jobs(raw_dir, out):
    xml_dir = out / "xml"
    xmls = sorted(xml_dir.glob("*.musicxml")) if xml_dir.is_dir() else []
    if xmls:
        jobs = []
        for p in xmls:
            stem = p.name[:-len(".musicxml")]
            krn = raw_dir / stem.replace("__", "/") if stem.endswith(".krn") else None
            jobs.append(dict(name=p.name, route="krn+xml" if krn and krn.exists() else "xml", xml=str(p), raw=None,
                             krn=str(krn) if krn and krn.exists() else None, key=stem, out=str(out)))
        return jobs
    raws = sorted(p for p in raw_dir.rglob("*") if p.is_file() and ".git" not in p.parts and (p.suffix.lower() in RAW_EXTS or is_musicxml_text(p)))
    return [dict(name=str(p.relative_to(raw_dir)), route="raw", xml=str(xml_dir / (str(p.relative_to(raw_dir)).replace("/", "__") + ".musicxml")),
                 raw=str(p), krn=str(p) if p.suffix == ".krn" else None, key=str(p.relative_to(raw_dir)).replace("/", "__"), out=str(out)) for p in raws]


def ext_counts(raw_dir):
    c = Counter()
    for dp, dn, fs in os.walk(raw_dir):
        dn[:] = [d for d in dn if d != ".git"]
        c.update(os.path.splitext(f)[1].lower() or "(none)" for f in fs)
    return dict(c.most_common(8))


def group(reason):  # for the counts only: rows keep the reason as reported
    reason = re.sub(r"No piano part found:.*", "No piano part found", reason)
    return re.sub(r"\d+ parts", "N parts", reason)[:90]


def summarise(sid, rows, files_in):
    st = Counter(r["status"] for r in rows)
    reasons = Counter()
    for r in rows:
        for k in ("kern_reason", "lmx_reason"):
            if r.get(k):
                reasons[group(r[k])] += 1
        if r["status"] == "unreadable":
            reasons[group(r["reason"])] += 1
    return {"id": sid, "files_in": files_in, "rows": len(rows), "status": dict(st),
            "to_kern": sum(bool(r.get("kern_ok")) for r in rows), "to_lmx": sum(bool(r.get("lmx_ok")) for r in rows),
            "kern_tokens": sum(r.get("kern_tokens") or 0 for r in rows), "lmx_tokens": sum(r.get("lmx_tokens") or 0 for r in rows),
            "n_measures": sum(r.get("n_measures") or 0 for r in rows), "reasons": dict(reasons.most_common(12))}


def run_source(sid, raw_dir, out, workers=2, retry_failed=False):
    raw_dir, out = Path(raw_dir), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = list_jobs(raw_dir, out)
    if not jobs:
        summary = {"id": sid, "status": "unsupported", "files_in": 0, "raw_dir": str(raw_dir), "raw_extensions": ext_counts(raw_dir)}
        write_atomic(out / "summary.json", json.dumps(summary, indent=1))
        return summary
    results = out / "results.jsonl"
    done = load_rows(results)
    if results.exists() and len(results.read_text().splitlines()) != len(done):  # torn or duplicate lines: keep valid rows only
        write_atomic(results, "".join(json.dumps(r) + "\n" for r in done.values()))
    todo = [j for j in jobs if j["name"] not in done or (retry_failed and done[j["name"]]["status"] in ("failed", "unreadable"))]
    if retry_failed:  # drop superseded rows so the file keeps one row per input
        redo = {j["name"] for j in todo}
        write_atomic(results, "".join(json.dumps(r) + "\n" for n, r in done.items() if n not in redo))
        done = {n: r for n, r in done.items() if n not in redo}
    with open(results, "a") as f, Pool(workers) as pool:
        for i, row in enumerate(pool.imap_unordered(convert_one, todo, chunksize=1), 1):
            f.write(json.dumps(row) + "\n")
            f.flush()
            done[row["input"]] = row
            if i % 500 == 0:
                print(f"{sid}: {i}/{len(todo)}", flush=True)
    summary = {**summarise(sid, [done[j["name"]] for j in jobs], len(jobs)), "status_run": "done", "new_this_run": len(todo)}
    write_atomic(out / "summary.json", json.dumps(summary, indent=1))
    return summary


def raw_dir_of(sid):
    found = None
    for r in csv.DictReader(open(ROOT / "data/sweep/funnel_stage.tsv"), delimiter="\t"):
        if r["id"] == sid and r["stage"] == "downloaded":
            found = ROOT / r["evidence"]   # the stage file is an append-only log: the last downloaded row wins (11-07: humdrum-data was re-downloaded into a new dir)
    if found:
        return found
    rep = json.load(open(ROOT / "data/converted" / sid / "report.json"))
    return ROOT / rep["raw_dir"]


def main():
    if "--lmx-worker" in sys.argv:
        return lmx_worker_main()
    ap = argparse.ArgumentParser()
    ap.add_argument("sid")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--multipart", action="store_true", help="kern with any spine count and LMX without a piano part, to kern_mp/ lmx_mp/ results_mp.jsonl (docs/MULTIPART.md)")
    ap.add_argument("--redo", action="store_true", help="with --multipart: convert every input again after a converter fix (old rows kept)")
    a = ap.parse_args()
    if a.multipart:
        import convert_multipart
        s = convert_multipart.run_source_mp(a.sid, raw_dir_of(a.sid), ROOT / "data/converted" / a.sid, a.workers, a.retry_failed, a.redo)
        print(json.dumps(s, indent=1))
        return
    s = run_source(a.sid, raw_dir_of(a.sid), ROOT / "data/converted" / a.sid, a.workers, a.retry_failed)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
