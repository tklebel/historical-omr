"""T0: greedy-decode arms C, K1, K2 (images from ops/t0_cut.py) with the saved SMT LMX weights of data/models/teacher-lmx256k/matched.s<X>.
Same decoder, batch size and settings as train/predict_smt.decode (greedy KV-cache decoder, BATCH, MAX_LEN, DECODE_BF16 unset).
Rows {"page_id", "lmx", "n_tokens", "hit_max_len"} go to data/t0/pred/<arm>.s<X>.jsonl; resumable (finished page ids are skipped).
usage (GPU): CUDA_VISIBLE_DEVICES=0 .venv-gpu/bin/python ops/t0_decode.py            (all arms, all three starts)
             .venv-gpu/bin/python ops/t0_decode.py C,K1 0,2                         (chosen arms, starts)
CPU test:    T0_LIMIT=4 CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python ops/t0_decode.py C 0   (4 images; output goes to data/t0/pred_test/)"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
import torch  # noqa: E402
from train.fast_decode import greedy  # noqa: E402
from train.predict_smt import BATCH  # noqa: E402
from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for  # noqa: E402

T0 = ROOT / "data" / "t0"
MODELS = ROOT / "data" / "models" / "teacher-lmx256k"


def decode(arm: str, start: int, limit: int | None):
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = T0 / ("pred_test" if limit else "pred") / f"{arm}.s{start}.jsonl"
    out.parent.mkdir(exist_ok=True)
    ids = sorted(p.stem for p in (T0 / "images" / arm).glob("*.png"))[:limit]
    done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    ids = [i for i in ids if i not in done]
    if not ids:
        print(arm, start, "nothing to do")
        return
    ck = torch.load(MODELS / f"matched.s{start}" / "last.pt", map_location=dev, weights_only=False)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i).to(dev).eval()
    model.load_state_dict(ck["model"])
    imgs = {i: load_image(str(T0 / "images" / arm / f"{i}.png")) for i in ids}
    assert all(im.shape[0] == HEIGHT for im in imgs.values())
    ids.sort(key=lambda i: imgs[i].shape[1])   # similar widths together, as predict_smt.decode
    with open(out, "a") as f, torch.no_grad():
        for b in range(0, len(ids), BATCH):
            chunk = ids[b:b + BATCH]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[i].shape[1] for i in chunk))
            for k, i in enumerate(chunk):
                im = torch.from_numpy(imgs[i] / 255.0).float()
                x[k, 0, :, : im.shape[1]] = im
            seq, finished = greedy(model, model.forward_encoder(x.to(dev)), w2i, MAX_LEN)
            for i, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
                toks = [i2w[t] for t in s[1:]]
                toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                f.write(json.dumps({"page_id": i, "lmx": " ".join(t for t in toks if t != "<pad>"), "n_tokens": len(toks), "hit_max_len": not fin}) + "\n")
            f.flush()
            print(arm, start, f"{b + len(chunk)} / {len(ids)}", flush=True)


if __name__ == "__main__":
    arms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["C", "K1", "K2"]
    starts = [int(s) for s in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, 1, 2]
    limit = int(os.environ["T0_LIMIT"]) if os.environ.get("T0_LIMIT") else None
    for s in starts:
        for a in arms:
            decode(a, s, limit)
