"""Decode loose line images with a trained SMT run (LMX target), no eval set and no scoring. Same model loading, picture preparation and greedy KV-cache decoder as
train/predict_smt.py decode; written for the hackathon demo on hand-cropped pool lines (D-2026-11-29-f). Never touches eval/harness.py.

usage: python ops/decode_images.py decode <run_dir> <images.jsonl> <out.jsonl> [--device cuda|cpu] [--batch N]
         images.jsonl: one row per image {"id": ..., "image": "<path>"}; out.jsonl rows {"id", "image", "lmx", "n_tokens", "hit_max_len"}
         prints the run's last.pt md5, the code commit and the decoder path first (the Linz host has no music21: the next step runs on artemis)
       python ops/decode_images.py musicxml <out.jsonl> <outdir>      (artemis only: LMX -> MusicXML with train/lmx_target, writes <id>.musicxml and conversion.jsonl)"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))   # train_smt imports its sibling modules as top-level names


def decode(run: Path, images: Path, out: Path, device: str, batch: int):
    import torch
    from train.fast_decode import greedy
    from train.height_guard import check_height
    from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
    check_height(run, HEIGHT)
    target = json.loads((run / "manifest.json").read_text()).get("target", "kern")
    assert target == "lmx", f"{run} has target {target}: this script writes LMX only"
    ck = torch.load(run / "last.pt", map_location=device, weights_only=False)
    print("last.pt md5", hashlib.md5((run / "last.pt").read_bytes()).hexdigest(), "height", HEIGHT, "decoder: greedy KV-cache (train/fast_decode.py), max tokens", MAX_LEN,
          "code", subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), flush=True)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i).to(device).eval()
    model.load_state_dict(ck["model"])
    rows = [json.loads(line) for line in open(images)]
    imgs = {r["id"]: load_image(r["image"]) for r in rows}
    out_rows = []
    with torch.no_grad():
        for b in range(0, len(rows), batch):
            chunk = rows[b:b + batch]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["id"]].shape[1] for r in chunk))
            for i, r in enumerate(chunk):
                im = torch.from_numpy(imgs[r["id"]] / 255.0).float()
                x[i, 0, :, : im.shape[1]] = im
            seq, finished = greedy(model, model.forward_encoder(x.to(device)), w2i, MAX_LEN)
            for r, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
                toks = [i2w[t] for t in s[1:]]
                toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                out_rows.append({"id": r["id"], "image": r["image"], "lmx": " ".join(t for t in toks if t != "<pad>"), "n_tokens": len(toks), "hit_max_len": not fin})
            print(f"{b + len(chunk)} / {len(rows)}", flush=True)
    tmp = out.with_name(out.name + ".part")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in out_rows))
    tmp.rename(out)
    if len(out_rows) != len(rows):
        sys.exit(f"SHORT OUTPUT: {len(out_rows)} of {len(rows)}")


def musicxml(out: Path, outdir: Path):
    from train.lmx_target import lmx_to_musicxml
    outdir.mkdir(parents=True, exist_ok=True)
    log = []
    for line in open(out):
        r = json.loads(line)
        log.append({"id": r["id"], "status": lmx_to_musicxml(r["lmx"], outdir / f"{r['id']}.musicxml")})
    (outdir / "conversion.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log))
    print(sum(x["status"] == "ok" for x in log), "of", len(log), "converted")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {k: a[a.index(k) + 1] for k in ("--device", "--batch") if k in a}
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if pos[0] == "decode":
        decode(Path(pos[1]), Path(pos[2]), Path(pos[3]), opt.get("--device", "cuda"), int(opt.get("--batch", 48)))
    else:
        musicxml(Path(pos[1]), Path(pos[2]))
