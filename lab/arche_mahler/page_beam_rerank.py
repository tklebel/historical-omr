"""Page reader decode step with beam search + bar-sum rerank (stand-in for the unpushed ops/page_reader_beam.py).
Built only from pushed parts: crops of ops/page_reader.py, train/beam_decode.beam_decode_nbest (as ops/beam_nbest.py calls it), pick() of ops/beam_rerank.py.
usage: python page_beam_rerank.py <repo> <run_dir> <manifest.jsonl> <systems.json> <crop_dir> <out_prefix> [beam=8]
writes <out_prefix>.nbest.jsonl (all hypotheses per system) and <out_prefix>.jsonl (the picked reading, the format page_reader.py join reads)."""
import json, os, sys
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve()
for p in (ROOT, ROOT / "train", ROOT / "ops"):
    sys.path.insert(0, str(p))
import torch
from train.predict_smt import BATCH, run_dims, run_encoder, run_target
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.height_guard import check_height
from train.beam_decode import beam_decode_nbest
import page_reader as PR
from beam_rerank import pick

run, manifest, systems, crops, prefix = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]), sys.argv[6]
beam = int(sys.argv[7]) if len(sys.argv) > 7 else 8
check_height(run, HEIGHT)
assert run_target(run) in ("lmx", "lmxplus")
nbest = Path(prefix + ".nbest.jsonl"); out = Path(prefix + ".jsonl")
done = {json.loads(l)["key"] for l in nbest.read_text().splitlines()} if nbest.exists() else set()
jobs = [(k, p) for k, p in PR.crops_of(PR.read_jsonl(manifest), json.loads(systems.read_text()), crops) if k not in done]
print(f"{len(jobs)} systems to read, {len(done)} done, beam {beam}, run {run.name}", flush=True)
if jobs:
    ck = torch.load(run / "last.pt", map_location="cuda", weights_only=False)
    w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).cuda().eval()
    model.load_state_dict(ck["model"])
    imgs = {k: load_image(p) for k, p in jobs}
    jobs.sort(key=lambda j: imgs[j[0]].shape[1])
    with open(nbest, "a") as f, torch.no_grad():
        for b in range(0, len(jobs), BATCH):
            chunk = jobs[b:b + BATCH]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[k].shape[1] for k, _ in chunk))
            for i, (k, _) in enumerate(chunk):
                im = torch.from_numpy(imgs[k] / 255.0).float()
                x[i, 0, :, : im.shape[1]] = im
            for (k, _), hyps in zip(chunk, beam_decode_nbest(model, model.forward_encoder(x.cuda()), w2i, MAX_LEN, beam=beam)):
                hs = []
                for ids, logp, fin in hyps:
                    toks = [i2w[t] for t in ids]
                    toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                    hs.append({"lmx": " ".join(t for t in toks if t != "<pad>"), "logp": logp, "fin": fin})
                f.write(json.dumps({"key": k, "hyps": hs}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(jobs)}", flush=True)
rows = [json.loads(l) for l in nbest.read_text().splitlines()]
changed = 0
with open(out, "w") as f:
    for r in rows:
        i = pick(r["hyps"], "barsum"); changed += i != 0
        h = r["hyps"][i]
        f.write(json.dumps({"key": r["key"], "lmx": h["lmx"], "n_tokens": len(h["lmx"].split()), "hit_max_len": not h["fin"], "pick": i}) + "\n")
print(f"RERANK {len(rows)} systems, {changed} changed from top-1, {sum(not r['hyps'][0]['fin'] for r in rows)} top-1 without <eos>")
