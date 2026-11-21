"""Time and compare the old decode loop and train/fast_decode.greedy on one checkpoint (issue 39).
usage: CUDA_VISIBLE_DEVICES=3 .venv-gpu/bin/python ops/bench_decode.py RUN EVAL_SET TIER N  -> data/bench/decode_speed[_fp32].json (FP32=1 disables bf16)"""
import json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
import torch
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
from train.predict_smt import BATCH, decode_slow
from train.fast_decode import greedy

run, eval_set, tier, n = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
ck = torch.load(run / "last.pt", map_location="cuda", weights_only=False)
w2i = ck["w2i"]
model = model_for(w2i).cuda().eval(); model.load_state_dict(ck["model"])
rows = [r for r in map(json.loads, (ROOT / "data/eval" / eval_set / "manifest.jsonl").read_text().splitlines()) if r["tier"] == tier][:n]
imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])

def run_all(fn):
    out, t0 = {}, 0.0
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=not os.environ.get("FP32")):
        for b in range(0, len(rows), BATCH):
            chunk = rows[b:b + BATCH]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
            for i, r in enumerate(chunk):
                im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float(); x[i, 0, :, : im.shape[1]] = im
            torch.cuda.synchronize(); t = time.time()
            enc = model.forward_encoder(x.cuda())
            seq, fin = fn(model, enc, w2i, MAX_LEN)
            torch.cuda.synchronize(); t0 += time.time() - t
            for r, s in zip(chunk, seq.tolist()):
                out[r["page_id"]] = s
    return out, t0

new, tn = run_all(greedy)      # new first: warm-up cost is charged to the new path
old, to = run_all(decode_slow)
diff = sum(old[k] != new[k] for k in old)
res = {"lines": len(rows), "batch": BATCH, "old_s": round(to, 1), "new_s": round(tn, 1), "old_lines_per_gpu_h": round(len(rows) / to * 3600), "new_lines_per_gpu_h": round(len(rows) / tn * 3600),
       "speedup": round(to / tn, 2), "lines_with_different_tokens": diff, "gpu": torch.cuda.get_device_name(), "checkpoint": str(run)}
Path(ROOT / "data/bench").mkdir(exist_ok=True)
suf = "_fp32" if os.environ.get("FP32") else ""
(ROOT / "data/bench" / f"decode_tokens{suf}.json").write_text(json.dumps({"old": old, "new": new}))   # raw token lists, so the difference count can be recomputed
(ROOT / "data/bench" / ("decode_speed_fp32.json" if os.environ.get("FP32") else "decode_speed.json")).write_text(json.dumps(res, indent=1)); print(json.dumps(res))
