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
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    w2i = json.loads({"kern": VOCAB, "lmx": VOCAB_LMX, "both": VOCAB_BOTH, "kern-lmx": VOCAB_BOTH, "lmxplus": VOCAB_LMXPLUS}[a.target].read_text())["w2i"]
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
    opt = torch.optim.AdamW(musvit_param_groups(model, a.lr, a.encoder_lr) if a.encoder == "musvit" else model.parameters(), lr=a.lr, weight_decay=0.01)
    man_path, ck_path = out / "manifest.json", out / "last.pt"
    man = {"issue": a.issue, "recipe": a.recipe, "lines": a.lines, "lines_used": len(rows), "target": a.target, "switch_step": round(a.steps * a.switch_frac) if a.target == "kern-lmx" else None, "seed": a.seed,
           "steps": a.steps, "batch": a.batch, "lr": a.lr, "encoder": a.encoder, "encoder_lr": a.encoder_lr if a.encoder == "musvit" else None, "encoder_frozen": a.encoder == "musvit" and a.encoder_lr == 0, "init_decoder": init_dec, "height": HEIGHT, "max_len": MAX_LEN,
           "params": sum(p.numel() for p in model.parameters()),
           **(dims if dims != {"d_model": 256, "dim_ff": 256} else {}),   # absent = 256/256 (every run before 2026-11-30)
           **code_identity(), "smt_commit": "20d8240",
            "hardware": torch.cuda.get_device_name(), "host": os.uname().nodename,
           "job": os.environ.get("SLURM_JOB_ID") or os.environ.get("OMR_JOB", ""),
           "data_ids_sha": __import__("hashlib").sha256("\n".join(r["id"] for r in rows).encode()).hexdigest(),
           "age": a.age, "age_share": a.age_share if a.age != "none" else 0.0,
           "wandb": "off" if a.no_wandb else "on", "step": 0, "target_tokens": 0, "images": 0, "gpu_hours": 0.0, "flop_sample": [], "status": "running"}
    if ck_path.exists():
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
        print("resumed at step", man["step"], flush=True)
    log = open(out / "metrics.jsonl", "a")
    track = tracking.start(out, {k: v for k, v in man.items() if k != "flop_sample"}, a.group, off=a.no_wandb)
    t0, step = time.time(), man["step"]
    model.train()
    loader = torch.utils.data.DataLoader(StepBatches(rows, w2i, a.seed, a.batch, (a.age, a.age_share), a.target, round(a.steps * a.switch_frac)), batch_size=None,
                                         sampler=range(step, a.steps), num_workers=WORKERS, prefetch_factor=4,
                                         pin_memory=True, persistent_workers=False)
    for x, di, y in loader:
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
        if step % a.log_every == 0:
            log.write(json.dumps({"step": step, "loss": loss.item(), "t": time.time()}) + "\n")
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
            print(f"step {step} loss {loss.item():.4f} gpu_h {man['gpu_hours']:.3f} peak_gpu_gb {torch.cuda.max_memory_allocated() / 2**30:.2f}", flush=True)
    man["status"] = "done"
    save(man_path, man)
    track.finish()


if __name__ == "__main__":
    main()
