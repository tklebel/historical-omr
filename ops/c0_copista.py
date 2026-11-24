"""C0 (T187): materials for the read of copista-28m as teacher on fresh pool pages (docs/reviews/copista_teacher_prereg_1124.md). CPU only.

  pick     -> data/c0-copista/work/pages.json  (Random(1); per library one shuffle of the accepted pool; the first 100 present pages per library are batch 1,
              then batches of 50 + 50 up to 600 pages in all; the whole draw order is written at once, before any page is opened)
  cut      -> work/cut.jsonl (one row per page), work/crops/<sha16>_<k>.png, work/kept.json (kept crops in draw order, batches added until >= 100 kept)
  teacher  -> work/copista/<crop id>.musicxml + runs.jsonl (wall seconds), via eval/run_copista.py on the first 100 kept crops
  sample   -> sample/NNN.png, index.tsv, summary.txt, author20.txt
Run under: systemd-run --user --scope -p MemoryMax=48G env CUDA_VISIBLE_DEVICES= .venv/bin/python ops/c0_copista.py <step>
"""
import json, os, random, subprocess, sys, tempfile
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
D = ROOT / "data" / "c0-copista"
W = D / "work"
PDM = "creativecommons.org/publicdomain/mark/1.0"
LIBS = ["bsb_mdz", "internet_archive"]
CAP_PER_LIB = 300
LO, HI = 2.5, 6.5


def store_path(sha):
    return ROOT / "data" / "store" / sha[:2] / sha[2:4] / sha


def pick():
    out = W / "pages.json"
    assert not out.exists(), "pages.json exists; the draw is fixed"
    W.mkdir(parents=True, exist_ok=True)
    excluded = {r["sha"] for r in json.loads((ROOT / "data/tmp-pl-sample/work/pages.json").read_text())["pages"]}
    rows = [json.loads(l) for l in open(ROOT / "data/pools/scans.jsonl")]
    rng = random.Random(1)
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
    sizes, pages = [], []
    start = 0
    for n in [100, 50, 50, 50, 50, 50, 50]:                     # 100 + 6 * 50 = 400 per library offered; the 600-page cap = 300 per library
        if start + n > CAP_PER_LIB:
            break
        b = len(sizes)
        for lib in LIBS:
            pages += [dict(r, batch=b) for r in perm[lib][start:start + n]]
        sizes.append(n); start += n
    tmp = W / ".pages.json.tmp"
    tmp.write_text(json.dumps({"batches_per_library": sizes, "pages": pages, "excluded_t163_pages": len(excluded), "skipped_missing_file_before_fill": skipped}))
    os.replace(tmp, out)
    print(len(pages), "pages in draw order,", len(sizes), "batches", sizes, skipped)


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
        n_staves = det["systems"][k]["n_staves"]
        ok = n_staves == 2 and h > 0 and LO <= w / h <= HI
        cid = f"{r['sha'][:16]}_{k}"
        if ok:
            cv2.imwrite(str(W / "crops" / f"{cid}.png"), c)
        systems.append({"k": k, "id": cid, "crop_hw": [h, w], "n_staves": n_staves, "kept": ok})
    return dict(row, systems=systems)


def cut():
    pages = json.loads((W / "pages.json").read_text())["pages"]
    (W / "crops").mkdir(exist_ok=True)
    log = W / "cut.jsonl"
    done = {json.loads(l)["sha"]: json.loads(l) for l in log.read_text().splitlines()} if log.exists() else {}
    nb = max(p["batch"] for p in pages) + 1
    for b in range(nb):
        todo = [p for p in pages if p["batch"] == b and p["sha"] not in done]
        if todo:
            with Pool(16) as pool, open(log, "a") as f:
                for row in pool.imap(cut_page, todo, chunksize=2):
                    done[row["sha"]] = row
                    f.write(json.dumps(row) + "\n"); f.flush()
        kept = [dict(s, sha=p["sha"], library=p["library"], item_id=p["item_id"], page_index=p["page_index"])
                for p in pages if p["batch"] <= b for s in done[p["sha"]]["systems"] if s["kept"]]
        seen = [p for p in pages if p["batch"] <= b]
        print(f"batch {b}: pages drawn {len(seen)}, system crops {sum(len(done[p['sha']]['systems']) for p in seen)}, kept {len(kept)}", flush=True)
        if len(kept) >= 100:
            break
    summ = {"pages_drawn": len(seen), "pages_failed": sum("error" in done[p["sha"]] for p in seen),
            "system_crops": sum(len(done[p["sha"]]["systems"]) for p in seen), "kept": len(kept),
            "kept_by_library": {lib: sum(k["library"] == lib for k in kept) for lib in LIBS},
            "first100_by_library": {lib: sum(k["library"] == lib for k in kept[:100]) for lib in LIBS}, "batches_used": b + 1}
    (W / "kept.json").write_text(json.dumps({"summary": summ, "kept": kept}))
    print(json.dumps(summ))


def teacher():
    kept = json.loads((W / "kept.json").read_text())["kept"][:100]
    out = W / "copista"
    r = subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "eval/run_copista.py"), "28m", str(out)] + [str(W / "crops" / f"{k['id']}.png") for k in kept])
    sys.exit(r.returncode)


def summarize(path):
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    parts = root.findall("part")
    bars = max((len(p.findall("measure")) for p in parts), default=0)
    notes = sum(1 for n in root.iter("note") if n.find("rest") is None and n.find("grace") is None)
    rests = sum(1 for n in root.iter("note") if n.find("rest") is not None)
    a = next(root.iter("attributes"), None)
    if a is None:
        return f"parts {len(parts)}, no attributes, bars {bars}, notes {notes}"
    clefs = ",".join(f"{c.findtext('sign')}{c.findtext('line') or ''}" for c in a.findall("clef"))
    key = a.findtext("key/fifths")
    mode = a.findtext("key/mode")
    ts = a.find("time")
    time = f"{ts.findtext('beats')}/{ts.findtext('beat-type')}" if ts is not None else "none"
    return f"parts {len(parts)}, staves {a.findtext('staves') or 1}, clefs {clefs}, key fifths {key}{' ' + mode if mode else ''}, time {time}, bars {bars}, notes {notes}, rests {rests}"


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
    kept = json.loads((W / "kept.json").read_text())["kept"][:100]
    runs = {}
    for l in (W / "copista" / "runs.jsonl").read_text().splitlines():
        r = json.loads(l); runs[r["page"]] = r
    idx, lines = ["n\tpage_id\tcrop_id\tlibrary\titem_id\tseconds"], []
    for n, k in enumerate(kept, 1):
        crop = cv2.imread(str(W / "crops" / f"{k['id']}.png"), cv2.IMREAD_GRAYSCALE)
        xml = W / "copista" / f"{k['id']}.musicxml"
        ren, note = None, ""
        if xml.exists():
            try:
                note = summarize(xml)
            except Exception as e:  # noqa: BLE001  broken XML from the teacher is recorded in the summary line and shown as such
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
        idx.append("\t".join([str(n), k["sha"][:16], k["id"], k["library"], k["item_id"], str(runs.get(k["id"], {}).get("wall_s", ""))]))
        lines.append(f"{n:03d}: {note}")
    (S / "index.tsv").write_text("\n".join(idx) + "\n")
    (S / "summary.txt").write_text("\n".join(lines) + "\n")
    (S / "author20.txt").write_text("\n".join(map(str, random.Random(2).sample(range(1, 101), 20))) + "\n")
    print(len(lines), "samples written")


if __name__ == "__main__":
    {"pick": pick, "cut": cut, "teacher": teacher, "sample": sample}[sys.argv[1]]()
