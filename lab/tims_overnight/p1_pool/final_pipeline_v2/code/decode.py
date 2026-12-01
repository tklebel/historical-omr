"""FROZEN beam-8 n-best decoding for the five beam systems (round C SMT, MuSViT 40k), for any manifest.
beam_nbest / to_lmx are verbatim from shared/scripts/decode_nbest.py (== ceil_h53_musvit/scripts/decode_musvit.py); model loading
as in those scripts. One line per beam (no padding), K hypotheses kept, sorted by summed log-prob. Shard i of n (round-robin over
the width-sorted order, as the originals). Resumes.
Usage: decode.py <roundc|musvit> <ckpt .pt or dir> <manifest.jsonl> <K> <shard> <nshards> <out.jsonl>"""
import json, os, sys
from pathlib import Path
fam = sys.argv[1]
CODE = Path({"roundc": "/data/nfs/tims/historical-omr-errors/ceil_beam/code",
             "musvit": "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/code",
             "p8": "/data/nfs/tims/omr-lab/projects/p8-glyph-data/run/code"}[fam])   # p8: P8's round C code tree (decode_p8.py used it)
DEV = os.environ.get("DEVICE", "cuda")
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(CODE / "train"))
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import _cross_kv, _step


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

def load_model(fam, ckp):
    ckp = Path(ckp)
    if fam in ("roundc", "p8"):
        ck = torch.load(ckp, map_location=DEV, weights_only=False)
        w2i = ck["w2i"]; model = model_for(w2i).to(DEV).eval()
    else:
        man = json.loads((ckp / "manifest.json").read_text())
        assert man.get("encoder") == "musvit" and man["target"] == "lmx" and man.get("height", 256) == HEIGHT, man
        dims = {"d_model": man.get("d_model", 256), "dim_ff": man.get("dim_ff", 256)}
        ck = torch.load(ckp / "last.pt", map_location=DEV, weights_only=False)
        w2i = ck["w2i"]; model = model_for(w2i, encoder="musvit", pretrained=False, **dims).to(DEV).eval()
    model.load_state_dict(ck["model"])
    return model, w2i


if __name__ == "__main__":
    ckp, man_path, K, shard, nsh, out = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
    model, w2i = load_model(fam, ckp); i2w = {i: t for t, i in w2i.items()}
    rows = [json.loads(l) for l in open(man_path)]
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])
    mine = rows[shard::nsh]
    done = {json.loads(l)["page_id"] for l in open(out)} if os.path.exists(out) else set()
    with open(out, "a") as f, torch.no_grad():
        for k, r in enumerate(mine):
            if r["page_id"] in done:
                continue
            im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()[None, None]
            enc = model.forward_encoder(im.to(DEV))
            seqs, fins, scores = beam_nbest(model, enc, w2i, MAX_LEN, K)
            hyps = []
            for s, fi, sc in zip(seqs, fins, scores):
                lmx, n = to_lmx(s, i2w)
                hyps.append({"lmx": lmx, "logp": sc, "finished": fi, "n_tokens": n})
            hyps.sort(key=lambda h: -h["logp"])
            f.write(json.dumps({"page_id": r["page_id"], "hyps": hyps}) + "\n"); f.flush()
    print("DONE", len(mine), flush=True)
