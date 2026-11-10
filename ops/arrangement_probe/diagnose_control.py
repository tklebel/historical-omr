"""Why do two unchanged eval lines pass the chain? Per page: v1 grams and best containment, v1b status, v2 verdict, and the same measures on the eval answer parsed straight from its MusicXML."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "ops", ROOT / "train"): sys.path.insert(0, str(p))
import music21
from firewall.keys import interval_ngrams, melodic_lines, SYM_N, MIN_GRAMS
import importlib.util
sp = importlib.util.spec_from_file_location("v1", ROOT / "train/leak_check_lines.py"); v1 = importlib.util.module_from_spec(sp); sp.loader.exec_module(v1)
D = ROOT / "data/datasets/arrangement-leak-probe"
rows = {json.loads(l)["id"]: json.loads(l) for l in open(D / "train.jsonl")}
for pg in ("o0226", "o2411"):
    r = rows[f"planted/ident/{pg}"]
    print("==", pg, "ekern lines", r["ekern"].count("\n"))
    print("line check v1:", v1.check(r)[1:], "threshold 0.25, MIN_GRAMS", MIN_GRAMS)
    kern = r["ekern"].replace("·", "").replace("**ekern_1.0", "**kern")
    sc = music21.converter.parse(kern, format="humdrum")
    ml = melodic_lines(sc)
    print("line: melodic lines", [len(x) for x in ml], "grams", len(interval_ngrams(sc, SYM_N)))
    gt = music21.converter.parse(Path(ROOT / f"data/calibration/olimpic-scanned-calib/gt/{pg}.musicxml").read_bytes().decode(), format="musicxml")
    mg = melodic_lines(gt)
    print("gt musicxml: melodic lines", [len(x) for x in mg], "grams", len(interval_ngrams(gt, SYM_N)))
    ev = v1.EVAL[f"olimpic-scanned-calib/{pg}"]
    g_line = interval_ngrams(sc, SYM_N)
    print("eval_grams entry", len(ev), "common with line", len(ev & g_line), "common with gt", len(ev & interval_ngrams(gt, SYM_N)))
    v2 = json.load(open(D / "leak_check_v2.json"))["excluded"].get(r["id"]); print("v2", v2, "| v1b", json.load(open(D / "leak_check_v1b.json"))["excluded"].get(r["id"]))
    # which other eval answers contain this page's grams
    hits = {k: len(g_line & s) for k, s in v1.EVAL.items() if g_line & s}
    print("best other eval answers by shared grams", sorted(hits.items(), key=lambda x: -x[1])[:3])
print("---- detail")
import os
os.environ.setdefault("V1B_RUN", "16")
spb = importlib.util.spec_from_file_location("v1b", ROOT / "ops/leak_check_lines_v1b.py"); v1b = importlib.util.module_from_spec(spb); spb.loader.exec_module(v1b)
for pg in ("o0226", "o2411"):
    r = rows[f"planted/ident/{pg}"]
    sc = music21.converter.parse(r["ekern"].replace("·", "").replace("**ekern_1.0", "**kern"), format="humdrum")
    gt = music21.converter.parse(Path(ROOT / f"data/calibration/olimpic-scanned-calib/gt/{pg}.musicxml").read_bytes().decode(), format="musicxml")
    print(pg, "line parts", len(sc.parts), "gt parts", len(gt.parts))
    for nm, s in (("line", sc), ("gt", gt)):
        for l in melodic_lines(s):
            iv = [b - a for a, b in zip(l, l[1:])]
            print("  ", nm, "notes", len(l), "intervals", iv[:24], "stretches(run16,>=4 distinct)", len(v1b.stretches(iv)))
    print("  v1b judge(line)", v1b.judge([[b - a for a, b in zip(l, l[1:])] for l in melodic_lines(sc)]))
