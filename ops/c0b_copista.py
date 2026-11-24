"""C0b (T187 second draw): materials for docs/reviews/copista_teacher_prereg_draw2_1124.md. CPU only. Logic copied from ops/c0_copista.py.

  pick   -> data/c0b-copista/work/pages.json (Random(2); excludes T163 pages and the 600 pages of data/c0-copista; written before any page is opened), overlap.json
  run    -> per batch: cut, copista-28m on every T177-kept crop of the batch, F2; stops when >= 100 crops pass T177 and F2 (work/cut.jsonl, work/kept.json, work/copista/)
  sample -> sample/NNN.png, sample/summary.txt (reader-facing), work/map.tsv, author20.txt, first100_f2.txt, first100_t177.txt
Run under: systemd-run --user --scope -p MemoryMax=48G env CUDA_VISIBLE_DEVICES= .venv/bin/python ops/c0b_copista.py <step>
"""
import hashlib, json, os, random, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
D = ROOT / "data" / "c0b-copista"
W = D / "work"
PDM = "creativecommons.org/publicdomain/mark/1.0"
LIBS = ["bsb_mdz", "internet_archive"]
CAP_PER_LIB = 300
LO, HI = 2.5, 6.5
F2_NOTES, F2_BARS = 10, (2, 16)


def store_path(sha):
    return ROOT / "data" / "store" / sha[:2] / sha[2:4] / sha


def pick():
    out = W / "pages.json"
    assert not out.exists(), "pages.json exists; the draw is fixed"
    W.mkdir(parents=True, exist_ok=True)
    t163 = {r["sha"] for r in json.loads((ROOT / "data/tmp-pl-sample/work/pages.json").read_text())["pages"]}
    first = {r["sha"] for r in json.loads((ROOT / "data/c0-copista/work/pages.json").read_text())["pages"]}
    excluded = t163 | first
    rows = [json.loads(l) for l in open(ROOT / "data/pools/scans.jsonl")]
    rng = random.Random(2)
    perm, skipped = {}, {}
    for lib in LIBS:
        pool = [r for r in rows if r["library"] == lib and PDM in r["rights"] and r["sha"] not in excluded]
        rng.shuffle(pool)
        picked, skipped[lib] = [], 0
        for r in pool:
            if len(picked) == CAP_PER_LIB:
                break
            if store_path(r["sha"]).exists():
                picked.append(r)
            else:
                skipped[lib] += 1
        perm[lib] = picked
    sizes, pages, start = [], [], 0
    for n in [100, 50, 50, 50, 50, 50, 50]:
        if start + n > CAP_PER_LIB:
            break
        b = len(sizes)
        for lib in LIBS:
            pages += [dict(r, batch=b) for r in perm[lib][start:start + n]]
        sizes.append(n); start += n
    tmp = W / ".pages.json.tmp"
    tmp.write_text(json.dumps({"batches_per_library": sizes, "pages": pages, "excluded_t163_pages": len(t163),
                               "excluded_first_draw_pages": len(first), "skipped_missing_file_before_fill": skipped}))
    os.replace(tmp, out)
    drawn = {p["sha"] for p in pages}
    ov = {"drawn": len(pages), "distinct": len(drawn), "overlap_t163": len(drawn & t163), "overlap_first_draw": len(drawn & first),
          "pages_json_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (W / "overlap.json").write_text(json.dumps(ov))
    print(json.dumps(ov), sizes, skipped)


def cut_page(r):
    import cv2
    cv2.setNumThreads(1)
    from eval import page_pipeline as pp
    row = {"sha": r["sha"], "library": r["library"], "item_id": r["item_id"], "page_index": r["page_index"], "batch": r["batch"]}
    gray = cv2.imread(str(store_path(r["sha"])), cv2.IMREAD_GRAYSCALE)
    if gray is None:
        return dict(row, error="unreadable image", systems=[])
    try:
        det = pp.detect(gray)
    except IndexError as e:
        return dict(row, error=f"detector IndexError: {e}", systems=[])
    crops = pp.crop_images(det)
    systems = []
    for k, c in enumerate(crops):
        h, w = c.shape[:2]
        ok = det["systems"][k]["n_staves"] == 2 and h > 0 and LO <= w / h <= HI
        cid = f"{r['sha'][:16]}_{k}"
        if ok:
            cv2.imwrite(str(W / "crops" / f"{cid}.png"), c)
        systems.append({"k": k, "id": cid, "crop_hw": [h, w], "n_staves": det["systems"][k]["n_staves"], "kept": ok})
    return dict(row, systems=systems)


def counts(path):
    """notes (non-rest, non-grace as in c0 summarize) and measures of the first part"""
    root = ET.parse(path).getroot()
    part = root.find("part")
    bars = len(part.findall("measure")) if part is not None else 0
    notes = sum(1 for n in (part.iter("note") if part is not None else []) if n.find("rest") is None and n.find("grace") is None)
    return notes, bars


def f2(xml):
    if not xml.exists():
        return False, None, None
    try:
        notes, bars = counts(xml)
    except ET.ParseError:
        return False, None, None
    return notes >= F2_NOTES and F2_BARS[0] <= bars <= F2_BARS[1], notes, bars


def run():
    pages = json.loads((W / "pages.json").read_text())["pages"]
    (W / "crops").mkdir(exist_ok=True)
    log = W / "cut.jsonl"
    done = {json.loads(l)["sha"]: json.loads(l) for l in log.read_text().splitlines()} if log.exists() else {}
    for b in range(max(p["batch"] for p in pages) + 1):
        todo = [p for p in pages if p["batch"] == b and p["sha"] not in done]
        if todo:
            with Pool(16) as pool, open(log, "a") as f:
                for row in pool.imap(cut_page, todo, chunksize=2):
                    done[row["sha"]] = row
                    f.write(json.dumps(row) + "\n"); f.flush()
        kept_b = [s for p in pages if p["batch"] == b for s in done[p["sha"]]["systems"] if s["kept"]]
        r = subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "eval/run_copista.py"), "28m", str(W / "copista")]
                           + [str(W / "crops" / f"{s['id']}.png") for s in kept_b])
        assert r.returncode == 0, "run_copista failed"
        seen = [p for p in pages if p["batch"] <= b]
        kept = [dict(s, sha=p["sha"], library=p["library"], item_id=p["item_id"], page_index=p["page_index"], batch=p["batch"])
                for p in seen for s in done[p["sha"]]["systems"] if s["kept"]]
        for k in kept:
            k["f2"], k["notes"], k["bars"] = f2(W / "copista" / f"{k['id']}.musicxml")
        n_f2 = sum(k["f2"] for k in kept)
        sys_crops = sum(len(done[p["sha"]]["systems"]) for p in seen)
        no_t177 = sum(not any(s["kept"] for s in done[p["sha"]]["systems"]) for p in seen)
        no_f2 = sum(not any(k["f2"] for k in kept if k["sha"] == p["sha"]) for p in seen)
        summ = {"pages_drawn": len(seen), "pages_failed": sum("error" in done[p["sha"]] for p in seen), "system_crops": sys_crops,
                "t177_kept": len(kept), "f2_kept": n_f2, "pages_no_crop_after_t177": no_t177, "pages_no_crop_after_f2": no_f2, "batches_used": b + 1}
        print(f"batch {b}: {json.dumps(summ)}", flush=True)
        if n_f2 >= 100:
            break
    (W / "kept.json").write_text(json.dumps({"summary": summ, "kept": kept}))


def summarize(path):
    root = ET.parse(path).getroot()
    parts = root.findall("part")
    a = next(root.iter("attributes"), None)
    if a is None:
        return f"parts {len(parts)}, no attributes"
    clefs = ",".join(f"{c.findtext('sign')}{c.findtext('line') or ''}" for c in a.findall("clef"))
    mode = a.findtext("key/mode")
    ts = a.find("time")
    time = f"{ts.findtext('beats')}/{ts.findtext('beat-type')}" if ts is not None else "none"
    return f"parts {len(parts)}, staves {a.findtext('staves') or 1}, clefs {clefs}, key fifths {a.findtext('key/fifths')}{' ' + mode if mode else ''}, time {time}"


def render_png(xml_path, png):
    import cairosvg, verovio
    verovio.enableLog(verovio.LOG_OFF)
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 100000, "pageHeight": 5000, "adjustPageWidth": True, "adjustPageHeight": True, "breaks": "none",
                   "header": "none", "footer": "none", "scale": 70, "pageMarginLeft": 20, "pageMarginRight": 20, "pageMarginTop": 20, "pageMarginBottom": 20})
    if not tk.loadData(Path(xml_path).read_text()) or tk.getPageCount() < 1:
        return None
    cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=str(png), background_color="white", scale=1.0)
    return png


def sample():
    import cv2, numpy as np
    S = D / "sample"
    S.mkdir(exist_ok=True)
    kept = json.loads((W / "kept.json").read_text())["kept"]
    for i, k in enumerate(kept, 1):
        k["draw_idx"] = i
    order = list(kept)
    random.Random(4).shuffle(order)
    runs = {}
    for l in (W / "copista" / "runs.jsonl").read_text().splitlines():
        r = json.loads(l); runs[r["page"]] = r
    mp, lines = ["n\tcrop_id\tdraw_idx\tt177\tf2\tnotes\tmeasures\tlibrary\tseconds"], []
    for n, k in enumerate(order, 1):
        k["n"] = n
        crop = cv2.imread(str(W / "crops" / f"{k['id']}.png"), cv2.IMREAD_GRAYSCALE)
        xml = W / "copista" / f"{k['id']}.musicxml"
        ren, note = None, ""
        if xml.exists():
            try:
                note = summarize(xml)
            except ET.ParseError as e:
                note = f"musicxml unreadable: {type(e).__name__}"
            with tempfile.TemporaryDirectory() as d:
                p = render_png(xml, Path(d) / "r.png")
                ren = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) if p else None
            if ren is None:
                note += " | verovio render failed"
        else:
            note = "copista produced no MusicXML"
        if ren is None:
            ren = np.full((60, 400), 255, np.uint8)
            cv2.putText(ren, "no rendering", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        W_ = min(1400, max(crop.shape[1], ren.shape[1]))
        crop = cv2.resize(crop, (W_, round(crop.shape[0] * W_ / crop.shape[1])), interpolation=cv2.INTER_AREA if W_ < crop.shape[1] else cv2.INTER_CUBIC)
        if ren.shape[1] > W_:
            ren = cv2.resize(ren, (W_, max(1, round(ren.shape[0] * W_ / ren.shape[1]))), interpolation=cv2.INTER_AREA)
        canvas = np.full((crop.shape[0] + 40 + ren.shape[0], W_), 255, np.uint8)
        canvas[:crop.shape[0]] = crop
        canvas[crop.shape[0] + 40:crop.shape[0] + 40 + ren.shape[0], :ren.shape[1]] = ren
        cv2.imwrite(str(S / f"{n:03d}.png"), canvas)
        mp.append("\t".join(map(str, [n, k["id"], k["draw_idx"], "yes", "yes" if k["f2"] else "no", k["notes"], k["bars"], k["library"], runs.get(k["id"], {}).get("wall_s", "")])))
        lines.append(f"{n:03d}: {note}")
    (W / "map.tsv").write_text("\n".join(mp) + "\n")
    (S / "summary.txt").write_text("\n".join(lines) + "\n")
    by_draw = sorted(order, key=lambda k: k["draw_idx"])
    f100 = [k["n"] for k in by_draw if k["f2"]][:100]
    t100 = [k["n"] for k in by_draw][:100]
    (W / "first100_f2.txt").write_text("\n".join(map(str, f100)) + "\n")
    (W / "first100_t177.txt").write_text("\n".join(map(str, t100)) + "\n")
    (W / "author20.txt").write_text("\n".join(map(str, random.Random(3).sample(f100, 20))) + "\n")
    print(len(lines), "samples written; first100_f2", len(f100))


if __name__ == "__main__":
    {"pick": pick, "run": run, "sample": sample}[sys.argv[1]]()
