"""What goes wrong on the clean drawn pictures: token-level comparison of the s0 prediction with the true LMX of each line.
Output: JSON with counts and a list of example lines, to /scratch/anatomy_drawn.json."""
import json, difflib, re, collections, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
OUT = Path(sys.argv[1])
man = {r["page_id"]: r for r in map(json.loads, (ROOT / "data/eval/olimpic-drawn/manifest.jsonl").read_text().splitlines())}
pred = {json.loads(l)["page_id"]: json.loads(l)["lmx"].split() for l in (ROOT / "train/runs/beat2.agerender.s0/pred/olimpic-drawn.tuning.jsonl").read_text().splitlines()}
res_d = {p["page_id"]: p for p in json.load(open(ROOT / "data/eval/results/beat.agerender.drawn/olimpic-drawn.tuning.json"))["pages"]}
res_s = {p["page_id"]: p for p in json.load(open(ROOT / "data/eval/results/beat2.agerender/olimpic-scanned.tuning.json"))["pages"]}

PITCH = re.compile(r"^[A-G][#b]?-?\d$")
DUR = {"1024th", "512th", "256th", "128th", "64th", "32nd", "16th", "eighth", "quarter", "half", "whole", "breve", "long", "maxima"}
def kind(t):
    if PITCH.match(t): return "pitch"
    if t in DUR: return "duration"
    if t == "dot": return "dot"
    if t == "rest": return "rest"
    if t == "measure": return "measure"
    if t == "chord": return "chord"
    if t in ("backup", "forward"): return "backup/forward"
    if t.startswith(("beam:", "stem:")): return "beam/stem"
    if t.startswith(("voice:", "staff:")): return "voice/staff"
    if t.startswith(("tuplet", "3in2", "5in4", "6in4", "7in8", "2in3")) or re.match(r"^\d+in\d+$", t): return "tuplet"
    if t.startswith(("slur", "tie")): return "slur/tie"
    if t in ("natural", "sharp", "flat", "double-sharp", "flat-flat") or t.startswith("accidental"): return "accidental"
    if t.startswith(("key:", "clef:", "time", "beats:", "beat-type:")): return "key/clef/time"
    if t == "grace" or t.startswith(("tremolo", "staccato", "accent", "tenuto", "fermata", "arpeggiate", "trill", "mordent", "turn", "staccatissimo", "strong")): return "ornament/articulation"
    return "other"

def measures(toks):
    out, cur = [], None
    for t in toks:
        if t == "measure":
            cur = []; out.append(cur)
        elif cur is not None:
            cur.append(t)
    return out

tot = collections.Counter(); sub = collections.Counter(); ins = collections.Counter(); dele = collections.Counter()
meas_diff = collections.Counter(); n_lines = 0; exact = 0; first_slip = collections.Counter()
tuplet_lines = []; nontuplet_lines = []; rows = []
for pid, r in man.items():
    truth = (RAW / (r["source_filename"] + ".lmx")).read_text().split()
    p = pred[pid]; n_lines += 1
    if truth == p: exact += 1
    sm = difflib.SequenceMatcher(a=truth, b=p, autojunk=False)
    nrep = 0; first = None
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal": continue
        if first is None: first = (op, i1, truth[i1:i1 + 3], p[j1:j1 + 3])
        if op == "replace":
            for t in truth[i1:i2]: sub[kind(t)] += 1; nrep += 1
        elif op == "delete":
            for t in truth[i1:i2]: dele[kind(t)] += 1
        elif op == "insert":
            for t in p[j1:j2]: ins[kind(t)] += 1
    for t in truth: tot[kind(t)] += 1
    mt, mp = len(measures(truth)), len(measures(p))
    meas_diff[mp - mt] += 1
    has_tup = any(kind(t) == "tuplet" for t in truth)
    ned_d = res_d[pid]["ed"] / res_d[pid]["numsyms"]; ned_s = res_s[pid]["ed"] / res_s[pid]["numsyms"]
    (tuplet_lines if has_tup else nontuplet_lines).append(ned_d)
    if first: first_slip[kind(first[2][0]) if first[2] else "insert:" + kind(first[3][0])] += 1
    rows.append({"page_id": pid, "song": r["song"], "image": r["image"], "n_truth": len(truth), "n_pred": len(p), "meas_truth": mt, "meas_pred": mp,
                 "ned_drawn": round(ned_d, 4), "ned_scan": round(ned_s, 4), "ratio_match": round(sm.ratio(), 3), "has_tuplet": has_tup,
                 "errors_drawn": res_d[pid]["errors"], "first_slip": first, "truth": truth, "pred": p})

summary = {
    "lines": n_lines, "exact_token_match": exact,
    "truth_tokens_by_kind": dict(tot.most_common()),
    "replaced_truth_tokens_by_kind": dict(sub.most_common()), "deleted_truth_tokens_by_kind": dict(dele.most_common()), "inserted_pred_tokens_by_kind": dict(ins.most_common()),
    "measure_count_pred_minus_truth": dict(sorted(meas_diff.items())),
    "first_slip_kind": dict(first_slip.most_common()),
    "mean_ned_drawn_tuplet_lines": round(sum(tuplet_lines) / len(tuplet_lines), 4), "n_tuplet_lines": len(tuplet_lines),
    "mean_ned_drawn_nontuplet_lines": round(sum(nontuplet_lines) / len(nontuplet_lines), 4), "n_nontuplet_lines": len(nontuplet_lines),
    "ned_drawn_buckets": dict(collections.Counter(("0" if r["ned_drawn"] == 0 else "<0.05" if r["ned_drawn"] < .05 else "<0.15" if r["ned_drawn"] < .15 else "<0.3" if r["ned_drawn"] < .3 else ">=0.3") for r in rows)),
}
json.dump({"summary": summary, "rows": rows}, open(OUT, "w"))
print(json.dumps(summary, indent=1))
