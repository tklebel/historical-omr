"""PLAN_v2 Part G win rule, 3 seeds vs 3 seeds on one eval set, same harness_hash. Lower OMR-NED is better. The candidate wins only when
gap >= GAP (GAP_MANY after more than 30 candidates), gap >= expected best-of-k selection gain (incumbent 3-seed sd * sqrt(2 ln k)), the song-level paired
CI of (candidate - incumbent) lies below 0 (upper end exactly 0 is not a win), candidate predicted/GT symbol ratio in [0.97, 1.03], failed conversions
and hit_max_len each <= incumbent + 5 (summed over the three seeds of each side), same hardware class. Scores come from the harness; this file only decides.
Refused (ValueError): not 3 seeds; seeds of one side differing in harness hash, gt_hash, tier, eval_set, line ids or page->song assignment; a duplicate seed
(same model + seed label on a side, or the same result on both sides); counts that are not ints >= 0; hardware (manifest "hardware" of each seed's run dir)
differing; decode batch differing when both sides are the same model family; a spec that pins k; a tuning-ledger row with no model name.
usage: python eval/partg_verdict.py SPEC.json [--expect EXPECTED.json]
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
from eval.harness import DATA, harness_hash, paired_bootstrap  # noqa: E402

GAP, GAP_MANY, MANY, RATIO, SLACK = 0.02, 0.03, 30, (0.97, 1.03), 5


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
    if len({(r["model"], r["seed_label"]) for r in rs}) != len(rs):
        raise ValueError("duplicate seed on one side (same model and seed label)")
    by = [{p["page_id"]: p for p in r["pages"]} for r in rs]
    if any(b.keys() != by[0].keys() for b in by):
        raise ValueError("seeds do not cover the same line ids")
    if any(b[i].get("song") != by[0][i].get("song") for b in by for i in b):
        raise ValueError("seeds assign lines to different songs")
    pages = [{**by[0][i], "ed": sum(b[i]["ed"] for b in by) / 3, "numsyms": sum(b[i]["numsyms"] for b in by) / 3,
              "gt_numsyms": sum(b[i]["gt_numsyms"] for b in by) / 3} for i in sorted(by[0])]
    return {**rs[0], "pages": pages, "omr_ned": sum(r["omr_ned"] for r in rs) / 3}


def seed_key(r: dict) -> tuple:
    return (r["model"], r["seed_label"], tuple(p["ed"] for p in r["pages"]))


def verdict(cand: list, inc: list, k_tested: int, hardware: tuple = ("same", "same"), family: tuple = ("same", "same")) -> dict:
    """cand/inc: 3 result dicts each, with hit_max_len, n_failed_lines, decode_batch (missing = KeyError, never defaulted).
    k_tested has no default: from_spec computes it from the tuning ledger."""
    if {seed_key(r) for r in cand} & {seed_key(r) for r in inc}:
        raise ValueError("the same result is on both sides")
    batches = [[r["decode_batch"] for r in cand], [r["decode_batch"] for r in inc]]
    if family[0] == family[1] and (set(batches[0]) != set(batches[1]) or None in batches[0] + batches[1]):
        raise ValueError(f"same model family {family[0]!r} but decode batches differ or are unknown: {batches}")
    if hardware[0] != hardware[1]:
        raise ValueError(f"different hardware class: {hardware}")
    a, b = pooled(cand), pooled(inc)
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
    if len(set(hws)) != 1:
        raise ValueError(f"seeds of one side ran on different hardware: {hws}")
    return hws


def ledger_k(ledger: Path, current_hash: str) -> dict:
    """k = distinct candidate models under current_hash. A candidate is a score row with a model name and no role marker
    ({"event": "role", "model", "harness_hash", "role"} line, same hash); a row with no model name is refused."""
    raw = Path(ledger).read_bytes()
    rows = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
    roles = {(r["model"], r["harness_hash"]) for r in rows if r.get("event") == "role"}
    models = set()
    for r in rows:
        if r.get("event") == "role":
            continue
        if "event" in r or not isinstance(r.get("model"), str) or not r["model"]:
            raise ValueError(f"tuning ledger row has no candidate model name and no role marker: {r}")
        if r["harness_hash"] == current_hash and (r["model"], r["harness_hash"]) not in roles:
            models.add(r["model"])
    return {"rows": len(rows), "sha256": hashlib.sha256(raw).hexdigest(), "k": len(models), "models": sorted(models)}


def from_spec(spec: dict, ledger: Path = DATA / "eval" / "tuning_ledger.jsonl", current_hash: str = None) -> dict:
    if "k_tested" in spec:
        raise ValueError("k is computed from the tuning ledger, not pinned in the spec")
    current_hash = current_hash or harness_hash()
    cand, inc = load_side(spec["candidate"]), load_side(spec["incumbent"])
    if any(r["harness_hash"] != current_hash for r in cand + inc):
        raise ValueError(f"results are not under the current harness_hash {current_hash}")
    hw = side_hardware(spec["candidate"]), side_hardware(spec["incumbent"])
    lk = ledger_k(ledger, current_hash)
    v = verdict(cand, inc, lk["k"], (hw[0][0], hw[1][0]), (spec["candidate"]["family"], spec["incumbent"]["family"]))
    return {**v, "hardware": [hw[0], hw[1]], "hardware_note": "manifest hardware of each seed's training run; lane and site are not verified",
            "ledger": {k: lk[k] for k in ("rows", "sha256", "k")}}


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
    if old != v["ledger"]:
        return 3, f"ledger grew from {old['rows']} to {v['ledger']['rows']} rows, regenerate" if old["rows"] != v["ledger"]["rows"] else \
            "ledger changed (same row count, other bytes), regenerate"
    return (0, "same") if matches(v, exp) else (1, "verdict differs from the expected file")


def main(argv: list, **kw) -> int:
    v = from_spec(json.loads(Path(argv[1]).read_text()), **kw)
    print(json.dumps(v, indent=1))
    if "--expect" in argv:
        code, msg = expect_code(v, json.loads(Path(argv[argv.index("--expect") + 1]).read_text()))
        print(f"--expect: {msg}")
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
