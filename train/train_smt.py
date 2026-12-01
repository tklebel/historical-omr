"""Train SMT (Sheet Music Transformer, data/raw/git/smt) from scratch on one data recipe: piano system image -> ekern.

Same recipe in every arm (issue #28); only --recipe and --lines change. Fixed number of optimizer steps, so runs at one
data size spend the same compute. Data order is a permutation seeded by (seed, epoch), so a resumed run replays the
exact batches it would have seen. Checkpoints are written temp + rename every --ckpt-every steps and on exit.

Recipe: comma list of <source>:<share>, sources are data/datasets/<source>/train.jsonl rows {"id", "image", "ekern"}.
The subset of --lines lines is chosen with selection seed 0 (not the training seed), so sizes are nested
(3,750 within 7,500 within 15,000) and all training seeds of one size see the same lines.

Compute, logged to <out>/manifest.json: target tokens trained on, images seen, GPU-hours (wall time x GPUs),
FLOPs (forward+backward of real steps measured with torch's FlopCounterMode on the first FLOP_SAMPLE steps,
mean per target token, times all target tokens: an estimate, recorded with its method).

usage: python train/train_smt.py --recipe grandstaff:1 --lines 15000 --seed 0 --steps 40000 --out train/runs/<name>
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.utils.flop_counter import FlopCounterMode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data" / "raw" / "git" / "smt"))
from data_augmentation.data_augmentation import augment  # noqa: E402
from smt_model import SMTConfig, SMTModelForCausalLM  # noqa: E402
import tracking  # noqa: E402  (train/ is on sys.path when run as a script)
from degrade import maybe_degrade, paper_sources  # noqa: E402

DATASETS = ROOT / "data" / "datasets"
VOCAB = Path(os.environ.get("OMR_VOCAB", ROOT / "train" / "vocab_bekern.json"))   # override only for smoke tests
VOCAB_LMX = ROOT / "train" / "vocab_lmx.json"
VOCAB_BOTH = ROOT / "train" / "vocab_both.json"
VOCAB_LMXPLUS = ROOT / "train" / "vocab_lmxplus.json"   # LMX-plus (train/lmxplus_target.py): LMX plus dynamics, hairpin and pedal tokens
HEIGHT, MAX_W, MAX_LEN = 256, 4096, 1512
HEIGHT = int(os.environ.get("OMR_SMT_HEIGHT", HEIGHT))   # plan round A run S2 (height 384); unset = 256; the manifest records it and predict_smt imports this same value
SPECIAL = ["<pad>", "<bos>", "<eos>", "<unk>", "<b>", "<t>", "<s>"]
FLOP_SAMPLE = 20
WORKERS = int(os.environ.get("OMR_WORKERS", 12))   # data-loader processes; --age v2 needs more CPU per line


def tokens(ekern: str) -> list[str]:
    """ekern -> bekern tokens: records by <b>, spines by <t>, chord notes by <s>, the parts of a note split at '·'.
    Header and bar numbers are dropped (the decoder writes **ekern_1.0 back)."""
    lines = [l for l in ekern.strip("\n").split("\n") if not l.startswith("**")]
    out = []
    for i, line in enumerate(lines):
        if i:
            out.append("<b>")
        for j, field in enumerate(line.split("\t")):
            if j:
                out.append("<t>")
            for k, note in enumerate(field.split(" ")):
                if k:
                    out.append("<s>")
                parts = note.split("·")
                if parts[0].startswith("="):
                    parts[0] = "=" + parts[0][1:].lstrip("0123456789")
                out.extend(p for p in parts if p)
    return out


def row_tokens(row: dict, target: str = "kern") -> list[str]:
    """Target tokens of one row: bekern tokens of its ekern, or the space-separated LMX tokens of its lmx field (train/lmx_target.py)."""
    if target == "lmxplus":   # LMX-plus tokens from the lmxplus field (train/lmxplus_target.py)
        return row["lmxplus"].split()
    if target == "both":   # kern tokens, <sep>, LMX tokens: the model writes kern first, then LMX; scoring reads the LMX part
        return tokens(row["ekern"]) + ["<sep>"] + row["lmx"].split()
    return tokens(row["ekern"]) if target == "kern" else row["lmx"].split()


def detokenize(toks: list[str], n_spines: int = 2) -> str:
    """bekern tokens -> ekern text (inverse of tokens())."""
    text, note = "", []
    for t in toks + ["<b>"]:
        if t in ("<b>", "<t>", "<s>"):
            text += "·".join(note) + {"<b>": "\n", "<t>": "\t", "<s>": " "}[t]
            note = []
        elif t not in SPECIAL:
            note.append(t)
    return "\t".join(["**ekern_1.0"] * n_spines) + "\n" + text


def build_vocab(sources: list[str]) -> dict:
    """One vocabulary for every arm: all tokens of all sources' full train sets (built once, committed)."""
    seen = set()
    for s in sources:
        for line in open(DATASETS / s / "train.jsonl"):
            seen.update(tokens(json.loads(line)["ekern"]))
    w2i = {t: i for i, t in enumerate(SPECIAL + sorted(seen - set(SPECIAL)))}
    VOCAB.write_text(json.dumps({"sources": sources, "w2i": w2i}, indent=0))
    return w2i


def excluded(src: str) -> set[str]:
    """Lines the G6 checks keep out of training: train/leak_check_lines.py (required) and, where it exists,
    train/olimpic_work_exclusion.py."""
    leak = DATASETS / src / "leak_check.json"
    if not leak.exists():
        sys.exit(f"{src}: no {leak.name}; run train/leak_check_lines.py {src} before training on it")
    out = set(json.loads(leak.read_text())["excluded"])
    work = DATASETS / src / "work_exclusion.json"
    return out | set(json.loads(work.read_text())["excluded_lines"]) if work.exists() else out


def select(recipe: str, n: int) -> list[dict]:
    rows = []
    shares = [(s, float(w)) for s, w in (part.split(":") for part in recipe.split(","))]
    total = sum(w for _, w in shares)
    for i, (src, w) in enumerate(shares):
        k = round(n * w / total) if i < len(shares) - 1 else n - len(rows)
        skip = excluded(src.removesuffix("-lmx"))   # <source>-lmx has the same ids as <source>, so the same leak and work exclusions
        pool = sorted((r for r in map(json.loads, open(DATASETS / src / "train.jsonl")) if r["id"] not in skip),
                      key=lambda r: r["id"])
        random.Random(0).shuffle(pool)
        if k > len(pool):
            sys.exit(f"{src}: {k} lines asked, {len(pool)} available")
        rows += [{**r, "source": src} for r in pool[:k]]
    return rows


# PDMX staves are drawn about 1.4x larger than OLiMPiC scanned dev (staff-line gap median 11.8 px vs 8.5 px at height 256,
# measured 2026-10-25 by the outside reader): white rows are added so that the resize to 256 shrinks them to dev size.
STAFF_PAD = {"pdmx-piano-norm": 1.4}


def load_image(path: str, pad: float = 1.0, age: tuple = ("none", 0.0)) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise OSError(f"cannot read the line picture {path}")
    if pad > 1:
        extra = round(img.shape[0] * (pad - 1))
        img = np.pad(img, ((extra // 2, extra - extra // 2), (0, 0)), constant_values=255)
    if age[0] != "none":   # scan-style look (issue #33, train/degrade.py); image only, drawn from the per-step numpy seed
        img = maybe_degrade(img, np.random.default_rng(np.random.randint(2**31)), age[1], age[0])
    w = min(MAX_W, max(32, round(img.shape[1] * HEIGHT / img.shape[0])))
    return cv2.resize(img, (w, HEIGHT), interpolation=cv2.INTER_AREA)


def damage_report(rows: list[dict], age: tuple, n: int = 32) -> tuple[int, int]:
    """How many of the first n training pictures differ from their clean version when load_image gets this --age setting
    (the proof line that train.log lacked for the round A damage runs, 2026-11-27). Uses the numpy global state, so call it before training seeds it."""
    np.random.seed(0)
    changed = sum(not np.array_equal(load_image(r["image"], STAFF_PAD.get(r.get("source", ""), 1.0)), load_image(r["image"], STAFF_PAD.get(r.get("source", ""), 1.0), age)) for r in rows[:n])
    return changed, min(n, len(rows))


def batch(rows: list[dict], w2i: dict, train: bool, age: tuple = ("none", 0.0), target: str = "kern"):
    imgs = [torch.from_numpy(load_image(r["image"]) / 255.0)[None].float() if not train
            else torch.from_numpy(load_image(r["image"], STAFF_PAD.get(r.get("source", ""), 1.0), age) / 255.0)[None].float() if age[0] == "v2"
            else augment(load_image(r["image"], STAFF_PAD.get(r.get("source", ""), 1.0), age))
            for r in rows]
    seqs = [[w2i["<bos>"]] + [w2i.get(t, w2i["<unk>"]) for t in row_tokens(r, target)] + [w2i["<eos>"]] for r in rows]
    x = torch.ones(len(imgs), 1, HEIGHT, max(i.shape[2] for i in imgs))
    for i, im in enumerate(imgs):
        x[i, :, : im.shape[1], : im.shape[2]] = im
    y = torch.zeros(len(seqs), max(map(len, seqs)), dtype=torch.long)
    for i, s in enumerate(seqs):
        y[i, : len(s)] = torch.tensor(s)
    return x, y[:, :-1], y[:, 1:]


class StepBatches(torch.utils.data.Dataset):
    """Item k = the batch of global step k: lines from a permutation seeded by (seed, epoch), augmentation seeded by
    (seed, step). Built in DataLoader workers, the same batch for a step whichever worker builds it, so resumes replay."""
    def __init__(self, rows, w2i, seed, bs, age=("none", 0.0), target="kern", switch_step=0):
        self.rows, self.w2i, self.seed, self.bs, self.per_epoch, self.age = rows, w2i, seed, bs, len(rows) // bs, age
        self.target, self.switch_step = target, switch_step

    def target_for(self, step):
        """kern-lmx (plan arm c): kern targets before switch_step, LMX targets from it on; the same images and order either way."""
        return ("kern" if step < self.switch_step else "lmx") if self.target == "kern-lmx" else self.target

    def __getitem__(self, step):
        epoch, pos = divmod(step, self.per_epoch)
        order = np.random.default_rng([self.seed, epoch]).permutation(len(self.rows))
        np.random.seed((self.seed * 1_000_003 + step) % 2**32)   # augment() draws from numpy's and torch's global
        torch.manual_seed(self.seed * 1_000_003 + step)            # generators (torchvision RandomApply/Perspective)
        return batch([self.rows[i] for i in order[pos * self.bs:(pos + 1) * self.bs]], self.w2i, train=True, age=self.age, target=self.target_for(step))


class WidenedConvNext(torch.nn.Module):
    """ConvNeXt of the vendored SMT (data/raw/git/smt, left untouched) ends in 256 channels. For --d-model 384 or 512 a 1x1 convolution maps them to d_model."""
    def __init__(self, convnext, d_model: int):
        super().__init__()
        self.convnext, self.proj = convnext, torch.nn.Conv2d(256, d_model, 1)

    def forward(self, pixel_values):
        return __import__("types").SimpleNamespace(last_hidden_state=self.proj(self.convnext(pixel_values=pixel_values).last_hidden_state))


def model_for(w2i: dict, encoder: str = "convnext", pretrained: bool = True, **dims) -> SMTModelForCausalLM:
    """The model of every run. dims overrides the sizes only for the CI tests (tests/test_ci_pipeline.py builds a tiny one on CPU); runs pass none.
    encoder "musvit" (--encoder musvit, manifest field `encoder`) swaps the ConvNeXt for the pretrained MuSViT ViT (train/encoder_musvit.py);
    pretrained=False builds it with random weights for a decode that loads last.pt next."""
    i2w = {i: t for t, i in w2i.items()}
    cfg = SMTConfig(maxh=HEIGHT, maxw=MAX_W, maxlen=MAX_LEN, out_categories=len(w2i), padding_token=w2i["<pad>"],
                    in_channels=1, w2i=w2i, i2w=i2w, **{"d_model": 256, "dim_ff": 256, "num_dec_layers": 8, "attn_heads": 4, "use_flash_attn": True, **dims})
    model = SMTModelForCausalLM(cfg)
    if encoder == "musvit":
        from encoder_musvit import swap_in_musvit
        swap_in_musvit(model, pretrained=pretrained)
    elif cfg.d_model != 256:
        model.encoder = WidenedConvNext(model.encoder, cfg.d_model)
    return model


def musvit_param_groups(model, lr: float, encoder_lr: float) -> list:
    """--encoder musvit: the pretrained ViT at encoder_lr (small, so the pretrained weights are not wiped out in the first steps), everything else
    (decoder, pos2D, the 768 -> 256 projection) at lr. encoder_lr 0 freezes the ViT: requires_grad off, no optimizer group (the projection still
    trains). The convnext path keeps its single group."""
    enc = list(model.encoder.vit.parameters())
    enc_ids = {id(p) for p in enc}
    rest = [{"params": [p for p in model.parameters() if id(p) not in enc_ids], "lr": lr}]
    if encoder_lr == 0:
        for p in enc:
            p.requires_grad_(False)
        return rest
    return rest + [{"params": enc, "lr": encoder_lr}]


def protected_params(model, init_rec: dict) -> list:
    """Issue #142 protect variant: the decoder parameters that --init-decoder loaded = every model.decoder parameter whose name is not in
    init_rec["missing"] (with a text-only decoder that is everything except the cross-attention blocks). Names are model.decoder-relative,
    the same names load_state_dict reported."""
    missing = set(init_rec["missing"])
    return [(n, p) for n, p in model.decoder.named_parameters() if n not in missing]


def split_pretrained_group(groups: list, protected: list, pretrained_lr: float) -> list:
    """--pretrained-lr X: move the loaded decoder tensors out of their group into a last group at lr X (same weight decay). Everything
    else keeps its group and lr (with musvit: rest at --lr, ViT at --encoder-lr)."""
    pids = {id(p) for _, p in protected}
    out = [{**g, "params": [p for p in g["params"] if id(p) not in pids]} for g in groups]
    return out + [{"params": [p for _, p in protected], "lr": pretrained_lr}]


def set_protected_frozen(protected: list, frozen: bool, step: int):
    """--freeze-decoder-steps N: requires_grad off on the loaded decoder tensors. With zero_grad(set_to_none=True) their .grad stays None, and
    AdamW skips a parameter whose grad is None entirely (no Adam update, no weight decay), so they stay bit-identical. Gradients still flow
    through them to the cross-attention and the encoder. At unfreeze AdamW starts their moments fresh (state is created on first update)."""
    for _, p in protected:
        p.requires_grad_(not frozen)
    print(f"protect: step {step}: {len(protected)} loaded decoder tensors ({sum(p.numel() for _, p in protected)} parameters) "
          f"{'frozen' if frozen else 'unfrozen, training'}", flush=True)


def init_decoder(model, path: str) -> dict:
    """--init-decoder <.pt>: load the decoder tensors of a saved state dict (a train_smt last.pt, or a bare state dict) by name into model.decoder
    (issue #136: a decoder trained on text alone, issue #135, under the encoders). Names present must match in shape (load_state_dict raises
    otherwise); missing and unexpected names are printed; a different vocabulary size is refused, except a larger model vocabulary whose first N tokens are the file's (N = file size, checked with both w2i): those N rows are copied. Returns the manifest record."""
    ck = torch.load(path, map_location="cpu", weights_only=False)
    sd = ck["model"] if isinstance(ck, dict) and "model" in ck else ck
    dec = {k.removeprefix("decoder."): v for k, v in sd.items() if k.startswith("decoder.")}
    if not dec:
        sys.exit(f"--init-decoder {path}: no tensor named decoder.* in it")
    want, have = model.decoder.vocab_projection.weight.shape[0], dec["vocab_projection.weight"].shape[0]
    rows = {}
    if want != have:
        file_w2i = ck.get("w2i") if isinstance(ck, dict) else None
        model_w2i = model.config.w2i
        extends = (want > have and file_w2i is not None and len(file_w2i) == have
                   and all(model_w2i.get(t) == i for t, i in file_w2i.items()))
        if not extends:
            sys.exit(f"--init-decoder {path}: vocabulary size {have} differs from this run's {want}, and the first {have} tokens of this run's vocabulary are not the file's; refusing")
        # the vocabulary rows (embedding, vocab_projection weight and bias) of the first `have` ids come from the file, the other rows stay fresh
        own = model.decoder.state_dict()
        for k, v in dec.items():
            if k.split(".")[0] in ("embedding", "vocab_projection") and v.shape[0] == have:
                full = own[k].clone()
                full[:have] = v
                dec[k] = full
        rows = {"vocab_rows_copied": have, "vocab_rows_new": want - have}
    res = model.decoder.load_state_dict(dec, strict=False)
    print(f"init-decoder: {len(dec) - len(res.unexpected_keys)} tensors loaded from {path}; missing {sorted(res.missing_keys)}; unexpected {sorted(res.unexpected_keys)}", flush=True)
    if rows:
        print(f"init-decoder: vocabulary rows copied {have}, new rows left fresh {want - have}", flush=True)
    return {"path": path, "sha256": __import__("hashlib").sha256(Path(path).read_bytes()).hexdigest(), "loaded": len(dec) - len(res.unexpected_keys),
            "missing": sorted(res.missing_keys), "unexpected": sorted(res.unexpected_keys), **rows}


def save(path: Path, obj):
    tmp = path.with_name(f".{path.name}.tmp")
    torch.save(obj, tmp) if path.suffix == ".pt" else tmp.write_text(json.dumps(obj, indent=1))
    os.replace(tmp, path)


# Every code file a training run reads, in one place. The manifest records the md5 of each, the commit that was really synced to the machine
# (file .synced_commit written by ops/sync_linz.sh from `git archive`; else git HEAD) and whether the tree differs from that commit.
CODE_FILES = ("train/train_smt.py", "train/degrade.py", "train/tracking.py", "train/height_guard.py", "train/kern_target.py", "train/lmx_target.py",
              "train/encoder_musvit.py", "train/vocab_bekern.json", "train/vocab_lmx.json", "train/vocab_both.json", "eval/harness.py")


def code_identity() -> dict:
    synced = ROOT / ".synced_commit"
    if synced.exists():
        commit, dirty = synced.read_text().strip(), "unknown: the tree was synced as files from that commit; code_md5 is the proof"
    else:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", *CODE_FILES], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    md5 = {f: __import__("hashlib").md5((ROOT / f).read_bytes()).hexdigest() for f in CODE_FILES if (ROOT / f).exists()}
    return {"code_commit": commit, "code_dirty": dirty, "code_md5": md5}


# --- text co-training (issue #142 arm 1 variant, 2026-12-01) -------------------------------------------------------------
# --text-data <folder>: after every --text-every picture steps, one extra optimizer step on a batch of --text-batch text lines
# (a train_textdec.py data folder: seqs.bin, index.npy, meta.json; training lines only). The text step is
# train_textdec.text_forward: each layer's cross-attention is swapped for ZeroCross (output zero) for that one forward and
# backward, then the real cross-attention is put back, so picture steps and the saved state dict are unchanged. Only the
# decoder is in the text graph, so only decoder tensors get a gradient; AdamW skips tensors without one. Same optimizer, same
# decoder group and learning rate. Text step k uses a permutation seeded by (seed, 1_000_003, epoch), k = step // text_every - 1,
# so a resume from last.pt replays the same text batches. The picture step counter and checkpoint schedule do not see text steps.

class ZeroCross(torch.nn.Module):
    """Stands in for a layer's cross-attention during a text step (same as train_textdec.ZeroCross): its output is zero."""
    def forward(self, query, key=None, value=None, key_padding_mask=None, return_weights=False, **kw):
        return torch.zeros_like(query), None


class TextLines:
    """Training lines of a train_textdec.py data folder, in fixed batches by text step number."""
    def __init__(self, data: Path, w2i: dict, vocab_file: Path, seed: int, bs: int):
        self.meta = json.loads((data / "meta.json").read_text())
        vocab_sha = __import__("hashlib").sha256(vocab_file.read_bytes()).hexdigest()
        if self.meta.get("vocab_size") != len(w2i) or self.meta.get("vocab_sha256") != vocab_sha:
            sys.exit(f"--text-data {data}: built with vocabulary size {self.meta.get('vocab_size')} sha256 {self.meta.get('vocab_sha256')}, "
                     f"this run's vocabulary {vocab_file} has size {len(w2i)} sha256 {vocab_sha}; refusing")
        self.seqs = np.frombuffer((data / "seqs.bin").read_bytes(), dtype=np.uint8)
        if int(self.seqs.max()) >= len(w2i):
            sys.exit(f"--text-data {data}: token id {int(self.seqs.max())} outside this run's vocabulary of {len(w2i)}; refusing")
        self.idx = np.load(data / "index.npy")
        self.train = np.flatnonzero(self.idx[:, 2] == 0)
        self.bos, self.eos, self.pad = w2i["<bos>"], w2i["<eos>"], w2i["<pad>"]
        self.seed, self.bs, self.per_epoch, self._epoch, self._order = seed, bs, len(self.train) // bs, None, None
        self.record = {"data": str(data), "meta_sha256": __import__("hashlib").sha256((data / "meta.json").read_bytes()).hexdigest(),
                       "vocab_sha256": vocab_sha, "train_lines": int(len(self.train)), "batch": bs,
                       "order": "text step k = step // text_every - 1; permutation of the training lines seeded by (seed, 1000003, epoch)"}

    def batch(self, k: int):
        epoch, pos = divmod(k, self.per_epoch)
        if epoch != self._epoch:
            self._epoch, self._order = epoch, np.random.default_rng([self.seed, 1_000_003, epoch]).permutation(self.train)
        rows = self._order[pos * self.bs:(pos + 1) * self.bs]
        seqs = [[self.bos] + self.seqs[o:o + n].tolist() + [self.eos] for o, n, _, _ in self.idx[rows]]
        y = torch.full((len(seqs), max(map(len, seqs))), self.pad, dtype=torch.long)
        for i, s in enumerate(seqs):
            y[i, :len(s)] = torch.tensor(s)
        return y[:, :-1], y[:, 1:]


def text_forward(model, di: torch.Tensor) -> torch.Tensor:
    """train_textdec.text_forward: Decoder.forward with an empty picture; same masks as SMTModelForCausalLM.forward_decoder."""
    b, n = di.shape
    dummy = torch.zeros(b, 1, model.decoder.embedding.embedding_dim, device=di.device)
    key_mask = model._generate_token_mask([n] * b, di.size(), device=di.device)
    causal = model._generate_causal_mask(n, di.device)
    _, logits, _ = model.decoder(decoder_input=di, encoder_output_2D=dummy, encoder_output_raw=dummy,
                                 tgt_mask=causal, tgt_key_padding_mask=key_mask, memory_key_padding_mask=None)
    return logits


_ZERO = ZeroCross()


def text_step(model, opt, di: torch.Tensor, y: torch.Tensor, dec_params: list) -> torch.Tensor:
    """One optimizer step on text alone. The real cross-attention modules go back in place even if the step raises."""
    layers = model.decoder.decoder.layers
    real = [layer.cross_attn for layer in layers]
    try:
        for layer in layers:
            layer.cross_attn = _ZERO
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = text_forward(model, di)
            loss = model.loss(logits.permute(0, 2, 1).contiguous(), y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
    finally:
        for layer, c in zip(layers, real):
            layer.cross_attn = c
    torch.nn.utils.clip_grad_norm_(dec_params, 1.0)
    opt.step()
    return loss.detach()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipe", required=True)
    ap.add_argument("--lines", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--steps", type=int, required=True)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--encoder", default="convnext", choices=["convnext", "musvit"], help="musvit: the pretrained MuSViT ViT-B/16 (data/external/musvit, train/encoder_musvit.py) in place of the ConvNeXt from scratch")
    ap.add_argument("--encoder-lr", type=float, default=2e-5, help="musvit only: learning rate of the pretrained encoder (second parameter group); the rest trains at --lr")
    ap.add_argument("--init-decoder", default=None, help="path to a .pt whose decoder.* tensors initialise the decoder (issue #136); manifest field init_decoder (path, sha256)")
    ap.add_argument("--freeze-decoder-steps", type=int, default=0, help="#142 protect, needs --init-decoder: for the first N steps the decoder tensors that --init-decoder loaded do not train (encoder, projection, cross-attention do); then they train. Manifest field freeze_decoder_steps")
    ap.add_argument("--pretrained-lr", type=float, default=None, help="#142 protect, needs --init-decoder: the loaded decoder tensors get this lr for the whole run (own optimizer group); cross-attention and the rest keep --lr. Manifest field pretrained_lr")
    ap.add_argument("--log-every", type=int, default=100, help="steps between metrics.jsonl rows (100 in every real run; smaller only for smoke tests)")
    ap.add_argument("--ckpt-every", type=int, default=2000)
    ap.add_argument("--keep-every", type=int, default=0, help="N > 0: every N steps copy the fresh last.pt to step_<step>.pt in the run folder (temp + rename); 0 = keep only last.pt. Resume still reads last.pt")
    ap.add_argument("--d-model", type=int, default=256, choices=[256, 384, 512], help="width of encoder output, decoder and pos2D; the manifest records d_model and dim_ff when not 256/256, and predict_smt and ops/decode_cpu.py rebuild the model from them")
    ap.add_argument("--dim-ff", type=int, default=None, help="decoder feed-forward width; default = --d-model")
    ap.add_argument("--out", required=True)
    ap.add_argument("--issue", type=int, default=28)
    ap.add_argument("--group", default="stage1-data-recipe")
    ap.add_argument("--age", default="none", choices=["none", "page", "page+text", "olimpic", "v2"], help="scan-style look of training images (train/degrade.py); v2 replaces the SMT augment")
    ap.add_argument("--age-share", type=float, default=1.0, help="share of training images that get the look (stage 2 part B1)")
    ap.add_argument("--target", default="kern", choices=["kern", "lmx", "both", "kern-lmx", "lmxplus"], help="lmxplus: LMX-plus tokens from the lmxplus field (vocab_lmxplus.json); kern-lmx: kern targets for the first --switch-frac of the steps, then LMX (vocab_both.json); lmx: LMX tokens from the lmx field (recipe source <source>-lmx, vocab_lmx.json); both: kern, <sep>, LMX (same recipe, vocab_both.json)")
    ap.add_argument("--switch-frac", type=float, default=2 / 3, help="kern-lmx only: share of the steps trained on kern targets")
    ap.add_argument("--no-wandb", action="store_true", help="log to files only; recorded in the manifest")
    ap.add_argument("--text-data", default=None, help="text co-training: a train_textdec.py data folder; after every --text-every picture steps one extra decoder-only step on text with cross-attention output zero; manifest field text_cotrain")
    ap.add_argument("--text-every", type=int, default=1, help="--text-data only: picture steps per text step")
    ap.add_argument("--text-batch", type=int, default=16, help="--text-data only: text lines per text step")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    vocab_file = {"kern": VOCAB, "lmx": VOCAB_LMX, "both": VOCAB_BOTH, "kern-lmx": VOCAB_BOTH, "lmxplus": VOCAB_LMXPLUS}[a.target]
    w2i = json.loads(vocab_file.read_text())["w2i"]
    text = TextLines(Path(a.text_data), w2i, vocab_file, a.seed, a.text_batch) if a.text_data else None
    if text:
        if a.text_every < 1:
            sys.exit("--text-every must be >= 1")
        text.record["every"] = a.text_every
        print(f"text co-training: {text.record['train_lines']} text lines from {a.text_data}, batch {a.text_batch}, one text step per {a.text_every} picture steps", flush=True)
    selected = select(a.recipe, a.lines)
    needs = ("kern", "lmx") if a.target == "kern-lmx" else (a.target,)   # kern-lmx trains on both, so a line must fit both
    rows = [r for r in selected if all(len(row_tokens(r, t)) + 2 <= MAX_LEN for t in needs)]
    print(f"{len(selected) - len(rows)} of {len(selected)} lines over {MAX_LEN} tokens (incl. bos/eos), dropped", flush=True)
    if len(rows) < a.lines * 0.99:
        sys.exit(f"{a.lines - len(rows)} of {a.lines} lines longer than {MAX_LEN} tokens: too many dropped")
    if a.age != "none":
        c, n = damage_report(rows, (a.age, a.age_share))
        print(f"damage check: --age {a.age} --age-share {a.age_share}: {c} of {n} sample pictures differ from clean (share {a.age_share} expects about {round(n * a.age_share)})", flush=True)
        if a.age == "v2":
            pages, patches = paper_sources()
            print(f"damage check: v2 paper: {len(pages)} whole pages ($OMR_PAPER_PAGES), {len(patches)} margin patches ($OMR_PAPER_BG); none = procedural paper", flush=True)
    torch.manual_seed(a.seed)
    dims = {"d_model": a.d_model, "dim_ff": a.dim_ff or a.d_model}
    model = model_for(w2i, encoder=a.encoder, **dims).cuda()
    init_dec = init_decoder(model, a.init_decoder) if a.init_decoder else None
    if (a.freeze_decoder_steps or a.pretrained_lr is not None) and not init_dec:
        sys.exit("--freeze-decoder-steps / --pretrained-lr need --init-decoder: they act on the tensors it loaded")
    protected = protected_params(model, init_dec) if init_dec else []
    groups = musvit_param_groups(model, a.lr, a.encoder_lr) if a.encoder == "musvit" else [{"params": list(model.parameters()), "lr": a.lr}]
    if a.pretrained_lr is not None:
        groups = split_pretrained_group(groups, protected, a.pretrained_lr)
    opt = torch.optim.AdamW(groups, lr=a.lr, weight_decay=0.01)
    for i, g in enumerate(opt.param_groups):
        print(f"optimizer group {i}: {len(g['params'])} tensors, {sum(p.numel() for p in g['params'])} parameters, lr {g['lr']}, weight_decay {g['weight_decay']}", flush=True)
    protect = {"freeze_decoder_steps": a.freeze_decoder_steps, "pretrained_lr": a.pretrained_lr,
               "protected_tensors": len(protected), "protected_params": sum(p.numel() for _, p in protected)} if protected and (a.freeze_decoder_steps or a.pretrained_lr is not None) else None
    man_path, ck_path = out / "manifest.json", out / "last.pt"
    man = {"issue": a.issue, "recipe": a.recipe, "lines": a.lines, "lines_used": len(rows), "target": a.target, "switch_step": round(a.steps * a.switch_frac) if a.target == "kern-lmx" else None, "seed": a.seed,
           "steps": a.steps, "batch": a.batch, "lr": a.lr, "encoder": a.encoder, "encoder_lr": a.encoder_lr if a.encoder == "musvit" else None, "encoder_frozen": a.encoder == "musvit" and a.encoder_lr == 0, "init_decoder": init_dec, "protect": protect, "height": HEIGHT, "max_len": MAX_LEN,
           "params": sum(p.numel() for p in model.parameters()),
           **(dims if dims != {"d_model": 256, "dim_ff": 256} else {}),   # absent = 256/256 (every run before 2026-11-30)
           **code_identity(), "smt_commit": "20d8240",
            "hardware": torch.cuda.get_device_name(), "host": os.uname().nodename,
           "job": os.environ.get("SLURM_JOB_ID") or os.environ.get("OMR_JOB", ""),
           "data_ids_sha": __import__("hashlib").sha256("\n".join(r["id"] for r in rows).encode()).hexdigest(),
           "age": a.age, "age_share": a.age_share if a.age != "none" else 0.0,
           "wandb": "off" if a.no_wandb else "on", "step": 0, "target_tokens": 0, "images": 0, "gpu_hours": 0.0, "flop_sample": [], "status": "running"}
    if text:   # flops counts picture steps only; text_steps and text_tokens count the extra text steps
        man |= {"text_cotrain": text.record, "text_steps": 0, "text_tokens": 0}
    if ck_path.exists():
        saved_text = json.loads(man_path.read_text()).get("text_cotrain")
        if saved_text != (text.record if text else None):
            sys.exit(f"resume: saved text_cotrain {saved_text} differs from this command line; refusing")
        ck = torch.load(ck_path, map_location="cuda", weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        from height_guard import check_height
        check_height(out, HEIGHT)   # a resume must train at the height of the first segment (11-25: S2 lost 70,000 steps to a 384 -> 256 resume)
        saved = json.loads(man_path.read_text())
        man = saved | {"status": "running", "job": man["job"], "steps": a.steps, "resumed_at": saved.get("resumed_at", []) + [saved["step"]],
                                                                                    "segments": saved.get("segments", []) + [{"job": os.environ.get("OMR_JOB"), "from_step": saved["step"], "gpu_hours_before": saved["gpu_hours"]}]}   # steps = target of THIS command (beat1.s512k said 256000 at step 512000); gpu_hours stays cumulative over the whole lineage, `segments` says how many hours were already in the manifest when each job started (hours_inherited = segments[0].gpu_hours_before when the run dir was copied from another run), so the hours of THIS run are gpu_hours minus that
        if man.get("switch_step") != (round(a.steps * a.switch_frac) if a.target == "kern-lmx" else None):
            sys.exit(f"resume: saved switch_step {man.get('switch_step')} differs from this command line; refusing")
        if man.get("protect") != protect:
            sys.exit(f"resume: saved protect settings {man.get('protect')} differ from this command line {protect}; refusing")
        print("resumed at step", man["step"], flush=True)
    if a.freeze_decoder_steps and man["step"] < a.freeze_decoder_steps:
        set_protected_frozen(protected, True, man["step"])   # a resume before step N comes back frozen; at or after N it stays trainable
    log = open(out / "metrics.jsonl", "a")
    track = tracking.start(out, {k: v for k, v in man.items() if k != "flop_sample"}, a.group, off=a.no_wandb)
    t0, step = time.time(), man["step"]
    model.train()
    loader = torch.utils.data.DataLoader(StepBatches(rows, w2i, a.seed, a.batch, (a.age, a.age_share), a.target, round(a.steps * a.switch_frac)), batch_size=None,
                                         sampler=range(step, a.steps), num_workers=WORKERS, prefetch_factor=4,
                                         pin_memory=True, persistent_workers=False)
    dec_params = [p for n, p in model.named_parameters() if n.startswith("decoder.")]
    text_sum, text_n, text_loss, text_checked = torch.zeros((), device="cuda"), 0, None, False
    for x, di, y in loader:
        if a.freeze_decoder_steps and step == a.freeze_decoder_steps:
            set_protected_frozen(protected, False, step)   # steps 1..N ran frozen; step N+1 is the first that updates them
        x, di, y = x.cuda(non_blocking=True), di.cuda(), y.cuda()
        sampling = len(man["flop_sample"]) < FLOP_SAMPLE
        with FlopCounterMode(display=False) if sampling else torch.enable_grad() as fc:
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = model(encoder_input=x, decoder_input=di, labels=y).loss
            opt.zero_grad(set_to_none=True)
            loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        ntok = int((y != w2i["<pad>"]).sum())
        if sampling:
            man["flop_sample"].append([fc.get_total_flops(), ntok])
        step += 1
        man["step"], man["target_tokens"], man["images"] = step, man["target_tokens"] + ntok, man["images"] + len(x)
        if text and step % a.text_every == 0:
            tdi, ty = text.batch(step // a.text_every - 1)
            tdi, ty = tdi.cuda(non_blocking=True), ty.cuda(non_blocking=True)
            text_loss = text_step(model, opt, tdi, ty, dec_params)
            if not text_checked:   # proof line, once per job: the text step reached only decoder tensors
                text_checked = True
                other = [n for n, p in model.named_parameters() if p.grad is not None and not n.startswith("decoder.")]
                cross = sum(p.grad is not None for n, p in model.named_parameters() if ".cross_attn." in n)
                print(f"text step check: {sum(p.grad is not None for p in dec_params)} decoder tensors with a gradient, {cross} cross-attention, {len(other)} outside the decoder {other[:3]}", flush=True)
            text_sum += text_loss
            text_n += 1
            man["text_steps"] += 1
            man["text_tokens"] += int((ty != w2i["<pad>"]).sum())
        if step % a.log_every == 0:
            row = {"step": step, "loss": loss.item(), "t": time.time()}
            if text:
                row |= {"text_loss": text_loss.item() if text_loss is not None else None,
                        "text_loss_mean": (text_sum / max(text_n, 1)).item() if text_n else None, "text_steps": man["text_steps"]}
                text_sum, text_n = torch.zeros((), device="cuda"), 0
            log.write(json.dumps(row) + "\n")
            log.flush()
            track.log(step, loss=loss.item(), target_tokens=man["target_tokens"], images=man["images"])
        if step % a.ckpt_every == 0 or step == a.steps:
            man["gpu_hours"] += (time.time() - t0) / 3600
            t0 = time.time()
            f, t = map(sum, zip(*man["flop_sample"]))
            man["flops"] = f / t * man["target_tokens"]   # read by train/decide.py budget_audit
            man["flops_method"] = f"FlopCounterMode fwd+bwd on the first {FLOP_SAMPLE} steps, per target token, x all target tokens"
            save(ck_path, {"model": model.state_dict(), "opt": opt.state_dict(), "w2i": w2i, "step": step})
            save(man_path, man)
            if a.keep_every and step % a.keep_every == 0:
                tmp = out / f".step_{step}.pt.tmp"
                shutil.copyfile(ck_path, tmp)
                os.replace(tmp, out / f"step_{step}.pt")
            print(f"step {step} loss {loss.item():.4f}" + (f" text_loss {text_loss.item():.4f} text_steps {man['text_steps']}" if text_loss is not None else "") + f" gpu_h {man['gpu_hours']:.3f} peak_gpu_gb {torch.cuda.max_memory_allocated() / 2**30:.2f}", flush=True)
    man["status"] = "done"
    save(man_path, man)
    track.finish()


if __name__ == "__main__":
    main()
