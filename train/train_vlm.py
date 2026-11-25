"""Fine-tune a vision-language model (Qwen2.5-VL-7B-Instruct = row A3, olmOCR-2-7B-1025 = row A3b of train/prereg/stage2_table.md)
on one line-image -> text recipe. Image in, text out: the answer is the bekern text of the line (--target kern) or its LMX
tokens (--target lmx), after a fixed short prompt. Issue #34.

Same line selection, order and augmentation as train/train_smt.py (its select(), excluded(), load_image(), augment, degrade
are imported, not copied): for one (recipe, lines, seed, batch) step k trains on exactly the lines the SMT run sees at step k.
--batch is the number of lines per optimizer step (default 16, as SMT); --micro-batch is how many of them go through the
model at once (memory knob; the loss is weighted by answer tokens so it does not change the result).

--mode full : every weight trained, bf16 weights + fp32 master copy in the optimizer (--master fp32), or bf16 weights updated
              with stochastic rounding and no master copy (--master none, for 96 GB cards). No quantized optimizer.
--mode lora : LoRA (fp32 adapters, rank --lora-r) on the language-model linears and, with --lora-vit 1, the vision blocks.
Gradient checkpointing is on (--no-grad-ckpt turns it off). bf16 everywhere, no quantization.

Files in --out: manifest.json (compute: train tokens, answer tokens, image tokens, GPU-hours, FLOPs measured with
FlopCounterMode on the first FLOP_SAMPLE steps plus the 6*N*tokens formula, peak GPU memory, code commit, data hash),
metrics.jsonl, last.pt (model weights only: all of them in full mode, the adapters in lora mode; the file the harness hashes),
opt.<step>.pt (optimizer). The caller appends "EXIT_CODE n" to train.log. A SIGTERM saves a checkpoint and exits 143.

usage: python train/train_vlm.py --model Qwen/Qwen2.5-VL-7B-Instruct --recipe olimpic-synthetic-norm:1 --lines 8000 --seed 0 --steps S --out train/runs/<name>
       python train/train_vlm.py decode <run> <eval_set> <tier>      (writes <run>/pred/<eval_set>.<tier>.jsonl as predict_smt.py does)
       python train/predict_smt.py score <run> <eval_set> <tier> <model_name> <seed>    (unchanged; reads manifest "target" and the pred file)
"""
import argparse
import hashlib
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch
from PIL import Image
from torch.utils.flop_counter import FlopCounterMode

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import tracking  # noqa: E402
from train_smt import HEIGHT, MAX_LEN, STAFF_PAD, augment, detokenize, load_image, row_tokens, select, tokens  # noqa: E402

FLOP_SAMPLE = 5
PROMPTS = {"kern": "Transcribe the music in this image to Humdrum kern.",
           "lmx": "Transcribe the music in this image to linearised MusicXML."}
HEADER = "**ekern_1.0\t**ekern_1.0\n"
IM_START, IM_END = "<|im_start|>", "<|im_end|>"
EOS_TEXT = (IM_END, "<|endoftext|>")
LORA_REGEX = r".*(layers\.\d+\.(self_attn\.(q|k|v|o)_proj|mlp\.(gate|up|down)_proj)|visual\.blocks\.\d+\.(attn\.(qkv|proj)|mlp\.(gate|up|down)_proj))"
LORA_REGEX_LLM = r".*layers\.\d+\.(self_attn\.(q|k|v|o)_proj|mlp\.(gate|up|down)_proj)"


# ---- text <-> line -------------------------------------------------------------------------------------------------
def answer_text(row: dict, target: str) -> str:
    """The text the model must write: bekern body (no header line, bar numbers dropped, as in train_smt.tokens) or LMX tokens."""
    if target == "lmx":
        return " ".join(row["lmx"].split())
    return detokenize(tokens(row["ekern"])).split("\n", 1)[1].rstrip("\n")


def text_to_ekern(text: str) -> str:
    """Inverse of answer_text for kern: the text the model wrote -> the ekern train/kern_target.py reads (same canonical form as SMT)."""
    return detokenize(tokens(HEADER + text.strip("\n")))


def pil_gray(arr) -> Image.Image:
    a = arr.numpy()[0] * 255 if torch.is_tensor(arr) else arr
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGB")


# ---- batches -------------------------------------------------------------------------------------------------------
def prompt_for(processor, target: str) -> str:
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPTS[target]}]}]
    return processor.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)


def encode_train(processor, images, answers, target):
    """Right-padded batch; labels = the answer tokens and <|im_end|> only (everything up to '<|im_start|>assistant\\n' is -100)."""
    prompt = prompt_for(processor, target)
    processor.tokenizer.padding_side = "right"
    enc = processor(text=[prompt + a + IM_END for a in answers], images=images, padding=True, return_tensors="pt")
    start_id, ids = processor.tokenizer.convert_tokens_to_ids(IM_START), enc["input_ids"]
    labels = ids.clone()
    for i in range(len(ids)):
        last = (ids[i] == start_id).nonzero().max().item()   # the assistant turn; the answer cannot contain <|im_start|>
        labels[i, : last + 3] = -100                          # <|im_start|> assistant \n
    labels[enc["attention_mask"] == 0] = -100
    enc["labels"] = labels
    return dict(enc)


class StepBatches(torch.utils.data.Dataset):
    """Item k = the micro-batches of global step k: the same lines and augmentation draws as train_smt.StepBatches for the same seed/batch."""
    def __init__(self, rows, processor, seed, bs, micro, target, age=("none", 0.0)):
        self.rows, self.processor, self.seed, self.bs, self.micro, self.target, self.age = rows, processor, seed, bs, micro, target, age
        self.per_epoch = len(rows) // bs

    def __getitem__(self, step):
        epoch, pos = divmod(step, self.per_epoch)
        order = np.random.default_rng([self.seed, epoch]).permutation(len(self.rows))
        np.random.seed((self.seed * 1_000_003 + step) % 2**32)
        torch.manual_seed(self.seed * 1_000_003 + step)
        rows = [self.rows[i] for i in order[pos * self.bs:(pos + 1) * self.bs]]
        imgs = [pil_gray(augment(load_image(r["image"], STAFF_PAD.get(r.get("source"), 1.0), self.age))) for r in rows]
        return [encode_train(self.processor, imgs[j:j + self.micro], [answer_text(r, self.target) for r in rows[j:j + self.micro]], self.target)
                for j in range(0, len(rows), self.micro)]


# ---- optimizer -----------------------------------------------------------------------------------------------------
def round_stochastic(x: torch.Tensor) -> torch.Tensor:
    """fp32 -> bf16 with random rounding, so updates below one bf16 step still move the weight on average."""
    i = x.contiguous().view(torch.int32)
    i = (i + torch.randint(0, 1 << 16, i.shape, dtype=torch.int32, device=i.device)) & -65536
    return i.view(torch.float32).to(torch.bfloat16)


class AdamW:
    """AdamW whose parameters may be bf16. master=True: fp32 master copy and fp32 moments (the usual mixed precision).
    master=False: bf16 weights get stochastic rounding and bf16 moments (about 4 bytes/param instead of 12). fp32 parameters
    (LoRA adapters) are updated in place with fp32 moments either way."""
    def __init__(self, params, wd=0.0, master=True, betas=(0.9, 0.999), eps=1e-8):
        self.params, self.wd, self.master, self.betas, self.eps, self.t, self.state = list(params), wd, master, betas, eps, 0, {}

    def step(self, lr):
        self.t += 1
        b1, b2 = self.betas
        for i, p in enumerate(self.params):
            if p.grad is None:
                continue
            low = p.dtype != torch.float32
            s = self.state.get(i)
            if s is None:
                mdt = torch.float32 if (self.master or not low) else p.dtype
                s = self.state[i] = {"m": torch.zeros_like(p, dtype=mdt), "v": torch.zeros_like(p, dtype=mdt)}
                if low and self.master:
                    s["w"] = p.detach().float().clone()
            w = s["w"] if "w" in s else p.detach().float()
            g = p.grad.float()
            m, v = s["m"].float().mul_(b1).add_(g, alpha=1 - b1), s["v"].float().mul_(b2).addcmul_(g, g, value=1 - b2)
            s["m"].copy_(m), s["v"].copy_(v)
            if self.wd:
                w.mul_(1 - lr * self.wd)
            w.addcdiv_(m / (1 - b1 ** self.t), (v / (1 - b2 ** self.t)).sqrt_().add_(self.eps), value=-lr)
            if low and not self.master:
                p.data.copy_(round_stochastic(w))
            else:
                p.data.copy_(w)

    def zero_grad(self):
        for p in self.params:
            p.grad = None

    def state_dict(self):
        return {"t": self.t, "state": self.state}

    def load_state_dict(self, sd):
        self.t, self.state = sd["t"], sd["state"]


def lr_at(step: int, lr: float, steps: int, warmup: int) -> float:
    """Linear warmup, then cosine down to 10% of lr."""
    if step < warmup:
        return lr * (step + 1) / warmup
    return lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * (step - warmup) / max(1, steps - warmup))))


# ---- model ---------------------------------------------------------------------------------------------------------
def load_model(model_id: str, mode: str, device: str, lora_r=64, lora_vit=True, seed=0, grad_ckpt=False):
    from transformers import Qwen2_5_VLForConditionalGeneration
    from transformers import AutoConfig
    config = AutoConfig.from_pretrained(model_id)
    if isinstance(getattr(config, "text_config", None), dict):  # olmOCR-2 was saved by transformers 4.55: a nested dict that 4.49 cannot read; the flat top-level fields are the same text config
        del config.text_config
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(model_id, config=config, torch_dtype=torch.bfloat16, attn_implementation=os.environ.get("OMR_ATTN", "sdpa")).to(device)   # 11-07: OMR_ATTN=eager to test the NaN at step 9
    if mode == "lora":
        from peft import LoraConfig, get_peft_model
        torch.manual_seed(seed)
        model = get_peft_model(model, LoraConfig(r=lora_r, lora_alpha=2 * lora_r, lora_dropout=0.05, target_modules=LORA_REGEX if lora_vit else LORA_REGEX_LLM))
    if grad_ckpt:
        model.config.use_cache = False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        if mode == "lora":
            model.enable_input_require_grads()
    return model


def trainable_state(model, mode):
    return {k: v.detach().cpu() for k, v in model.state_dict().items()} if mode == "full" else \
        {n: p.detach().cpu() for n, p in model.named_parameters() if p.requires_grad}


def save(path: Path, obj):
    tmp = path.with_name(f".{path.name}.tmp")
    torch.save(obj, tmp) if path.suffix == ".pt" else tmp.write_text(json.dumps(obj, indent=1))
    os.replace(tmp, path)


# ---- train ---------------------------------------------------------------------------------------------------------
def train(a):
    from transformers import AutoProcessor
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = a.device
    processor = AutoProcessor.from_pretrained(a.model)
    selected = select(a.recipe, a.lines)
    rows = [r for r in selected if len(row_tokens(r, "kern")) + 2 <= MAX_LEN]   # the same filter as train_smt, so the same ids and data hash
    print(f"{len(selected) - len(rows)} of {len(selected)} lines over {MAX_LEN} bekern tokens, dropped", flush=True)
    if len(rows) < a.lines * 0.99:
        sys.exit(f"{a.lines - len(rows)} of {a.lines} lines too long: too many dropped")
    torch.manual_seed(a.seed)
    if a.mem_cap_gb:   # pretend the card is smaller (a 141 GB H200 acting as a 96 GB card): allocations past the cap raise OOM
        torch.cuda.set_per_process_memory_fraction(min(1.0, a.mem_cap_gb * 2**30 / torch.cuda.get_device_properties(0).total_memory))   # a cap above the card size is no cap (hel card: 95.06 GiB total)
    model = load_model(a.model, a.mode, dev, a.lora_r, bool(a.lora_vit), a.seed, a.grad_ckpt)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = AdamW(params, wd=a.wd, master=a.master == "fp32")
    n_params = sum(p.numel() for p in model.parameters())
    man_path, ck_path = out / "manifest.json", out / "last.pt"
    man = {"issue": a.issue, "model": a.model, "mode": a.mode, "master": a.master if a.mode == "full" else "n/a", "recipe": a.recipe, "lines": a.lines, "lines_used": len(rows),
           "target": a.target, "switch_step": None, "seed": a.seed, "steps": a.steps, "batch": a.batch, "micro_batch": a.micro_batch, "lr": a.lr, "warmup": a.warmup,
           "wd": a.wd, "lora_r": a.lora_r if a.mode == "lora" else None, "lora_vit": a.lora_vit if a.mode == "lora" else None, "grad_ckpt": a.grad_ckpt,
           "prompt": PROMPTS[a.target], "height": HEIGHT, "max_len": MAX_LEN, "params": n_params, "trainable_params": sum(p.numel() for p in params),
           "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "hardware": torch.cuda.get_device_name() if dev == "cuda" else "cpu", "host": os.uname().nodename,
           "job": os.environ.get("SLURM_JOB_ID") or os.environ.get("OMR_JOB", ""),
           "data_ids_sha": hashlib.sha256("\n".join(r["id"] for r in rows).encode()).hexdigest(),
           "age": a.age, "age_share": a.age_share if a.age != "none" else 0.0, "wandb": "off" if a.no_wandb else "on",
           "step": 0, "train_tokens": 0, "target_tokens": 0, "image_tokens": 0, "images": 0, "gpu_hours": 0.0, "peak_mem_gb": 0.0, "flop_sample": [], "status": "running"}
    if ck_path.exists():
        ck = torch.load(ck_path, map_location="cpu", weights_only=False)
        opt_path = out / f"opt.{ck['step']}.pt"
        if not opt_path.exists():
            sys.exit(f"resume: {ck_path.name} is at step {ck['step']} but {opt_path.name} is missing; refusing")
        model.load_state_dict(ck["model"], strict=a.mode == "full")
        opt.load_state_dict(torch.load(opt_path, map_location=dev, weights_only=False))
        man = json.loads(man_path.read_text()) | {"status": "running", "job": man["job"]}
        from height_guard import check_height
        check_height(out, HEIGHT)   # a resume must train at the height of the first segment (11-25)
        print("resumed at step", man["step"], flush=True)
    log = open(out / "metrics.jsonl", "a")
    track = tracking.start(out, {k: v for k, v in man.items() if k != "flop_sample"}, a.group, off=a.no_wandb)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    t0, step = time.time(), man["step"]
    model.train()
    loader = torch.utils.data.DataLoader(StepBatches(rows, processor, a.seed, a.batch, a.micro_batch, a.target, (a.age, a.age_share)), batch_size=None,
                                         sampler=range(step, a.steps), num_workers=a.workers, prefetch_factor=2 if a.workers else None, pin_memory=dev == "cuda")

    def commit():
        man["gpu_hours"] += (time.time() - t0) / 3600
        f, t = map(sum, zip(*man["flop_sample"])) if man["flop_sample"] else (0, 1)
        man["flops"] = f / t * man["train_tokens"]   # read by train/decide.py budget_audit
        man["flops_method"] = f"FlopCounterMode fwd+bwd (with checkpoint recompute) on the first {a.flop_steps} steps, per processed token (image + prompt + answer), x all processed tokens"
        man["flops_formula"] = 6 * n_params * man["train_tokens"]   # prereg formula 6*N*train tokens, N = all parameters
        if not a.no_ckpt:
            save(out / f"opt.{step}.pt", opt.state_dict())
            save(ck_path, {"model": trainable_state(model, a.mode), "step": step, "mode": a.mode, "base": a.model})
            for old in out.glob("opt.*.pt"):
                if old.name != f"opt.{step}.pt":
                    old.unlink()
        save(man_path, man)

    for micro in loader:
        t_step = time.time()
        n_target = sum(int((m["labels"] != -100).sum()) for m in micro)
        n_all = sum(int(m["attention_mask"].sum()) for m in micro)
        sampling = len(man["flop_sample"]) < a.flop_steps
        lr = lr_at(step, a.lr, a.steps, a.warmup)
        loss_sum = 0.0
        with FlopCounterMode(display=False) if sampling else torch.enable_grad() as fc:
            for mi, m in enumerate(micro):
                m = {k: v.to(dev, non_blocking=True) for k, v in m.items()}
                with torch.autocast(device_type=dev, dtype=torch.bfloat16):
                    loss = model(**m).loss
                w = int((m["labels"] != -100).sum()) / n_target   # HF loss is a mean over the micro-batch answer tokens; weight it to a token mean over the step
                (loss * w).backward()
                loss_sum += loss.item() * w
                bad = [n for n, q in model.named_parameters() if q.grad is not None and not torch.isfinite(q.grad).all()]
                if bad:   # 11-07: loss finite but grad norm NaN at step 9 of the smoke; name the micro-batch and the parameters
                    print(f"step {step + 1}: non-finite grad after micro-batch {mi}: {len(bad)} tensors, first {bad[:3]}, last {bad[-2:]}; lengths {m['attention_mask'].sum(1).tolist()}, "
                          f"target tokens {int((m['labels'] != -100).sum())}, loss {loss.item()}", flush=True)
                    raise SystemExit(f"non-finite grad at step {step + 1}")
                if not math.isfinite(loss.item()):
                    print(f"step {step + 1}: micro-batch loss {loss.item()}, target tokens {int((m['labels'] != -100).sum())}, lengths {m['attention_mask'].sum(1).tolist()}, "
                          f"pixel_values finite {bool(torch.isfinite(m['pixel_values']).all())}", flush=True)
        gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
        if not (torch.isfinite(gn) and math.isfinite(loss_sum)):   # 11-06: a NaN update ruined three 7B runs; stop at the first one, do not skip it
            print(f"step {step + 1}: non-finite loss {loss_sum} grad norm {float(gn)}; micro-batch target tokens {[int((m['labels'] != -100).sum()) for m in micro]}, "
                  f"lengths {[m['attention_mask'].sum(1).tolist() for m in micro]}", flush=True)
            raise SystemExit(f"non-finite loss/grad at step {step + 1}")
        opt.step(lr)
        opt.zero_grad()
        if sampling:
            man["flop_sample"].append([fc.get_total_flops(), n_all])
        step += 1
        man["step"], man["target_tokens"], man["train_tokens"] = step, man["target_tokens"] + n_target, man["train_tokens"] + n_all
        man["images"] += sum(len(m["image_grid_thw"]) for m in micro)
        man["image_tokens"] += sum(int(m["image_grid_thw"].prod(-1).sum()) // 4 for m in micro)   # 2x2 merged patches = <|image_pad|> tokens
        if dev == "cuda":
            man["peak_mem_gb"] = max(man["peak_mem_gb"], torch.cuda.max_memory_allocated() / 2**30)
        if step % a.log_every == 0 or step == 1:
            rec = {"step": step, "loss": loss_sum, "grad_norm": float(gn), "lr": lr, "sec_per_step": time.time() - t_step, "peak_mem_gb": man["peak_mem_gb"], "t": time.time()}
            log.write(json.dumps(rec) + "\n")
            log.flush()
            track.log(step, loss=loss_sum, target_tokens=man["target_tokens"], images=man["images"], sec_per_step=rec["sec_per_step"])
            print(f"step {step} loss {loss_sum:.4f} gn {float(gn):.2f} {rec['sec_per_step']:.2f}s/step peak {man['peak_mem_gb']:.1f} GiB", flush=True)
        if step % a.ckpt_every == 0 or step == a.steps or stop:
            commit()
            t0 = time.time()
            print(f"checkpoint at step {step} gpu_h {man['gpu_hours']:.3f}", flush=True)
        if stop:
            man["status"] = "stopped"
            save(man_path, man)
            sys.exit(143)
    man["status"] = "done"
    save(man_path, man)
    track.finish()


DECODE_BATCH = 4   # lines per decode batch for every reported VLM row (D-2026-11-09-f); eval/harness.py puts it into harness_hash


# ---- decode --------------------------------------------------------------------------------------------------------
def decode(run: Path, eval_set: str, tier: str, batch: int, max_new: int, limit: int, device: str, model_override: str | None = None):
    """Greedy decoding of every line of an eval tier; writes <run>/pred/<eval_set>.<tier>.jsonl like predict_smt.decode (resumable)."""
    from transformers import AutoProcessor
    man = json.loads((run / "manifest.json").read_text())
    from height_guard import check_height
    check_height(run, HEIGHT)   # a 384/512 model must not be decoded at 256 (11-24)
    target = man["target"]
    base = model_override or man["model"]
    ck = torch.load(run / "last.pt", map_location="cpu", weights_only=False)
    model = load_model(base, man["mode"], device, man["lora_r"] or 64, True if man["lora_vit"] is None else bool(man["lora_vit"]))
    res = model.load_state_dict(ck["model"], strict=man["mode"] == "full")
    if man["mode"] == "lora":
        assert not res.unexpected_keys, res.unexpected_keys
        model = model.merge_and_unload()
    model.eval()
    processor = AutoProcessor.from_pretrained(base)
    processor.tokenizer.padding_side = "left"
    tok = processor.tokenizer
    eos_ids = tok.convert_tokens_to_ids(list(EOS_TEXT))
    prompt = prompt_for(processor, target)
    out = run / "pred" / f"{eval_set}.{tier}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    manifest = ROOT / "data" / "eval" / eval_set / "manifest.jsonl"
    rows = [r for r in map(json.loads, manifest.read_text().splitlines()) if r["tier"] == tier]
    rows = [r for r in (rows[:limit] if limit else rows) if r["page_id"] not in done]   # --limit picks the first N lines of the tier, done or not
    imgs = {r["page_id"]: pil_gray(load_image(r["image"])) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].size[0])
    with open(out, "a") as f:
        for b in range(0, len(rows), batch):
            chunk = rows[b:b + batch]
            enc = processor(text=[prompt] * len(chunk), images=[imgs[r["page_id"]] for r in chunk], padding=True, return_tensors="pt").to(device)
            with torch.no_grad(), torch.autocast(device_type=device, dtype=torch.bfloat16):
                gen = model.generate(**enc, max_new_tokens=max_new, do_sample=False, eos_token_id=eos_ids, pad_token_id=tok.pad_token_id, use_cache=True)
            for r, g in zip(chunk, gen[:, enc["input_ids"].shape[1]:].tolist()):
                stop_at = next((i for i, t in enumerate(g) if t in eos_ids), None)
                ids = g if stop_at is None else g[:stop_at]
                text = tok.decode(ids, skip_special_tokens=True)
                body = {"ekern": text_to_ekern(text)} if target == "kern" else {"lmx": " ".join(text.split())}
                f.write(json.dumps({"page_id": r["page_id"], **body, "n_tokens": len(ids), "hit_max_len": stop_at is None}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(rows)}", flush=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "decode":
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd"), ap.add_argument("run"), ap.add_argument("eval_set"), ap.add_argument("tier")
        ap.add_argument("--batch", type=int, default=DECODE_BATCH)
        ap.add_argument("--max-new", type=int, default=4096, help="generated tokens (Qwen BPE) per line; a line that does not end by then is written with hit_max_len true")
        ap.add_argument("--limit", type=int, default=0, help="only the first N lines (tests)")
        ap.add_argument("--device", default="cuda")
        ap.add_argument("--model", default=None, help="override the base model path of the manifest (tests)")
        a = ap.parse_args()
        return decode(Path(a.run), a.eval_set, a.tier, a.batch, a.max_new, a.limit, a.device, a.model)
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="Qwen/Qwen2.5-VL-7B-Instruct (A3) or allenai/olmOCR-2-7B-1025 (A3b, the bf16 checkpoint)")
    ap.add_argument("--mode", choices=["full", "lora"], default="lora")
    ap.add_argument("--master", choices=["fp32", "none"], default="fp32", help="full mode: fp32 master weights (about 112 GB for 7B in total) or none = bf16 + stochastic rounding (about 56 GB)")
    ap.add_argument("--recipe", required=True)
    ap.add_argument("--lines", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--steps", type=int, required=True)
    ap.add_argument("--batch", type=int, default=16, help="lines per optimizer step (as train_smt)")
    ap.add_argument("--micro-batch", type=int, default=4, help="lines per forward/backward; memory only")
    ap.add_argument("--lr", type=float, default=None, help="default 1e-5 full, 2e-4 lora")
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument("--wd", type=float, default=0.0)
    ap.add_argument("--lora-r", type=int, default=64)
    ap.add_argument("--lora-vit", type=int, default=1, help="lora: also adapt the vision blocks")
    ap.add_argument("--grad-ckpt", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--ckpt-every", type=int, default=500)
    ap.add_argument("--log-every", type=int, default=10)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--out", required=True)
    ap.add_argument("--issue", type=int, default=34)
    ap.add_argument("--group", default="stage2-vlm")
    ap.add_argument("--age", default="none", choices=["none", "page", "page+text"])
    ap.add_argument("--age-share", type=float, default=1.0)
    ap.add_argument("--target", default="kern", choices=["kern", "lmx"])
    ap.add_argument("--no-wandb", action="store_true")
    ap.add_argument("--flop-steps", type=int, default=FLOP_SAMPLE, help="steps measured with FlopCounterMode (0 = none; the 11-04 memory runs OOM-ed at 94 GB inside it)")
    ap.add_argument("--no-ckpt", action="store_true", help="memory/timing runs: write manifest.json only, no last.pt / opt.*.pt (such a run cannot be decoded or resumed)")
    ap.add_argument("--mem-cap-gb", type=float, default=0, help="cap GPU memory at this many GiB (test a 96 GB card on a bigger one)")
    a = ap.parse_args()
    a.lr = a.lr or (1e-5 if a.mode == "full" else 2e-4)
    train(a)


if __name__ == "__main__":
    main()
