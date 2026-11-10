"""Leak check v1c for line-level training sets: the gate that closes the two holes the unchanged-eval-answer control found (ops/arrangement_probe/out/controls_report.md,
44 of 2,422 unchanged answers stayed in the training set after v1, v2 and v1b).

Rule (the v1b run rule, applied to EVERY line whether or not v1 judged it):
  - the line is turned into melodic lines in four views: (a) music21 parts as parsed (firewall.keys.melodic_lines), (b) every spine of the kern text on its own
    ("separated": a *^ split starts two new lines, a *v merge continues the left one), (c) "continued": the left child of a *^ continues the parent's line.
    music21 reads a *^ at the top of a piano line as one merged part (o0226: 1 part of 31 notes against 2 parts in the MusicXML answer), so (a) alone compares other melodic lines than the answer has; (d) the merged line of firewall/eval_grams_v2.score_lines, which the eval index also holds.
  - the line is excluded when a stretch of RUN consecutive intervals with >= MIN_DISTINCT distinct values (v1b constants) in any view also occurs in an eval/calibration answer (same index as v1b).
  - rule 3, same notes in another order (the stretch rule cannot see an answer whose voices the kern conversion regrouped; 23 of 2,422 unchanged answers had no 16-stretch in any view):
    the pitch histogram of the line (every note) overlaps the histogram of one eval answer by >= PITCHSET_OVERLAP of the larger note count, both with >= PITCHSET_MIN notes and counts within 0.6 of each other.
    Measured 11-10 against 800 training lines of olimpic-synthetic-lmx and rendered-32k-lmx (best of 3,620 answers): max 0.81 (best 0.5-0.8 for unrelated lines), so 0.85 flags none of them.
  - a line in which no view has such a stretch cannot be judged (o2411: a 20-note line of 3,3,3,-9 repeated has 2 distinct values): excluded, counted as "unjudgeable", never kept as clean.
  - a line music21 or the spine reader cannot parse is excluded, counted "unparsable".
Output: data/datasets/<set>/leak_check_v1c.json; --merge adds the keys to leak_check.json "excluded" and records "v1c" in versions (like v1b); --out NAME writes the merged result to NAME instead.
usage: python ops/leak_check_lines_v1c.py <set> [workers] [--merge | --out NAME] [--score-level [--trigger any|nonformula]] [--detail]
--score-level (default off): a score (row field 'score') with one matched line is dropped whole; an unjudgeable line is kept when its score has judged lines and none matched,
dropped when it has none (apply_score_level). A line that v1, v2 or v1b already excluded for a match (leak_check.json) counts as matched. --detail writes leak_check_v1c_detail.json (per line: status, rules that fired, best histogram overlap).
"""
import hashlib
import json
import os
import re
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.eval_grams_v2 import score_lines  # noqa: E402  (the line the eval index holds as "merged": every note of the score by offset, then pitch)
from firewall.keys import melodic_lines  # noqa: E402
from firewall.leak_record import write_json  # noqa: E402
from ops import leak_check_lines_v1b as b1b  # noqa: E402  (same eval index, RUN and MIN_DISTINCT; importing builds the index)

RUN, MIN_DISTINCT, INDEX, N_ANSWERS = b1b.RUN, b1b.MIN_DISTINCT, b1b.INDEX, b1b.N_ANSWERS
PITCHSET_OVERLAP, PITCHSET_MIN = float(os.environ.get("V1C_HIST", 0.85)), 20   # V1C_HIST overrides the threshold for a measurement only
FIG_MAX_PERIOD, FIG_SHARE = 12, 0.4   # a matched stretch is a formula (accompaniment figure) when >= FIG_SHARE of its positions repeat with one period of 1..FIG_MAX_PERIOD intervals
HIST = ROOT / "data" / "firewall" / "eval_pitch_hist_v1c.npz"   # one 128-bin pitch histogram per eval/calibration answer (build: python ops/leak_check_lines_v1c.py --build-hist)
STEP = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
PITCH = re.compile(r"([a-gA-G])\1*")


def pitch_hist(score):
    import numpy as np
    m = score_lines(score)["merged"]
    h = np.zeros(128, dtype=np.int16)
    for x in (m[0] if m else ()):
        h[x] += 1
    return h


def _hist_one(a):
    import music21
    return pitch_hist(music21.converter.parse(a[1]))


def build_hist(workers: int = 6):
    import numpy as np
    from firewall import eval_grams_v2 as E
    paths = sorted({hashlib.sha256(Path(p).read_bytes()).hexdigest(): p for _, p in E.pages()}.items())
    with Pool(workers) as pool:
        hs = pool.map(_hist_one, paths, chunksize=4)
    tmp = HIST.with_name("." + HIST.name + ".tmp.npz")
    np.savez(tmp, keys=np.array([k for k, _ in paths]), hist=np.stack(hs))
    os.replace(tmp, HIST)


def load_hist():
    import numpy as np
    if not HIST.exists():
        raise SystemExit(f"{HIST} missing: python ops/leak_check_lines_v1c.py --build-hist")
    z = np.load(HIST)
    h = z["hist"].astype("int32")
    keep = h.sum(1) >= PITCHSET_MIN
    return z["keys"][keep], h[keep], h.sum(1)[keep]


ANS_KEYS, ANS_HIST, ANS_N = load_hist() if __name__ != "__main__" else (None, None, None)


def pitchset_match(score):
    """(overlap, answer key) of the best answer when it reaches PITCHSET_OVERLAP, else None."""
    import numpy as np
    h = pitch_hist(score).astype("int32")
    n = int(h.sum())
    if n < PITCHSET_MIN:
        return None
    ov = np.minimum(h, ANS_HIST).sum(1) / np.maximum(n, ANS_N)
    ok = np.minimum(n, ANS_N) / np.maximum(n, ANS_N) >= 0.6
    ov = np.where(ok, ov, 0.0)
    i = int(ov.argmax())
    return (float(ov[i]), str(ANS_KEYS[i])) if ov[i] >= PITCHSET_OVERLAP else None


def midi(tok: str):
    """MIDI number of one kern note token (ties, beams, durations ignored); None for a rest or a non-pitch token."""
    tok = tok.replace("·", "")
    m = PITCH.search(re.sub(r"^[\d.]+", "", tok))
    if not m or "r" in tok:
        return None
    n = len(m.group(0))
    octave = 3 + n if m.group(1).islower() else 4 - n
    return 12 * (octave + 1) + STEP[m.group(1).lower()] + tok.count("#") - tok.count("-")


def spine_lines(ekern: str, continued: bool) -> list:
    """Top-note lines per spine. continued=False: *^ ends the parent and starts two new lines; True: the left child continues the parent, the right is new. *v: the left line continues."""
    tracks, lines = [], []    # tracks[column] = index into lines

    def new():
        lines.append([])
        return len(lines) - 1

    for raw in ekern.split("\n"):
        if not raw or raw.startswith("!"):
            continue
        toks = raw.split("\t")
        if raw.startswith("**"):
            tracks = [new() for _ in toks]
        elif raw.startswith("*"):
            if "*^" in toks or "*v" in toks or "*x" in toks:
                out, i = [], 0
                while i < len(toks):
                    t = toks[i]
                    if t == "*^":
                        out += [tracks[i], new()] if continued else [new(), new()]
                    elif t == "*v":
                        out.append(tracks[i])
                        while i + 1 < len(toks) and toks[i + 1] == "*v":
                            i += 1
                    elif t == "*x":
                        raise ValueError("spine exchange")
                    else:
                        out.append(tracks[i])
                    i += 1
                tracks = out
        elif raw.startswith("="):
            continue
        else:
            if len(toks) != len(tracks):
                raise ValueError(f"{len(toks)} tokens for {len(tracks)} spines")
            for t, k in zip(toks, tracks):
                if t != ".":
                    ms = [x for x in (midi(s) for s in t.split(" ")) if x is not None]
                    if ms:
                        lines[k].append(max(ms))
    return [l for l in lines if len(l) > 1]


def views(ekern: str):
    """(interval lists of the melodic lines of views a-c, merged line intervals, the music21 score, number of music21 parts)."""
    import music21
    kern = ekern.replace("·", "").replace("**ekern_1.0", "**kern")
    score = music21.converter.parse(kern, format="humdrum")
    n_parts = len(melodic_lines(score))
    ls = melodic_lines(score) + spine_lines(ekern, False) + spine_lines(ekern, True)
    mg = score_lines(score)["merged"]
    return [[y - x for x, y in zip(l, l[1:])] for l in ls], [[y - x for x, y in zip(l, l[1:])] for l in mg], score, n_parts


def hist_best(score):
    """(best overlap over all answers, answer key) with no threshold; the same overlap pitchset_match thresholds."""
    import numpy as np
    h = pitch_hist(score).astype("int32")
    n = int(h.sum())
    if n < PITCHSET_MIN:
        return 0.0, None
    ov = np.minimum(h, ANS_HIST).sum(1) / np.maximum(n, ANS_N)
    ov = np.where(np.minimum(n, ANS_N) / np.maximum(n, ANS_N) >= 0.6, ov, 0.0)
    i = int(ov.argmax())
    return float(ov[i]), str(ANS_KEYS[i])


def is_formula(run: list) -> bool:
    """The stated period rule: the best share over periods p = 1..FIG_MAX_PERIOD of positions with run[i] == run[i+p] is >= FIG_SHARE."""
    return max((sum(run[i] == run[i + p] for i in range(len(run) - p)) / (len(run) - p) for p in range(1, FIG_MAX_PERIOD + 1) if len(run) > p), default=0.0) >= FIG_SHARE


def longest_common_run(a: list, b: list) -> list:
    best, end, prev = 0, 0, [0] * (len(b) + 1)
    for i, x in enumerate(a, 1):
        cur = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best, end = cur[j], i
        prev = cur
    return a[end - best:end]


_SEQS = {}


def answer_seqs(key: str) -> list:
    """Interval lists (part lines and merged line) of one eval answer, rebuilt from the ordered 6-gram sequences of data/firewall/eval_grams_v2.json."""
    if not _SEQS:
        for k, f in json.loads((ROOT / "data" / "firewall" / "eval_grams_v2.json").read_text())["files"].items():
            _SEQS[k] = [list(q[0]) + [g[-1] for g in q[1:]] for q in f["seqs"] if q]
    return _SEQS[key]


def match_formula(all_lines: list, key: str) -> bool:
    """The longest interval run any view of the line shares with the matched answer is a formula."""
    best = []
    for l in all_lines:
        for a in answer_seqs(key):
            r = longest_common_run(l, a)
            if len(r) > len(best):
                best = r
    return is_formula(best)


def first_hit(lines):
    for iv in lines:
        for g in b1b.stretches(iv):
            if g in INDEX:
                return sorted(INDEX[g])[0]
    return None


def judge_full(lines: list, merged: list, score, n_parts: int) -> dict:
    """lines = melodic lines of views a-c (music21 parts first, n_parts of them; they decide whether the line is judgeable), merged = the merged line (searched only: a chord stack has many distinct values).
    Returns {status: match | clean | unjudgeable, rules: {run, views, hist: answer or None}, overlap: best histogram overlap}. Every rule is evaluated, so rule counts can be taken first-match and alone."""
    judged = any(b1b.stretches(iv) for iv in lines)
    ov, ov_key = hist_best(score)
    rules = {"run": first_hit(lines[:n_parts]), "views": first_hit(lines[n_parts:] + merged), "hist": ov_key if ov >= PITCHSET_OVERLAP else None}
    if not judged:
        return {"status": "unjudgeable", "rules": rules, "overlap": ov}
    if not any(rules.values()):
        return {"status": "clean", "rules": rules, "overlap": ov}
    key = next(rules[r] for r in ("run", "views", "hist") if rules[r])
    return {"status": "match", "rules": rules, "overlap": ov, "formula": match_formula(lines + merged, key)}


def check_full(row: dict) -> dict:
    try:
        d = judge_full(*views(row["ekern"]))
    except Exception as e:  # noqa: BLE001  music21's humdrum parser raises many types; counted, as in v1
        return {"id": row["id"], "status": "unparsable", "error": type(e).__name__, "rules": {}, "overlap": 0.0}
    d["id"] = row["id"]
    return d


def first_rule(d: dict):
    """(rule, answer) of the first rule in the order run, views, hist that matched."""
    for r in ("run", "views", "hist"):
        if d["rules"].get(r):
            return r, d["rules"][r]
    return None, None


def check(row: dict):
    """(id, 1.0 | 0.0 | 'unjudgeable' | 'unparsable', answer or error name). An unjudgeable line is reported as such even when the histogram rule would match."""
    d = check_full(row)
    if d["status"] in ("unparsable", "unjudgeable"):
        return row["id"], d["status"], d.get("error")
    r, ans = first_rule(d)
    return row["id"], (1.0 if r else 0.0), ans


def earlier_matched(excluded: dict) -> set:
    """Line ids that v1, v2, v1b (or an earlier v1c run) excluded for a match (a list value; strings are unjudgeable/unparsable drops)."""
    return {k for k, v in excluded.items() if isinstance(v, list)}


def apply_score_level(items: list) -> dict:
    """items = [(line id, score id, status)], status in match | clean | unjudgeable | unparsable. A score with one matched line is dropped whole ("score_matched" for its other lines);
    "match_formula" (--trigger nonformula only) is a judged line that does not trigger and is kept; an unjudgeable line is kept when its score has judged lines and none matched, dropped ("score_unjudgeable") when the score has no judged line; an unparsable line is always dropped."""
    matched = {sc for _, sc, st in items if st == "match"}
    judged = {sc for _, sc, st in items if st in ("match", "match_formula", "clean")}
    out = {}
    for i, sc, st in items:
        if st == "unparsable":
            out[i] = "unparsable"
        elif st == "match":
            out[i] = "match"
        elif sc in matched:
            out[i] = "score_matched"
        elif st == "unjudgeable" and sc not in judged:
            out[i] = "score_unjudgeable"
    return out


def main(source: str, workers: int, merge: bool, out_name: str = "", score_level: bool = False, detail: bool = False, trigger: str = "any", root: Path = ROOT / "data" / "datasets"):
    d = root / source
    rows = [json.loads(l) for l in open(d / "train.jsonl")]
    answer_seqs(next(iter(json.loads((ROOT / "data" / "firewall" / "eval_grams_v2.json").read_text())["files"])))   # load before the pool forks
    with Pool(workers) as p:
        res = p.map(check_full, rows, chunksize=64)
    if detail:   # per-line status, rules that fired and best histogram overlap: the null and the per-rule counts
        write_json(d / "leak_check_v1c_detail.json", {x["id"]: [x["status"], x["rules"], round(x["overlap"], 4), x.get("formula")] for x in res})
    if score_level:
        before = earlier_matched(json.loads((d / "leak_check.json").read_text())["excluded"]) if (d / "leak_check.json").exists() else set()
        def st(r, x):
            if x["status"] in ("clean", "unjudgeable") and r["id"] in before:
                return "match"
            return "match_formula" if trigger == "nonformula" and x["status"] == "match" and x["formula"] else x["status"]
        reason = apply_score_level([(r["id"], r["score"], st(r, x)) for r, x in zip(rows, res)])
    else:    # id -> "match" | "unjudgeable" | "unparsable"
        reason = {x["id"]: x["status"] for x in res if x["status"] != "clean"}
    answer = {x["id"]: first_rule(x)[1] for x in res}
    exc = {i: ([1.0, answer[i] or "earlier_step"] if why == "match" else why) for i, why in reason.items()}
    by_rule = {r: sum(1 for x in res if x["status"] == "match" and first_rule(x)[0] == r) for r in ("run", "views", "hist")}
    out = {"n_lines": len(rows), "n_judged": sum(1 for x in res if x["status"] in ("match", "clean")), "score_level": score_level, "trigger": trigger if score_level else None,
           "n_formula_matches": sum(1 for x in res if x.get("formula")),
           "n_unjudgeable": sum(1 for x in res if x["status"] == "unjudgeable"), "n_unparsable": sum(1 for x in res if x["status"] == "unparsable"),
           "n_matched_lines": sum(1 for x in res if x["status"] == "match"), "n_matched_first_rule": by_rule,
           "n_excluded": len(exc), "n_excluded_by_reason": {k: list(reason.values()).count(k) for k in set(reason.values())},
           "run": RUN, "min_distinct": MIN_DISTINCT, "eval_answers": N_ANSWERS, "excluded": exc}
    write_json(d / "leak_check_v1c.json", out)
    if merge or out_name:
        base = json.loads((d / "leak_check.json").read_text())
        keep = d / "leak_check.v1_only.json"
        if not out_name and not keep.exists():
            shutil.copy(d / "leak_check.json", keep)
        merged = dict(base)
        merged["excluded"] = {**base["excluded"], **{k: v for k, v in exc.items() if k not in base["excluded"]}}
        merged["n_excluded"] = len(merged["excluded"])
        merged["v1c"] = {k: out[k] for k in out if k != "excluded"}
        merged["versions"] = {**base.get("versions", {}), "v1c": {"run": RUN, "min_distinct": MIN_DISTINCT, "eval_answers": N_ANSWERS, "score_level": score_level,
                              "n_unjudgeable": out["n_unjudgeable"], "n_unparsable": out["n_unparsable"], "n_matched_lines": out["n_matched_lines"],
                              "n_added": len(merged["excluded"]) - len(base["excluded"])}}
        write_json(d / (out_name or "leak_check.json"), merged)
    print(json.dumps({k: v for k, v in out.items() if k != "excluded"}))


if __name__ == "__main__":
    if "--build-hist" in sys.argv:
        build_hist()
        sys.exit(0)
    ANS_KEYS, ANS_HIST, ANS_N = load_hist()
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    out_name = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""
    trig = sys.argv[sys.argv.index("--trigger") + 1] if "--trigger" in sys.argv else None
    a = [x for x in a if x not in (out_name, trig)]
    main(a[0], int(a[1]) if len(a) > 1 else 16, "--merge" in sys.argv, out_name, "--score-level" in sys.argv, "--detail" in sys.argv,
         sys.argv[sys.argv.index("--trigger") + 1] if "--trigger" in sys.argv else "any")
