"""Evidence for the olimpic-synthetic-lmx lines that v1c matches to an eval/calibration answer (round 2, T69, item 5).
Reads data/datasets/scratch-v1c-olimpic-synthetic-lmx/{train.jsonl,leak_check_v1c_detail.json} (scratch copy of the set, v1c --detail run), and for EVERY matched line compares it with the answer it matched:
longest common run of intervals (any line view against the answer's part lines and merged line), longest common run of absolute pitches, the share of the line covered by the interval run,
note counts and the histogram overlap. Writes the evidence JSON (argv[1]) and, for the 60-line sample (random.Random(SEED) over the sorted matched ids), the rows for the report table.
usage: python ops/arrangement_probe/v1c_match_evidence.py <out.json>
"""
import hashlib
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SEED = 1110
SET = ROOT / "data" / "datasets" / "scratch-v1c-olimpic-synthetic-lmx"
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def common_run(a, b):
    """(length, end in a, end in b) of the longest common run."""
    best, prev = (0, 0, 0), [0] * (len(b) + 1)
    for i, x in enumerate(a, 1):
        cur = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best[0]:
                    best = (cur[j], i, j)
        prev = cur
    return best


def figuration(r):
    """Highest share of positions with r[i] == r[i+p] over p = 1..12: an arpeggio or accompaniment figure repeats with a short period (0.4 and over = figuration)."""
    return max((sum(r[i] == r[i + p] for i in range(len(r) - p)) / (len(r) - p) for p in range(1, 13) if len(r) > p), default=0.0)


def name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def ans_paths():
    from firewall import eval_grams_v2 as E
    return {hashlib.sha256(Path(p).read_bytes()).hexdigest(): (k, p) for k, p in E.pages()}


def work(args):
    import music21
    from firewall import eval_grams_v2 as E
    from firewall.keys import melodic_lines
    from ops import leak_check_lines_v1c as v
    rid, ekern, key, path, rule = args
    kern = ekern.replace("·", "").replace("**ekern_1.0", "**kern")
    sc = music21.converter.parse(kern, format="humdrum")
    mg = E.score_lines(sc)["merged"]
    lines = melodic_lines(sc) + v.spine_lines(ekern, False) + v.spine_lines(ekern, True) + mg
    asc = music21.converter.parse(path)
    al = [l for ls in E.score_lines(asc).values() for l in ls]
    iv = lambda l: [y - x for x, y in zip(l, l[1:])]
    best_int, best_cov, best_abs, best = 0, 0.0, 0, None
    for l in lines:
        for a in al:
            r, i, j = common_run(iv(l), iv(a))
            if r > best_int:
                best_int, best = r, (iv(l)[i - r:i], l[i - r] - a[j - r], l[i - r:i - r + 13], a[j - r:j - r + 13])
            best_cov = max(best_cov, r / max(1, len(l) - 1))
            best_abs = max(best_abs, common_run(l, a)[0])
    run, off, lnotes, anotes = best
    n_line = int(sum(len(x) for x in E.score_lines(sc)["merged"]))
    n_ans = int(sum(len(x) for x in E.score_lines(asc)["merged"]))
    amerged = E.score_lines(asc)["merged"]
    return {"id": rid, "rule": rule, "answer": key, "int_run": best_int, "cov": round(best_cov, 2), "fig": round(figuration(run), 2), "distinct": len(set(run)), "offset": off, "run10": run[:10], "line_notes": " ".join(name(m) for m in lnotes), "ans_notes": " ".join(name(m) for m in anotes), "abs_run": best_abs, "n_line": n_line, "n_ans": n_ans,
            "ans_excerpt": " ".join(name(m) for m in (amerged[0][:14] if amerged else []))}


def verdict(e):
    """Stated rule on the longest interval run shared with the matched answer. figuration (>= 0.4 of positions repeat with a period <= 12) = common formula (accompaniment pattern);
    otherwise a run of >= 28 intervals with the same absolute pitches (offset 0) = same piece; otherwise >= 16 intervals with >= 8 distinct values = same tune other edition (transposed or edited);
    anything else = common formula."""
    if e["fig"] >= 0.4:
        return "common formula"
    if e["offset"] == 0 and e["int_run"] >= 28:
        return "same piece"
    if e["int_run"] >= 16 and e["distinct"] >= 8:
        return "same tune other edition"
    return "common formula"


if __name__ == "__main__":
    det = json.load(open(SET / "leak_check_v1c_detail.json"))
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(SET / "train.jsonl")}
    ap = ans_paths()
    matched = sorted(i for i, (st, r, o, *_) in det.items() if st == "match")
    todo = []
    for i in matched:
        rules = det[i][1]
        rule = next(r for r in ("run", "views", "hist") if rules.get(r))
        key = rules[rule]
        todo.append((i, rows[i]["ekern"], key, ap[key][1], rule))
    with Pool(6) as p:
        ev = p.map(work, todo, chunksize=4)
    for e in ev:
        e["verdict"] = verdict(e)
    sample = random.Random(SEED).sample(matched, 60)
    for e in ev:
        e["page"] = ap[e["answer"]][0]
        e["in_sample"] = e["id"] in sample
        e["line_excerpt"] = " | ".join([l.replace("·", "") for l in rows[e["id"]]["ekern"].split("\n") if l and l[0] not in "*=!"][:5])
    json.dump({"n_matched": len(matched), "seed": SEED, "sample": sample, "evidence": ev}, open(sys.argv[1], "w"))
    print(len(matched), "matched;", len(sample), "sampled with seed", SEED)
