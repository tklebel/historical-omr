"""CPU tests for train/train_vlm.py with a tiny random-init Qwen2.5-VL (same architecture class, real tokenizer/processor files
from the cached 7B snapshot; no weights downloaded). Run: CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python -m pytest tests/test_train_vlm.py -x -q"""
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "train"), str(ROOT)]
SNAP = glob.glob("/data/nfs/ruggsea/hf-cache/hub/models--Qwen--Qwen2.5-VL-7B-Instruct/snapshots/*")
pytestmark = pytest.mark.skipif(not SNAP, reason="Qwen2.5-VL tokenizer files not cached")
ENV = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "HF_HOME": "/data/nfs/ruggsea/hf-cache", "WANDB_MODE": "disabled"}


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    from transformers import AutoProcessor, Qwen2_5_VLConfig, Qwen2_5_VLForConditionalGeneration
    d = tmp_path_factory.mktemp("tiny")
    vision = dict(depth=2, hidden_size=32, intermediate_size=64, num_heads=2, out_hidden_size=32, fullatt_block_indexes=[1], window_size=112)
    cfg = Qwen2_5_VLConfig(vocab_size=151936, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2,
                           vision_config=vision, rope_scaling={"type": "mrope", "mrope_section": [1, 1, 2]}, image_token_id=151655, video_token_id=151656,
                           vision_start_token_id=151652, vision_end_token_id=151653, bos_token_id=151643, eos_token_id=151645, pad_token_id=151643)
    torch.manual_seed(0)
    Qwen2_5_VLForConditionalGeneration(cfg).to(torch.bfloat16).save_pretrained(d)
    AutoProcessor.from_pretrained(SNAP[0]).save_pretrained(d)
    return str(d)


def rows(target, n=3):
    from train_smt import select
    return select("olimpic-synthetic-lmx:1", n)


def check_label_mask(proc, enc, answers):
    """For each sequence the supervised tokens decode to exactly <answer><|im_end|>."""
    for ids, lab, ans in zip(enc["input_ids"], enc["labels"], answers):
        got = proc.tokenizer.decode(ids[lab != -100])
        assert got == ans + "<|im_end|>", (got[:80], ans[:80])


@pytest.mark.parametrize("target", ["kern", "lmx"])
def test_labels_cover_only_the_answer(tiny, target):
    from transformers import AutoProcessor
    import train_vlm as v
    proc = AutoProcessor.from_pretrained(tiny)
    rs = rows(target)
    answers = [v.answer_text(r, target) for r in rs]
    imgs = [v.pil_gray(v.load_image(r["image"])) for r in rs]
    enc = v.encode_train(proc, imgs, answers, target)
    check_label_mask(proc, enc, answers)
    broken = dict(enc, labels=enc["input_ids"].clone())   # the mask a bug would give: prompt and image tokens supervised too
    with pytest.raises(AssertionError):
        check_label_mask(proc, broken, answers)


def test_kern_text_roundtrips_to_the_smt_ekern(tiny):
    import train_vlm as v
    from train_smt import detokenize, tokens
    for r in rows("kern", 20):
        assert v.text_to_ekern(v.answer_text(r, "kern")) == detokenize(tokens(r["ekern"]))


def test_stochastic_rounding_moves_a_bf16_weight_that_plain_rounding_cannot():
    import train_vlm as v
    p = torch.nn.Parameter(torch.full((20000,), 1.0, dtype=torch.bfloat16))
    for sr in (False, True):
        q = torch.nn.Parameter(p.detach().clone())
        opt = v.AdamW([q], master=False)
        for _ in range(50):
            q.grad = torch.ones_like(q)
            opt.step(1e-4)   # one update is 1e-4, a bf16 step at 1.0 is 7.8e-3
        moved = (1.0 - q.float().mean()).item()
        if sr:
            assert abs(moved - 50 * 1e-4) < 2e-3
    plain = p.detach().clone().float() - 1e-4
    assert plain.to(torch.bfloat16).float().mean().item() == 1.0   # plain rounding loses the whole update


def run(*args):
    r = subprocess.run([sys.executable, str(ROOT / "train" / "train_vlm.py"), *args], capture_output=True, text=True, env=ENV, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
    return r


@pytest.mark.parametrize("mode,target,recipe,extra", [("lora", "kern", "olimpic-synthetic-norm:1", []), ("lora", "lmx", "olimpic-synthetic-lmx:1", []),
                                                      ("full", "kern", "olimpic-synthetic-norm:1", ["--master", "none"]), ("full", "lmx", "olimpic-synthetic-lmx:1", ["--master", "fp32"])])
def test_train_resume_decode(tiny, tmp_path, mode, target, recipe, extra):
    out = tmp_path / "run"
    common = ["--model", tiny, "--mode", mode, "--recipe", recipe, "--target", target, "--lines", "8", "--seed", "0", "--batch", "4", "--micro-batch", "2",
              "--out", str(out), "--device", "cpu", "--workers", "0", "--no-wandb", "--ckpt-every", "1", "--log-every", "1", *extra]
    run(*common, "--steps", "2")
    man = json.loads((out / "manifest.json").read_text())
    assert man["status"] == "done" and man["step"] == 2 and man["lines_used"] == 8
    for k in ("gpu_hours", "target_tokens", "train_tokens", "image_tokens", "flops", "flops_formula", "code_commit", "data_ids_sha", "params", "seed", "recipe", "target"):
        assert k in man and man[k] not in (None, ""), k
    for k in ("target_tokens", "train_tokens", "image_tokens", "flops", "flops_formula", "params"):
        assert man[k] > 0, k
    assert man["train_tokens"] > man["target_tokens"] > 0
    assert (out / "last.pt").exists() and (out / "opt.2.pt").exists() and not (out / "opt.1.pt").exists()
    first_loss = [json.loads(l)["loss"] for l in (out / "metrics.jsonl").read_text().splitlines()]
    run(*common, "--steps", "3")   # resumes at 2, trains step 3 only
    man = json.loads((out / "manifest.json").read_text())
    assert man["step"] == 3 and len((out / "metrics.jsonl").read_text().splitlines()) == len(first_loss) + 1
    run("decode", str(out), "olimpic-scanned", "tuning", "--limit", "3", "--max-new", "12", "--batch", "2", "--device", "cpu")
    preds = [json.loads(l) for l in (out / "pred" / "olimpic-scanned.tuning.jsonl").read_text().splitlines()]
    assert len(preds) == 3
    field = "ekern" if target == "kern" else "lmx"
    assert set(preds[0]) == {"page_id", field, "n_tokens", "hit_max_len"}   # the keys predict_smt.decode writes for this target
    run("decode", str(out), "olimpic-scanned", "tuning", "--limit", "3", "--max-new", "12", "--device", "cpu")   # resumable: nothing new
    assert len((out / "pred" / "olimpic-scanned.tuning.jsonl").read_text().splitlines()) == 3


def test_olmocr_nested_text_config_loads_on_pinned_transformers():
    """olmOCR-2-7B-1025 config has a nested text_config dict; transformers 4.49 crashed on it (GSC1 jobs 5761694/5, 2026-11-06)."""
    import inspect
    import train_vlm
    src = inspect.getsource(train_vlm.load_model)
    assert 'isinstance(getattr(config, "text_config", None), dict)' in src
