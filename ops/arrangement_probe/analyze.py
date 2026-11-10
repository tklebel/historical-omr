"""Probe step 5: tables from the chain output of data/datasets/arrangement-leak-probe (markdown to stdout and out/tables.md).
A line counts as CAUGHT by a rule when the rule excluded it by a match (v1 containment >= 0.25 of interval 6-grams; v2 rules; v1b 16-interval run). Lines the chain drops only because it
cannot judge them (v1b unjudgeable, unparsable) are listed apart: they leave the training set but not because a copy was seen."""
import csv, json, sys, collections, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
D = ROOT / "data/datasets/arrangement-leak-probe"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops/arrangement_probe")); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
from find_versions import read_pool
rows = [json.loads(l) for l in open(D / "train.jsonl")]
v1 = json.loads((D / "leak_check.v1_only.json").read_text())["excluded"]
v2 = json.loads((D / "leak_check_v2.json").read_text())["excluded"]
v1b = json.loads((D / "leak_check_v1b.json").read_text())["excluded"]
def m1(i): return i in v1 and v1[i] != "unparsable"
def m2(i): return i in v2 and v2[i] != "unparsable"
def m1b(i): return i in v1b and isinstance(v1b[i], list)
def unj(i): return v1b.get(i) in ("unjudgeable", "unparsable") or v1.get(i) == "unparsable" or v2.get(i) == "unparsable"
def anym(i): return m1(i) or m2(i) or m1b(i)
pool, _ = read_pool()
wk = {r["mxl"].lstrip("./"): r["wk_excluded"] for r in pool}
hand = list(csv.DictReader(open(OUT / "versions_hand.tsv"), delimiter="\t"))
ver = [h for h in hand if h["verdict"] == "version"]
out = []
P = out.append
P("### Table 1: every hand-verified version, lines the builder produced and which rule excluded them\n")
P("| work | PDMX title | PDMX composer | key (sharps) | bars | builder lines | work key at selection | v1 | v2 | v1b match | cannot judge | any match | version caught |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter(); per_work = collections.defaultdict(lambda: [0, 0, 0, 0])   # versions, versions with lines, caught, caught by wk
for h in ver:
    cid = Path(h["mxl"]).stem
    ids = [r["id"] for r in rows if r.get("score") == cid]
    n = len(ids); a = [sum(f(i) for i in ids) for f in (m1, m2, m1b, unj, anym)]
    w = wk[h["mxl"].lstrip("./")]
    caught = bool(w or a[4])
    P(f"| {h['work']} | {h['title']} | {h['composer']} | {h['key_sharps']} | {h['bars']} | {n} | {'excluded' if w else 'no'} | {a[0]} | {a[1]} | {a[2]} | {a[3]} | {a[4]} | {'yes' if caught else 'NO'} |")
    pw = per_work[h["work"]]; pw[0] += 1; pw[1] += n > 0; pw[2] += caught; pw[3] += bool(w)
    tot["versions"] += 1; tot["with_lines"] += n > 0; tot["caught"] += caught; tot["caught_by_lines"] += bool(a[4]); tot["lines"] += n
    for k, f in zip(("v1", "v2", "v1b", "cannot_judge", "any"), (m1, m2, m1b, unj, anym)): tot["lines_" + k] += sum(f(i) for i in ids)
P("\n### Table 2: per eval work (M = works with at least one verified version)\n")
P("| eval work | versions | with builder lines | versions caught | caught by work key at selection | work caught (any version) |")
P("|---|---|---|---|---|---|")
for w, (nv, nl, c, c2) in per_work.items():
    P(f"| {w} | {nv} | {nl} | {c} | {c2} | {'yes' if c else 'NO'} |")
M = len(per_work); N = sum(1 for v in per_work.values() if v[2])
by_rule = {r: sum(1 for w in per_work if any((m(i) for i in [x['id'] for x in rows if x.get('score') in {Path(h['mxl']).stem for h in ver if h['work'] == w}])) ) for r, m in (("v1", m1), ("v2", m2), ("v1b", m1b), ("any line rule", anym))}
wkw = sum(1 for v in per_work.values() if v[3])
P(f"\ncaught: {N} of {M}")
P(f"\nper rule, works with at least one version line excluded by that rule: {json.dumps(by_rule)}; works with a version excluded by the work key at selection: {wkw} of {M}")
P(f"\nversions: {tot['versions']} verified, {tot['with_lines']} gave at least one builder line, {tot['caught']} caught (work key or a line); lines: {tot['lines']} produced, matched by v1 {tot['lines_v1']}, v2 {tot['lines_v2']}, v1b {tot['lines_v1b']}, any rule {tot['lines_any']}, dropped as cannot judge {tot['lines_cannot_judge']}")
P("\n### Table 3: planted eval lines (50 OLiMPiC-scanned eval pages, one line per group per page)\n")
P("| group | what was done | lines | v1 | v2 | v1b match | any match | cannot judge (dropped, no match) | passes the chain |")
P("|---|---|---|---|---|---|---|---|---|")
desc = {"ident": "eval answer unchanged (control)", "p2": "transposed up 2 semitones", "p7": "transposed up 7 semitones (another key)", "half": "rhythm halved (durations x 1/2)", "dbl": "rhythm doubled (durations x 2)"}
for g in ("ident", "p2", "p7", "half", "dbl"):
    ids = [r["id"] for r in rows if r.get("group") == g]
    c = [sum(f(i) for i in ids) for f in (m1, m2, m1b, anym)]
    u = sum(unj(i) and not anym(i) for i in ids)
    P(f"| {g} | {desc[g]} | {len(ids)} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {u} | {sum(not anym(i) and not unj(i) for i in ids)} |")
P("\nplanted lines that PASS the chain (id, notes in line):")
for r in rows:
    if r.get("group") and not anym(r["id"]) and not unj(r["id"]):
        from render_lines import note_count
        P(f"- {r['id']} ({note_count(r['ekern'])} notes)")
open(OUT / "tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
