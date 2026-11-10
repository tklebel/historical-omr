"""Round 2 (1): the unchanged eval answers of all 2,472 OLiMPiC-scanned eval pages through the chain (data/datasets/arrangement-leak-probe-controls). Which lines stay in the training set (not excluded by v1, v2, v1b match,
and not dropped as unjudgeable) and why: v1 gram count and shared grams with the line's OWN eval page, parts in the kern parse of the line against the MusicXML parse of the answer, v1b status. Writes out/controls_report.md."""
import importlib.util, json, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
D = ROOT / "data/datasets/arrangement-leak-probe-controls"
for p in (ROOT, ROOT / "ops", ROOT / "train"): sys.path.insert(0, str(p))
import music21
from firewall.keys import interval_ngrams, melodic_lines, SYM_N, MIN_GRAMS
def load(name, path):
    sp = importlib.util.spec_from_file_location(name, ROOT / path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
v1 = load("v1", "train/leak_check_lines.py"); v1b = load("v1b", "ops/leak_check_lines_v1b.py")
rows = [json.loads(l) for l in open(D / "train.jsonl")]
kept_out = json.loads((D / "leak_check.json").read_text())["excluded"]
by_tier = collections.defaultdict(lambda: collections.Counter())
kept = []
for r in rows:
    by_tier[r["tier"]]["lines"] += 1
    if r["id"] in kept_out:
        by_tier[r["tier"]]["excluded_or_dropped"] += 1
    else:
        by_tier[r["tier"]]["kept"] += 1; kept.append(r)
res = collections.Counter(); detail = []
for r in kept:
    sc = music21.converter.parse(r["ekern"].replace("·", "").replace("**ekern_1.0", "**kern"), format="humdrum")
    g = interval_ngrams(sc, SYM_N)
    gt = music21.converter.parse(Path(ROOT / f"data/calibration/olimpic-scanned-calib/gt/{r['page']}.musicxml").read_bytes().decode(), format="musicxml")
    own = v1.EVAL[f"olimpic-scanned-calib/{r['page']}"]
    shared = len(g & own); parts_line, parts_gt = len(sc.parts), len(gt.parts)
    if len(g) >= MIN_GRAMS:
        kind = "A: v1 judged (>= 20 grams), containment < 0.25; v1b skips it" + (" ; 0 grams shared with its own page" if shared == 0 else f" ; {shared} of {len(own)} own-page grams shared")
    else:
        j = v1b.judge([[b - a for a, b in zip(l, l[1:])] for l in melodic_lines(sc)])
        kind = f"B: fewer than 20 grams ({len(g)}); v1b result {j[0]}"
    res[kind.split(";")[0] + (" ; parts line/gt differ" if parts_line != parts_gt else " ; same parts")] += 1
    detail.append((r["page"], r["tier"], len(g), len(own), shared, parts_line, parts_gt, kind))
L = ["## Controls: unchanged eval answers of all OLiMPiC-scanned eval pages\n", "| tier | lines converted | excluded (match) or dropped (cannot judge) | kept in the training set |", "|---|---|---|---|"]
for t, c in by_tier.items(): L.append(f"| {t} | {c['lines']} | {c['excluded_or_dropped']} | {c['kept']} |")
tot = sum(c["lines"] for c in by_tier.values()); k = sum(c["kept"] for c in by_tier.values())
L.append(f"\nkept in the training set: {k} of {tot} unchanged eval lines\n\n| reason bucket | lines |\n|---|---|")
for a, b in res.most_common(): L.append(f"| {a} | {b} |")
L.append("\nfirst 12 kept lines: page, tier, grams in line, grams of own eval page, shared, parts in line parse, parts in answer parse, bucket")
for d in detail[:12]: L.append("- " + " | ".join(map(str, d)))
(OUT / "controls_report.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
