"""Page reader: a system finder plus our line reader, so page-level sets can be scored (branch exp/page-reader).

Our SMT model reads ONE system (a line of music, trained on piano systems) per image. The page-level sets (SMB pages, Lieder, Quartets, Polish, MusiCorpus,
CollabScore) are whole pages. This script wraps the model for whole pages in five stages that run in three Python environments, passing files:

  build-smb  (.venv)      SMB dev2 pages -> eval_pages/smb-dev2-pages/ (page images, page-level truth MusicXML, manifest, region boxes)
  find       (homr venv)  homr 0.7.1 staff detection (its own detect_staffs_in_image + repair_systems, used as a library) -> systems.json:
                          per page the systems (boxes in page pixels, staves per system as homr groups them). Every system is cut whatever its staff count.
  decode     (.venv-gpu)  crop every system of every page with a margin, read it with a run dir (manifest.json + last.pt) -> systems.<run>.jsonl
  join       (.venv)      per-system LMX -> MusicXML with the converter of train/predict_smt.py, systems joined in page order into one single-part
                          two-staff MusicXML per page: <out>/<page_id>.musicxml (the layout of ops/score_manifest.py). Later systems lose a clef/key/time
                          that repeats the running one, and their durations are rescaled when divisions differ.
  score      (.venv)      the comparison of ops/score_manifest.py (musicdiff, harness._parse_csv, harness._ned) over ALL pages of the manifest: a page with
                          no prediction (no system found, nothing decoded) gets the harness placeholder = NED 1. Writes no ledger row; records harness_hash; --systems adds a breakdown by the page's staff count per system. A page that crashes musicdiff counts as NED 1 and is listed.
  boxes      (any)        precision/recall of the found system boxes against the SMB region boxes (IoU > 0.5).

eval/harness.py is imported read-only and never changed. Typical run (see the issue for the exact commands):
  python ops/page_reader.py build-smb
  HOMR_PY ops/page_reader.py find eval_pages/smb-dev2-pages/manifest.jsonl <work>/systems.json [--shard i/n]
  python ops/page_reader.py decode <run_dir> <manifest> <work>/systems.json <work>/crops <work>/systems.<name>.jsonl
  python ops/page_reader.py join <run_dir> <work>/systems.json <work>/systems.<name>.jsonl <work>/pred.<name>
  python ops/page_reader.py score eval_pages/smb-dev2-pages/manifest.jsonl <work>/pred.<name> <work>/score.<name>.json
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = Path("/data/nfs/ruggsea/historical-omr")   # the main checkout holds data/ (untracked)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))   # train_smt imports tracking as a top-level module

MARGIN_V = 3.0    # crop margin above and below the staff lines, in staff-line spacings (calibrated against the SMB region boxes, see boxes)
MARGIN_X = 2.0    # left and right
MIN_UNIT = 4.0


def write_atomic(path: Path, text: str):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + f".{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


# ---------------------------------------------------------------- build-smb
def build_smb(a):
    """SMB dev2 pages -> page-level evaluation set. Truth = the page's full kern (field "page".kern of the parquet row) -> hum2xml -> one part, two staves:
    the same call as the system set (ops/smb_lines.kern_to_musicxml, no lenient fallback). A page whose kern has other than two spines or that hum2xml
    refuses is left out and listed in build_report.json."""
    import io
    import pyarrow.parquet as pq
    from PIL import Image
    sys.path.insert(0, str(ROOT / "ops"))
    import smb_lines as sl
    split = sl.check_split()
    pages = split["dev2_pages"]
    out = Path(a.out)
    meta = [json.loads(l)["file_name"] for l in open(sl.SRC / "metadata.jsonl")]
    index = {fn: i for i, fn in enumerate(meta)}
    table = pq.read_table(sl.SRC / "data/test-00000-of-00001.parquet")
    kept_systems = {}   # system-set rows: page -> {region index: bbox}
    for l in open(MAIN / "data/datasets/smb-dev2-lmx/train.jsonl"):
        r = json.loads(l)
        kept_systems.setdefault(r["page"], {})[int(r["id"].rsplit("-s", 1)[1])] = r["bbox"]
    manifest, regions, dropped = [], {}, {}
    for fn in pages:
        row = table.slice(index[fn], 1).to_pylist()[0]
        comp, work, stem = fn.split("/")[1:]
        pid = f"smbp__{comp}__{work}__{Path(stem).stem}"
        img = out / "images" / f"{pid}.png"
        if not img.exists():
            write_atomic_bytes(img, row["image"]["bytes"])
        W, H = Image.open(io.BytesIO(row["image"]["bytes"])).size
        regs = []
        for k, reg in enumerate(row["regions"]):
            b = reg["bbox"]
            regs.append({"k": k, "box": [max(0, round(b["x"] / 100 * W)), max(0, round(b["y"] / 100 * H)),
                                         min(W, round((b["x"] + b["width"]) / 100 * W)), min(H, round((b["y"] + b["height"]) / 100 * H))],
                         "has_kern": bool(reg["kern"]), "in_system_set": k in kept_systems.get(fn, {})})
        regions[pid] = {"W": W, "H": H, "regions": regs}
        gt = out / "gt" / f"{pid}.musicxml"
        if not gt.exists():
            kern = json.loads(row["page"])["kern"]
            gt.parent.mkdir(parents=True, exist_ok=True)
            why = sl.kern_to_musicxml(kern, gt)
            if why != "ok":
                dropped[pid] = why
                continue
        work_group = re.sub(r"_\d+$", "", f"{comp}/{work}")
        manifest.append({"page_id": pid, "gt": str(gt), "image": str(img), "image_sha256": hashlib.sha256(img.read_bytes()).hexdigest(),
                         "archive": "smb-dev2-pages", "tier": "tuning", "song": work_group, "source_filename": fn})
    write_atomic(out / "manifest.jsonl", "".join(json.dumps(r) + "\n" for r in manifest))
    write_atomic(out / "regions.json", json.dumps(regions))
    rep = {"dev2_pages": len(pages), "manifest_rows": len(manifest), "dropped_truth": dropped,
           "regions": sum(len(v["regions"]) for v in regions.values()),
           "regions_with_kern": sum(r["has_kern"] for v in regions.values() for r in v["regions"])}
    write_atomic(out / "build_report.json", json.dumps(rep, indent=1))
    print(json.dumps({k: (v if k != "dropped_truth" else len(v)) for k, v in rep.items()}))


def write_atomic_bytes(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + f".{os.getpid()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


# ---------------------------------------------------------------- find (homr venv)
def find(a):
    """Run homr's staff and system detection on every page of a manifest (CPU). Resumable: pages already in the output are kept."""
    from homr.main import ProcessingConfig, detect_staffs_in_image
    from homr.system_repair import repair_systems
    out = Path(a.out)
    done = json.loads(out.read_text()) if out.exists() else {}
    rows = read_jsonl(a.manifest)
    if a.shard:
        i, n = map(int, a.shard.split("/"))
        rows = rows[i::n]
    cfg = ProcessingConfig(False, False, False, False, -1, False, bool(os.environ.get("HOMR_GPU")), False, False)   # segnet on GPU when HOMR_GPU is set (only its fp16 weights are installed)
    for k, r in enumerate(rows):
        pid = r["page_id"]
        if pid in done:
            continue
        try:
            multi, _img, debug, _title, _n, to_input = detect_staffs_in_image(r["image"], cfg)
            multi = repair_systems(debug, multi)
            systems = []
            for m in multi:
                staffs = m.staffs
                n_staves = sum(2 if s.is_grandstaff else 1 for s in staffs)
                pts = [to_input((s.min_x, s.min_y)) for s in staffs] + [to_input((s.max_x, s.max_y)) for s in staffs]
                x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
                y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
                unit_in = float(sum(s.average_unit_size for s in staffs) / len(staffs))
                unit_in *= abs(to_input((0, 1))[1] - to_input((0, 0))[1])   # unit size back to input pixels (vertical scale of the mapping)
                systems.append({"box": [x0, y0, x1, y1], "n_staves": n_staves, "unit": unit_in})
            systems.sort(key=lambda s: (s["box"][1], s["box"][0]))
            status = "ok" if systems else "no_systems"   # every system is cut whatever its staff count (Ruggero 2026-11-30: the model is not piano only)
            done[pid] = {"status": status, "systems": systems}
        except Exception as e:  # noqa: BLE001  homr raises plain Exception("No staffs found") and similar: record the page as failed, keep going
            done[pid] = {"status": "finder_failed", "systems": [], "error": f"{type(e).__name__}: {str(e)[:120]}"}
        write_atomic(out, json.dumps(done))
        print(k, pid, done[pid]["status"], len(done[pid]["systems"]), flush=True)


# ---------------------------------------------------------------- crops, decode (.venv-gpu)
def crop_boxes(box, unit, W, H, margin_v=MARGIN_V, margin_x=MARGIN_X):
    u = max(unit, MIN_UNIT)
    x0, y0, x1, y1 = box
    return [max(0, round(x0 - margin_x * u)), max(0, round(y0 - margin_v * u)), min(W, round(x1 + margin_x * u)), min(H, round(y1 + margin_v * u))]


def crops_of(manifest, systems, crop_dir: Path):
    """Yield (key, png path) for every system of every piano page; key = '<page_id>#<k>'. PNG written once."""
    import cv2
    for r in manifest:
        s = systems.get(r["page_id"])
        if not s or not s["systems"]:
            continue
        img = None
        for k, sy in enumerate(s["systems"]):
            p = crop_dir / f"{r['page_id']}_{k}.png"
            if not p.exists():
                img = cv2.imread(r["image"], cv2.IMREAD_GRAYSCALE) if img is None else img
                H, W = img.shape
                x0, y0, x1, y1 = crop_boxes(sy["box"], sy["unit"], W, H)
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp = p.with_name("." + p.name)
                cv2.imwrite(str(tmp) + ".png", img[y0:y1, x0:x1])
                os.replace(str(tmp) + ".png", p)
            yield f"{r['page_id']}#{k}", str(p)


def decode(a):
    import torch
    from train.predict_smt import BATCH, run_dims, run_encoder, run_target
    from train.train_smt import HEIGHT, MAX_LEN, detokenize, load_image, model_for
    from train.fast_decode import greedy
    from train.height_guard import check_height
    run = Path(a.run)
    check_height(run, HEIGHT)
    target = run_target(run)
    assert target in ("lmx", "lmxplus", "kern"), f"target {target} not wired in the page reader (lmx, lmxplus or kern)"
    manifest = read_jsonl(a.manifest)
    systems = json.loads(Path(a.systems).read_text())
    out = Path(a.out)
    done = {json.loads(l)["key"] for l in out.read_text().splitlines()} if out.exists() else set()
    jobs = [(k, p) for k, p in crops_of(manifest, systems, Path(a.crops)) if k not in done]
    print(f"{len(jobs)} systems to read, {len(done)} done", flush=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"   # CPU is only for smoke tests
    ck = torch.load(run / "last.pt", map_location=dev, weights_only=False)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).to(dev).eval()
    model.load_state_dict(ck["model"])
    imgs = {k: load_image(p) for k, p in jobs}
    jobs.sort(key=lambda j: imgs[j[0]].shape[1])
    with open(out, "a") as f, torch.no_grad():
        for b in range(0, len(jobs), BATCH):
            chunk = jobs[b:b + BATCH]
            x = torch.ones(len(chunk), 1, HEIGHT, max(imgs[k].shape[1] for k, _ in chunk))
            for i, (k, _) in enumerate(chunk):
                im = torch.from_numpy(imgs[k] / 255.0).float()
                x[i, 0, :, : im.shape[1]] = im
            seq, fin = greedy(model, model.forward_encoder(x.to(dev)), w2i, MAX_LEN)
            for (k, _), s, fi in zip(chunk, seq.tolist(), fin.tolist()):
                toks = [i2w[t] for t in s[1:]]
                toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
                text = {"lmx": " ".join(t for t in toks if t != "<pad>")} if target != "kern" else {"ekern": detokenize(toks)}
                f.write(json.dumps({"key": k, **text, "n_tokens": len(toks), "hit_max_len": not fi}) + "\n")
            f.flush()
            print(f"{b + len(chunk)} / {len(jobs)}", flush=True)


# ---------------------------------------------------------------- join (.venv)
def join_systems(xml_paths, out_path: Path):
    """Join per-system MusicXML files (one part each, in page order) into one part; measures are appended and renumbered, divisions are brought to the
    least common multiple, and a clef/key/time that repeats the running one is dropped. Returns the number of measures."""
    import xml.etree.ElementTree as ET
    trees = [ET.parse(p) for p in xml_paths]
    divs = []
    for t in trees:
        d = t.getroot().find("part/measure/attributes/divisions")
        divs.append(int(d.text) if d is not None else 1)
    L = math.lcm(*divs)
    base_part = trees[0].getroot().find("part")
    state, n = {}, 0
    for t, d in zip(trees, divs):
        part = t.getroot().find("part")
        if L // d != 1:
            for el in part.iter("duration"):
                el.text = str(int(el.text) * (L // d))
        for m in part.findall("measure"):
            n += 1
            m.attrib["number"] = str(n)
            att = m.find("attributes")
            if att is not None:
                for el in list(att):
                    if el.tag == "divisions":
                        el.text = str(L)
                    if el.tag in ("divisions", "staves") and n > 1:
                        att.remove(el)   # stated once, in the first measure of the page
                    elif el.tag in ("key", "time", "clef"):
                        k, sig = (el.tag, el.attrib.get("number", "")), ET.tostring(el)
                        if state.get(k) == sig:
                            att.remove(el)
                        state[k] = sig
                if len(att) == 0:
                    m.remove(att)
            if t is not trees[0]:
                base_part.append(m)
    ET.ElementTree(trees[0].getroot()).write(str(out_path), encoding="utf-8", xml_declaration=True)
    return n


def join(a):
    from train.predict_smt import convert_lines, run_target
    run = Path(a.run)
    target = run_target(run)
    key = "ekern" if target == "kern" else "lmx"
    systems = json.loads(Path(a.systems).read_text())
    preds = {r["key"]: r for r in read_jsonl(a.preds)}
    out = Path(a.out)
    xml_dir = out / "systems_xml"
    how = convert_lines(target, {k.replace("#", "_"): r[key] for k, r in preds.items()}, xml_dir)
    stats = {"pages": 0, "joined": 0, "systems": 0, "systems_unconvertible": 0, "pages_no_system_converted": 0}
    for pid, s in systems.items():
        if not s["systems"]:
            continue
        stats["pages"] += 1
        files = []
        for k in range(len(s["systems"])):
            stats["systems"] += 1
            p = xml_dir / f"{pid}_{k}.musicxml"
            if p.exists() and p.stat().st_size:
                files.append(p)
            else:
                stats["systems_unconvertible"] += 1
        if not files:
            stats["pages_no_system_converted"] += 1
            continue
        join_systems(files, out / f"{pid}.musicxml")
        stats["joined"] += 1
    write_atomic(out / "join_report.json", json.dumps(stats, indent=1))
    print(json.dumps(stats))


# ---------------------------------------------------------------- score (.venv)
def score(a):
    """Same comparison as ops/score_manifest.py, but every manifest page counts: no prediction file = the harness placeholder (unparseable) = NED 1.
    Also reports the score over the pages that have a prediction. Not a ledger row."""
    import shutil
    import subprocess
    import tempfile
    from eval import harness
    rows = [r for r in read_jsonl(a.manifest) if r["tier"] == a.tier]
    pred = Path(a.pred_dir)
    have = [i for i, r in enumerate(rows) if (pred / f"{r['page_id']}.musicxml").exists() and (pred / f"{r['page_id']}.musicxml").stat().st_size]
    pages, crashed = {}, []

    def run_batch(idx):
        """musicdiff over the pages idx; if it crashes on one (e.g. an 'inexpressible' duration in a joined page), split until the page is alone, then count it as a
        placeholder (NED 1) and list it in n_scorer_crash."""
        with tempfile.TemporaryDirectory() as w:
            w = Path(w)
            for sub in ("gt", "pred", "out"):
                (w / sub).mkdir()
            for i in idx:
                shutil.copy(rows[i]["gt"], w / "gt" / f"{i}.musicxml")
                src = pred / f"{rows[i]['page_id']}.musicxml"
                if i in have_set:
                    shutil.copy(src, w / "pred" / f"{i}.musicxml")
                else:
                    (w / "pred" / f"{i}.musicxml").write_text(harness.PLACEHOLDER)
            p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt", "--predicted_folder", "pred",
                                "--output_folder", "out"], cwd=w, capture_output=True, text=True)
            if p.returncode == 0:
                pages.update(harness._parse_csv(w / "out" / "output.csv"))
                return
        if len(idx) == 1:
            assert idx[0] in have_set, "the scorer crashed on a placeholder: " + p.stderr[-300:]
            crashed.append(rows[idx[0]]["page_id"])
            have_set.discard(idx[0])
            run_batch(idx)
            return
        h = len(idx) // 2
        run_batch(idx[:h])
        run_batch(idx[h:])

    have_set = set(have)
    run_batch(list(range(len(rows))))
    have = sorted(have_set)
    allp = [pages[i] for i in range(len(rows))]
    hv = [pages[i] for i in have]
    by_staves = {}
    if a.systems:   # break the score down by the page's most common staff count per system: 1, 2, 3, 4+; pages with no system found are their own group
        systems = json.loads(Path(a.systems).read_text())
        groups = {}
        for i, r in enumerate(rows):
            sy = systems.get(r["page_id"], {}).get("systems", [])
            if not sy:
                g = "no system found"
            else:
                counts = [x["n_staves"] for x in sy]
                m = max(set(counts), key=counts.count)
                g = f"{m} staves" if m <= 3 else "4+ staves"
            groups.setdefault(g, []).append(i)
        for g, idx in sorted(groups.items()):
            hv_g = [pages[i] for i in idx if i in have]
            by_staves[g] = {"n_pages": len(idx), "n_with_prediction": len(hv_g), "omr_ned_all_pages": harness._ned([pages[i] for i in idx]),
                            "omr_ned_pages_with_prediction": harness._ned(hv_g) if hv_g else None}
    res = {"by_page_staff_count": by_staves, "manifest": a.manifest, "pred_dir": str(pred), "n_pages": len(rows), "n_with_prediction": len(have), "n_placeholder": len(rows) - len(have), "n_scorer_crash": len(crashed), "scorer_crash_pages": crashed,
           "omr_ned_all_pages": harness._ned(allp), "omr_ned_pages_with_prediction": harness._ned(hv) if hv else None,
           "harness_hash": harness.harness_hash(), "note": "manifest scorer, no ledger row, not a result"}
    write_atomic(Path(a.out), json.dumps(res, indent=1))
    print(json.dumps(res))


def score_harness(a):
    """The frozen scorer itself (eval.harness.score, tuning tier, so no ledger look): writes data/eval/results/<model>/<eval_set>.tuning[.s<seed>].json.
    A page with no prediction file, or listed in --crash-list (pages on which musicdiff crashes, from `score`), gets None = the harness placeholder = NED 1."""
    from eval import harness
    rows = harness.load_manifest(a.eval_set, "tuning")
    crash = set(json.loads(Path(a.crash_list).read_text()).get("scorer_crash_pages", [])) if a.crash_list else set()
    files = {}
    for r in rows:
        p = Path(a.pred_dir) / f"{r['page_id']}.musicxml"
        files[r["page_id"]] = p if p.exists() and p.stat().st_size and r["page_id"] not in crash else None
    res = harness.score(a.model, a.eval_set, "tuning", files, seed_label=f"s{a.seed}" if a.seed else "")
    print(json.dumps({"model": a.model, "eval_set": a.eval_set, "seed": a.seed, "omr_ned": res["omr_ned"], "ci95": res["ci95"], "n_pages": res["n_pages"],
                      "n_replaced_by_placeholder": res["n_replaced_by_placeholder"], "n_scorer_crash": len(crash)}))


# ---------------------------------------------------------------- boxes
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u else 0.0


def match(found, truth, thr=0.5):
    """Greedy one-to-one matching by IoU; returns number of matches."""
    pairs = sorted(((iou(f, t), i, j) for i, f in enumerate(found) for j, t in enumerate(truth)), reverse=True)
    uf, ut, n = set(), set(), 0
    for v, i, j in pairs:
        if v <= thr:
            break
        if i not in uf and j not in ut:
            uf.add(i); ut.add(j); n += 1
    return n


def boxes(a):
    systems = json.loads(Path(a.systems).read_text())
    regions = json.loads(Path(a.regions).read_text())
    tot = {"pages": 0, "found": 0, "truth": 0, "matched": 0, "pages_same_count": 0}
    per_page = {}
    for pid, s in systems.items():
        if pid not in regions or s["status"] == "finder_failed":
            continue
        truth = [r["box"] for r in regions[pid]["regions"] if (r["in_system_set"] if a.kept_only else r["has_kern"])]
        found = [crop_boxes(x["box"], x["unit"], regions[pid]["W"], regions[pid]["H"], a.margin_v, a.margin_x) for x in s["systems"]]
        m = match(found, truth)
        per_page[pid] = [len(found), len(truth), m]
        tot["pages"] += 1; tot["found"] += len(found); tot["truth"] += len(truth); tot["matched"] += m
        tot["pages_same_count"] += len(found) == len(truth)
    tot["precision"] = tot["matched"] / tot["found"] if tot["found"] else None
    tot["recall"] = tot["matched"] / tot["truth"] if tot["truth"] else None
    tot["finder_failed_pages"] = sum(s["status"] == "finder_failed" for s in systems.values())
    tot["margin_v"], tot["margin_x"], tot["truth_set"] = a.margin_v, a.margin_x, "system-set regions" if a.kept_only else "regions with kern"
    print(json.dumps(tot))
    if a.out:
        write_atomic(Path(a.out), json.dumps({"total": tot, "per_page [found, truth, matched]": per_page}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("build-smb"); p.add_argument("--out", default=str(ROOT / "eval_pages/smb-dev2-pages")); p.set_defaults(f=build_smb)
    p = sp.add_parser("find"); p.add_argument("manifest"); p.add_argument("out"); p.add_argument("--shard"); p.set_defaults(f=find)
    p = sp.add_parser("decode"); p.add_argument("run"); p.add_argument("manifest"); p.add_argument("systems"); p.add_argument("crops"); p.add_argument("out"); p.set_defaults(f=decode)
    p = sp.add_parser("join"); p.add_argument("run"); p.add_argument("systems"); p.add_argument("preds"); p.add_argument("out"); p.set_defaults(f=join)
    p = sp.add_parser("score"); p.add_argument("manifest"); p.add_argument("pred_dir"); p.add_argument("out"); p.add_argument("--tier", default="tuning"); p.add_argument("--systems"); p.set_defaults(f=score)
    p = sp.add_parser("score-harness"); p.add_argument("model"); p.add_argument("eval_set"); p.add_argument("seed", type=int); p.add_argument("pred_dir")
    p.add_argument("--crash-list"); p.set_defaults(f=score_harness)
    p = sp.add_parser("boxes"); p.add_argument("systems"); p.add_argument("regions"); p.add_argument("--out"); p.add_argument("--kept-only", action="store_true")
    p.add_argument("--margin-v", type=float, default=MARGIN_V); p.add_argument("--margin-x", type=float, default=MARGIN_X); p.set_defaults(f=boxes)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
