"""n-best beam decode of an SMT reader run, plus the text-only LM's log-probability of every hypothesis.
Imports code142 unchanged (cwd must be /data/nfs/hussam/textdec/code142, env OMR_SMT_HEIGHT=256).

beam mode:   decode_nbest.py beam <run_dir> <K> <shard> <nshards> <out.jsonl> [ids_every]
             Lines in predict_smt's width-sorted order, taken round-robin (shard i of n). Each line alone (no padding), fp32.
             Beam = train/beam_decode._beam_one with length_penalty 0 and no guard, but ALL K final hypotheses are kept.
greedy mode: decode_nbest.py greedy <run_dir> <out.jsonl> [ids_every]
             Exactly predict_smt.decode's greedy path (width-sorted, batches of 48, fp32), timed.
ids_every=m keeps only every m-th line of the sorted order (timing subsets).
Output rows: {"page_id", "sec", "hyps": [{"ids", "lmx", "logp", "lm_logp", "n_tok", "finished"}]} (beam), sorted by logp desc.
n_tok counts the tokens after <bos> up to and including <eos> (as beam_decode's length)."""
import json, os, sys, time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "train"))
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import _cross_kv, _step, greedy
from train.height_guard import check_height
import train.predict_smt as P

LM_PATH = "/data/nfs/hussam/textdec/weights/setA-lmxplus-small-s0-step180000.pt"


def load_reader(run):
    check_height(run, HEIGHT)
    ck = torch.load(run / "last.pt", map_location="cpu", weights_only=False)
    w2i = ck["w2i"]
    model = model_for(w2i, encoder=P.run_encoder(run), pretrained=False, **P.run_dims(run)).cuda().eval()
    model.load_state_dict(ck["model"])
    return model, w2i


def load_lm(w2i):
    from train_textdec import ZeroCross
    t = torch.load(LM_PATH, map_location="cpu", weights_only=False)
    assert t["w2i"] == w2i, "text LM vocabulary differs from the reader's"
    m = model_for(w2i, **(t["dims"] or {}))
    for layer in m.decoder.decoder.layers:
        layer.cross_attn = ZeroCross()
    missing, unexpected = m.load_state_dict(t["model"], strict=False)
    assert not unexpected, unexpected
    assert all(not k.startswith("decoder.") for k in missing), [k for k in missing if k.startswith("decoder.")][:5]
    return m.cuda().eval()


@torch.no_grad()
def lm_logp(lm, w2i, hyps_ids):
    """Sum of log p_LM(token) over tokens after <bos> up to and including <eos> (if the hypothesis finished)."""
    from train_textdec import text_forward
    bos, pad = w2i["<bos>"], w2i["<pad>"]
    seqs = [[bos] + ids for ids in hyps_ids]
    n = max(map(len, seqs))
    x = torch.full((len(seqs), n), pad, dtype=torch.long)
    for i, s in enumerate(seqs):
        x[i, :len(s)] = torch.tensor(s)
    x = x.cuda()
    lp = text_forward(lm, x[:, :-1]).float().log_softmax(-1)
    g = lp.gather(-1, x[:, 1:, None])[..., 0]
    return [float(g[i, :len(s) - 1].sum()) for i, s in enumerate(seqs)]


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
    length = torch.zeros(beam, device=device)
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
        length = length[src] + (~fin[src]).float()
        fin = fin[src] | (tok == eos)
        for k, vv in self_kv:
            k.copy_(k[src]); vv.copy_(vv[src])
        last = t + 1
        if fin.all():
            break
    return out[:, :last + 1].tolist(), fin.tolist(), scores.tolist(), length.tolist()


def strip(seq, w2i, i2w):
    """ids after <bos> up to and including <eos>; lmx text as predict_smt writes it."""
    eos, pad = w2i["<eos>"], w2i["<pad>"]
    s = seq[1:]
    ids = s[: s.index(eos) + 1] if eos in s else s
    toks = [i2w[t] for t in ids if t != eos]
    return ids, " ".join(t for t in toks if t != "<pad>")


def tuning_rows(every):
    man = ROOT / "data" / "eval" / "olimpic-scanned" / "manifest.jsonl"
    rows = [r for r in map(json.loads, man.read_text().splitlines()) if r["tier"] == "tuning"]
    assert len(rows) == 1396
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])
    return rows[::every], imgs


def main():
    mode = sys.argv[1]
    run = Path(sys.argv[2])
    model, w2i = load_reader(run)
    i2w = {i: t for t, i in w2i.items()}
    if mode == "greedy":
        out, every = sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1
        rows, imgs = tuning_rows(every)
        torch.cuda.synchronize(); t0 = time.time()
        res = []
        with torch.no_grad():
            for b in range(0, len(rows), P.BATCH):
                chunk = rows[b:b + P.BATCH]
                x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
                for i, r in enumerate(chunk):
                    im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()
                    x[i, 0, :, : im.shape[1]] = im
                enc = model.forward_encoder(x.cuda())
                seq, finished = greedy(model, enc, w2i, MAX_LEN)
                for r, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
                    ids, lmx = strip(s, w2i, i2w)
                    res.append({"page_id": r["page_id"], "lmx": lmx, "n_tok": len(ids), "finished": fin})
        torch.cuda.synchronize(); dt = time.time() - t0
        with open(out, "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        print(json.dumps({"mode": "greedy", "lines": len(rows), "sec": dt, "sec_per_line": dt / len(rows)}), flush=True)
        return
    K, shard, nsh, out = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    every = int(sys.argv[7]) if len(sys.argv) > 7 else 1
    lm = load_lm(w2i)
    rows, imgs = tuning_rows(every)
    mine = rows[shard::nsh]
    done = {json.loads(l)["page_id"] for l in open(out)} if os.path.exists(out) else set()
    tot = 0.0
    with open(out, "a") as f, torch.no_grad():
        for k, r in enumerate(mine):
            if r["page_id"] in done:
                continue
            torch.cuda.synchronize(); t0 = time.time()
            im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()[None, None]
            enc = model.forward_encoder(im.cuda())
            seqs, fins, scores, lens = beam_nbest(model, enc, w2i, MAX_LEN, K)
            torch.cuda.synchronize(); dt = time.time() - t0
            tot += dt
            hyps = []
            for s, fi, sc, ln in zip(seqs, fins, scores, lens):
                ids, lmx = strip(s, w2i, i2w)
                hyps.append({"ids": ids, "lmx": lmx, "logp": sc, "n_tok": len(ids), "finished": fi})
            for h, l in zip(hyps, lm_logp(lm, w2i, [h["ids"] for h in hyps])):
                h["lm_logp"] = l
            hyps.sort(key=lambda h: -h["logp"])
            f.write(json.dumps({"page_id": r["page_id"], "sec": dt, "hyps": hyps}) + "\n"); f.flush()
            if k % 20 == 0:
                print(k + 1, len(mine), round(tot, 1), flush=True)
    print(json.dumps({"mode": "beam", "K": K, "shard": shard, "lines": len(mine), "beam_sec": tot}), flush=True)


if __name__ == "__main__":
    main()
