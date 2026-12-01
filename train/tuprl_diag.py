"""Issue #170 step 0: can sampling reach a tuplet answer? Decode only, no training.

Part 1 and 3 need the true tokens, so they use tuplet lines the start model never trained on (--fresh sources, the model's own
picture damage). Part 2 also runs on the tuplet lines of OLiMPiC scanned tuning (true tuplet count from the true MusicXML).
  1  teacher-forced probability and rank of the first true tuplet word
  2  share of lines where at least one of G samples has the true number of tuplet words, G = 8, 16, 32, 64, at each temperature
  3  the true tokens copied up to and including the first tuplet word, then free: greedy once, and 8 samples
usage: python train/tuprl_diag.py --init <run> --out <file.json> [--n 200] [--fresh a,b] [--tuning 1]
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "train")]
from grpo_smt import build_model, texts   # noqa: E402
from sample_decode import sample   # noqa: E402

RAT = re.compile(r"^\d+in\d+$")
ntup = lambda s: sum(bool(RAT.match(t)) for t in s.split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=200, help="unseen tuplet lines per fresh source")
    ap.add_argument("--fresh", default="olimpic-synthetic-lmx,rendered-128k-lmx")
    ap.add_argument("--temps", default="1.0,1.3")
    ap.add_argument("--g", type=int, default=64)
    ap.add_argument("--tuning", type=int, default=1)
    a = ap.parse_args()
    from train_smt import DATASETS, HEIGHT, MAX_LEN, batch, excluded, load_image, model_for, row_tokens, select
    man = json.loads((a.init / "manifest.json").read_text())
    target, age = man["target"], (man.get("age", "none"), man.get("age_share", 1.0) or 1.0)
    ck = torch.load(a.init / "last.pt", map_location="cuda", weights_only=False)
    w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
    model = build_model(model_for, w2i, man).cuda()
    model.load_state_dict(ck["model"]); model.eval(); del ck
    seen = {r["id"] for r in select(man["recipe"], man["lines"])}
    temps = [float(t) for t in a.temps.split(",")]
    amp = lambda: torch.autocast("cuda", dtype=torch.bfloat16)
    res = {"init": str(a.init), "g": a.g, "temps": temps, "lines": []}

    def samples(x, temp, g, prefix=None):
        out = []
        for k in range(0, g, 32):   # 32 answers per call
            n = min(32, g - k)
            with torch.no_grad(), amp():
                enc = model.forward_encoder(x).repeat_interleave(n, 0)
                seq, fin, _ = sample(model, enc, w2i, MAX_LEN, temperature=temp, prefix=None if prefix is None else prefix.repeat(n, 1))
            out += [(t, bool(f)) for t, f in zip(texts(seq, i2w), fin.tolist())]
        return out

    rng = np.random.default_rng(170)
    for src in [s for s in a.fresh.split(",") if s]:
        skip = excluded(src.removesuffix("-lmx"))
        pool = sorted((r for r in map(json.loads, open(DATASETS / src / "train.jsonl")) if r["id"] not in skip and r["id"] not in seen), key=lambda r: r["id"])
        pool = [{**r, "source": src} for r in pool if len(row_tokens(r, target)) + 2 <= MAX_LEN and any(RAT.match(t) for t in row_tokens(r, target))]
        n_all = len(pool)
        pool = [pool[i] for i in sorted(rng.permutation(len(pool))[: a.n])]
        print(f"{src}: {n_all} unseen tuplet lines, using {len(pool)}", flush=True)
        for li, r in enumerate(pool):
            np.random.seed(170 + li); torch.manual_seed(170 + li)
            x, di, y = batch([r], w2i, train=True, age=age, target=target)
            x, di, y = x.cuda(), di.cuda(), y.cuda()
            toks = row_tokens(r, target)
            j = next(i for i, t in enumerate(toks) if RAT.match(t))
            true_n = sum(bool(RAT.match(t)) for t in toks)
            with torch.no_grad(), amp():
                enc = model.forward_encoder(x)
                lp = torch.log_softmax(model.forward_decoder(enc, di).logits.float(), -1)[0]
            p_first = float(lp[j, y[0, j]].exp()); rank = int((lp[j] > lp[j, y[0, j]]).sum()) + 1
            p_any_ratio = float(sum(lp[j, i].exp() for t, i in w2i.items() if RAT.match(t)))
            p_all = [float(lp[i, y[0, i]].exp()) for i, t in enumerate(toks) if RAT.match(t)]
            row = {"set": src, "id": r["id"], "true_n": true_n, "first_pos": j, "n_tokens": len(toks), "p_first": p_first, "rank_first": rank,
                   "p_any_ratio_at_first": p_any_ratio, "p_tuplet_words_tf_median": float(np.median(p_all))}
            row["greedy_n"] = ntup(samples(x, 0, 1)[0][0])
            for t in temps:
                row[f"sample_n_T{t}"] = [ntup(s) for s, _ in samples(x, t, a.g)]
            prefix = torch.full((1, j + 2), -1, dtype=torch.long, device="cuda")
            prefix[0, 1: j + 2] = y[0, : j + 1]
            row["forced_greedy_n"] = ntup(samples(x, 0, 1, prefix)[0][0])
            row["forced_sample_n"] = [ntup(s) for s, _ in samples(x, 1.0, 8, prefix)]
            res["lines"].append(row)
            if li % 20 == 0:
                print(src, li, {k: v for k, v in row.items() if not isinstance(v, list)}, flush=True)
                a.out.write_text(json.dumps(res))
    if a.tuning:
        tman = [r for r in map(json.loads, open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
        for li, r in enumerate(tman):
            true_n = open(r["gt"], encoding="utf-8").read().count("<time-modification")
            if not true_n:
                continue
            im = load_image(r["image"])
            x = torch.from_numpy(im / 255.0).float()[None, None].cuda()
            row = {"set": "olimpic-scanned-tuning", "id": r["page_id"], "true_n": true_n, "greedy_n": ntup(samples(x, 0, 1)[0][0])}
            for t in temps:
                row[f"sample_n_T{t}"] = [ntup(s) for s, _ in samples(x, t, a.g)]
            res["lines"].append(row)
            if len(res["lines"]) % 20 == 0:
                print("tuning", li, {k: v for k, v in row.items() if not isinstance(v, list)}, flush=True)
                a.out.write_text(json.dumps(res))
    a.out.write_text(json.dumps(res))
    print("done", len(res["lines"]), flush=True)


if __name__ == "__main__":
    main()
