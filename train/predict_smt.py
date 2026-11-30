"""Read every line of an eval set tier with a trained SMT checkpoint (batched greedy decoding; OMR_DECODE_BEAM=<n> switches to beam search, written to <eval_set>.<tier>.beam<n>.jsonl), write ekern, convert
to MusicXML (train/kern_target.py) and score with the frozen harness. Issue #28.

Step 1 (GPU): <run>/pred/<eval_set>.<tier>.jsonl rows {"page_id", "ekern", "n_tokens", "hit_max_len"}; resumable.
Step 2 (CPU): MusicXML under <run>/pred/<eval_set>.<tier>/<page_id>.musicxml, then harness.score() with model name
<stage>.<arm>.n<lines> and seed label s<seed>, so results land in data/eval/results/<model>/ as train/decide.py reads.

For a run whose manifest.json says target lmx, rows carry "lmx" (space-joined LMX tokens) instead of "ekern", and scoring
converts with train/lmx_target.lmx_to_musicxml (rule LMX_STRICT, lenient since 2026-11-09). A line that fails conversion gets no MusicXML file, so the
harness replaces it with its unparseable placeholder and musicdiff scores it NED 1, exactly as for kern lines that
ekern_to_musicxml cannot convert. The count of such lines is reported in the score summary as "n_failed_lines".

usage: python train/predict_smt.py decode <run_dir> <eval_set> <tier>
       python train/predict_smt.py score  <run_dir> <eval_set> <tier> <model_name> <seed>
"""
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BATCH = 48
WORKERS = 8   # processes for the line -> MusicXML conversion in score()


def run_target(run: Path) -> str:
    t = json.loads((run / "manifest.json").read_text()).get("target", "kern")   # runs from before --target are kern
    return "lmx" if t == "kern-lmx" else t   # kern-lmx ends on LMX targets: decoded and scored as LMX


def run_encoder(run: Path) -> str:
    """Manifest field `encoder` (train_smt --encoder): convnext (every run before 2026-11-30 has no field) or musvit; the model is rebuilt to match before last.pt is loaded."""
    return json.loads((run / "manifest.json").read_text()).get("encoder", "convnext")


def run_dims(run: Path) -> dict:
    """Manifest fields `d_model` and `dim_ff` (train_smt --d-model, --dim-ff); absent (every run before 2026-11-30) = 256 and 256."""
    m = json.loads((run / "manifest.json").read_text())
    return {"d_model": m.get("d_model", 256), "dim_ff": m.get("dim_ff", 256)}


def split_both(toks: list[str]) -> tuple[list[str], list[str]]:
    """Target 'both': kern tokens, <sep>, LMX tokens. No <sep> (the kern part never ended): the LMX part is empty."""
    k = toks.index("<sep>") if "<sep>" in toks else len(toks)
    return toks[:k], toks[k + 1:]


def decode_slow(model, enc, w2i, max_len):
    """The original greedy loop: the whole prefix goes through the decoder at every step. Kept as the reference for tests/test_decode_kv.py."""
    import torch
    seq = torch.full((enc.shape[0], 1), w2i["<bos>"], device=enc.device)
    finished = torch.zeros(enc.shape[0], dtype=torch.bool, device=enc.device)
    for _ in range(max_len - 1):
        nxt = model.forward_decoder(enc, seq).logits[:, -1].argmax(-1)
        nxt = torch.where(finished, torch.full_like(nxt, w2i["<pad>"]), nxt)
        seq = torch.cat([seq, nxt[:, None]], 1)
        finished |= nxt == w2i["<eos>"]
        if finished.all():
            break
    return seq, finished


def select_rows(manifest_text: str, tier: str, done: set, ids_file: str | None):
    """Manifest rows of one tier not yet decoded; with ids_file (one page_id per line) only those pages, and an id not in the tier is an error."""
    rows = [r for r in map(json.loads, manifest_text.splitlines()) if r["tier"] == tier and r["page_id"] not in done]
    if ids_file:
        want = [l.strip() for l in Path(ids_file).read_text().splitlines() if l.strip()]
        missing = set(want) - {r["page_id"] for r in rows} - done
        if missing:
            sys.exit(f"DECODE_IDS: {len(missing)} ids not in tier {tier}: {sorted(missing)[:3]}")
        rows = [r for r in rows if r["page_id"] in set(want)]
    return rows


def decoder_and_suffix():
    """OMR_DECODE_BEAM unset: the greedy KV-cache decoder and no file-name suffix. OMR_DECODE_BEAM=<n>: beam search of width n (train/beam_decode.py;
    OMR_DECODE_REPEAT_GUARD=1 adds the 8-gram guard, OMR_DECODE_LP=<x> the length penalty) and the suffix .beam<n>, so score() never reads it."""
    from train.fast_decode import greedy
    n = os.environ.get("OMR_DECODE_BEAM")
    if not n:
        return greedy, ""
    from functools import partial
    from train.beam_decode import beam_decode
    guard = bool(os.environ.get("OMR_DECODE_REPEAT_GUARD"))
    return partial(beam_decode, beam=int(n), length_penalty=float(os.environ.get("OMR_DECODE_LP", "0")), repeat_guard=guard), f".beam{n}" + (".rg" if guard else "")


def decode(run: Path, eval_set: str, tier: str):
    """DECODE_IDS=<file> decodes only those pages (smoke tests) into pred/<eval_set>.<tier>.subset.jsonl, a name score() never reads."""
    import torch
    from train.train_smt import HEIGHT, MAX_LEN, detokenize, load_image, model_for
    from train.height_guard import check_height
    check_height(run, HEIGHT)   # a 384/512 model must not be decoded at 256 (11-24)
    target = run_target(run)
    decode_fn, suffix = decoder_and_suffix()

    ck = torch.load(run / "last.pt", map_location="cuda", weights_only=False)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).cuda().eval()
    model.load_state_dict(ck["model"])
    ids_file = os.environ.get("DECODE_IDS")
    out = run / "pred" / f"{eval_set}.{tier}{suffix}{'.subset' if ids_file else ''}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["page_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    manifest = ROOT / "data" / "eval" / eval_set / "manifest.jsonl"   # read directly: no music21 on the GPU host
    rows = select_rows(manifest.read_text(), tier, done, ids_file)
    imgs = {r["page_id"]: load_image(r["image"]) for r in rows}
    rows.sort(key=lambda r: imgs[r["page_id"]].shape[1])   # similar widths together: less padding
    with open(out, "a") as f, torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=bool(os.environ.get("DECODE_BF16"))):
        for b in range(0, len(rows), BATCH):
            chunk = rows[b:b + BATCH]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[r["page_id"]].shape[1] for r in chunk))
            for i, r in enumerate(chunk):
                im = torch.from_numpy(imgs[r["page_id"]] / 255.0).float()
                x[i, 0, :, : im.shape[1]] = im
            enc = model.forward_encoder(x.cuda())
            seq, finished = decode_fn(model, enc, w2i, MAX_LEN)
            for r, s, fin in zip(chunk, seq.tolist(), finished.tolist()):
                toks = [i2w[t] for t in s[1:]]
                toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                if target == "both":   # kern part, <sep>, LMX part; no <sep> means the LMX part is empty and the line fails conversion
                    kern_toks, lmx_toks = split_both(toks)
                    text = {"ekern": detokenize(kern_toks), "lmx": " ".join(t for t in lmx_toks if t != "<pad>")}
                else:
                    text = {"ekern": detokenize(toks)} if target == "kern" else {"lmx": " ".join(t for t in toks if t != "<pad>")}
                f.write(json.dumps({"page_id": r["page_id"], **text, "n_tokens": len(toks), "hit_max_len": not fin}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(rows)}", flush=True)


def check_decoded(run: Path, eval_set: str, tier: str, n_pages: int):
    """Refuse to score a decode that did not finish: the last EXIT_CODE line of decode.log must be 0 and every page must have a prediction row
    (11-08: four 7B decodes ran out of memory at 624 of 1,396 lines and were scored as if complete; the missing lines counted as NED 1)."""
    log = run / "decode.log"
    codes = [l for l in log.read_text(errors="replace").splitlines() if l.startswith("EXIT_CODE")] if log.exists() else []
    rows = sum(1 for _ in open(run / "pred" / f"{eval_set}.{tier}.jsonl"))
    if not codes or codes[-1].split()[1] != "0" or rows < n_pages:
        sys.exit(f"REFUSED to score {run}: last decode.log line {codes[-1] if codes else 'EXIT_CODE missing'!r}, {rows} prediction rows for {n_pages} pages")


def _convert_one(job):
    target, text, path = job
    from train.kern_target import ekern_to_musicxml
    from train.lmx_target import lmx_to_musicxml
    if target == "lmxplus":   # LMX-plus (train/lmxplus_target.py): the decoded text sits in the "lmx" key like every non-kern target
        from train.lmxplus_target import lmxplus_to_musicxml
        return lmxplus_to_musicxml(text, path)
    return (ekern_to_musicxml if target == "kern" else lmx_to_musicxml)(text, path)


def _converter_hash(target: str) -> str:
    """Changes when the converter code changes (a rule change such as LMX_STRICT must reconvert); the external hum2xml binary is not hashed."""
    files = ["train/kern_target.py", "eval/convert_kern.py"] if target == "kern" else ["train/lmx_target.py"]
    if target == "lmxplus":
        files = ["train/lmx_target.py", "train/lmxplus_target.py"]
    return hashlib.sha256(b"".join((ROOT / f).read_bytes() for f in files)).hexdigest()[:16]


def convert_lines(target: str, texts: dict, xml_dir: Path, workers: int = WORKERS) -> dict:
    """texts {page_id: pred text} -> {page_id: converter result}; writes xml_dir/<page_id>.musicxml. A line whose sidecar xml_dir/.src/<page_id>.json
    holds the same hash of (converter code, text) and whose file state matches is not converted again. Misses are converted over `workers`
    processes and merged in the order of `texts`."""
    src = xml_dir / ".src"
    src.mkdir(parents=True, exist_ok=True)
    conv = _converter_hash(target)
    hashes = {p: hashlib.sha256(f"{target}\n{conv}\n{t}".encode()).hexdigest() for p, t in texts.items()}
    how, todo = {}, []
    for p in texts:
        side = src / f"{p}.json"
        old = json.loads(side.read_text()) if side.exists() else None
        if old and old["hash"] == hashes[p] and (xml_dir / f"{p}.musicxml").exists() == old["file"]:
            how[p] = old["how"]
        else:
            (xml_dir / f"{p}.musicxml").unlink(missing_ok=True)
            todo.append(p)
    jobs = [(target, texts[p], str(xml_dir / f"{p}.musicxml")) for p in todo]
    if workers <= 1:
        results = map(_convert_one, jobs)
    else:
        pool = ProcessPoolExecutor(workers)
        results = pool.map(_convert_one, jobs, chunksize=4)
    for p, h in zip(todo, results):
        how[p] = h
        path = xml_dir / f"{p}.musicxml"
        side = src / f"{p}.json"
        tmp = side.with_name(f".{p}.tmp")
        tmp.write_text(json.dumps({"hash": hashes[p], "how": h, "file": path.exists()}))
        os.replace(tmp, side)
    return {p: how[p] for p in texts}


def convert(run: Path, eval_set: str, tier: str):
    """Step 2a for an account that cannot write the shared ledger: predictions -> MusicXML under <run>/pred/<eval_set>.<tier>/, nothing scored.
    Then: python ops/score_manifest.py data/eval/<eval_set>/manifest.jsonl <run>/pred/<eval_set>.<tier> --tier <tier>"""
    from eval import harness
    rows = harness.load_manifest(eval_set, tier)
    check_decoded(run, eval_set, tier, len(rows))
    key = "ekern" if run_target(run) == "kern" else "lmx"
    preds = {json.loads(l)["page_id"]: json.loads(l) for l in (run / "pred" / f"{eval_set}.{tier}.jsonl").read_text().splitlines()}
    xml_dir = run / "pred" / f"{eval_set}.{tier}"
    xml_dir.mkdir(exist_ok=True)
    how = convert_lines(run_target(run), {r["page_id"]: preds[r["page_id"]][key] for r in rows if r["page_id"] in preds}, xml_dir)
    print(f"converted {sum(1 for p in how if (xml_dir / f'{p}.musicxml').exists())} of {len(rows)} lines to MusicXML in {xml_dir}")


def score(run: Path, eval_set: str, tier: str, model_name: str, seed: int, stage: str | None = None):
    from eval import harness
    check_decoded(run, eval_set, tier, len(harness.load_manifest(eval_set, tier)))
    target = run_target(run)

    preds = {json.loads(l)["page_id"]: json.loads(l) for l in (run / "pred" / f"{eval_set}.{tier}.jsonl").read_text().splitlines()}
    xml_dir = run / "pred" / f"{eval_set}.{tier}"
    xml_dir.mkdir(exist_ok=True)
    rows = harness.load_manifest(eval_set, tier)
    key = "ekern" if target == "kern" else "lmx"
    how = convert_lines(target, {r["page_id"]: preds[r["page_id"]][key] for r in rows if r["page_id"] in preds}, xml_dir)
    files = {}
    for r in rows:
        p = r["page_id"]
        how.setdefault(p, "no prediction")
        path = xml_dir / f"{p}.musicxml"
        files[p] = path if path.exists() and path.stat().st_size else None
    how = {r["page_id"]: how[r["page_id"]] for r in rows}
    res = harness.score(model_name, eval_set, tier, files, seed_label=f"s{seed}" if seed else "",
                        checkpoint=run / "last.pt" if tier != "tuning" else None, stage=stage)   # seed 0 unlabelled: the file train/decide.py reads
    conv = {}
    for v in how.values():
        conv[v] = conv.get(v, 0) + 1
    summary = {"model": model_name, "target": target, "seed": seed, "eval_set": eval_set, "tier": tier, "n_pages": res["n_pages"],
               "omr_ned": res["omr_ned"], "ci95": res["ci95"], "n_replaced_by_placeholder": res["n_replaced_by_placeholder"],
               "conversion": conv, "n_failed_lines": sum(f is None for f in files.values()), "hit_max_len": sum(v["hit_max_len"] for v in preds.values())}
    tmp = run / f".score.{eval_set}.{tier}.json.tmp"
    tmp.write_text(json.dumps(summary, indent=1))
    os.replace(tmp, run / f"score.{eval_set}.{tier}.json")
    print(json.dumps(summary))


if __name__ == "__main__":
    cmd, run, eval_set, tier = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    decode(run, eval_set, tier) if cmd == "decode" else convert(run, eval_set, tier) if cmd == "convert" else score(run, eval_set, tier, sys.argv[5], int(sys.argv[6]), *sys.argv[7:8])
