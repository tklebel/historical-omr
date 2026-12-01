"""Score every distinct candidate of every tuning line: the stored greedy prediction and the beam n-best.
Conversion = predict_smt._convert_one (lmxplus_to_musicxml, unchanged). Score = the body of musicdiff._diff_omr_ned_metrics
(the call that `musicdiff --ml_training_evaluation` makes per file, used by score_cells.py), with the truth parsed once per line.
Also the bar lengths of the converted candidate (music21), for the bar-sum check.
Run with the scoring env, cwd /data/nfs/hussam/textdec/code142, LMX_PYTHON set.
usage: score_hyps.py <greedy pred.jsonl> <nbest.jsonl or -> <out.jsonl> <xml_dir> [workers]
Output row per (line, distinct candidate): {"page_id", "lmx_sha", "src": ["greedy", "b0", ...], "ok", "how", "ed", "ng", "np",
"bars": [[staff highestTime...] per bar], "ts": [bar length of the time signature in force or null]}.
A candidate with no MusicXML (conversion failed) gets ok False, ed = ng, np = 0 (NED 1, as the harness placeholder)."""
import hashlib, json, os, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "train")
import train.predict_smt as P
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
converter21.register()

MAN = {r["page_id"]: r for r in map(json.loads, open("data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"}
assert len(MAN) == 1396


def bar_lengths(s):
    parts = list(s.parts)
    meas = [list(p.getElementsByClass(m21.stream.Measure)) for p in parts]
    n = min(len(m) for m in meas) if meas else 0
    bars, ts, cur = [], [], None
    for i in range(n):
        t = meas[0][i].getElementsByClass(m21.meter.TimeSignature)
        if t:
            cur = float(t[0].barDuration.quarterLength)
        bars.append([round(float(ms[i].highestTime), 4) for ms in meas])
        ts.append(cur)
    return bars, ts


def one_line(job):
    pid, cands, xdir = job
    Comparison._memoizer_mem = {}
    gt_failed = False
    try:
        gt = m21.converter.parse(MAN[pid]["gt"], forceSource=True, acceptSyntaxErrors=False)
        if isinstance(gt, m21.stream.Opus):
            gt = gt.scores[0]
    except Exception as e:
        print(f"PARSE FAIL truth {pid}: {type(e).__name__}", file=sys.stderr, flush=True)
        gt = m21.stream.Score()
        gt_failed = True
    assert len(list(gt.parts)), pid
    ag = AnnScore(gt, DetailLevel.Default)
    ng = ag.notation_size()
    out = []
    d = Path(xdir) / pid
    d.mkdir(parents=True, exist_ok=True)
    for sha, (lmx, src) in cands.items():
        path = d / f"{sha}.musicxml"
        how = P._convert_one(("lmxplus", lmx, str(path)))
        row = {"page_id": pid, "lmx_sha": sha, "src": src, "how": how, "ng": ng,
               "gt_failed": gt_failed, "parse_failed": False, "bars_failed": False}
        if not path.exists():
            row.update(ok=False, ed=ng, np=0, bars=[], ts=[])
            out.append(row); continue
        try:
            ps = m21.converter.parse(path, forceSource=True, acceptSyntaxErrors=True)
            if isinstance(ps, m21.stream.Opus):
                ps = ps.scores[0]
        except Exception as e:
            print(f"PARSE FAIL prediction {pid} {sha}: {type(e).__name__}", file=sys.stderr, flush=True)
            ps = m21.stream.Score()
            row["parse_failed"] = True
        try:
            bars, ts = bar_lengths(ps)
        except Exception as e:
            print(f"BAR LENGTH FAIL {pid} {sha}: {type(e).__name__}", file=sys.stderr, flush=True)
            bars, ts = [], []
            row["bars_failed"] = True
        ap = AnnScore(ps, DetailLevel.Default)
        _, ed = Comparison.annotated_scores_diff(ap, ag)
        row.update(ok=True, ed=ed, np=ap.notation_size(), bars=bars, ts=ts)
        out.append(row)
        Comparison._memoizer_mem = {}
    return out


def main():
    gfile, nfile, out, xdir = sys.argv[1:5]
    nw = int(sys.argv[5]) if len(sys.argv) > 5 else 64
    cands = {pid: {} for pid in MAN}

    def add(pid, lmx, src):
        sha = hashlib.sha1(lmx.encode()).hexdigest()[:16]
        cands[pid].setdefault(sha, (lmx, []))[1].append(src)

    for l in open(gfile):
        r = json.loads(l)
        add(r["page_id"], r["lmx"], "greedy")
    if nfile != "-":
        for l in open(nfile):
            r = json.loads(l)
            for k, h in enumerate(r["hyps"]):
                add(r["page_id"], h["lmx"], f"b{k}")
    jobs = [(pid, c, xdir) for pid, c in cands.items() if c]
    jobs.sort(key=lambda j: -sum(len(v[0]) for v in j[1].values()))   # longest first
    n = 0
    fails = {"no_musicxml": 0, "parse_failed": 0, "bars_failed": 0, "gt_failed": 0, "rows": 0}
    with Pool(nw) as p, open(out, "w") as f:
        for rows in p.imap_unordered(one_line, jobs):
            for r in rows:
                fails["rows"] += 1
                fails["no_musicxml"] += not r["ok"] if "ok" in r else 0
                fails["parse_failed"] += r["parse_failed"]
                fails["bars_failed"] += r["bars_failed"]
                fails["gt_failed"] += r["gt_failed"]
                f.write(json.dumps(r) + "\n")
            n += 1
            if n % 100 == 0:
                print(n, len(jobs), flush=True)
    print("done", n, flush=True)
    print("silent-failure counts (scored as empty or all-wrong):", json.dumps(fails), flush=True)


if __name__ == "__main__":
    main()
