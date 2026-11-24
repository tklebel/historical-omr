"""T163: measure the synthetic-only LMX transcriber on whole PDM scan pages, CPU only (docs/reviews/pseudo_label_measure_1124.md).

  pick   -> data/tmp-pl-sample/work/pages.json   (random.Random(0), 100 bsb_mdz + 100 internet_archive PDM pages, sha file present)
  decode SHARD NSHARD THREADS -> work/decode.<SHARD>.jsonl   one row per page: layout, crop sizes, LMX per system, seconds (resumable)
  filter -> work/lines.jsonl, work/summary.json, sample/ (100 accepted lines as png + txt, index.tsv)
Run each under: systemd-run --user --scope -p MemoryMax=24G env CUDA_VISIBLE_DEVICES= .venv/bin/python ops/pl_measure.py ...
"""
import json, os, random, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "train"))
W = ROOT / "data" / "tmp-pl-sample" / "work"
RUN = ROOT / "train" / "runs" / "format2.olimpic8k.lmx.s2"   # best tuning-dev OMR-NED of the five s0-s4 (0.3182)
PDM = "creativecommons.org/publicdomain/mark/1.0"
LIBS = {"bsb_mdz": 100, "internet_archive": 100}


def store_path(sha):
    return ROOT / "data" / "store" / sha[:2] / sha[2:4] / sha


def pick():
    rows = [json.loads(l) for l in open(ROOT / "data/pools/scans.jsonl")]
    rng = random.Random(0)
    out, skipped = [], {}
    for lib, n in LIBS.items():
        pool = [r for r in rows if r["library"] == lib and PDM in r["rights"]]
        ch = rng.sample(pool, n)
        skipped[lib] = sum(not store_path(r["sha"]).exists() for r in ch)
        out += [r for r in ch if store_path(r["sha"]).exists()]
    tmp = W / ".pages.json.tmp"
    tmp.write_text(json.dumps({"pages": out, "skipped_missing_file": skipped}))
    os.replace(tmp, W / "pages.json")
    print(len(out), skipped)


def decode(shard, nshard, threads):
    import cv2, torch
    torch.set_num_threads(threads)
    from eval import page_pipeline as pp
    from train.fast_decode import greedy
    from train.train_smt import HEIGHT, MAX_LEN, MAX_W, model_for
    ck = torch.load(RUN / "last.pt", map_location="cpu", weights_only=False)
    w2i = ck["w2i"]; i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i).eval(); model.load_state_dict(ck["model"])
    pages = json.loads((W / "pages.json").read_text())["pages"][shard::nshard]
    out = W / f"decode.{shard}.jsonl"
    done = {json.loads(l)["sha"] for l in out.read_text().splitlines()} if out.exists() else set()
    (W / "crops").mkdir(exist_ok=True)
    for r in pages:
        if r["sha"] in done:
            continue
        t0 = time.perf_counter()
        gray = cv2.imread(str(store_path(r["sha"])), cv2.IMREAD_GRAYSCALE)
        row = {"sha": r["sha"], "library": r["library"], "item_id": r["item_id"], "page_index": r["page_index"], "threads": threads}
        if gray is None:
            row.update(error="unreadable image")
        else:
            try:
                det = pp.detect(gray)
            except IndexError as e:   # eval/system_cut._staff_x finds no staff line in the opened image: a detector failure, recorded and counted
                det = None
                row.update(error=f"detector IndexError: {e}", layout_reasons=["detector_crashed"], n_systems=0, seconds_detect=time.perf_counter() - t0, systems=[])
        if gray is not None and det is not None:
            row.update(layout_reasons=pp.check_layout(det), n_systems=len(det["systems"]), seconds_detect=time.perf_counter() - t0, systems=[])
            crops = pp.crop_images(det)
            t1 = time.perf_counter()
            for k0 in range(0, len(crops), 8):
                chunk = []
                for k, c in enumerate(crops[k0:k0 + 8], k0):
                    cv2.imwrite(str(W / "crops" / f"{r['sha'][:16]}_{k}.png"), c)
                    w = min(MAX_W, max(32, round(c.shape[1] * HEIGHT / c.shape[0])))
                    chunk.append(cv2.resize(c, (w, HEIGHT), interpolation=cv2.INTER_AREA))
                x = torch.ones(len(chunk), 1, HEIGHT, max(c.shape[1] for c in chunk))
                for i, c in enumerate(chunk):
                    x[i, 0, :, :c.shape[1]] = torch.from_numpy(c / 255.0).float()
                with torch.no_grad():
                    seq, fin = greedy(model, model.forward_encoder(x), w2i, MAX_LEN)
                for k, (s, f) in enumerate(zip(seq.tolist(), fin.tolist()), k0):
                    toks = [i2w[t] for t in s[1:]]
                    toks = toks[:toks.index("<eos>")] if "<eos>" in toks else toks
                    row["systems"].append({"k": k, "crop_hw": list(crops[k].shape), "lmx": " ".join(t for t in toks if t != "<pad>"), "hit_max_len": not f,
                                           "bars": len(det["systems"][k]["bars"]), "n_staves": det["systems"][k]["n_staves"]})
            row["seconds_decode"] = time.perf_counter() - t1
        row["seconds_page"] = time.perf_counter() - t0
        with open(out, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(shard, r["sha"][:8], row.get("n_systems"), round(row["seconds_page"], 1), flush=True)


if __name__ == "__main__" and sys.argv[1] != "filter":
    {"pick": lambda: pick(), "decode": lambda: decode(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))}[sys.argv[1]]()


def one_line(job):
    """LMX text -> (status, grams) : converter result of the scoring path (lenient), then music21 interval 6-grams."""
    import music21
    from firewall.keys import SYM_N, interval_ngrams
    from train.lmx_target import lmx_to_musicxml
    sid, text = job
    path = W / "xml" / f"{sid}.musicxml"
    how = lmx_to_musicxml(text, path)
    if how != "ok":
        return sid, how, None, None
    try:
        grams = interval_ngrams(music21.converter.parse(str(path)), SYM_N)
    except Exception as e:  # noqa: BLE001  music21 raises many types on bad XML; the line is rejected and counted by name
        return sid, "music21 parse failed: " + type(e).__name__, None, None
    strict = lmx_to_musicxml(text, W / "xml" / f"{sid}.strict.musicxml", strict=True)
    (W / "xml" / f"{sid}.strict.musicxml").unlink(missing_ok=True)
    return sid, "ok", sorted(grams), strict == "ok"


def filt():
    import shutil, statistics
    from multiprocessing import Pool
    from firewall.keys import MIN_GRAMS
    from train.select import PSEUDO_LABEL_SYM_THRESHOLD, symbolic_clear
    (W / "xml").mkdir(exist_ok=True)
    pages = [json.loads(l) for f in sorted(W.glob("decode.*.jsonl")) for l in open(f)]
    lines = []
    for p in pages:
        for s in p.get("systems", []):
            lines.append({"id": f"{p['sha'][:16]}_{s['k']}", "library": p["library"], "sha": p["sha"], "k": s["k"], "lmx": s["lmx"], "hit_max_len": s["hit_max_len"],
                          "layout_ok": not p["layout_reasons"], "crop_hw": s["crop_hw"]})
    todo = [(l["id"], l["lmx"]) for l in lines if l["lmx"] and not l["hit_max_len"]]
    with Pool(8) as pool:
        res = {sid: (how, g, strict) for sid, how, g, strict in pool.map(one_line, todo, chunksize=4)}
    eval_grams = {k: {tuple(g) for g in (v["grams"] if isinstance(v, dict) else v)}
                  for k, v in json.loads((ROOT / "data/firewall/eval_grams.json").read_text()).items()}
    for l in lines:
        how, g, strict = res.get(l["id"], ("empty or hit max length", None, None))
        l["convert"], l["strict_ok"] = how, strict
        l["grams"] = g
        l["stage"] = ("hit_max_len" if l["hit_max_len"] else "empty" if not l["lmx"] else "convert_fail" if how != "ok" else
                      "too_few_grams" if len(g) < MIN_GRAMS else "to_check")
    check = [{"id": l["id"], "grams": {"teacher": set(map(tuple, l["grams"]))}} for l in lines if l["stage"] == "to_check"]
    kept, leaks = symbolic_clear(check, eval_grams)   # train/select.symbolic_clear(pool, eval_grams), threshold PSEUDO_LABEL_SYM_THRESHOLD = 0.25
    kept_ids, leak = {p["id"] for p in kept}, {x[0]: x for x in leaks}
    for l in lines:
        if l["stage"] == "to_check":
            l["stage"] = "accepted" if l["id"] in kept_ids else "leak"
            l["max_containment"] = leak[l["id"]][1] if l["id"] in leak else None
    n = len(lines)
    count = lambda pred: sum(1 for l in lines if pred(l))
    stages = {s: count(lambda l, s=s: l["stage"] == s) for s in ["hit_max_len", "empty", "convert_fail", "too_few_grams", "leak", "accepted"]}
    acc = [l for l in lines if l["stage"] == "accepted"]
    summ = {"pages": len(pages), "pages_failed": sum("error" in p for p in pages), "pages_with_0_systems": sum(p.get("n_systems") == 0 for p in pages),
            "lines": n, "stages": stages, "accepted": len(acc), "accepted_share": len(acc) / n if n else 0,
            "accepted_on_layout_ok_pages": sum(l["layout_ok"] for l in acc), "lines_on_layout_ok_pages": count(lambda l: l["layout_ok"]),
            "pages_layout_ok": sum(1 for p in pages if "layout_reasons" in p and not p["layout_reasons"]),
            "strict_ok_among_converted": count(lambda l: l["strict_ok"]), "converted": count(lambda l: l["convert"] == "ok"),
            "by_library": {lib: {"lines": count(lambda l, lib=lib: l["library"] == lib), "accepted": sum(l["library"] == lib for l in acc)} for lib in ["bsb_mdz", "internet_archive"]},
            "seconds_page_median": statistics.median(p["seconds_page"] for p in pages if "seconds_page" in p),
            "seconds_page_mean": statistics.mean(p["seconds_page"] for p in pages if "seconds_page" in p),
            "seconds_detect_median": statistics.median(p["seconds_detect"] for p in pages if "seconds_detect" in p),
            "seconds_decode_median_nonempty": statistics.median(p["seconds_decode"] for p in pages if p.get("n_systems")),
            "lines_per_page_median": statistics.median(p.get("n_systems", 0) for p in pages), "lines_per_page_mean": n / len(pages),
            "layout_reasons": {}}
    for p in pages:
        for r in p.get("layout_reasons", []):
            summ["layout_reasons"][r] = summ["layout_reasons"].get(r, 0) + 1
    for name, obj in [("lines.jsonl", None), ("summary.json", summ)]:
        tmp = W / f".{name}.tmp"
        tmp.write_text("\n".join(json.dumps({k: v for k, v in l.items() if k != "grams"}) for l in lines) if obj is None else json.dumps(obj, indent=1))
        os.replace(tmp, W / name)
    S = ROOT / "data" / "tmp-pl-sample" / "sample"
    S.mkdir(exist_ok=True)
    pick100 = random.Random(0).sample(acc, min(100, len(acc)))
    idx = ["id\tlibrary\tpage_sha\tsystem\timage\ttranscription_file\tlmx"]
    for l in pick100:
        shutil.copy(W / "crops" / f"{l['id']}.png", S / f"{l['id']}.png")
        (S / f"{l['id']}.lmx.txt").write_text(l["lmx"] + "\n")
        idx.append("\t".join([l["id"], l["library"], l["sha"], str(l["k"]), f"{l['id']}.png", f"{l['id']}.lmx.txt", l["lmx"]]))
    (S / "index.tsv").write_text("\n".join(idx) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__" and sys.argv[1] == "filter":
    filt()
