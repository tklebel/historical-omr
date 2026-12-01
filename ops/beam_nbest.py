"""GPU step: decode every line of an eval set tier with beam search and keep ALL beam hypotheses (for reranking).
usage: python ops/beam_nbest.py <run_dir> <eval_set> <tier> [beam=8]   -> <run_dir>/pred/<eval_set>.<tier>.nbest<beam>.jsonl, rows {"page_id","hyps":[{"lmx","logp","fin"}]} best first.
Same model build, batching and max_len as train/predict_smt.decode; resumable; prints the decode wall time (model load excluded) to stderr."""
import json, os, sys, time
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(v, "8")   # the beam search runs on the card; keep the host at 8 threads
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "train"))
import torch
torch.set_num_threads(8)
from train.predict_smt import BATCH, run_dims, run_encoder, run_target, select_rows
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.height_guard import check_height
from train.beam_decode import beam_decode_nbest

run, eval_set, tier = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
beam = int(sys.argv[4]) if len(sys.argv) > 4 else 8
assert run_target(run) in ("lmx", "lmxplus"), "n-best reranking is written for LMX and LMX-plus targets"
check_height(run, HEIGHT)
ck = torch.load(run / "last.pt", map_location="cuda", weights_only=False)
w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).cuda().eval()
model.load_state_dict(ck["model"])
ids_file = os.environ.get("NBEST_IDS")   # timing subsets: those pages only, into a .subset file the scorer never reads
out = run / "pred" / f"{eval_set}.{tier}.nbest{beam}{'.greedy' if os.environ.get('NBEST_GREEDY') else ''}{'.subset' if ids_file else ''}.jsonl"
out.parent.mkdir(exist_ok=True)
done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
rows = select_rows((ROOT / "data" / "eval" / eval_set / "manifest.jsonl").read_text(), tier, done, ids_file)
imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])
t0 = time.time()
with open(out, "a") as f, torch.no_grad():
    for b in range(0, len(rows), BATCH):
        chunk = rows[b:b + BATCH]
        x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
        for i, r in enumerate(chunk):
            im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()
            x[i, 0, :, : im.shape[1]] = im
        enc = model.forward_encoder(x.cuda())
        if os.environ.get("NBEST_GREEDY"):   # timing reference only: the KV-cache greedy decoder of predict_smt, one hypothesis per line
            from train.fast_decode import greedy
            seq, fin = greedy(model, enc, w2i, MAX_LEN)
            all_hyps = [[(s_[1:], 0.0, bool(f_))] for s_, f_ in zip(seq.tolist(), fin.tolist())]
        else:
            all_hyps = beam_decode_nbest(model, enc, w2i, MAX_LEN, beam=beam)
        for r, hyps in zip(chunk, all_hyps):
            hs = []
            for ids, logp, fin in hyps:
                toks = [i2w[t] for t in ids]
                toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                hs.append({"lmx": " ".join(t for t in toks if t != "<pad>"), "logp": logp, "fin": fin})
            f.write(json.dumps({"page_id": r["page_id"], "hyps": hs}) + "\n")
        f.flush()
        print(f"{b + len(chunk)} / {len(rows)}", flush=True)
print(f"DECODE_SECONDS {time.time() - t0:.1f} lines {len(rows)} beam {beam} run {run.name} {eval_set}.{tier}", file=sys.stderr)
