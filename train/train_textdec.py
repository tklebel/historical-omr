"""Stage A of issue #135: train the SMT decoder on LMX text alone (next-token prediction, no pictures).

The model is model_for() of train/train_smt.py, unchanged, so the saved tensors load by name into the reader (#136,
--init-decoder). With no picture, each layer's cross-attention is replaced by a block that returns zeros. The layer
then computes norm1(x + 0) where the reader computes norm1(x + cross_attn(x, picture)); every other operation is the
reader's own code path (Decoder.forward). Cross-attention weights stay at their initial values and are not saved.

Two subcommands:

  build  writes one data folder per arm: seqs.bin (uint8 token ids, back to back), index.npy (offset, length,
         held-out flag, source number), meta.json (counts, rules, input hashes).
           --arm all  every row of the LMX text corpus (/data/nfs/hussam/lmx-corpus/corpus, built for #135), cut
                      into runs of whole bars, plus every leak-passed line of the two image sets the recipe uses.
           --arm 16k  exactly the 16,000 lines of the round C recipe (olimpic-synthetic-lmx:1,rendered-128k-lmx:1),
                      chosen by train_smt.select(); the matched baseline of #135.
  train  trains one arm and saves best.pt and last.pt in the #136 contract: {"model": decoder tensors by their
         SMTModelForCausalLM names, cross-attention absent; "w2i": train/vocab_lmx.json; "manifest": {...}}.

Cutting a corpus part into lines: a line is a run of whole bars that starts at a barline. Its target length is drawn
from the token lengths of the image-set lines, and bars are added while the line stays within it (at least one bar).
Image-set lines repeat the key and the clefs after their first "measure" token; a cut line gets the key and clefs in
force at its first bar inserted the same way, unless that bar already states them. Lines with a token outside
vocab_lmx.json, or longer than MAX_LEN with <bos> and <eos>, are dropped and counted.

Held-out split: 2% of scores, by sha256 of a score key; PDMX scores are keyed by their IPFS hash in both the corpus
and rendered-128k-lmx, so one score never sits on both sides. Both arms are scored on the same held-out lines.

usage:
  python train/train_textdec.py build --arm all --out /data/nfs/hussam/textdec/data/all
  python train/train_textdec.py train --data /data/nfs/hussam/textdec/data/all --out <run dir> --seed 0
"""
import argparse
import gzip
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_smt as T  # noqa: E402  (the model, the vocabulary path, select() and excluded() come from here)

CORPUS = Path(os.environ.get("OMR_LMX_CORPUS", "/data/nfs/hussam/lmx-corpus/corpus"))
IMAGE_SETS = ["olimpic-synthetic-lmx", "rendered-128k-lmx"]
RECIPE_16K = "olimpic-synthetic-lmx:1,rendered-128k-lmx:1"
SET_A = ["rendered-plus-verovio-lmx", "rendered-plus-musescore-lmx"]   # issue #142 arm 1: set A, LMX-plus labels (field "lmxplus")
HELDOUT_PCT = 2
LEN_SEED = 20261130


_excluded = T.excluded


def excluded(src: str) -> set[str]:
    """train_smt.excluded() reads <src without -lmx>/leak_check.json. On the NFS layout read 2026-11-30, rendered-128k
    exists only as rendered-128k-lmx, so fall back to the -lmx folder. Same files, same rule."""
    base = src.removesuffix("-lmx")
    for name in (base, base + "-lmx"):
        if (T.DATASETS / name / "leak_check.json").exists():
            return _excluded(name)
    return _excluded(base)   # exits with upstream's message


T.excluded = excluded   # select() calls excluded() through the module, so it uses the fallback too


def score_key(source: str, ident: str) -> str:
    """One key per score across sources: PDMX ids end in the score's IPFS hash (Qm...)."""
    stem = ident.rstrip("/").split("/")[-1].split(".")[0]
    if stem.startswith("Qm") and len(stem) == 46:
        return "pdmx:" + stem
    return f"{source}:{ident}"


def heldout(key: str) -> bool:
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 100 < HELDOUT_PCT


def image_set_rows(src: str) -> list[dict]:
    skip = excluded(src)
    return [r for r in map(json.loads, open(T.DATASETS / src / "train.jsonl")) if r["id"] not in skip]


def update_state(toks: list[str], lo: int, hi: int, state: dict):
    """Key and clefs in force after reading toks[lo:hi]; state = {"key": token, "clefs": {staff: token}}."""
    for i in range(lo, hi):
        t = toks[i]
        if t.startswith("key:fifths:"):
            state["key"] = t
        elif t.startswith("clef:"):
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            state["clefs"][int(nxt.split(":")[1]) if nxt.startswith("staff:") and nxt[6:].isdigit() else 1] = t


def restate(line: list[str], state: dict, staves: int) -> list[str]:
    """Rewrite the head of a line that starts mid-score the way image lines write it: measure, key, the bar's own time
    signature if it has one, then one clef per staff in staff order. The bar's own key or clefs win over the state."""
    i, key, time_toks, clefs = 1, state["key"], [], dict(state["clefs"])
    while i < len(line):
        t = line[i]
        if t.startswith("key:"):
            key = t
        elif t == "time" or t.startswith("beats:") or t.startswith("beat-type:"):
            time_toks.append(t)
        elif t.startswith("clef:"):
            nxt = line[i + 1] if i + 1 < len(line) else ""
            if nxt.startswith("staff:") and nxt[6:].isdigit():
                clefs[int(nxt[6:])] = t
                i += 1
            else:
                clefs[1] = t
        else:
            break
        i += 1
    head = [line[0]] + ([key] if key else []) + time_toks
    for st in sorted(clefs):
        head += [clefs[st]] + ([f"staff:{st}"] if staves > 1 else [])
    return head + line[i:]


def cut_part(toks: list[str], bar_starts: list[int], staves: int, rng: random.Random, lengths: list[int]) -> list[list[str]]:
    out, b, read = [], 0, 0
    state = {"key": None, "clefs": {}}
    ends = bar_starts[1:] + [len(toks)]
    while b < len(bar_starts):
        target = rng.choice(lengths)
        e = b
        while e + 1 < len(bar_starts) and ends[e + 1] - bar_starts[b] <= target:
            e += 1
        line = toks[bar_starts[b]:ends[e]]
        update_state(toks, read, bar_starts[b], state)
        read = bar_starts[b]
        if b > 0:
            line = restate(line, state, staves)
        out.append(line)
        b = e + 1
    return out


def vocab_path(name: str) -> Path:
    return T.ROOT / "train" / f"vocab_{name}.json"


def build(a):
    vocab = vocab_path("lmxplus" if a.arm == "setA" else "lmx")
    w2i = json.loads(vocab.read_text())["w2i"]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seqs, index, sources, keys = bytearray(), [], [], []
    counts = {}
    leak = json.loads(Path(a.exclude).read_text()) if a.exclude else {"scores": [], "lines": []}
    drop_scores = set(leak["scores"])

    def add(source: str, key: str, toks: list[str]):
        c = counts.setdefault(source, {"lines": 0, "tokens": 0, "heldout_lines": 0, "dropped_oov": 0, "dropped_long": 0, "dropped_leak": 0})
        if key in drop_scores and not source.endswith("-lmx") and ":heldout-only" not in source:   # image-set lines passed upstream's own chain
            c["dropped_leak"] += 1
            return
        if len(toks) + 2 > T.MAX_LEN:
            c["dropped_long"] += 1
            return
        ids = [w2i.get(t) for t in toks]
        if None in ids:
            c["dropped_oov"] += 1
            return
        if source not in sources:
            sources.append(source)
        h = heldout(key)
        index.append((len(seqs), len(ids), int(h), sources.index(source)))
        keys.append(key)
        seqs.extend(bytes(ids))
        c["lines"] += 1
        c["tokens"] += len(ids)
        c["heldout_lines"] += h

    if a.arm == "setA":   # #142: every usable line of set A as text; held-out = 2% of its scores by hash (a score's two renders fall together)
        for src in SET_A:
            for r in image_set_rows(src):
                add(src, score_key(src, r["score"]), r["lmxplus"].split())
    elif a.arm == "16k":   # held-out lines of the 16k choice are added once, by the loop below
        for r in T.select(RECIPE_16K, 16000):
            k = score_key(r["source"], r["score"])
            if not heldout(k):
                add(r["source"], k, r["lmx"].split())
    else:
        for src in IMAGE_SETS:
            for r in image_set_rows(src):
                add(src, score_key(src, r["score"]), r["lmx"].split())
    # held-out lines of the image sets, so both arms are scored on the same lines (the 16k arm adds only its own above)
    if a.arm == "16k":
        for src in IMAGE_SETS:
            for r in image_set_rows(src):
                k = score_key(src, r["score"])
                if heldout(k):
                    add(src + ":heldout-only", k, r["lmx"].split())
    lengths = sorted(r["lmx_tokens"] for src in IMAGE_SETS for r in image_set_rows(src)) if a.arm != "setA" else [0]
    if a.arm == "all":
        rng = random.Random(LEN_SEED)
        files = sorted(CORPUS.glob("*.jsonl.gz"))
        for f in files:
            for line in gzip.open(f, "rt"):
                row = json.loads(line)
                key = score_key(row["source"], row["id"])
                for p in row["parts"]:
                    if "lmx" not in p:
                        continue
                    for toks in cut_part(p["lmx"].split(), p["bar_starts"], p["staves"], rng, lengths):
                        add("corpus:" + row["source"], key, toks)
    idx = np.array(index, dtype=np.int64)
    if a.arm == "16k":   # the 16k lines train; held-out lines of every source score
        train_src = {i for i, s in enumerate(sources) if not s.endswith(":heldout-only")}
        keep = np.array([(r[2] == 1) or (r[3] in train_src) for r in index])
        idx = idx[keep]
    if a.arm == "16k":
        keys = [k for k, m in zip(keys, keep) if m]
    (out / "keys.txt").write_text("\n".join(keys) + "\n")
    np.save(out / "index.npy", idx)
    (out / "seqs.bin").write_bytes(bytes(seqs))
    meta = {"arm": a.arm, "sources": sources, "counts": counts, "lines": int(len(idx)),
            "train_lines": int((idx[:, 2] == 0).sum()), "heldout_lines": int((idx[:, 2] == 1).sum()),
            "train_tokens": int(idx[idx[:, 2] == 0, 1].sum()), "heldout_pct": HELDOUT_PCT, "len_seed": LEN_SEED,
            "recipe_16k": RECIPE_16K if a.arm == "16k" else None, "set_a": SET_A if a.arm == "setA" else None, "vocab": str(vocab), "vocab_sha256": hashlib.sha256(vocab.read_bytes()).hexdigest(), "vocab_size": len(w2i),
            "corpus": str(CORPUS) if a.arm == "all" else None,
            "corpus_files": {f.name: f.stat().st_size for f in sorted(CORPUS.glob("*.jsonl.gz"))} if a.arm == "all" else None,
            "length_quantiles": {q: lengths[int(q * (len(lengths) - 1))] for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
            "exclude": {"file": a.exclude, "sha256": hashlib.sha256(Path(a.exclude).read_bytes()).hexdigest(), "scores": len(drop_scores),
                        "rule": leak.get("rule")} if a.exclude else None,
            "commit": git_commit()}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("arm", "lines", "train_lines", "heldout_lines", "train_tokens")}))


def git_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(T.ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown"
    except OSError:
        return "unknown"


class ZeroCross(torch.nn.Module):
    """Stands in for a layer's cross-attention while there is no picture: its output is zero."""
    def forward(self, query, key=None, value=None, key_padding_mask=None, return_weights=False, **kw):
        return torch.zeros_like(query), None


def text_forward(model, di: torch.Tensor) -> torch.Tensor:
    """Decoder.forward with an empty picture; same masks as SMTModelForCausalLM.forward_decoder."""
    b, n = di.shape
    dummy = torch.zeros(b, 1, model.decoder.embedding.embedding_dim, device=di.device)
    key_mask = model._generate_token_mask([n] * b, di.size(), device=di.device)
    causal = model._generate_causal_mask(n, di.device)
    _, logits, _ = model.decoder(decoder_input=di, encoder_output_2D=dummy, encoder_output_raw=dummy,
                                 tgt_mask=causal, tgt_key_padding_mask=key_mask, memory_key_padding_mask=None)
    return logits


def decoder_state(model) -> dict:
    return {k: v.detach().cpu() for k, v in model.state_dict().items()
            if k.startswith("decoder.") and ".cross_attn." not in k}


class Lines:
    def __init__(self, data: Path, w2i: dict):
        self.seqs = np.frombuffer((data / "seqs.bin").read_bytes(), dtype=np.uint8)
        self.idx = np.load(data / "index.npy")
        self.meta = json.loads((data / "meta.json").read_text())
        self.bos, self.eos, self.pad = w2i["<bos>"], w2i["<eos>"], w2i["<pad>"]
        self.train = np.flatnonzero(self.idx[:, 2] == 0)
        self.held = np.flatnonzero(self.idx[:, 2] == 1)

    def batch(self, rows):
        seqs = [[self.bos] + self.seqs[o:o + n].tolist() + [self.eos] for o, n, _, _ in self.idx[rows]]
        y = torch.full((len(seqs), max(map(len, seqs))), self.pad, dtype=torch.long)
        for i, s in enumerate(seqs):
            y[i, :len(s)] = torch.tensor(s)
        return y[:, :-1], y[:, 1:]


def heldout_sets(lines: Lines, n: int) -> dict:
    """"image": every held-out line of the two image sets, the same lines in both arms (the stopping rule reads it).
    "corpus": a fixed sample of n held-out corpus lines (arm all only)."""
    src = lines.meta["sources"]
    image = [int(r) for r in lines.held if not src[lines.idx[r, 3]].startswith("corpus:")]
    corpus = [int(r) for r in lines.held if src[lines.idx[r, 3]].startswith("corpus:")]
    out = {"image": image}
    if corpus:
        out["corpus"] = sorted(np.random.default_rng(0).choice(corpus, size=min(n, len(corpus)), replace=False).tolist())
    return out


@torch.no_grad()
def evaluate(model, lines: Lines, rows: list, bs: int = 32) -> float:
    model.eval()
    tot, ntok = 0.0, 0
    for i in range(0, len(rows), bs):
        di, y = (t.cuda() for t in lines.batch(rows[i:i + bs]))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = text_forward(model, di)
        loss = torch.nn.functional.cross_entropy(logits.float().permute(0, 2, 1), y, ignore_index=lines.pad, reduction="sum")
        tot += loss.item()
        ntok += int((y != lines.pad).sum())
    model.train()
    return tot / ntok


def train(a):
    meta = json.loads((Path(a.data) / "meta.json").read_text())
    w2i = json.loads(vocab_path("lmxplus" if meta["arm"] == "setA" else "lmx").read_text())["w2i"]
    lines = Lines(Path(a.data), w2i)
    if lines.meta["vocab_size"] != len(w2i):
        sys.exit("data folder was built with another vocabulary")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    dims = {k: v for k, v in (("d_model", a.d_model), ("num_dec_layers", a.layers), ("attn_heads", a.heads), ("dim_ff", a.ff)) if v}
    model = T.model_for(w2i, **dims).cuda()   # no dims: the reader's own sizes (256, 8 layers, 4 heads, 256)
    cross = [layer.cross_attn for layer in model.decoder.decoder.layers]
    for layer in model.decoder.decoder.layers:
        layer.cross_attn = ZeroCross()
    params = [p for n, p in model.named_parameters() if n.startswith("decoder.")]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / a.warmup) if a.warmup else 1.0)
    held = heldout_sets(lines, a.eval_lines)
    man = {"issue": 142 if lines.meta["arm"] == "setA" else 135, "arm": lines.meta["arm"], "data": str(a.data), "data_meta": lines.meta, "seed": a.seed,
           "batch": a.batch, "lr": a.lr, "warmup": a.warmup, "dims": dims or "model_for defaults", "max_steps": a.steps, "patience": a.patience, "stop_on": a.stop_on, "eval_every": a.eval_every,
           "eval_lines": {k: len(v) for k, v in held.items()}, "trained_params": sum(p.numel() for p in params),
           "commit": git_commit(), "host": os.uname().nodename, "job": os.environ.get("ERIS_JOB"), "step": 0,
           "tokens": 0, "gpu_hours": 0.0, "evals": [], "status": "running"}
    T.save(out / "manifest.json", man)
    log = open(out / "train.log", "a")
    step, best, since, t0 = 0, math.inf, 0, time.time()
    per_epoch = len(lines.train) // a.batch

    def checkpoint(name):
        # put the real cross-attention back so the file names match the reader; then drop it from the file
        for layer, c in zip(model.decoder.decoder.layers, cross):
            layer.cross_attn = c
        T.save(out / name, {"model": decoder_state(model), "w2i": w2i, "dims": dims, "manifest": man})
        for layer in model.decoder.decoder.layers:
            layer.cross_attn = ZeroCross()

    while step < a.steps:
        epoch, pos = divmod(step, per_epoch)
        if pos == 0 or step == 0:
            order = np.random.default_rng([a.seed, epoch]).permutation(lines.train)
        di, y = (t.cuda(non_blocking=True) for t in lines.batch(order[pos * a.batch:(pos + 1) * a.batch]))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = text_forward(model, di)
            loss = model.loss(logits.permute(0, 2, 1).contiguous(), y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        sched.step()
        step += 1
        man["step"], man["tokens"] = step, man["tokens"] + int((y != lines.pad).sum())
        if step % 100 == 0:
            log.write(json.dumps({"step": step, "loss": round(loss.item(), 5), "t": round(time.time(), 1)}) + "\n")
            log.flush()
        if step % a.eval_every == 0 or step == a.steps:
            ev = {"step": step, **{k: round(evaluate(model, lines, v), 5) for k, v in held.items()}}
            man["evals"].append(ev)
            man["gpu_hours"] += (time.time() - t0) / 3600
            t0 = time.time()
            score = ev.get(a.stop_on, ev.get("image", ev.get("corpus")))
            if score < best:
                best, since = score, 0
                man["best"] = ev
                checkpoint("best.pt")
            else:
                since += a.eval_every
            print(json.dumps(ev), flush=True)
            T.save(out / "manifest.json", man)
            if since >= a.patience:
                man["stopped"] = f"held-out {a.stop_on}-line loss did not fall for {since} steps"
                break
    man["status"] = "done"
    checkpoint("last.pt")
    T.save(out / "manifest.json", man)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--arm", choices=["all", "16k", "setA"], required=True, help="setA: issue #142 arm 1, the LMX-plus text of the rendered-plus sets")
    b.add_argument("--out", required=True)
    b.add_argument("--exclude", default=None, help="leak file from train/textdec_leak.py: {scores: [score keys], rule}; every corpus line of those scores is dropped")
    t = sub.add_parser("train")
    t.add_argument("--data", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--seed", type=int, default=0)
    t.add_argument("--steps", type=int, default=400_000)
    t.add_argument("--batch", type=int, default=16)
    t.add_argument("--lr", type=float, default=1e-4)
    t.add_argument("--eval-every", type=int, default=2_000)
    t.add_argument("--eval-lines", type=int, default=4_000)
    t.add_argument("--patience", type=int, default=10_000)
    t.add_argument("--d-model", type=int, default=0, help="decoder width; 0 = model_for default (256)")
    t.add_argument("--layers", type=int, default=0, help="decoder layers; 0 = default (8)")
    t.add_argument("--heads", type=int, default=0, help="attention heads; 0 = default (4)")
    t.add_argument("--ff", type=int, default=0, help="feed-forward width; 0 = default (256)")
    t.add_argument("--stop-on", choices=["image", "corpus"], default="image", help="held-out set the stop rule and best.pt read; corpus = text-only scores (bucket c in #135)")
    t.add_argument("--warmup", type=int, default=0, help="linear learning-rate warm-up steps; 0 = constant rate, as in the recipe")
    a = ap.parse_args()
    build(a) if a.cmd == "build" else train(a)


if __name__ == "__main__":
    main()
