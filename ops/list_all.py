"""Run ops/list_catalogue.py over every accepted spec of data/sweep/catalogue-list-1112 and fold the result into ops/catalogues.tsv.

usage: .venv/bin/python ops/list_all.py [--workers 4] [--max-pages 400] [--fold-only]
Skips catalogues already listed (data/enumerations/<id>.jsonl exists and is in summary.jsonl). Sets entries_seen and
share_enumerated (seen / entries_total_known, capped at 1, whole-catalogue counts, not music counts); status becomes
'enumerated' at share >= 0.99, otherwise 'partial' with the stop reason in `how`. Every other row is left alone.
"""
import argparse, csv, io, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parent.parent
G = R / "data/sweep/catalogue-list-1112"
E = R / "data/enumerations"
SUMMARY = E / "summary.jsonl"


G2 = R / "data/sweep/catalogue-complete-1113"


def accepted_specs():
    """{id: grid dir name} of every accepted spec or spec_no_total; the newer grid (1113) wins over 1112."""
    got = {}
    for g in (G, G2):
        last = {}
        for l in open(g / "ledger.jsonl"):
            r = json.loads(l)
            last[r["id"]] = r.get("verdict", "")
        for i, v in last.items():
            f = g / "out" / f"{i}.json"
            if str(v).startswith("accept") and f.exists() and json.loads(f.read_text()).get("status") in ("spec", "spec_no_total"):
                got[i] = g.name
    return got


def run(cid, max_pages):
    p = subprocess.run([sys.executable, str(R / "ops/list_catalogue.py"), cid, "--max-pages", str(max_pages)], capture_output=True, text=True, timeout=6 * 3600)
    if p.returncode not in (0, 3):
        return {"catalogue": cid, "error": p.stderr.strip().splitlines()[-1][:200] if p.stderr.strip() else f"rc {p.returncode}"}
    return json.loads(p.stdout.strip().splitlines()[-1])


def fold():
    done = {}
    for l in open(SUMMARY):
        r = json.loads(l)
        if "error" not in r:
            done[r["catalogue"]] = r      # later lines win
    slug = {}
    for cells in ("catalogue-enum-1111", "catalogue-complete-1113"):
        for r in csv.DictReader(open(R / "data/sweep" / cells / "cells.tsv"), delimiter="\t"):
            slug[r["id"]] = (r["name"], r["family"])
    P = R / "ops/catalogues.tsv"
    rows = list(csv.reader(open(P, newline=""), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01"))
    ix = {h: i for i, h in enumerate(rows[0])}
    by = {(r[ix["name"]], r[ix["family"]]): r for r in rows[1:]}
    n = 0
    for cid, d in done.items():
        if cid not in slug or slug[cid] not in by:
            continue
        r = by[slug[cid]]
        try:
            total = int(r[ix["entries_total_known"]].replace(",", ""))
        except ValueError:
            total = d["entries_total_known"]
        ratio = d["entries_seen"] / total if total else 0     # above 1.05 the item regex counts things that are not items: not enumerated
        share = min(1.0, ratio)
        r[ix["entries_seen"]] = str(d["entries_seen"])
        r[ix["share_enumerated"]] = f"{share:.4f}" if ratio <= 1.05 else ""
        r[ix["status"]] = "enumerated" if 0.99 <= ratio <= 1.05 else "partial"
        if not total:   # no total stated anywhere: the listing is what exists; closed by the note, share unknown
            r[ix["status"]], r[ix["share_enumerated"]] = "no_total_stated", ""
        r[ix["evidence_path"]] = f"data/enumerations/{cid}.jsonl"
        base = r[ix["how"]].split(" | listing:")[0]
        r[ix["how"]] = re.sub(r"\s+", " ", f"{base} | listing: {d['entries_seen']} items on {d['pages']} pages, stopped {d['stopped']}" + (f"; seen/total {ratio:.2f}: item regex over-counts, share not trusted" if ratio > 1.05 else ""))
        n += 1
    b = io.StringIO()
    csv.writer(b, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar="\x01").writerows(rows)
    fd, t = tempfile.mkstemp(dir=P.parent, prefix="catalogues.tsv.tmp")
    open(fd, "w", newline="").write(b.getvalue())
    os.replace(t, P)
    print("folded", n, "of", len(done), "listed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-pages", type=int, default=400)
    ap.add_argument("--fold-only", action="store_true")
    a = ap.parse_args()
    E.mkdir(parents=True, exist_ok=True)
    SUMMARY.touch()
    if not a.fold_only:
        have = {}
        for l in open(SUMMARY):
            r = json.loads(l)
            have[r["catalogue"]] = None if "error" in r else r.get("src")   # the latest line wins: an error is retried
        specs = accepted_specs()
        todo = [c for c, g in sorted(specs.items()) if have.get(c) != g]
        print("listing", len(todo), "catalogues", flush=True)
        with ThreadPoolExecutor(a.workers) as ex:
            for d in ex.map(lambda c: run(c, a.max_pages), todo):
                with open(SUMMARY, "a") as f:
                    f.write(json.dumps(d) + "\n")
                print(json.dumps(d), flush=True)
    fold()
    latest = {}
    for l in open(SUMMARY):
        r = json.loads(l); latest[r["catalogue"]] = "error" in r
    if any(latest.values()):   # a catalogue whose last attempt errored: non-zero so Restart=on-failure resumes (done ones are skipped)
        sys.exit(3)
