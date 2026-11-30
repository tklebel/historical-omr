"""Decode a MuSViT SMT checkpoint (issue #53 arm 3) on OLiMPiC scanned tuning or SMB dev2.
mode greedy:  exactly predict_smt.decode at 9bd8369 (rows sorted by width, batches of 48 padded white on the right, fp32), all lines.
mode greedy1: the same greedy decoder, one line per batch (no padding): the matched reference for the per-line beam.
mode beam:    beam search of width K per line keeping all K final hypotheses (n-best) with summed log-probs; shard i of n
              (lines round-robin from the width-sorted order). Same algorithm as ceilings/beam/decode_nbest.py (train/beam_decode._beam_one,
              length penalty 0, no guard).
Usage: decode_musvit.py <ckpt_dir> <set: tuning|smb> greedy <out.jsonl>
       decode_musvit.py <ckpt_dir> <set> greedy1 <out.jsonl>
       decode_musvit.py <ckpt_dir> <set> beam <K> <shard> <nshards> <out.jsonl>
Code: ceil_h53_musvit/code = git archive of hack/integration 9bd8369 (LF), vendored SMT 20d8240, MuSViT config.json in data/external/musvit."""
import json, os, sys
from pathlib import Path

CODE = Path("/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/code")
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(CODE / "train"))
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import _cross_kv, _step, greedy

SETS = {"tuning": "/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl",
        "smb": "/data/nfs/datasets/historical-omr/eval/smb-dev2/manifest.jsonl"}
BATCH = 48


def rows_for(s):
    rows = [r for r in map(json.loads, open(SETS[s])) if r["tier"] == "tuning"]
    for r in rows:   # SMB manifest points at the owner's private checkout; the same files sit in the shared dataset folder
        r["image"] = r["image"].replace("/data/nfs/ruggsea/historical-omr/data/datasets/", "/data/nfs/datasets/historical-omr/datasets/")
    return rows


@torch.no_grad()
def beam_nbest(model, enc, w2i, max_len, beam):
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
    ckdir, s, mode = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    man = json.loads((ckdir / "manifest.json").read_text())
    assert man.get("encoder") == "musvit" and man["target"] == "lmx" and man.get("height", 256) == HEIGHT, man
    dims = {"d_model": man.get("d_model", 256), "dim_ff": man.get("dim_ff", 256)}
    ck = torch.load(ckdir / "last.pt", map_location="cuda", weights_only=False)
    w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i, encoder="musvit", pretrained=False, **dims).cuda().eval()
    model.load_state_dict(ck["model"])
    rows = rows_for(s)
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])
    if mode in ("greedy", "greedy1"):
        out = sys.argv[4]; bs = BATCH if mode == "greedy" else 1
        with open(out, "w") as f, torch.no_grad():
            for b in range(0, len(rows), bs):
                chunk = rows[b:b + bs]
                x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
                for i, r in enumerate(chunk):
                    im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()
                    x[i, 0, :, : im.shape[1]] = im
                enc = model.forward_encoder(x.cuda())
                seq, finished = greedy(model, enc, w2i, MAX_LEN)
                for r, sq, fin in zip(chunk, seq.tolist(), finished.tolist()):
                    lmx, n = to_lmx(sq, i2w)
                    f.write(json.dumps({"page_id": r["page_id"], "lmx": lmx, "n_tokens": n, "hit_max_len": not fin}) + "\n")
                f.flush()
                if b % (bs * 10) == 0:
                    print(b + len(chunk), flush=True)
        print("DONE", flush=True)
        return
    K, shard, nsh, out = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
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
            for sq, fi, sc in zip(seqs, fins, scores):
                lmx, n = to_lmx(sq, i2w)
                hyps.append({"lmx": lmx, "logp": sc, "finished": fi, "n_tokens": n})
            hyps.sort(key=lambda h: -h["logp"])
            f.write(json.dumps({"page_id": r["page_id"], "hyps": hyps}) + "\n"); f.flush()
            print(k + 1, len(mine), flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
