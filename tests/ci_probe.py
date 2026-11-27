"""Called by tests/test_ci_pipeline.py in a fresh process (the image height is read from the environment when train_smt is imported).
usage: OMR_SMT_HEIGHT=64 python tests/ci_probe.py tokens|flags|overfit. Prints one JSON object. CPU only, no lab data: uses samples/olimpic_synthetic_8."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import train_smt as T  # noqa: E402

S = ROOT / "samples/olimpic_synthetic_8"
ROWS = [{**json.loads(l), "image": str(S / json.loads(l)["image"])} for l in open(S / "lines.jsonl")]


def vocab(target):
    toks = sorted({t for r in ROWS for t in T.row_tokens(r, target)} - set(T.SPECIAL))
    return {t: i for i, t in enumerate(T.SPECIAL + toks)}


def do_tokens():
    out = {}
    for target in ("kern", "lmx"):
        w2i = vocab(target)
        i2w = {i: t for t, i in w2i.items()}
        ok = 0
        for r in ROWS:
            toks = T.row_tokens(r, target)
            ids = [w2i[t] for t in toks]
            back = [i2w[i] for i in ids]
            assert back == toks, (target, r["id"])
            if target == "kern":
                assert T.tokens(T.detokenize(toks)) == toks, ("kern text round trip", r["id"])
                assert not any(("·" in t) or ("\t" in t) or (" " in t) for t in toks), ("a kern token still holds a separator", r["id"])
            else:
                assert " ".join(back) == " ".join(r["lmx"].split()), ("lmx text round trip", r["id"])
            ok += 1
        out[target] = ok
    out["first_line_tokens"] = [len(T.row_tokens(ROWS[0], "kern")), len(T.row_tokens(ROWS[0], "lmx"))]
    return out


def do_flags():
    w2i = vocab("lmx")
    out = {}
    with tempfile.TemporaryDirectory() as d:   # --lines N: select() takes N items from a dataset folder with a leak file
        (Path(d) / "tiny").mkdir()
        (Path(d) / "tiny/train.jsonl").write_text("\n".join(json.dumps(r) for r in ROWS) + "\n")
        (Path(d) / "tiny/leak_check.json").write_text(json.dumps({"excluded": []}))
        T.DATASETS = Path(d)
        out["lines"] = {n: len(T.select("tiny:1", n)) for n in (3, 5, 8)}
    sb = lambda seed, age: T.StepBatches(ROWS, w2i, seed, 4, age, "lmx")[0]
    x_off, x_on, x_off2 = sb(0, ("none", 0.0))[0], sb(0, ("page", 1.0))[0], sb(0, ("none", 0.0))[0]
    x_s1 = sb(1, ("none", 0.0))[0]
    out["height_in_tensor"] = [int(x_off.shape[2]), T.HEIGHT]
    out["same_seed_same_batch"] = bool(torch.equal(x_off, x_off2))
    out["damage_report"] = list(T.damage_report(ROWS, ("page", 1.0), 8))
    out["damage_changes_batch"] = bool(x_on.shape != x_off.shape or not torch.equal(x_on, x_off))
    out["other_seed_other_batch"] = bool(x_s1.shape != x_off.shape or not torch.equal(x_s1, x_off))
    return out


def do_overfit():
    w2i = vocab("lmx")
    torch.manual_seed(0)
    dims = dict(dim_ff=64, num_dec_layers=1, attn_heads=2, use_flash_attn=False)   # d_model stays 256: the encoder outputs 256 channels
    model = T.model_for(w2i, **dims)
    params = sum(p.numel() for p in model.parameters())
    x, di, y = T.batch(ROWS[:4], w2i, train=False, target="lmx")
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3)
    model.train()
    losses = []
    for _ in range(40):
        loss = model(encoder_input=x, decoder_input=di, labels=y).loss
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(loss.item())
    model.eval()
    with torch.no_grad():
        a = model(encoder_input=x, decoder_input=di).logits
    with tempfile.TemporaryDirectory() as d:
        T.save(Path(d) / "last.pt", {"model": model.state_dict(), "w2i": w2i})
        ck = torch.load(Path(d) / "last.pt", map_location="cpu", weights_only=False)
        m2 = T.model_for(w2i, **dims)
        m2.load_state_dict(ck["model"])
    m2.eval()
    with torch.no_grad():
        b = m2(encoder_input=x, decoder_input=di).logits
    return {"first_loss": losses[0], "last_loss": losses[-1], "params": params, "vocab": len(w2i),
            "reload_same_output": bool(torch.allclose(a, b, atol=1e-6))}


def do_batchhash():
    """The first 3 training batches of the sample (height 64, seed 0, no damage, LMX target). Tokens (decoder input, labels) are hashed exactly; the
    pictures only by shape and a coarse mean, because pixel values depend on the image library version (the runner differs from the lab)."""
    import hashlib
    w2i = vocab("lmx")
    ds = T.StepBatches(ROWS, w2i, 0, 4, ("none", 0.0), "lmx")
    h, means = hashlib.sha256(), []
    for step in range(3):
        x, *rest = ds[step]
        means.append([list(x.shape), round(float(x.float().mean()), 1)])
        for t in rest:
            h.update(t.numpy().tobytes())
    return {"token_sha256": h.hexdigest()[:16], "pictures": means}


def do_vlm():
    """The 7B path without the 7B: its prompt and its batch builder (labels only on the answer) with the real Qwen2.5-VL processor (a few MB from Hugging Face)."""
    import train_vlm as V
    from transformers import AutoProcessor
    proc = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-7B-Instruct")
    out = {}
    for target in ("kern", "lmx"):
        prompt = V.prompt_for(proc, target)
        assert V.PROMPTS[target] in prompt and prompt.rstrip().endswith("assistant"), prompt[-80:]
        imgs = [V.pil_gray(torch.from_numpy(T.load_image(r["image"]) / 255.0)[None].float()) for r in ROWS[:2]]
        answers = [V.answer_text(r, target) for r in ROWS[:2]]
        enc = V.encode_train(proc, imgs, answers, target)
        lab, ids = enc["labels"], enc["input_ids"]
        n_ans = [int((lab[i] != -100).sum()) for i in range(2)]
        text = [proc.tokenizer.decode(ids[i][lab[i] != -100]) for i in range(2)]
        assert all(answers[i].split()[0] in text[i] for i in range(2)), text
        assert all(n > 3 for n in n_ans)
        assert all("Transcribe" not in t and "<|im_end|>" in t for t in text), ("the labels cover the prompt", text)
        out[target] = {"answer_tokens": n_ans, "keys": sorted(enc)}
    return out


if __name__ == "__main__":
    print(json.dumps({"tokens": do_tokens, "flags": do_flags, "overfit": do_overfit, "vlm": do_vlm, "batchhash": do_batchhash}[sys.argv[1]]()))
