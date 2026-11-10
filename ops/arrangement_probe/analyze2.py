"""Round 2 tables from data/datasets/arrangement-leak-probe-r2 (versions of out/versions_hand_r2.tsv + the 50-page planted lines of round 1, rerun) -> out/tables_r2.md.
A line is MATCHED by v1 (containment of interval 6-grams >= 0.25), v2 (any v2 rule) or v1b (16-interval run); 'cannot judge' = dropped by v1b as unjudgeable or unparsable (no copy seen)."""
import csv, json, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
D = ROOT / "data/datasets/arrangement-leak-probe-r2"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
from render_lines import note_count
rows = [json.loads(l) for l in open(D / "train.jsonl")]
v1 = json.loads((D / "leak_check.v1_only.json").read_text())["excluded"]
v2 = json.loads((D / "leak_check_v2.json").read_text())["excluded"]
v1b = json.loads((D / "leak_check_v1b.json").read_text())["excluded"]
kept_out = json.loads((D / "leak_check.json").read_text())["excluded"]
m1 = lambda i: i in v1 and v1[i] != "unparsable"
m2 = lambda i: i in v2 and v2[i] != "unparsable"
m1b = lambda i: i in v1b and isinstance(v1b[i], list)
anym = lambda i: m1(i) or m2(i) or m1b(i)
unj = lambda i: i in kept_out and not anym(i)
barrier = {r["mxl"] for r in csv.DictReader(open(OUT / "candidates2.tsv"), delimiter="\t")}
ver = [h for h in csv.DictReader(open(OUT / "versions_hand_r2.tsv"), delimiter="\t") if h["verdict"] == "version"]
out = []; P = out.append
P("### Table R2-1: every verified version (title search, melody search or both), builder lines and the rule that excluded them\n")
P("| work | PDMX title | PDMX composer | bars | found by | builder lines | v1 | v2 | v1b match | cannot judge | any match | version caught |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
per = collections.defaultdict(lambda: collections.defaultdict(list))   # work -> found_by group -> [(has_lines, caught)]
tot = collections.Counter()
for h in ver:
    cid = Path(h["mxl"]).stem
    ids = [r["id"] for r in rows if r.get("score") == cid]
    a = [sum(f(i) for i in ids) for f in (m1, m2, m1b, unj, anym)]
    caught = a[4] > 0
    P(f"| {h['work']} | {h['title']} | {h['composer']} | {h['bars']} | {h['found_by']} | {len(ids)} | {a[0]} | {a[1]} | {a[2]} | {a[3]} | {a[4]} | {'yes' if caught else 'NO'} |")
    for g in ("title", "melody"):
        if g in h["found_by"]:
            per[h["work"]][g].append((len(ids) > 0, caught))
    tot["barrier_covers"] += h["mxl"] in barrier
    tot["versions"] += 1; tot["lines"] += len(ids); tot["lines_matched"] += a[4]; tot["versions_caught"] += caught; tot["versions_with_lines"] += len(ids) > 0
P("\n### Table R2-2: per eval work\n")
P("| eval work | found by title: versions | with builder lines | caught | found by melody: versions | with builder lines | caught |")
P("|---|---|---|---|---|---|---|")
for w, g in per.items():
    P(f"| {w} | {len(g['title'])} | {sum(l for l, _ in g['title'])} | {sum(c for _, c in g['title'])} | {len(g['melody'])} | {sum(l for l, _ in g['melody'])} | {sum(c for _, c in g['melody'])} |")
for g in ("title", "melody"):
    ws = [w for w in per if per[w][g]]
    n = sum(1 for w in ws if any(c for _, c in per[w][g]))
    P(f"\ncaught-{g}: {n} of {len(ws)}")
P(f"\nbarrier (composer + alias title) would have dropped {tot['barrier_covers']} of the {tot['versions']} verified versions")
P(f"\nversions verified {tot['versions']} (with builder lines {tot['versions_with_lines']}), versions with a matched line {tot['versions_caught']}, lines {tot['lines']}, lines matched {tot['lines_matched']}")
P("\n### Table R2-3: planted eval lines, rerun (50 OLiMPiC-scanned eval pages)\n")
P("| group | what was done | lines | v1 | v2 | v1b match | any match | kept in the training set |")
P("|---|---|---|---|---|---|---|---|")
desc = {"ident": "unchanged eval answer (control)", "p2": "up 2 semitones", "p7": "up 7 semitones (another key)", "half": "rhythm halved", "dbl": "rhythm doubled"}
for g in ("ident", "p2", "p7", "half", "dbl"):
    ids = [r["id"] for r in rows if r.get("group") == g]
    c = [sum(f(i) for i in ids) for f in (m1, m2, m1b, anym)]
    P(f"| {g} | {desc[g]} | {len(ids)} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {sum(i not in kept_out for i in ids)} |")
idn = [r for r in rows if r.get("group") == "ident"]
n_ex = sum(r["id"] in kept_out for r in idn)
P(f"\nplanted unchanged: {n_ex} of {len(idn)}")
for r in idn:
    if r["id"] not in kept_out: P(f"- NOT excluded: {r['id']} ({note_count(r['ekern'])} notes)")
open(OUT / "tables_r2.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
