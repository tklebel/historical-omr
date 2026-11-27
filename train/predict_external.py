"""Decode an eval set tier with an external single-system model (Zeus or SMT fp-grandstaff) into the same prediction rows
train/predict_smt.py writes, so its `score` step (converters + frozen harness) is reused unchanged. Issue #55 (competitor bars on tuning-dev).

  zeus  (OLiMPiC authors, TensorFlow 2.12, LMX output; run with data/tools/zeus-venv/bin/python)
  smt   (PRAIG/smt-fp-grandstaff, torch, bekern output; run with .venv/bin/python)

Run dir <run>/ gets manifest.json {"target": "lmx"|"kern"}, pred/<eval_set>.<tier>.jsonl rows {"page_id", "lmx"|"ekern", "n_tokens",
"hit_max_len"} (resumable) and decode.log ending in EXIT_CODE 0, which is what predict_smt.check_decoded wants. --limit N decodes only the
first N manifest rows of the tier (dry run). The image width for smt is a flag because the model was trained on 2100x2970 pages.

usage: python train/predict_external.py decode zeus|smt <run_dir> <eval_set> <tier> [--limit N] [--batch B] [--width W]
then:  .venv/bin/python train/predict_smt.py score <run_dir> <eval_set> <tier> <model_name> 0     (OMR_DATA=<scratch> for a dry scoring)
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
ZEUS_MODEL = ROOT / "data/tools/zeus-olimpic-1.0/model/zeus-olimpic-1.0-2024-02-12.model"
SMT_SNAPSHOT = "PRAIG/smt-fp-grandstaff"   # revision pinned below; MIT
SMT_REVISION = "6f8d5c093d218a71117ef51492efc2952adcc217"


def pending(run: Path, eval_set: str, tier: str, limit: int | None):
    out = run / "pred" / f"{eval_set}.{tier}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    manifest = ROOT / "data" / "eval" / eval_set / "manifest.jsonl"
    rows = [r for r in map(json.loads, manifest.read_text().splitlines()) if r["tier"] == tier]
    rows = rows[:limit] if limit else rows
    return out, [r for r in rows if r["page_id"] not in done]


def decode_zeus(run: Path, eval_set: str, tier: str, limit, batch: int, width):
    from zeus import InferenceOptions, Zeus
    out, rows = pending(run, eval_set, tier, limit)
    model = Zeus.load(ZEUS_MODEL)
    t0 = time.time()
    opts = InferenceOptions(batch_size=batch)   # library defaults: max_prediction_length 700, max_image_width 1500
    with open(out, "a") as f:
        for b in range(0, len(rows), batch * 4):   # chunks keep the file growing so a stall is visible
            chunk = rows[b:b + batch * 4]
            for r, lmx in zip(chunk, model.predict([Path(r["image"]).read_bytes() for r in chunk], opts)):
                toks = lmx.split()
                f.write(json.dumps({"page_id": r["page_id"], "lmx": " ".join(toks), "n_tokens": len(toks),
                                    "hit_max_len": len(toks) >= opts.max_prediction_length}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(rows)}  {(time.time() - t0) / (b + len(chunk)):.2f} s/line incl. model load", flush=True)


def decode_smt(run: Path, eval_set: str, tier: str, limit, batch: int, width):
    import cv2
    import torch
    from huggingface_hub import snapshot_download
    from train.train_smt import SMTModelForCausalLM, detokenize   # train_smt puts the smt repo on sys.path
    out, rows = pending(run, eval_set, tier, limit)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = SMTModelForCausalLM.from_pretrained(snapshot_download(SMT_SNAPSHOT, revision=SMT_REVISION)).to(dev).eval()
    model.i2w = {int(k): v for k, v in model.i2w.items()}   # the hub config stores the keys as strings
    t0 = time.time()
    with open(out, "a") as f:   # one line at a time: no batch padding, so the output does not depend on its neighbours
        for n, r in enumerate(rows, 1):
            img = cv2.imread(r["image"], cv2.IMREAD_GRAYSCALE)
            h = round(img.shape[0] * width / img.shape[1])
            x = torch.from_numpy(cv2.resize(img, (width, h), interpolation=cv2.INTER_AREA) / 255.0).float()[None, None].to(dev)
            with torch.no_grad():
                toks, _ = model.predict(x)
            f.write(json.dumps({"page_id": r["page_id"], "ekern": detokenize(toks), "n_tokens": len(toks),
                                "hit_max_len": len(toks) >= model.maxlen - 1}) + "\n")
            f.flush()
            print(f"{n} / {len(rows)}  {(time.time() - t0) / n:.2f} s/line on {dev}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["decode"])
    ap.add_argument("model", choices=["zeus", "smt"])
    ap.add_argument("run", type=Path)
    ap.add_argument("eval_set")
    ap.add_argument("tier")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--width", type=int, default=1800)
    a = ap.parse_args()
    a.run.mkdir(parents=True, exist_ok=True)
    (a.run / "manifest.json").write_text(json.dumps({"target": "lmx" if a.model == "zeus" else "kern", "model": a.model}))
    code = 1
    try:
        (decode_zeus if a.model == "zeus" else decode_smt)(a.run, a.eval_set, a.tier, a.limit, a.batch, a.width)
        code = 0
    finally:
        with open(a.run / "decode.log", "a") as log:
            log.write(f"EXIT_CODE {code}\n")
