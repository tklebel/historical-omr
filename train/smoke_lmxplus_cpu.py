"""CPU smoke training of the real SMT (train_smt.model_for, full size) on LMX-plus targets: a plumbing proof, not a result.

Phase 1: --lines lines of data/datasets/olimpic-synthetic-lmxplus/train.jsonl that contain at least one direction token (first --lines in id order),
         --steps steps of batch --batch through train_smt.StepBatches (the real batch builder, augmentation on), AdamW --lr.
Phase 2 (--overfit-steps K, optional): K more steps on the --decode lines only, so the greedy decode can show the new tokens in place
         even when phase 1 is far too short to learn 400 lines.
After each phase: greedy decode (train/predict_smt.decode_slow) of the first --decode training lines, truth vs prediction, and how many
direction tokens of the truth sit inside a matching block of the token alignment (difflib) with the prediction ("in place").

usage: CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python train/smoke_lmxplus_cpu.py --lines 400 --steps 200 --batch 4 --out data/reports/lmxplus_smoke
Writes <out>/losses.jsonl, <out>/decode_phase{1,2}.txt, <out>/summary.json.
"""
import argparse
import difflib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import torch  # noqa: E402
import train_smt as T  # noqa: E402
from predict_smt import decode_slow  # noqa: E402
from lmxplus_target import DIRECTION_SET, OUT_DIR, VOCAB  # noqa: E402


def decode(model, rows, w2i, max_len):
    i2w = {i: t for t, i in w2i.items()}
    model.eval()
    with torch.no_grad():
        x, _, _ = T.batch(rows, w2i, train=False, target="lmxplus")
        seq, fin = decode_slow(model, model.forward_encoder(x), w2i, max_len)
    out = []
    for r, s, f in zip(rows, seq.tolist(), fin.tolist()):
        toks = [i2w[t] for t in s[1:]]
        toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
        out.append((r, [t for t in toks if t != "<pad>"], f))
    model.train()
    return out


def in_place(truth, pred):
    """Direction tokens of the truth that lie inside a matching block of the token alignment truth vs pred."""
    matched = set()
    for a, b, n in difflib.SequenceMatcher(a=truth, b=pred, autojunk=False).get_matching_blocks():
        matched.update(range(a, a + n))
    total = [i for i, t in enumerate(truth) if t in DIRECTION_SET]
    return sum(i in matched for i in total), len(total)


def report(decoded, path):
    lines, summary = [], []
    for r, pred, finished in decoded:
        truth = r["lmxplus"].split()
        ok, n = in_place(truth, pred)
        n_pred = sum(t in DIRECTION_SET for t in pred)
        summary.append({"id": r["id"], "truth_tokens": len(truth), "pred_tokens": len(pred), "hit_max_len": not finished,
                        "direction_tokens_truth": n, "direction_tokens_pred": n_pred, "direction_tokens_in_place": ok,
                        "token_match_ratio": round(difflib.SequenceMatcher(a=truth, b=pred, autojunk=False).ratio(), 4)})
        lines += [f"## {r['id']}  truth {len(truth)} tokens, prediction {len(pred)} tokens, direction tokens truth {n} / predicted {n_pred} / in place {ok}",
                  "TRUTH: " + " ".join(truth), "PRED:  " + " ".join(pred), ""]
    Path(path).write_text("\n".join(lines))
    return summary


def train(model, opt, loader, w2i, log, phase, steps):
    losses = []
    t0 = time.time()
    for x, di, y in loader:
        loss = model(encoder_input=x, decoder_input=di, labels=y).loss
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        losses.append(loss.item())
        log.write(json.dumps({"phase": phase, "step": len(losses), "loss": loss.item(), "t": round(time.time() - t0, 1)}) + "\n")
        log.flush()
        if len(losses) % 10 == 0 or len(losses) == steps:
            print(f"phase {phase} step {len(losses)}/{steps} loss {loss.item():.4f} {time.time() - t0:.0f}s", flush=True)
    return losses


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", type=int, default=400)
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--decode", type=int, default=5)
    ap.add_argument("--decode-max", type=int, default=500)
    ap.add_argument("--overfit-steps", type=int, default=0)
    ap.add_argument("--threads", type=int, default=32)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in map(json.loads, open(OUT_DIR / "train.jsonl")) if r["n_direction_tokens"] > 0 and r["lmxplus_tokens"] + 2 <= T.MAX_LEN]
    rows = sorted(rows, key=lambda r: r["id"])[: a.lines]
    w2i = json.loads(VOCAB.read_text())["w2i"]
    torch.manual_seed(a.seed)
    model = T.model_for(w2i)
    params = sum(p.numel() for p in model.parameters())
    print(f"{len(rows)} lines, vocab {len(w2i)}, params {params}, height {T.HEIGHT}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    log = open(out / "losses.jsonl", "w")
    model.train()
    loader = torch.utils.data.DataLoader(T.StepBatches(rows, w2i, a.seed, a.batch, target="lmxplus"), batch_size=None, sampler=range(a.steps), num_workers=8)
    losses1 = train(model, opt, loader, w2i, log, 1, a.steps)
    dec_rows = rows[: a.decode]
    s1 = report(decode(model, dec_rows, w2i, a.decode_max), out / "decode_phase1.txt")
    summary = {"lines": len(rows), "steps": a.steps, "batch": a.batch, "lr": a.lr, "seed": a.seed, "params": params, "vocab": len(w2i), "height": T.HEIGHT,
               "phase1_loss_first_mid_last": [losses1[0], losses1[len(losses1) // 2], losses1[-1]], "phase1_decode": s1}
    print(json.dumps(summary, indent=1), flush=True)
    if a.overfit_steps:
        loader2 = torch.utils.data.DataLoader(T.StepBatches(dec_rows, w2i, a.seed, len(dec_rows), target="lmxplus"), batch_size=None,
                                              sampler=range(a.overfit_steps), num_workers=4)
        losses2 = train(model, opt, loader2, w2i, log, 2, a.overfit_steps)
        s2 = report(decode(model, dec_rows, w2i, a.decode_max), out / "decode_phase2.txt")
        summary.update(overfit_steps=a.overfit_steps, phase2_loss_first_mid_last=[losses2[0], losses2[len(losses2) // 2], losses2[-1]], phase2_decode=s2)
        print(json.dumps({k: summary[k] for k in ("phase2_loss_first_mid_last", "phase2_decode")}, indent=1), flush=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
