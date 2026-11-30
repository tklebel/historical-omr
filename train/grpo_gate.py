"""Gate 2 of issue #138, and the reranking control of its pilot: is there anything for GRPO to learn, and do the rules point to it?
No training.

Step 1 (GPU) `sample`: for every line of a tier, from a saved SMT, write to <run>/pred/<eval_set>.<tier>.gate<G>[.beam<K>].jsonl
    (one row per line: page_id, cands [{kind, lmx, finished, logp}]):
      kind greedy  the normal answer (fast_decode.greedy)
      kind sample  G answers sampled at --temperature (sample_decode.sample)
      kind beam    with --beam K: the K final hypotheses of beam search (beam_decode.beam_candidates), best beam score first
    Pictures are decoded in width order, as predict_smt.decode does. The file names have no plain <tier>.jsonl form, so
    predict_smt.score() never reads them.
Step 2 (CPU) `pick`: converts every candidate to MusicXML, scores every candidate against the true score with the frozen scorer's
    comparison (musicdiff + eval.harness._parse_csv, as ops/score_manifest.py; an unconvertible candidate gets harness.PLACEHOLDER as
    the scorer does), then picks one answer per line in several ways:
      greedy                 the normal answer
      samples:rules:<set>    among greedy + samples: fewest weighted rule violations, ties broken by log-probability
      samples:oracle         among greedy + samples: lowest edit distance to the true score (the ceiling of best-of-G, NOT a model result)
      beam:top               plain beam search (the best beam score)
      beam:rules:<set>       among the beam hypotheses, the rule pick: beam K + bar-sum reranking is the cheap control GRPO must beat
      beam:oracle            the ceiling of the beam
    For each: pooled OMR-NED with its song-level 95% interval, the same on lines whose true score has tuplets and on the others, lines
    changed against greedy, rule rates, and notes / rests / tuplet words against greedy (the cheating guard).
    Writes <gate file>.pick.json. Manifest scorer, no ledger row, not a result.

usage: python train/grpo_gate.py sample RUN olimpic-scanned tuning [--g 8] [--beam 8] [--temperature 1.0] [--seed 0] [--ckpt step_256000.pt]
       python train/grpo_gate.py pick   RUN olimpic-scanned tuning [--g 8] [--beam 8] [--ckpt step_256000.pt]
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]

RULE_SETS = {   # weights per rule: violations counted as in lmx_rewards.reward (bar_sum by share of inner bars, the others 0/1)
    "bar": {"bar_sum": 1.0},
    "bar+tie": {"bar_sum": 1.0, "tie_pitch": 1.0},
    "bar+tie+key": {"bar_sum": 1.0, "tie_pitch": 1.0, "key_natural": 1.0, "key_redundant": 1.0},
}


def gate_path(run: Path, eval_set: str, tier: str, g: int, beam: int = 0, ckpt: str = "last.pt") -> Path:
    """The weights file is part of the name (unless last.pt), so two checkpoints of one run never share (or resume into) one file."""
    tag = "" if ckpt == "last.pt" else f".{Path(ckpt).stem}"
    return run / "pred" / f"{eval_set}.{tier}{tag}.gate{g}{f'.beam{beam}' if beam else ''}.jsonl"


def sample_cmd(run: Path, eval_set: str, tier: str, g: int, beam: int, temperature: float, seed: int, device: str = "cuda", limit: int = 0,
               ckpt: str = "last.pt"):
    import torch
    from beam_decode import beam_candidates
    from fast_decode import greedy
    from height_guard import check_height
    from predict_smt import run_target
    from sample_decode import sample
    from grpo_smt import build_model
    from train_smt import HEIGHT, MAX_LEN, load_image, model_for
    check_height(run, HEIGHT)
    check_target(run_target(run))
    ck = torch.load(run / ckpt, map_location=device, weights_only=False)
    print(f"weights {run / ckpt} (step {ck.get('step')})", flush=True)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = build_model(model_for, w2i, json.loads((run / "manifest.json").read_text())).to(device).eval()   # ConvNeXt or MuSViT, from the manifest
    model.load_state_dict(ck["model"])
    rows = [r for r in map(json.loads, (ROOT / "data" / "eval" / eval_set / "manifest.jsonl").read_text().splitlines()) if r["tier"] == tier]
    out = gate_path(run, eval_set, tier, g, beam, ckpt)
    out.parent.mkdir(exist_ok=True)   # a run folder copied from linz_runs has no pred/ yet
    done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    rows = [r for r in rows if r["page_id"] not in done][: limit or None]   # --limit: smoke tests only; `pick` needs every line
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])   # similar widths together: less padding
    gen = torch.Generator(device=device).manual_seed(seed)

    def text(s):
        toks = [i2w[t] for t in s[1:]]
        toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
        return " ".join(t for t in toks if t != "<pad>")

    per_batch = max(1, 48 // (g + 1))   # about 48 sequences per decode, as predict_smt.BATCH
    with open(out, "a") as f, torch.no_grad():
        for b in range(0, len(rows), per_batch):
            chunk = rows[b:b + per_batch]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
            for i, r in enumerate(chunk):
                im = imgs[r["page_id"]]
                x[i, 0, :, : im.shape[1]] = torch.from_numpy(im / 255.0).float()
            enc = model.forward_encoder(x.to(device))
            gseq, gfin = greedy(model, enc, w2i, MAX_LEN)
            _, _, glogp = sample(model, enc, w2i, MAX_LEN, temperature=0)   # the greedy answer's log-probability
            sseq, sfin, slogp = sample(model, enc.repeat_interleave(g, 0), w2i, MAX_LEN, temperature=temperature, generator=gen)
            beams = beam_candidates(model, enc, w2i, MAX_LEN, beam=beam) if beam else [None] * len(chunk)
            for i, r in enumerate(chunk):
                cands = [{"kind": "greedy", "lmx": text(gseq[i].tolist()), "finished": bool(gfin[i]), "logp": float(glogp[i])}]
                cands += [{"kind": "sample", "lmx": text(sseq[i * g + k].tolist()), "finished": bool(sfin[i * g + k]), "logp": float(slogp[i * g + k])}
                          for k in range(g)]
                if beams[i] is not None:
                    bseq, bfin, bscore = beams[i]
                    cands += [{"kind": "beam", "lmx": text(bseq[k].tolist()), "finished": bool(bfin[k]), "logp": float(bscore[k])} for k in range(len(bseq))]
                f.write(json.dumps({"page_id": r["page_id"], "cands": cands}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(rows)}", flush=True)


def check_target(target: str):
    """The rules read LMX and LMX-plus. LMX-plus answers need the LMX-plus converter (train/lmxplus_target.py, hack/integration)."""
    if target not in ("lmx", "lmxplus"):
        sys.exit(f"the rules read LMX or LMX-plus; this run's target is {target}")
    if target == "lmxplus" and not (ROOT / "train" / "lmxplus_target.py").exists():
        sys.exit("LMX-plus run, but this tree has no train/lmxplus_target.py: run from a tree with hack/integration")


def violations(info: dict, weights: dict) -> float:
    return sum(w * (info["bar_frac"] if rule == "bar_sum" else float(bool(info[rule]))) for rule, w in weights.items())


def has_tuplets(gt_path: str) -> bool:
    return "<time-modification>" in Path(gt_path).read_text()


def pick_cmd(run: Path, eval_set: str, tier: str, g: int, beam: int, ckpt: str = "last.pt"):
    from eval import harness
    from lmx_rewards import RULES, check
    from predict_smt import convert_lines, run_target
    target = run_target(run)
    check_target(target)
    rows = harness.load_manifest(eval_set, tier)
    gpath = gate_path(run, eval_set, tier, g, beam, ckpt)
    lines = {r["page_id"]: r for r in map(json.loads, gpath.read_text().splitlines())}
    missing = [r["page_id"] for r in rows if r["page_id"] not in lines]
    if missing:
        sys.exit(f"{len(missing)} lines of {tier} have no candidates (first {missing[:3]}); finish `sample` first")
    texts = {f"{p}__{k}": c["lmx"] for p, line in lines.items() for k, c in enumerate(line["cands"])}
    xml_dir = gpath.with_suffix("")
    xml_dir.mkdir(exist_ok=True)
    convert_lines(target, texts, xml_dir)
    keys = [(r, f"{r['page_id']}__{k}") for r in rows for k in range(len(lines[r["page_id"]]["cands"]))]
    with tempfile.TemporaryDirectory() as w:   # one musicdiff call over every candidate
        w = Path(w)
        for sub in ("gt", "pred", "out"):
            (w / sub).mkdir()
        for i, (r, cid) in enumerate(keys):
            shutil.copy(r["gt"], w / "gt" / f"{i}.musicxml")
            pred = xml_dir / f"{cid}.musicxml"
            if harness._usable(pred):
                shutil.copy(pred, w / "pred" / f"{i}.musicxml")
            else:
                (w / "pred" / f"{i}.musicxml").write_text(harness.PLACEHOLDER)
        p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                            "--predicted_folder", "pred", "--output_folder", "out"], cwd=w, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-500:]
        per = harness._parse_csv(w / "out" / "output.csv")
    scored = {cid: per[i] for i, (_, cid) in enumerate(keys)}
    info = {cid: check(t) for cid, t in texts.items()}
    tuplet = {r["page_id"]: has_tuplets(r["gt"]) for r in rows}
    gpath.with_suffix(".cands.json").write_text(json.dumps({cid: {"ed": scored[cid]["ed"], "numsyms": scored[cid]["numsyms"], "tuplet": tuplet[cid.split("__")[0]],
        "kind": lines[cid.split("__")[0]]["cands"][int(cid.split("__")[1])]["kind"],
        **{k: bool(info[cid][k]) for k in RULES}, "bar_frac": info[cid]["bar_frac"], "n_notes": info[cid]["n_notes"]} for cid in scored}))   # per-candidate table for analysis (#138 gate 2)

    def line_ned(c):
        return scored[c]["ed"] / max(1, scored[c]["numsyms"])

    choice = {}
    for r in rows:
        p = r["page_id"]
        cands = lines[p]["cands"]
        pools = {"samples": [k for k, c in enumerate(cands) if c["kind"] in ("greedy", "sample")],
                 "beam": [k for k, c in enumerate(cands) if c["kind"] == "beam"]}
        choice.setdefault("greedy", {})[p] = f"{p}__0"
        for pool, ks in pools.items():
            if not ks:
                continue
            ids = [f"{p}__{k}" for k in ks]
            meta = {f"{p}__{k}": cands[k] for k in ks}
            if pool == "beam":
                choice.setdefault("beam:top", {})[p] = ids[0]
            choice.setdefault(f"{pool}:oracle", {})[p] = min(ids, key=lambda c: (line_ned(c), ids.index(c)))
            for n, wts in RULE_SETS.items():   # an answer that never ended is ranked last; then fewest violations, then most probable
                choice.setdefault(f"{pool}:rules:{n}", {})[p] = min(
                    ids, key=lambda c: (not meta[c]["finished"], violations(info[c], wts), -meta[c]["logp"], ids.index(c)))

    def ned_ci(ch, keep):
        pages = [{"page_id": r["page_id"], "song": r.get("song"), "archive": r["archive"], **scored[ch[r["page_id"]]]} for r in rows if keep(r)]
        return {"omr_ned": harness._ned(pages), "ci95": harness.bootstrap_ci(pages), "n_lines": len(pages)}

    greedy = choice["greedy"]
    res = {"run": str(run), "ckpt": ckpt, "eval_set": eval_set, "tier": tier, "g": g, "beam": beam, "n_lines": len(rows),
           "note": "manifest scorer, no ledger row, not a result; oracle rows are ceilings that use the true score", "selections": {}}
    for name, ch in choice.items():
        counts = {k: sum(info[ch[p]][k] for p in ch) / max(1, sum(info[greedy[p]][k] for p in ch)) for k in ("n_notes", "n_rests", "n_tuplets")}
        # (over all 1,396 lines the greedy answers always hold notes, rests and tuplets, so the denominators are never 0)
        s = res["selections"][name] = {**ned_ci(ch, lambda r: True),
                                       "tuplet_lines": ned_ci(ch, lambda r: tuplet[r["page_id"]]),
                                       "other_lines": ned_ci(ch, lambda r: not tuplet[r["page_id"]]),
                                       "lines_changed_vs_greedy": sum(texts[ch[p]] != texts[greedy[p]] for p in ch),   # by text: a beam answer may equal greedy
                                       "counts_vs_greedy": counts,
                                       "rule_rates": {k: sum(bool(info[ch[p]][k]) for p in ch) / len(ch) for k in RULES}}
        print(f"{name:24s} OMR-NED {s['omr_ned']:.4f} ({s['ci95'][0]:.4f}-{s['ci95'][1]:.4f})  tuplet lines {s['tuplet_lines']['omr_ned']:.4f} "
              f"(n={s['tuplet_lines']['n_lines']})  other {s['other_lines']['omr_ned']:.4f}  changed {s['lines_changed_vs_greedy']:4d}  "
              f"notes {counts['n_notes']:.3f} rests {counts['n_rests']:.3f} tuplets {counts['n_tuplets']:.3f}  bar {s['rule_rates']['bar_sum']:.3f}")
    out = gpath.with_suffix(".pick.json")
    out.write_text(json.dumps(res, indent=1))
    print(f"wrote {out} (manifest scorer: no ledger row, not a result)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "pick"])
    ap.add_argument("run", type=Path)
    ap.add_argument("eval_set")
    ap.add_argument("tier")
    ap.add_argument("--g", type=int, default=8)
    ap.add_argument("--beam", type=int, default=0, help="also keep the K hypotheses of beam search (the reranking control)")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default="cuda", help="cpu only for a smoke test")
    ap.add_argument("--ckpt", default="last.pt", help="weights file in RUN, e.g. step_256000.pt of a hero run; part of the output file name; give the same to pick")
    ap.add_argument("--limit", type=int, default=0, help="sample only the first N lines (smoke test; pick refuses an incomplete file)")
    a = ap.parse_args()
    if a.tier != "tuning":
        sys.exit("the gate looks at the tuning part only (confirm and sealed are opened once, for a final model)")
    if a.cmd == "sample":
        sample_cmd(a.run, a.eval_set, a.tier, a.g, a.beam, a.temperature, a.seed, a.device, a.limit, a.ckpt)
    else:
        pick_cmd(a.run, a.eval_set, a.tier, a.g, a.beam, a.ckpt)


if __name__ == "__main__":
    main()
