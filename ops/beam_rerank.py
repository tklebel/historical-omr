"""CPU step: pick one hypothesis per line from the n-best file and write a run dir the frozen scorer reads.
usage: python ops/beam_rerank.py <run_dir> <eval_set> <tier> <variant> [beam=8]
variants: top1 (best beam score), barsum (Tim's rule, issue #53: highest share of valid bars among hypotheses with the bar count of the top-1, ties by log-prob),
          barsum_nobars (same without the bar-count restriction), alina (fewest bar_sum violations of ops/lmx_rewards_145.py among same-bar-count hyps, ties logp),
          alinakey (fewest bar_sum + key_natural + key_redundant violations, same restriction)
writes train/runs/decode.beam8[rerank|rerankkey].<base>/ with manifest.json (copy), pred/<eval_set>.<tier>.jsonl and decode.log (EXIT_CODE 0, from the n-best decode log)."""
import json, os, shutil, sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import lmx_rewards_145 as L

def tim_share(hyps, ms_list):
    """Tim's rule: share of bars whose every staff length equals E. E = time signature in force, else the most common staff length over non-first bars of all
    hypotheses of the line; a shorter first bar whose staves agree counts as a pickup."""
    common = Counter()
    for ms in ms_list:
        for m in ms[1:]:
            for l in L.staff_lengths(m).values():
                if l > 0: common[l] += 1
    mode = common.most_common(1)[0][0] if common else None
    out = []
    for ms in ms_list:
        if not ms: out.append(0.0); continue
        staffs = {e["staff"] for m in ms for e in m["events"] if e["kind"] in ("note", "rest")}
        ok = 0
        for k, m in enumerate(ms):
            E = m["time"] if m["time"] is not None else mode
            if E is None: continue
            sl = L.staff_lengths(m, E)
            vals = [sl.get(s, F(0)) for s in staffs]
            if all(v == E for v in vals): ok += 1
            elif k == 0 and len(set(vals)) == 1 and vals[0] < E and vals[0] > 0: ok += 1   # pickup
        out.append(ok / len(ms))
    return out

def pick(h, variant):
    toks = [L.strip_directions(x["lmx"].split()) for x in h]   # LMX-plus: direction marks (and the staff token after each) out before the bar rules
    nm = [len(L.parse(t)) for t in toks]
    same = [i for i in range(len(h)) if nm[i] == nm[0]]
    if variant == "top1": return 0
    if variant == "barsum":
        sh = tim_share(h, [L.parse(t) for t in toks]); cand = same
        return max(cand, key=lambda i: (sh[i], h[i]["logp"]))
    if variant == "barsum_nobars":
        sh = tim_share(h, [L.parse(t) for t in toks])
        return max(range(len(h)), key=lambda i: (sh[i], h[i]["logp"]))
    chk = [L.check(t) for t in toks]
    viol = (lambda c: len(c["bar_sum"])) if variant == "alina" else (lambda c: len(c["bar_sum"]) + len(c["key_natural"]) + len(c["key_redundant"]))
    return min(same, key=lambda i: (viol(chk[i]), -h[i]["logp"]))

if __name__ == "__main__":
    run, eval_set, tier, variant = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    beam = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    name = {"top1": "decode.beam%d", "barsum": "decode.beam%drerank", "barsum_nobars": "decode.beam%drerankfree", "alina": "decode.beam%drerankalina", "alinakey": "decode.beam%drerankkey"}[variant] % beam
    dst = ROOT / "train" / "runs" / (os.environ["OUT_NAME"] if os.environ.get("OUT_NAME") else f"{name}.{run.name}")
    (dst / "pred").mkdir(parents=True, exist_ok=True)
    shutil.copy(run / "manifest.json", dst / "manifest.json")
    rows = [json.loads(l) for l in (run / "pred" / f"{eval_set}.{tier}.nbest{beam}.jsonl").read_text().splitlines()]
    n_man = sum(1 for l in (ROOT / 'data' / 'eval' / eval_set / 'manifest.jsonl').read_text().splitlines() if json.loads(l)['tier'] == tier)
    assert len(rows) == n_man, f'n-best file has {len(rows)} lines, manifest tier has {n_man}: decode did not finish'
    changed = 0
    with open(dst / "pred" / f"{eval_set}.{tier}.jsonl", "w") as f:
        for r in rows:
            i = pick(r["hyps"], variant); changed += i != 0
            h = r["hyps"][i]
            f.write(json.dumps({"page_id": r["page_id"], "lmx": h["lmx"], "n_tokens": len(h["lmx"].split()), "hit_max_len": not h["fin"], "pick": i}) + "\n")
    # EXIT_CODE line: the n-best decode of this run finished (its own log has the same line) with every page present
    (dst / "decode.log").write_text(f"derived from {run.name} nbest{beam} {eval_set}.{tier}, variant {variant}, {len(rows)} lines, {changed} changed from top-1\nEXIT_CODE 0\n")
    print(f"{dst.name}: {len(rows)} lines, {changed} changed from top-1")
