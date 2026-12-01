"""GRPO fine-tuning of a saved SMT with verifiable rewards (issue #138, arms B and C).

Per step: B training pictures (the same recipe, damage and line order as train_smt.StepBatches), G answers sampled per picture,
each answer scored by train/lmx_rewards.reward, advantages normalised inside each picture's group, then one on-policy update of
    loss = -mean_tokens(A * log p(answer))  +  beta * KL(model || frozen start, k3 estimator per token)  +  alpha * CE(true score)
One update per batch of samples, so the PPO ratio is 1 and no clipping is needed. Dropout is off throughout (eval mode), so the
log-probabilities of the update are those of the policy that sampled.

Arms:  --arm B   reward = -ned_tok(answer, truth)                       (truth only)
       --arm C   reward = -ned_tok - 0.05 * bar_frac - 0.05 * [tie rule]  (lmx_rewards.PILOT_WEIGHTS)
Arm A (the control) is the recipe itself continued: copy the start run folder and resume train/train_smt.py with more --steps,
for the same GPU time as B and C: train/grpo_arm_a.py reads the GPU-hours of the finished B and C runs and the start run's own
supervised step rate and prints the --steps and the command (and writes arm_a_plan.json into A's folder). For a hero start, A is
the hero run's own kept checkpoint at the same GPU time (the same script names it). The second control is beam 8 + bar-sum
reranking of the start model (train/grpo_gate.py, row beam:rules:bar): C has to beat both at greedy decode.

Logged every step to <out>/metrics.jsonl: mean reward, ned_tok, finished share, share of groups with zero advantage, KL, CE, the rate
of every rule (penalised or not) on the samples, and every count of lmx_rewards.COUNTS (tokens, bars, notes, rests, whole-bar rests,
tuplet words, ties, slurs, accidentals) of the answers against the true scores, plus the share of answers whose staves differ from
the true score's; logp_gap = mean |log p at sampling - log p in the update| per token (bf16 KV-cache sampling against the
teacher-forced pass; no importance ratio is applied). Every --eval-every steps the greedy answers of --heldout training lines are
scored the same way (kind "heldout"; synthetic pictures: it shows drift and rule rates, never the verdict, which comes from the
OLiMPiC scanned tuning decode only).
Stops by itself when KL > --kill-kl, or when a held-out count of --drift-counts (notes, rests, ties) moves more than --max-drift
(5%) away from its step-0 value (the start model), counts under --drift-min-count at step 0 excepted.

Start models: any train_smt LMX or LMX-plus run. The model is rebuilt from the start run's manifest (fields encoder, d_model, dim_ff,
as predict_smt.run_encoder/run_dims), so the hero runs (MuSViT encoder, LMX-plus, #140) load as well as round C.
Those need main from PR #139 on (model_for(encoder=...), row_tokens("lmxplus")); on an older tree the script refuses.
--encoder-lr sets the encoder's learning rate apart from the decoder's (0 freezes the encoder).

The output folder looks like a train_smt run (last.pt with model/opt/w2i/step, manifest.json with target, height, encoder, d_model,
dim_ff), so train/predict_smt.py decode/convert and ops/score_manifest.py work on it unchanged.

usage: python train/grpo_smt.py --init data/models/linz_runs/beat3.agerender.s1 --arm C --seed 1 --steps 2000 --out runs/hack.138.grpo.C.s1
       python train/grpo_smt.py --init <hero run> --init-ckpt step_256000.pt --arm C --seed 0 ... (a hero start at its 256k weights)
"""
import argparse
import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "train")]
from lmx_rewards import COUNTS, PILOT_WEIGHTS, RULES, check, reward   # noqa: E402
from sample_decode import sample   # noqa: E402

ARMS = {"B": {}, "C": PILOT_WEIGHTS}
TARGETS = {"lmx": "lmx", "lmxplus": "lmxplus"}   # target -> field of a data row holding its text


def model_kwargs(man: dict) -> dict:
    """train_smt.model_for arguments that rebuild a run's model from its manifest: nothing for a stock run (ConvNeXt, width 256), so
    main's model_for works; encoder/pretrained/d_model/dim_ff for MuSViT and wider runs (pretrained=False: the weights are loaded next)."""
    kw = {}
    if man.get("encoder", "convnext") != "convnext":
        kw.update(encoder=man["encoder"], pretrained=False)
    if man.get("d_model", 256) != 256 or man.get("dim_ff", 256) != 256:
        kw.update(d_model=man.get("d_model", 256), dim_ff=man.get("dim_ff", 256))
    return kw


def build_model(model_for, w2i: dict, man: dict):
    kw = model_kwargs(man)
    try:
        return model_for(w2i, **kw)
    except TypeError as e:
        sys.exit(f"this tree's train_smt.model_for cannot build the start model ({kw}): {e}. Run from main with PR #139 (MuSViT, --d-model) or later.")
CODE_FILES = ("train/grpo_smt.py", "train/lmx_rewards.py", "train/sample_decode.py", "train/fast_decode.py", "train/train_smt.py",
              "train/degrade.py", "train/encoder_musvit.py", "train/vocab_lmx.json", "train/vocab_lmxplus.json", "eval/harness.py")


def group_advantages(rewards: torch.Tensor, g: int, eps: float = 1e-4) -> torch.Tensor:
    """rewards (B*G,) in picture order -> (r - group mean) / (group std + eps); a group whose answers all score the same gets 0."""
    r = rewards.view(-1, g)
    std = r.std(1, keepdim=True, unbiased=False)
    return ((r - r.mean(1, keepdim=True)) / (std + eps) * (std > 1e-8)).view(-1)


def token_logprobs(model, enc, seq: torch.Tensor) -> torch.Tensor:
    """log p of every token after <bos>: seq (N, T) -> (N, T-1), from one teacher-forced pass of the decoder over enc (N, ...)."""
    logits = model.forward_decoder(enc, seq[:, :-1]).logits.float()
    return torch.log_softmax(logits, -1).gather(2, seq[:, 1:, None])[:, :, 0]


def answer_mask(seq: torch.Tensor, eos: int) -> torch.Tensor:
    """1 for every generated token up to and including the first <eos>, 0 after it: (N, T) -> (N, T-1)."""
    gen = seq[:, 1:]
    after = (gen == eos).long().cumsum(1) - (gen == eos).long()   # >0 strictly after the first <eos>
    return (after == 0).float()


def grpo_loss(model, ref, enc, enc_ref, seq, adv, eos, beta):
    """Policy-gradient term and KL to the frozen start model, both averaged over all answer tokens of the batch."""
    lp = token_logprobs(model, enc, seq)
    mask = answer_mask(seq, eos)
    with torch.no_grad():
        lp_ref = token_logprobs(ref, enc_ref, seq)
    d = lp_ref - lp
    kl = (torch.exp(d) - d - 1) * mask   # k3 estimator, >= 0, unbiased for KL(model || ref) under the model's samples
    n = mask.sum().clamp(min=1)
    pg = -(adv[:, None] * lp * mask).sum() / n
    return pg + beta * kl.sum() / n, pg.detach(), (kl.sum() / n).detach(), (lp * mask).sum(1).detach()


def texts(seq: torch.Tensor, i2w: dict) -> list[str]:
    out = []
    for s in seq.tolist():
        toks = [i2w[t] for t in s[1:]]
        toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
        out.append(" ".join(t for t in toks if t not in ("<pad>", "<bos>")))
    return out


def score_answers(answers, truths, finished, weights):
    rs, infos = [], []
    for a, t, f in zip(answers, truths, finished):
        r, info = reward(a, t, bool(f), weights)
        rs.append(r)
        infos.append(info)
    return rs, infos


def summary(infos, truths, prefix=""):
    """Rule rates, ned_tok, every count of lmx_rewards.COUNTS against the true scores (<name>_ratio, e.g. notes_ratio, ties_ratio,
    tokens_ratio) and the share of answers whose set of staves differs from the true score's (staffs_mismatch). The cheapest way to
    satisfy the rules is to delete notes or ties, add rests, drop a staff or shorten the line: these ratios moving away from their
    step-0 value (the start model) is the cheating signal (#145 review)."""
    gt = [check(t) for t in truths]
    return {**{f"{prefix}rate_{k}": float(np.mean([bool(i[k]) for i in infos])) for k in RULES},
            f"{prefix}bar_frac": float(np.mean([i["bar_frac"] for i in infos])),
            f"{prefix}ned_tok": float(np.mean([i["ned_tok"] for i in infos])),
            f"{prefix}staffs_mismatch": float(np.mean([i["staffs"] != x["staffs"] for i, x in zip(infos, gt)])),
            **{f"{prefix}{k[2:]}_ratio": ratio(sum(i[k] for i in infos), sum(x[k] for x in gt)) for k in COUNTS},
            **{f"{prefix}{k}": int(sum(i[k] for i in infos)) for k in COUNTS}}


def drift(start: dict, now: dict, counts=("notes", "rests", "ties"), max_drift: float = 0.05, min_count: int = 20, prefix: str = "heldout_"):
    """Counts that moved more than max_drift (relative) from the start model's held-out answers: [(name, start, now)]. Counts under
    min_count at the start are too small to judge and skipped."""
    out = []
    for c in counts:
        a, b = start.get(f"{prefix}n_{c}"), now.get(f"{prefix}n_{c}")
        if a is not None and b is not None and a >= min_count and abs(b - a) / a > max_drift:
            out.append((c, a, b))
    return out


def ratio(a, b):
    """a / b, or None when the true scores hold none of that thing (a 0 there would read as "all deleted")."""
    return float(a / b) if b else None


def fmt(x):
    return "-" if x is None else f"{x:.3f}"


def code_identity() -> dict:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", *CODE_FILES], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    return {"code_commit": commit, "code_dirty": dirty,
            "code_md5": {f: hashlib.md5((ROOT / f).read_bytes()).hexdigest() for f in CODE_FILES if (ROOT / f).exists()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", type=Path, required=True, help="saved SMT run folder (manifest.json + weights) to start from")
    ap.add_argument("--init-ckpt", default="last.pt", help="weights file inside --init, e.g. step_256000.pt of a hero run kept with --keep-every")
    ap.add_argument("--arm", choices=sorted(ARMS), required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--steps", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pictures", type=int, default=8, help="pictures per step (B); 8 x G=8 is the size the run plan times")
    ap.add_argument("--g", type=int, default=8, help="answers sampled per picture (G)")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=3e-6)
    ap.add_argument("--encoder-lr", type=float, default=None, help="learning rate of model.encoder (default: --lr; 0 freezes the encoder)")
    ap.add_argument("--beta", type=float, default=0.02, help="weight of the KL to the frozen start model")
    ap.add_argument("--alpha", type=float, default=0.5, help="weight of the supervised CE on the true score")
    ap.add_argument("--heldout", type=int, default=64)
    ap.add_argument("--weights", default="", help="arm C only: override the rule penalties, e.g. bar_sum=0.1,tie_pitch=0.025 (default lmx_rewards.PILOT_WEIGHTS)")
    ap.add_argument("--fresh", default="", help="comma list of sources: train on THEIR lines the start model never saw (ids not in its recipe selection, nor in the "
                    "held-out check). The start has memorised its own lines (sampled NED 0.004, 68%% of groups with equal rewards).")
    ap.add_argument("--eval-every", type=int, default=100)
    ap.add_argument("--ckpt-every", type=int, default=200)
    ap.add_argument("--kill-kl", type=float, default=0.5)
    ap.add_argument("--max-drift", type=float, default=0.05, help="stop when a held-out count moves more than this (relative) from step 0")
    ap.add_argument("--drift-counts", default="notes,rests,ties", help="held-out counts watched by --max-drift")
    ap.add_argument("--drift-min-count", type=int, default=20, help="counts smaller than this at step 0 are not watched")
    ap.add_argument("--max-gpu-hours", type=float, default=0.0, help="stop cleanly after this many GPU-hours (0 = no limit)")
    ap.add_argument("--issue", type=int, default=138)
    ap.add_argument("--device", default="cuda", help="cuda for runs; cpu only for a smoke test of the loop (no autocast, very slow)")
    a = ap.parse_args()
    if a.weights:
        if a.arm != "C":
            sys.exit("--weights only for arm C")
        ARMS["C"] = {k: float(v) for k, v in (kv.split("=") for kv in a.weights.split(","))}
    dev = a.device
    cuda = dev.startswith("cuda")

    def amp():
        return torch.autocast("cuda", dtype=torch.bfloat16, enabled=cuda)

    def sync():
        if cuda:
            torch.cuda.synchronize()

    from train_smt import HEIGHT, MAX_LEN, WORKERS, StepBatches, load_image, model_for, row_tokens, save, select
    init_man = json.loads((a.init / "manifest.json").read_text())
    target = init_man.get("target")
    if target not in TARGETS or int(init_man.get("height", 256)) != HEIGHT:
        sys.exit(f"{a.init}: target {target} height {init_man.get('height')}; GRPO needs an LMX or LMX-plus model at height {HEIGHT}")
    field = TARGETS[target]
    recipe, n_lines, age = init_man["recipe"], init_man["lines"], (init_man.get("age", "none"), init_man.get("age_share", 1.0) or 1.0)
    rows = [r for r in select(recipe, n_lines) if len(row_tokens(r, target)) + 2 <= MAX_LEN]
    if row_tokens(rows[0], target) != rows[0][field].split():   # main's row_tokens has no lmxplus branch and would hand back LMX silently
        sys.exit(f"this tree's train_smt.row_tokens does not read the {field} field; run from main with PR #139 (LMX-plus) or later")
    data_sha = hashlib.sha256("\n".join(r["id"] for r in rows).encode()).hexdigest()
    if data_sha != init_man.get("data_ids_sha"):
        sys.exit(f"the lines selected now ({data_sha[:12]}) are not the start model's training lines ({str(init_man.get('data_ids_sha'))[:12]})")
    first = recipe.split(",")[0].split(":")[0]   # held-out: the next lines of the first source's seeded order, never trained on
    seen = {r["id"] for r in rows}
    n_first = sum(r["source"] == first for r in rows)
    try:
        heldout = [r for r in select(f"{first}:1", n_first + a.heldout) if r["id"] not in seen
                   and len(row_tokens(r, target)) + 2 <= MAX_LEN][: a.heldout]
    except SystemExit:   # the start model trained on every line of its first source (the hero runs use all lines): none is unseen
        heldout = []
    heldout_kind = "unseen"
    if len(heldout) < a.heldout:   # fall back to seen lines: still shows note-count drift and rule rates, not generalisation
        heldout, heldout_kind = rows[-a.heldout:], "seen"
    print(f"held-out check: {len(heldout)} {heldout_kind} training lines", flush=True)

    train_rows = rows
    if a.fresh:   # same pool rules as train_smt.select (leak exclusions, sorted by id), minus every line the start model trained on or the held-out check uses
        import random
        from train_smt import DATASETS, excluded
        banned = seen | {r["id"] for r in heldout}
        train_rows = []
        for src in a.fresh.split(","):
            skip = excluded(src.removesuffix("-lmx"))
            pool = sorted((r for r in map(json.loads, open(DATASETS / src / "train.jsonl")) if r["id"] not in skip and r["id"] not in banned), key=lambda r: r["id"])
            train_rows += [{**r, "source": src} for r in pool if len(row_tokens(r, target)) + 2 <= MAX_LEN]
        random.Random(a.seed).shuffle(train_rows)
        print(f"fresh lines: {len(train_rows)} from {a.fresh}", flush=True)
        if not train_rows:
            sys.exit("--fresh: no unseen lines")
    a.out.mkdir(parents=True, exist_ok=True)
    ck_path, man_path = a.out / "last.pt", a.out / "manifest.json"
    start_bytes = (a.init / a.init_ckpt).read_bytes()   # read once: md5 and weights come from the same bytes even if a running job replaces the file
    start = torch.load(io.BytesIO(start_bytes), map_location=dev, weights_only=False)
    start_md5 = hashlib.md5(start_bytes).hexdigest()
    del start_bytes
    w2i = start["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    eos = w2i["<eos>"]
    torch.manual_seed(a.seed)
    model = build_model(model_for, w2i, init_man).to(dev)
    model.load_state_dict(start["model"])
    init_step = start.get("step")
    del start   # the start checkpoint also holds its optimizer state (about 1 GB for the 94M hero model): not needed on the card
    ref = copy.deepcopy(model).eval().requires_grad_(False)
    enc_lr = a.lr if a.encoder_lr is None else a.encoder_lr
    enc_params = list(model.encoder.parameters())
    enc_ids = {id(p) for p in enc_params}
    groups = [{"params": [p for p in model.parameters() if id(p) not in enc_ids], "lr": a.lr}]
    if enc_lr > 0:
        groups.append({"params": enc_params, "lr": enc_lr})
    else:   # frozen encoder: no gradient, no optimizer group
        for p in enc_params:
            p.requires_grad_(False)
    opt = torch.optim.AdamW(groups, weight_decay=0.0)
    man = {"issue": a.issue, "kind": "grpo", "arm": a.arm, "weights": ARMS[a.arm], "fresh": a.fresh, "fresh_lines": len(train_rows) if a.fresh else 0, "init": str(a.init), "init_ckpt": a.init_ckpt, "init_step": init_step,
           "init_md5": start_md5, "recipe": recipe, "lines": n_lines, "target": target,
           **{k: init_man[k] for k in ("encoder", "d_model", "dim_ff") if k in init_man}, "encoder_lr": enc_lr, "heldout_kind": heldout_kind,
           "height": HEIGHT, "max_len": MAX_LEN, "age": age[0], "age_share": age[1], "data_ids_sha": data_sha, "seed": a.seed,
           "steps": a.steps, "pictures": a.pictures, "g": a.g, "temperature": a.temperature, "lr": a.lr, "beta": a.beta, "alpha": a.alpha,
           "max_drift": a.max_drift, "drift_counts": a.drift_counts, "drift_min_count": a.drift_min_count,
           **code_identity(), "hardware": torch.cuda.get_device_name() if cuda else "cpu", "host": os.uname().nodename,
           "job": os.environ.get("SLURM_JOB_ID") or os.environ.get("OMR_JOB", ""), "step": 0, "gpu_hours": 0.0, "status": "running"}
    if ck_path.exists():
        ck = torch.load(ck_path, map_location=dev, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        saved = json.loads(man_path.read_text())
        if saved["arm"] != a.arm or saved["seed"] != a.seed or saved["init_md5"] != man["init_md5"]:
            sys.exit("resume: arm, seed or start model differ from the saved run; refusing")
        man = saved | {"status": "running", "steps": a.steps, "resumed_at": saved.get("resumed_at", []) + [saved["step"]]}
        print("resumed at step", man["step"], flush=True)
    log = open(a.out / "metrics.jsonl", "a")
    model.eval()   # dropout off: the update's log-probabilities are those of the sampling policy
    gen = torch.Generator(device=dev)

    def heldout_eval(step):
        texts_out, fins, truths = [], [], []
        with torch.no_grad():
            for b in range(0, len(heldout), 16):
                chunk = heldout[b:b + 16]
                imgs = [load_image(r["image"]) for r in chunk]
                x = torch.ones(len(chunk), 1, HEIGHT, max(i.shape[1] for i in imgs))
                for i, im in enumerate(imgs):
                    x[i, 0, :, : im.shape[1]] = torch.from_numpy(im / 255.0).float()
                with amp():
                    seq, fin, _ = sample(model, model.forward_encoder(x.to(dev)), w2i, MAX_LEN, temperature=0)
                texts_out += texts(seq, i2w)
                fins += fin.tolist()
                truths += [r[field] for r in chunk]
        _, infos = score_answers(texts_out, truths, fins, ARMS[a.arm])
        row = {"kind": "heldout", "step": step, "finished": float(np.mean(fins)), **summary(infos, truths, "heldout_")}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(json.dumps(row), flush=True)
        return row

    step = man["step"]
    if step == 0:
        man["heldout_start"] = heldout_eval(0)   # the start model's held-out answers: the reference of the drift stop (kept for resumes)
    watched = [c.strip() for c in a.drift_counts.split(",") if c.strip()]

    def drift_stop(row):
        moved = drift(man["heldout_start"], row, watched, a.max_drift, a.drift_min_count)
        return "; ".join(f"held-out {c} {x} -> {y}" for c, x, y in moved)
    loader = torch.utils.data.DataLoader(StepBatches(train_rows, w2i, a.seed, a.pictures, age, target), batch_size=None,
                                         sampler=range(step, a.steps), num_workers=WORKERS, prefetch_factor=4, pin_memory=cuda)
    t0 = time.time()
    for x, di, y in loader:
        t_step = time.time()
        x, di, y = x.to(dev, non_blocking=True), di.to(dev), y.to(dev)
        truths = texts(torch.cat([di[:, :1], y], 1), i2w)
        gen.manual_seed(a.seed * 1_000_003 + step)
        with torch.no_grad(), amp():
            enc0 = model.forward_encoder(x)
            seq, fin, logp_sample = sample(model, enc0.repeat_interleave(a.g, 0), w2i, MAX_LEN, temperature=a.temperature, generator=gen)
            enc_ref = ref.forward_encoder(x).repeat_interleave(a.g, 0)
        sync()
        t_sampled = time.time()
        answers = texts(seq, i2w)
        rep_truths = [t for t in truths for _ in range(a.g)]
        rs, infos = score_answers(answers, rep_truths, fin.tolist(), ARMS[a.arm])
        r = torch.tensor(rs, device=dev)
        adv = group_advantages(r, a.g)
        with amp():
            enc = model.forward_encoder(x)
            loss, pg, kl, logp_update = grpo_loss(model, ref, enc.repeat_interleave(a.g, 0), enc_ref, seq, adv, eos, a.beta)
            ce = torch.nn.functional.cross_entropy(model.forward_decoder(enc, di).logits.float().permute(0, 2, 1), y, ignore_index=w2i["<pad>"])
            loss = loss + a.alpha * ce
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sync()
        step += 1
        man["step"] = step
        row = {"kind": "train", "step": step, "t": time.time(), "sec_sample": t_sampled - t_step, "sec_step": time.time() - t_step,
               "answer_tokens": int(answer_mask(seq, eos).sum()),
               "logp_gap": float(((logp_sample.float() - logp_update.float()).abs().sum() / answer_mask(seq, eos).sum().clamp(min=1))), "reward": float(r.mean()), "pg": float(pg), "kl": float(kl), "ce": float(ce.detach()),
               "finished": float(fin.float().mean()), "zero_adv_groups": float((adv.view(-1, a.g).abs().sum(1) == 0).float().mean()),
               **summary(infos, rep_truths)}
        log.write(json.dumps(row) + "\n")
        if step % 10 == 0 or step <= 10:   # every one of the first 10 steps: the step time the run plan asks for
            log.flush()
            print(f"step {step} {row['sec_step']:.1f}s (sampling {row['sec_sample']:.1f}s) reward {row['reward']:.4f} ned_tok {row['ned_tok']:.4f} "
                  f"kl {row['kl']:.4f} ce {row['ce']:.4f} bar {row['rate_bar_sum']:.3f} tie {row['rate_tie_pitch']:.3f} "
                  f"notes {fmt(row['notes_ratio'])} rests {fmt(row['rests_ratio'])} ties {fmt(row['ties_ratio'])} tuplets {fmt(row['tuplets_ratio'])} "
                  f"length {fmt(row['tokens_ratio'])} logp_gap {row['logp_gap']:.4f}", flush=True)
        drifted = drift_stop(heldout_eval(step)) if step % a.eval_every == 0 else ""
        hours = man["gpu_hours"] + (time.time() - t0) / 3600
        stop = row["kl"] > a.kill_kl or bool(drifted) or (a.max_gpu_hours and hours >= a.max_gpu_hours)
        if step % a.ckpt_every == 0 or step == a.steps or stop:
            man["gpu_hours"], t0 = hours, time.time()
            save(ck_path, {"model": model.state_dict(), "opt": opt.state_dict(), "w2i": w2i, "step": step})
            save(man_path, man)
        if stop:
            man["status"] = (f"stopped: kl {row['kl']:.3f} > {a.kill_kl}" if row["kl"] > a.kill_kl
                             else f"stopped: {drifted} (more than {a.max_drift:.0%})" if drifted else f"stopped: {a.max_gpu_hours} GPU-hours")
            save(man_path, man)
            print(man["status"], flush=True)
            return
    heldout_eval(step)
    man["status"] = "done"
    save(man_path, man)


if __name__ == "__main__":
    main()
