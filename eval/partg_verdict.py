"""PLAN_v2 Part G win rule, 3 seeds vs 3 seeds on one eval set, same harness_hash. Lower OMR-NED is better. The candidate wins only when
gap >= GAP (GAP_MANY after more than 30 candidates), gap >= expected best-of-k selection gain (incumbent 3-seed sd * sqrt(2 ln k)), the song-level paired
CI of (candidate - incumbent) lies below 0 (upper end exactly 0 is not a win), candidate predicted/GT symbol ratio in [0.97, 1.03], failed conversions
and hit_max_len each <= incumbent + 5 (summed over the three seeds of each side), same hardware class. Scores come from the harness; this file only decides.
Refused (ValueError): not 3 seeds; seeds of one side differing in harness hash, gt_hash, tier, eval_set, line ids or page->song assignment; a duplicate seed
(same model + seed label on a side, or the same result on both sides); counts that are not ints >= 0; hardware (manifest "hardware" of each seed's run dir)
differing; decode batch differing when both sides are the same model family; a spec that pins k; a tuning-ledger row with no model name.
usage: python eval/partg_verdict.py SPEC.json [--expect EXPECTED.json] [--out VERDICT.json]   (--out writes the verdict as pure JSON, atomically)
SPEC: {"candidate": {"family": str, "seeds": [{"result": path, "stdout": path}] x3}, "incumbent": {...}}.
stdout = the score.stdout of the seed (its last line is the JSON of train/predict_smt.py score, which carries hit_max_len and n_failed_lines the harness
result file lacks); its directory also holds manifest.json (hardware) and decode.log (decode batch).
k = number of distinct CANDIDATE models scored on tuning-dev under the current harness_hash, read from data/eval/tuning_ledger.jsonl at verdict time;
rows of non-candidates (oracles, band workers) carry a role marker line {"event": "role", "model", "harness_hash", "role"} and are not counted. The verdict records k, the ledger row count and sha256.
--expect compares the verdict with a committed one (every key, every list element, numbers to 1e-9): exit 0 same, exit 1 numbers differ with the same ledger,
exit 3 INCONCLUSIVE when the ledger read now is not the one the expected file was made from (regenerate it)."""
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, HarnessRefused, _ned, harness_hash, paired_bootstrap  # noqa: E402

GAP, GAP_MANY, MANY, RATIO, SLACK = 0.02, 0.03, 30, (0.97, 1.03), 5
COPY_TOL = 1e-3    # per-line ed of two real seeds differ by whole edits; closer than this is a copy
ORACLES = ("oracle.lmx-roundtrip", "oracle.kern-roundtrip")    # the only models a ledger role marker may exempt from k


def count(r: dict, key: str) -> int:
    """A count from a result: missing is a KeyError, anything but an int >= 0 (bool included) is a ValueError."""
    if type(r[key]) is not int or r[key] < 0:
        raise ValueError(f"{key} must be an int >= 0, got {r[key]!r}")
    return r[key]


def pooled(rs: list) -> dict:
    """Per page, mean over the seeds' ed and numsyms; the pooled result the harness bootstrap can pair."""
    if len(rs) != 3:
        raise ValueError(f"Part G compares 3 seeds against 3 seeds, got {len(rs)}")
    for key in ("harness_hash", "gt_hash", "tier", "eval_set"):
        if len({r[key] for r in rs}) != 1:
            raise ValueError(f"seeds differ in {key}")
    if len({r["model"] for r in rs}) != 1:
        raise ValueError(f"a side must be one model per Part G, got {sorted({r['model'] for r in rs})}")
    if len({r["seed_label"] for r in rs}) != len(rs):
        raise ValueError("duplicate seed on one side (same seed label)")
    for r in rs:
        if abs(_ned(r["pages"]) - r["omr_ned"]) > 1e-9:
            raise ValueError(f"omr_ned {r['omr_ned']} of {r['model']} {r['seed_label']!r} does not match its per-line scores ({_ned(r['pages'])})")
    by = [{p["page_id"]: p for p in r["pages"]} for r in rs]
    if any(b.keys() != by[0].keys() for b in by):
        raise ValueError("seeds do not cover the same line ids")
    if any(b[i].get("song") != by[0][i].get("song") for b in by for i in b):
        raise ValueError("seeds assign lines to different songs")
    if any(b[i]["gt_numsyms"] != by[0][i]["gt_numsyms"] for b in by for i in b):
        raise ValueError("seeds differ in gt_numsyms on some line")
    eds = [[b[i]["ed"] for i in sorted(b)] for b in by]
    if any(max(abs(x - y) for x, y in zip(eds[a], eds[c])) <= COPY_TOL for a in range(3) for c in range(a + 1, 3)):
        raise ValueError("two seeds have identical per-line ed lists, to within 1e-3 (a relabelled copy)")
    pages = [{**by[0][i], "ed": sum(b[i]["ed"] for b in by) / 3, "numsyms": sum(b[i]["numsyms"] for b in by) / 3} for i in sorted(by[0])]
    if len(pages) != len(by[0]):
        raise ValueError("a line was dropped while pooling")
    return {**rs[0], "pages": pages, "omr_ned": sum(r["omr_ned"] for r in rs) / 3}


def seed_key(r: dict) -> tuple:
    return (r["model"], r["seed_label"], tuple(p["ed"] for p in r["pages"]))


def verdict(cand: list, inc: list, k_tested: int, hardware: tuple = ("same", "same"), family: tuple = ("same", "same")) -> dict:
    """cand/inc: 3 result dicts each, with hit_max_len, n_failed_lines, decode_batch (missing = KeyError, never defaulted).
    k_tested has no default: from_spec computes it from the tuning ledger."""
    a, b = pooled(cand), pooled(inc)
    if {seed_key(r) for r in cand} & {seed_key(r) for r in inc}:
        raise ValueError("the same result is on both sides")
    if {r["seed_label"] for r in cand} != {r["seed_label"] for r in inc}:
        raise ValueError(f"seed labels differ between the sides: {sorted(r['seed_label'] for r in cand)} / {sorted(r['seed_label'] for r in inc)}")
    batches = [[r["decode_batch"] for r in cand], [r["decode_batch"] for r in inc]]
    if family[0] == family[1] and (set(batches[0]) != set(batches[1]) or None in batches[0] + batches[1]):
        raise ValueError(f"same model family {family[0]!r} but decode batches differ or are unknown: {batches}")
    if hardware[0] != hardware[1]:
        raise ValueError(f"different hardware class: {hardware}")
    pb = paired_bootstrap(a, b)    # refuses a different harness hash, eval set, tier, ground truth
    gap = round(-pb["delta"], 10)
    need = GAP_MANY if k_tested > MANY else GAP
    sel = statistics.stdev([r["omr_ned"] for r in inc]) * math.sqrt(2 * math.log(k_tested)) if k_tested > 1 else 0.0
    ratio = sum(p["numsyms"] - p["gt_numsyms"] for p in a["pages"]) / sum(p["gt_numsyms"] for p in a["pages"])   # harness numsyms = symbols in both scores
    fail = lambda rs: sum(count(r, "n_failed_lines") + count(r, "n_replaced_by_placeholder") for r in rs)  # noqa: E731
    maxlen = lambda rs: sum(count(r, "hit_max_len") for r in rs)  # noqa: E731
    bad = []
    if gap < need:
        bad.append("gap")
    if gap < sel:
        bad.append("best_of_k")
    if not pb["ci95"][1] < 0:
        bad.append("ci")
    if not RATIO[0] <= ratio <= RATIO[1]:
        bad.append("symbol_ratio")
    if fail(cand) > fail(inc) + SLACK:
        bad.append("failed_conversion")
    if maxlen(cand) > maxlen(inc) + SLACK:
        bad.append("hit_max_len")
    return {"win": not bad, "failed_clauses": bad, "gap": gap, "needed_gap": need, "selection_gain": sel, "k_tested": k_tested,
            "ci95_delta": pb["ci95"], "symbol_ratio": ratio, "failed": [fail(cand), fail(inc)], "hit_max_len": [maxlen(cand), maxlen(inc)],
            "hardware": list(hardware), "family": list(family), "decode_batch": batches}


def decode_batch(log: Path):
    """'batch N' / 'batch-N' in the log (VLM decodes write it); else the first progress step 'N / total' (SMT decodes step by BATCH); else None."""
    text = Path(log).read_text()
    m = re.search(r"batch[ -](\d+)", text) or re.search(r"^(\d+) / \d+$", text, re.M)
    return int(m.group(1)) if m else None


def load_side(side: dict) -> list:
    out = []
    for s in side["seeds"]:
        r = json.loads(Path(s["result"]).read_text())
        extra = json.loads(Path(s["stdout"]).read_text().strip().splitlines()[-1])
        if extra["model"] != r["model"] or extra["omr_ned"] != r["omr_ned"]:
            raise ValueError(f"{s['stdout']} is not the score of {s['result']}")
        out.append({**r, "hit_max_len": extra["hit_max_len"], "n_failed_lines": extra["n_failed_lines"],
                    "decode_batch": decode_batch(Path(s["stdout"]).with_name("decode.log"))})
    return out


def side_hardware(side: dict) -> list:
    """The manifest "hardware" of each seed's run, in seed order; one value per side (a GPU model, not a lane or site)."""
    hws = [json.loads(Path(s["stdout"]).with_name("manifest.json").read_text())["hardware"] for s in side["seeds"]]
    if any(not isinstance(h, str) or not h for h in hws):
        raise ValueError(f"manifest hardware missing or empty: {hws}")
    if len(set(hws)) != 1:
        raise ValueError(f"seeds of one side ran on different hardware: {hws}")
    return hws


def ledger_k(ledger: Path, current_hash: str, eval_set: str, tier: str, judged: set) -> dict:
    """k = distinct CANDIDATE models of this eval_set and tier under current_hash. A candidate is a score row with a model name and no role marker.
    A marker line {"event": "role", "model", "harness_hash", "role": "oracle"} is accepted only for a model in ORACLES that is not being judged,
    only after a score row of that model with the same hash, with nothing but oracle rows and marker lines between them. Anything else is refused."""
    raw = Path(ledger).read_bytes()
    rows = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
    exempted, cands = [], []
    for i, r in enumerate(rows):
        if r.get("event") == "role":
            m = r.get("model")
            if r.get("role") != "oracle" or m not in ORACLES:
                raise ValueError(f"role marker is only for role 'oracle' on {ORACLES}: {r}")
            if m in judged:
                raise ValueError(f"role marker on a model being judged: {r}")
            before = [j for j in range(i) if rows[j].get("model") == m and "event" not in rows[j]]
            if not before or rows[before[-1]]["harness_hash"] != r.get("harness_hash"):
                raise ValueError(f"role marker has no score row of its model and hash before it: {r}")
            if any(not (x.get("event") == "role" or x.get("model") in ORACLES) for x in rows[before[-1] + 1:i]):
                raise ValueError(f"a candidate row sits between the marker and its score row: {r}")
            exempted.append({"model": m, "harness_hash": r["harness_hash"], "role": "oracle"})
            continue
        if "event" in r or not isinstance(r.get("model"), str) or not r["model"]:
            raise ValueError(f"tuning ledger row has no candidate model name and no role marker: {r}")
        if "eval_set" not in r or "harness_hash" not in r:
            raise ValueError(f"tuning ledger row has no eval_set or harness_hash: {r}")
        cands.append(r)
    marked = {(e["model"], e["harness_hash"]) for e in exempted}
    models = {r["model"] for r in cands if r["harness_hash"] == current_hash and r["eval_set"] == eval_set and r.get("tier", tier) == tier
              and (r["model"], r["harness_hash"]) not in marked}
    return {"rows": len(rows), "sha256": hashlib.sha256(raw).hexdigest(), "k": len(models), "models": sorted(models), "exempted": exempted}


def apply_climb_rules(c: dict | None, v: dict) -> dict | None:
    """Part G rules 5-7 (eval/partg_climb.py), wired in 11-24 (row T102). spec["climb"] = {climb_spent_h, remaining_h, gpu_h, gain_ned, consecutive_failed, gpu_h_since_last_win,
    and for a confirmation look: confirm_look true, ticks_since_last_confirm}. Refuses (ValueError -> VERDICT: REFUSED) a candidate over the climb share or the cost per 0.01 NED, and a
    confirm look under 5 ticks after the last or without a tuning win; prints the ceiling flag. No 'climb' key = no check (older specs keep working)."""
    if c is None:
        return None
    import eval.partg_climb as pc
    if not pc.climb_budget_ok(c["climb_spent_h"], c["remaining_h"]):
        raise ValueError(f"Part G rule 5: climb spent {c['climb_spent_h']} GPU-h is over a third of the remaining {c['remaining_h']}")
    if not pc.win_cost_ok(c["gpu_h"], c["gain_ned"]):
        raise ValueError(f"Part G rule 5: {c['gpu_h']} GPU-h for a gain of {c['gain_ned']} NED is over 10 GPU-h per 0.01")
    if c.get("confirm_look") and not pc.confirm_allowed(bool(v["win"]), c["ticks_since_last_confirm"]):
        raise ValueError(f"Part G rule 6: a confirmation look needs a tuning win and at least 5 ticks since the last (win={v['win']}, ticks={c['ticks_since_last_confirm']})")
    return {"ceiling_reached": pc.ceiling_reached(c["consecutive_failed"], c["gpu_h_since_last_win"]), "rules": "5,6,7 checked"}


def from_spec(spec: dict, ledger: Path = DATA / "eval" / "tuning_ledger.jsonl", current_hash: str = None) -> dict:
    if "k_tested" in spec:
        raise ValueError("k is computed from the tuning ledger, not pinned in the spec")
    current_hash = current_hash or harness_hash()
    cand, inc = load_side(spec["candidate"]), load_side(spec["incumbent"])
    if any(r["harness_hash"] != current_hash for r in cand + inc):
        raise ValueError(f"results are not under the current harness_hash {current_hash}")
    hw = side_hardware(spec["candidate"]), side_hardware(spec["incumbent"])
    lk = ledger_k(ledger, current_hash, cand[0]["eval_set"], cand[0]["tier"], {r["model"] for r in cand + inc})
    v = verdict(cand, inc, lk["k"], (hw[0][0], hw[1][0]), (spec["candidate"]["family"], spec["incumbent"]["family"]))
    climb = apply_climb_rules(spec.get("climb"), v)
    return {**v, "climb": climb, "hardware": [hw[0], hw[1]], "hardware_note": "manifest hardware of each seed's training run; lane and site are not verified",
            "exempted": lk["exempted"], "ledger": {k: lk[k] for k in ("rows", "sha256", "k")}}


def matches(v, exp) -> bool:
    """Same keys, same list lengths, numbers within 1e-9, everything else equal."""
    if isinstance(v, dict):
        return isinstance(exp, dict) and v.keys() == exp.keys() and all(matches(v[k], exp[k]) for k in v)
    if isinstance(v, list):
        return isinstance(exp, list) and len(v) == len(exp) and all(matches(x, y) for x, y in zip(v, exp))
    if isinstance(v, float) or isinstance(exp, float):
        return isinstance(exp, (int, float)) and isinstance(v, (int, float)) and abs(v - exp) < 1e-9
    return v == exp and type(v) is type(exp)


def expect_code(v: dict, exp: dict) -> tuple:
    """(0, ok) same; (1, ...) numbers differ with the same ledger; (3, ...) INCONCLUSIVE: the ledger the expected file was made from is not the one read now."""
    old = exp.get("ledger")
    if old is None:
        return 3, "expected file has no ledger record, regenerate"
    if old["rows"] > v["ledger"]["rows"]:
        return 2, f"ledger is shorter ({v['ledger']['rows']} rows) than the one the expected file was made from ({old['rows']}): rows were removed, refused"
    if old != v["ledger"]:
        return 3, f"ledger grew from {old['rows']} to {v['ledger']['rows']} rows, regenerate" if old["rows"] != v["ledger"]["rows"] else \
            "ledger changed (same row count, other bytes), regenerate"
    return (0, "same") if matches(v, exp) else (1, "verdict differs from the expected file")


def main(argv: list, **kw) -> int:
    """0 verdict printed (and --expect same); 1 numbers differ from --expect with the same ledger; 2 refused (inputs not acceptable, or any error: bad path, bad JSON, wrong shape,
    a ledger shorter than the expected file's); 3 INCONCLUSIVE (ledger moved). The last printed line is always 'VERDICT: WIN', 'VERDICT: NO WIN <clauses>' or 'VERDICT: REFUSED'."""
    try:
        v = from_spec(json.loads(Path(argv[1]).read_text()), **kw)
        exp = json.loads(Path(argv[argv.index("--expect") + 1]).read_text()) if "--expect" in argv else None
        if "--out" in argv:
            out = Path(argv[argv.index("--out") + 1])
            tmp = out.with_name(out.name + ".tmp")
            tmp.write_text(json.dumps(v, indent=1) + "\n")
            tmp.replace(out)
        code, msg = expect_code(v, exp) if exp is not None else (0, None)
    except Exception as e:   # every failure is a refusal (exit 2), never a traceback that exits 1 like 'numbers differ'
        print(f"REFUSED: {type(e).__name__}: {e}")
        print("VERDICT: REFUSED")
        return 2
    print(json.dumps(v, indent=1))
    if msg:
        print(f"--expect: {msg}")
    if code == 2:
        print("VERDICT: REFUSED")
        return 2
    print("VERDICT: WIN" if v["win"] else "VERDICT: NO WIN " + ",".join(v["failed_clauses"]))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
