"""Step 1 of issue #165: text-LM log-probability of every candidate of a stored beam-8 n-best file (Hussam's set-A small scorer, unchanged).
Run with cwd /data/nfs/hussam/textdec/code142 (his train package), env OMR_SMT_HEIGHT=256, one free card:
  python <this file> <nbest.jsonl> <w2i source .pt (a pick checkpoint)> <out.jsonl>
Out row per line: {"page_id", "lm": [lm_logp per hypothesis in n-best order], "n_tok": [tokens incl. <eos> when finished]}. Resumable by page_id (append).
Same arithmetic as /data/nfs/hussam/textdec/rerank/decode_nbest.py lm_logp(); ids rebuilt from the lmx text (+ <eos> if the hypothesis finished)."""
import json, os, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), "train"))
import torch
from train.train_smt import model_for
from train_textdec import ZeroCross, text_forward

LM_PATH = "/data/nfs/hussam/textdec/weights/setA-lmxplus-small-s0-step180000.pt"
nbest, w2i_src, out = sys.argv[1:4]
w2i = torch.load(w2i_src, map_location="cpu", weights_only=False)["w2i"]
t = torch.load(LM_PATH, map_location="cpu", weights_only=False)
assert t["w2i"] == w2i, "text LM vocabulary differs from the reader's"
lm = model_for(w2i, **(t["dims"] or {}))
for layer in lm.decoder.decoder.layers:
    layer.cross_attn = ZeroCross()
missing, unexpected = lm.load_state_dict(t["model"], strict=False)
assert not unexpected and all(not k.startswith("decoder.") for k in missing)
lm = lm.cuda().eval()
bos, eos, pad = w2i["<bos>"], w2i["<eos>"], w2i["<pad>"]
done = {json.loads(l)["page_id"] for l in open(out)} if os.path.exists(out) else set()
k = 0
with open(out, "a") as f, torch.no_grad():
    for l in open(nbest):
        r = json.loads(l)
        if r["page_id"] in done: continue
        ids = [[w2i[x] for x in h["lmx"].split()] + ([eos] if h["fin"] else []) for h in r["hyps"]]
        seqs = [[bos] + s for s in ids]
        n = max(map(len, seqs))
        x = torch.full((len(seqs), n), pad, dtype=torch.long)
        for i, s in enumerate(seqs): x[i, :len(s)] = torch.tensor(s)
        x = x.cuda()
        lp = text_forward(lm, x[:, :-1]).float().log_softmax(-1)
        g = lp.gather(-1, x[:, 1:, None])[..., 0]
        lmv = [float(g[i, :len(s) - 1].sum()) for i, s in enumerate(seqs)]
        f.write(json.dumps({"page_id": r["page_id"], "lm": lmv, "n_tok": [len(s) for s in ids]}) + "\n"); f.flush()
        k += 1
        if k % 200 == 0: print(k, flush=True)
print("EXIT_CODE 0")
