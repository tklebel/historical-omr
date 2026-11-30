"""CPU twin of `train/predict_smt.py decode`: same model, same greedy decoder (train/fast_decode.py), same output rows, device cpu.
For diagnostics when every card is taken (2026-11-30: the clean-drawn decode of the round C models). Score afterwards with
`python train/predict_smt.py score <run> <eval_set> <tier> <model_name> <seed>` as usual.

usage: CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python ops/decode_cpu.py <run_dir> <eval_set> <tier> [limit] [threads]
Writes <run>/pred/<eval_set>.<tier>.jsonl (resumable; with a limit: .subset.jsonl, which score() never reads)."""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "train"))
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.fast_decode import greedy
from train.height_guard import check_height
from train.predict_smt import run_target, run_encoder, run_dims, select_rows, BATCH

run, eval_set, tier = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 0
torch.set_num_threads(int(sys.argv[5]) if len(sys.argv) > 5 else 32)
check_height(run, HEIGHT)
assert run_target(run) in ("lmx", "lmxplus"), run_target(run)   # lmxplus: same "lmx" key in the decoded rows (train/predict_smt.py)

ck = torch.load(run / "last.pt", map_location="cpu", weights_only=False)
w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).eval(); model.load_state_dict(ck["model"])
out = run / "pred" / f"{eval_set}.{tier}{'.subset' if limit else ''}.jsonl"
out.parent.mkdir(exist_ok=True)
done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
rows = select_rows((ROOT / "data" / "eval" / eval_set / "manifest.jsonl").read_text(), tier, done, None)
if limit: rows = rows[:limit]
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
        enc = model.forward_encoder(x)
        seq, finished = greedy(model, enc, w2i, MAX_LEN)
        for r, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
            toks = [i2w[t] for t in s[1:]]
            toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
            f.write(json.dumps({"page_id": r["page_id"], "lmx": " ".join(t for t in toks if t != "<pad>"), "n_tokens": len(toks), "hit_max_len": not fin}) + "\n")
        f.flush()
        print(f"{b + len(chunk)} / {len(rows)}  {time.time() - t0:.0f}s", flush=True)
print("EXIT_CODE 0")
