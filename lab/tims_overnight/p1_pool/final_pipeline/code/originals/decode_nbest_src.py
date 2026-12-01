"""Decode OLiMPiC scanned tuning lines with the SMT checkpoint of beat2.agerender.s0.
mode greedy: exactly predict_smt.decode (rows sorted by width, batches of 48, fp32), all lines, one process.
mode beam:   beam search of width K per line keeping ALL K final hypotheses (n-best) with their summed log-probs;
             shard i of n (lines taken round-robin from the width-sorted order).
Usage: decode_nbest.py greedy <out.jsonl>
       decode_nbest.py beam <K> <shard> <nshards> <out.jsonl>
Code: the repo copy in ceil_beam/code (vendored SMT at 20d8240 in data/raw/git/smt). Model and helpers unmodified."""
import json, os, sys
from pathlib import Path

CODE = Path("/data/nfs/tims/historical-omr-errors/ceil_beam/code")
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(CODE / "train"))
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import _cross_kv, _step, greedy

CKPT = "/data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/beat2.agerender.s0.last.pt"
MAN = "/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl"
BATCH = 48


@torch.no_grad()
def beam_nbest(model, enc, w2i, max_len, beam):
    """train/beam_decode._beam_one (length_penalty 0, no guard), returning every final hypothesis instead of the best one."""
    device = enc.device
    pad, eos, bos = w2i["<pad>"], w2i["<eos>"], w2i["<bos>"]
    layers = model.decoder.decoder.layers
    n_heads, d_head = layers[0].self_attn.num_heads, layers[0].self_attn.d_head
    cross = [(k.repeat(beam, 1, 1, 1), v.repeat(beam, 1, 1, 1)) for k, v in _cross_kv(model, enc)]
    dtype = cross[0][0].dtype
    self_kv = [(torch.empty(beam, n_heads, max_len, d_head, device=device, dtype=dtype),
                torch.empty(beam, n_heads, max_len, d_head, device=device, dtype=dtype)) for _ in layers]
    out = torch.full((beam, max_len), pad, dtype=torch.long, device=device)
    out[:, 0] = bos
    scores = torch.full((beam,), float("-inf"), device=device)
    scores[0] = 0.0
    fin = torch.zeros(beam, dtype=torch.bool, device=device)
    last = 0
    for t in range(max_len - 1):
        logp = _step(model, out[:, t], t, self_kv, cross).float().log_softmax(-1)
        v = logp.shape[-1]
        done_row = torch.full((v,), float("-inf"), device=device)
        done_row[pad] = 0.0
        logp = torch.where(fin[:, None], done_row, logp)
        top, idx = (scores[:, None] + logp).flatten().topk(beam)
        src, tok = idx // v, idx % v
        scores = top
        out = out[src]
        out[:, t + 1] = tok
        fin = fin[src] | (tok == eos)
        for k, vv in self_kv:
            k.copy_(k[src]); vv.copy_(vv[src])
        last = t + 1
        if fin.all():
            break
    return out[:, :last + 1].tolist(), fin.tolist(), scores.tolist()


def to_lmx(seq, i2w):
    toks = [i2w[t] for t in seq[1:]]
    toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
    return " ".join(t for t in toks if t != "<pad>"), len(toks)


def main():
    mode = sys.argv[1]
    ck = torch.load(CKPT, map_location="cuda", weights_only=False)
    w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i).cuda().eval()
    model.load_state_dict(ck["model"])
    rows = [r for r in map(json.loads, open(MAN)) if r["tier"] == "tuning"]
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])
    if mode == "greedy":
        out = sys.argv[2]
        with open(out, "w") as f, torch.no_grad():
            for b in range(0, len(rows), BATCH):
                chunk = rows[b:b + BATCH]
                x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
                for i, r in enumerate(chunk):
                    im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()
                    x[i, 0, :, : im.shape[1]] = im
                enc = model.forward_encoder(x.cuda())
                seq, finished = greedy(model, enc, w2i, MAX_LEN)
                for r, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
                    lmx, n = to_lmx(s, i2w)
                    f.write(json.dumps({"page_id": r["page_id"], "lmx": lmx, "n_tokens": n, "hit_max_len": not fin}) + "\n")
                f.flush(); print(b + len(chunk), flush=True)
        return
    K, shard, nsh, out = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    mine = rows[shard::nsh]
    done = {json.loads(l)["page_id"] for l in open(out)} if os.path.exists(out) else set()
    with open(out, "a") as f, torch.no_grad():
        for k, r in enumerate(mine):
            if r["page_id"] in done:
                continue
            im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()[None, None]
            enc = model.forward_encoder(im.cuda())
            seqs, fins, scores = beam_nbest(model, enc, w2i, MAX_LEN, K)
            hyps = []
            for s, fi, sc in zip(seqs, fins, scores):
                lmx, n = to_lmx(s, i2w)
                hyps.append({"lmx": lmx, "logp": sc, "finished": fi, "n_tokens": n})
            hyps.sort(key=lambda h: -h["logp"])
            f.write(json.dumps({"page_id": r["page_id"], "hyps": hyps}) + "\n"); f.flush()
            print(k + 1, len(mine), flush=True)


if __name__ == "__main__":
    main()
