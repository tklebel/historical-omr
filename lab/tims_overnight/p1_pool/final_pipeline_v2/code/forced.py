"""E3: teacher-force every candidate of a line through one model (same incremental decoder step as the beam search, fp32).
FROZEN copy of scripts/force_score.py; only change: the candidate file is an argument (rows {page_id, image, cands}).
Usage: forced.py <family: roundc|musvit> <ckpt: .pt file or dir> <cands.jsonl> <out.jsonl>
Output rows: {page_id, n_unk: [...], tok: base64 float16 per-token log-probs (tokens + <eos>), lens: [...]}  (resumes if out exists)"""
import json, os, sys, base64, time
from pathlib import Path
import numpy as np
fam, ckp, cands_file, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
CODE = Path({"roundc": "/data/nfs/tims/historical-omr-errors/ceil_beam/code",
             "musvit": "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/code"}[fam])
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(CODE / "train"))
import torch
DEV = os.environ.get("DEVICE", "cuda")
if DEV == "cpu": torch.set_num_threads(int(os.environ.get("TORCH_THREADS", 8)))
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import _cross_kv, _step

if fam == "roundc":
    ck = torch.load(ckp, map_location=DEV, weights_only=False)
    w2i = ck["w2i"]; model = model_for(w2i).to(DEV).eval()
else:
    man = json.loads((ckp / "manifest.json").read_text())
    assert man.get("encoder") == "musvit" and man["target"] == "lmx" and man.get("height", 256) == HEIGHT, man
    dims = {"d_model": man.get("d_model", 256), "dim_ff": man.get("dim_ff", 256)}
    ck = torch.load(ckp / "last.pt", map_location=DEV, weights_only=False)
    w2i = ck["w2i"]; model = model_for(w2i, encoder="musvit", pretrained=False, **dims).to(DEV).eval()
model.load_state_dict(ck["model"])
pad, eos, bos, unk = w2i["<pad>"], w2i["<eos>"], w2i["<bos>"], w2i["<unk>"]
UNK_LP = -20.0
PARALLEL = os.environ.get("PARALLEL", "1") == "1"
CH = int(os.environ.get("CHUNK", 40))
rows = [json.loads(l) for l in open(cands_file)]
done = {json.loads(l)["page_id"] for l in open(out)} if os.path.exists(out) else set()
t0 = time.time()


@torch.no_grad()
def score_line(img, cands):
    toks = [c.split() for c in cands]
    # a candidate at the length cap (unfinished beam row) is scored without <eos>, truncated to MAX_LEN - 1 tokens
    trunc = [len(tk) + 2 > MAX_LEN for tk in toks]
    ids = [[w2i.get(t, unk) for t in tk[:MAX_LEN - 1]] + ([] if tr else [eos]) for tk, tr in zip(toks, trunc)]
    isunk = [[t not in w2i for t in tk[:MAX_LEN - 1]] + ([] if tr else [False]) for tk, tr in zip(toks, trunc)]
    N = len(ids); L = max(len(x) for x in ids)
    assert L + 1 <= MAX_LEN, L
    seq = torch.full((N, L + 1), pad, dtype=torch.long, device=DEV); seq[:, 0] = bos
    for i, x in enumerate(ids):
        seq[i, 1:len(x) + 1] = torch.tensor(x, device=DEV)
    im = torch.from_numpy(img / 255.0).float()[None, None].to(DEV)
    enc = model.forward_encoder(im)
    if not PARALLEL:
        cross = [(k.repeat(N, 1, 1, 1), v.repeat(N, 1, 1, 1)) for k, v in _cross_kv(model, enc)]
        layers = model.decoder.decoder.layers
        nh, dh = layers[0].self_attn.num_heads, layers[0].self_attn.d_head
        dtype = cross[0][0].dtype
        self_kv = [(torch.empty(N, nh, L + 1, dh, device=DEV, dtype=dtype), torch.empty(N, nh, L + 1, dh, device=DEV, dtype=dtype)) for _ in layers]
    if PARALLEL:   # one teacher-forced pass (training path: causal mask), chunks of candidates
        lps = []
        for c0 in range(0, N, CH):
            sq = seq[c0:c0 + CH]
            logits = model.forward_decoder(enc.repeat(sq.shape[0], 1, 1, 1), sq[:, :L]).logits.float().log_softmax(-1)
            lps.append(logits.gather(2, sq[:, 1:L + 1, None])[:, :, 0])
        lp = torch.cat(lps).cpu().numpy()
    else:
        lp = torch.zeros(N, L, device=DEV)
        for t in range(L):
            logp = _step(model, seq[:, t], t, self_kv, cross).float().log_softmax(-1)
            lp[:, t] = logp.gather(1, seq[:, t + 1:t + 2])[:, 0]
        lp = lp.cpu().numpy()
    res_tok, lens, nunk = [], [], []
    for i, x in enumerate(ids):
        a = lp[i, :len(x)].copy()
        u = np.array(isunk[i]); a[u] = UNK_LP
        res_tok.append(a.astype(np.float32)); lens.append(len(x)); nunk.append(int(u.sum()))
    return res_tok, lens, nunk, trunc


with open(out, "a") as f:
    for k, r in enumerate(rows):
        if r["page_id"] in done:
            continue
        img = load_image(r["image"])
        tok, lens, nunk, trunc = score_line(img, r["cands"])
        blob = base64.b64encode(np.concatenate(tok).astype(np.float32).tobytes()).decode()
        f.write(json.dumps({"page_id": r["page_id"], "lens": lens, "n_unk": nunk, "trunc": trunc, "tok": blob}) + "\n"); f.flush()
        if k % 50 == 0:
            print(k, len(rows), f"{time.time() - t0:.0f}s", flush=True)
print("DONE", flush=True)
