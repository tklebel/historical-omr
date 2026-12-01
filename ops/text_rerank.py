"""Step 2 of issue #165 (CPU): choose one candidate per line with Hussam's frozen text-scorer weights, write a run folder the frozen scorer reads.
usage: python ops/text_rerank.py <run name e.g. hero1.mix50.s0.step96000> <eval_set> <nbest dir with pred/> <lm sidecar jsonl> [variant=lmbar|lm]
lmbar (frozen_weights.json): candidates with the bar count of the top-1; maximise (logp + 0.2 lm_logp) / n_tok + 0.5 * bar_validity.
lm (secondary): all candidates; maximise (logp + 0.2 lm_logp) / n_tok.
bar_validity = ops/beam_rerank.tim_share (the pick's own bar rule), not Hussam's music21 reimplementation. Writes train/runs/<run>.beam8rerank.txt[lm]/."""
import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import lmx_rewards as L
from beam_rerank import tim_share

run, eval_set, nb_dir, lm_file = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
variant = sys.argv[5] if len(sys.argv) > 5 else "lmbar"
LAM, MU = 0.2, (0.5 if variant == "lmbar" else 0.0)
rows = [json.loads(l) for l in open(nb_dir / "pred" / f"{eval_set}.tuning.nbest8.jsonl")]
lm = {r["page_id"]: r for r in map(json.loads, open(lm_file))}
n_man = sum(1 for l in open(ROOT / "data/eval" / eval_set / "manifest.jsonl") if json.loads(l)["tier"] == "tuning")
assert len(rows) == n_man == len(lm), (len(rows), n_man, len(lm))
dst = ROOT / "train" / "runs" / (run + (".beam8rerank.txt" if variant == "lmbar" else ".beam8rerank.txtlm"))
(dst / "pred").mkdir(parents=True, exist_ok=True)
shutil.copy(nb_dir / "manifest.json", dst / "manifest.json")
changed = vs_bar = 0
with open(dst / "pred" / f"{eval_set}.tuning.jsonl", "w") as f:
    for r in rows:
        h = r["hyps"]; s = lm[r["page_id"]]; assert len(s["lm"]) == len(h)
        toks = [L.strip_directions(x["lmx"].split()) for x in h]
        ms = [L.parse(t) for t in toks]
        sh = tim_share(h, ms)
        pool = [i for i in range(len(h)) if len(ms[i]) == len(ms[0])] if variant == "lmbar" else list(range(len(h)))
        i = max(pool, key=lambda i: (h[i]["logp"] + LAM * s["lm"][i]) / s["n_tok"][i] + MU * sh[i])
        b = max([j for j in range(len(h)) if len(ms[j]) == len(ms[0])], key=lambda j: (sh[j], h[j]["logp"]))   # the bar-sum choice
        changed += i != 0; vs_bar += i != b
        f.write(json.dumps({"page_id": r["page_id"], "lmx": h[i]["lmx"], "n_tokens": len(h[i]["lmx"].split()), "hit_max_len": not h[i]["fin"], "pick": i}) + "\n")
(dst / "decode.log").write_text(f"derived from {nb_dir.name} nbest8 {eval_set}.tuning + {lm_file.name}, variant {variant} (lam {LAM}, a 1, mu {MU}), {len(rows)} lines, {changed} changed from top-1, {vs_bar} differ from the bar-sum choice\nEXIT_CODE 0\n")
print(f"{dst.name} {eval_set}: {len(rows)} lines, {changed} changed from top-1, {vs_bar} differ from bar-sum")
