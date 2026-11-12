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


def accepted_specs():
    last = {}
    for l in open(G / "ledger.jsonl"):
        r = json.loads(l)
        last[r["id"]] = r.get("verdict", "")
    ids = [i for i, v in last.items() if str(v).startswith("accept") and (G / "out" / f"{i}.json").exists()]
    return [i for i in sorted(ids) if json.loads((G / "out" / f"{i}.json").read_text())["status"] == "spec"]


def run(cid, max_pages):
    p = subprocess.run([sys.executable, str(R / "ops/list_catalogue.py"), cid, "--max-pages", str(max_pages)], capture_output=True, text=True, timeout=6 * 3600)
    if p.returncode:
        return {"catalogue": cid, "error": p.stderr.strip().splitlines()[-1][:200] if p.stderr.strip() else f"rc {p.returncode}"}
    return json.loads(p.stdout.strip().splitlines()[-1])


def fold():
    done = {}
    for l in open(SUMMARY):
        r = json.loads(l)
        if "error" not in r:
            done[r["catalogue"]] = r
    slug = {}
    for r in csv.DictReader(open(R / "data/sweep/catalogue-enum-1111/cells.tsv"), delimiter="\t"):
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
        have = {json.loads(l)["catalogue"] for l in open(SUMMARY) if "error" not in json.loads(l)}
        todo = [c for c in accepted_specs() if c not in have]
        print("listing", len(todo), "catalogues", flush=True)
        with ThreadPoolExecutor(a.workers) as ex:
            for d in ex.map(lambda c: run(c, a.max_pages), todo):
                with open(SUMMARY, "a") as f:
                    f.write(json.dumps(d) + "\n")
                print(json.dumps(d), flush=True)
    fold()
