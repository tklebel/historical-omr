"""Hackathon demo page (T85): decode 12 fixed lines (+ the clean drawn twins of the 6 OLiMPiC ones) with one run, engrave the prediction and the truth
with Verovio, score every line with the same musicdiff call as the harness, name the failure classes with analysis/error_atlas.py, write an HTML page.
No ledger row, no harness result file: eval/harness.py is only read (PLACEHOLDER), eval/ and data/eval/ are never written.

usage: python ops/demo_page.py <run_dir> <out_dir> [--decode-only] [--greedy]
  run_dir: folder with manifest.json + last.pt (target lmx or lmxplus; encoder, sizes and target are read from the manifest)
  out_dir: gets decoded.jsonl, xml/, engraved/, panels/, results.json, page.html (everything), public/ (the same without the SMB panels: SMB is CC-BY-NC, no redistribution)
  Step 1 needs a GPU python (.venv-gpu) and runs alone with --decode-only; step 2 needs the CPU .venv (music21, verovio, musicdiff). docs/demo_1201/REBUILD.sh runs both.
The line list is docs/demo_1201/lines.json (fixed, not recomputed when the run changes). Decoding is greedy, batch 1 (a line decoded alone can differ in a symbol
from the same line inside the batch of 48 of the evaluation run)."""
import base64
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))   # train_smt imports its sibling modules as top-level names
SHARED = Path("/data/nfs/datasets/historical-omr/shared/demo_1201")
CUTS = ROOT / "data/demo/crops_1129/cuts.jsonl"
PANEL_W = 1500


def manifest(eval_set):
    return {r["page_id"]: r for r in map(json.loads, (ROOT / "data/eval" / eval_set / "manifest.jsonl").read_text().splitlines())}


def demo_items():
    """Rows {id, set, why, image, gt (or None), twin_image, source, licence}. Twins of OLiMPiC lines get their own row id <id>.twin."""
    spec = json.loads((ROOT / "docs/demo_1201/lines.json").read_text())["lines"]
    olim, drawn, smb = manifest("olimpic-scanned"), manifest("olimpic-drawn"), manifest("smb-dev2")
    cuts = {r["id"]: r for r in map(json.loads, CUTS.read_text().splitlines())}
    items = []
    for s in spec:
        i = s["id"]
        if s["set"] == "olimpic":
            items.append({**s, "image": olim[i]["image"], "gt": olim[i]["gt"], "source": f"OLiMPiC scanned tuning line, {olim[i]['source_filename']}", "licence": "CC BY-SA (UFAL, Charles University)"})
            items.append({"id": i + ".twin", "set": "twin", "of": i, "why": "the clean drawn twin of " + i + " (same truth)", "image": drawn[i]["image"], "gt": olim[i]["gt"],
                          "source": "OLiMPiC synthetic picture of the same line", "licence": "CC BY-SA (UFAL, Charles University)"})
        elif s["set"] == "smb":
            items.append({**s, "image": smb[i]["image"], "gt": str(SHARED / s["gt"]), "source": f"SMB dev2, {smb[i]['source_filename']}", "licence": "CC-BY-NC-4.0, no redistribution: private bundle only"})
        else:
            c = cuts[i]
            items.append({**s, "image": str(ROOT / c["file"]), "gt": None, "source": f"{c['source_url']} (box {c['box_xyxy_fullres']})", "licence": f"{c['rights_class']} (Bavarian State Library), no true score"})
    return items


def decode(run: Path, out_dir: Path, greedy_only: bool = False):
    """GPU step: decode of every item, batch 1, same loading and picture preparation as train/predict_smt.py decode. Default: beam 8, then Tim's bar-sum rerank among the
    hypotheses (ops/beam_rerank.pick, issue #53), the decode shown at the talk. --greedy: the KV-cache greedy decoder."""
    import torch
    from predict_smt import run_dims, run_encoder, run_target
    from train.fast_decode import greedy
    from train.height_guard import check_height
    from train.train_smt import HEIGHT, MAX_LEN, load_image, model_for
    sys.path.insert(0, str(ROOT / "ops"))
    from beam_rerank import pick
    from train.beam_decode import beam_decode_nbest
    check_height(run, HEIGHT)
    target = run_target(run)
    mode = "greedy" if greedy_only else "beam 8 + bar-sum rerank"
    assert target in ("lmx", "lmxplus"), f"{run}: target {target}; the demo reads LMX or LMX-plus runs"
    ck = torch.load(run / "last.pt", map_location="cuda", weights_only=False)
    w2i = ck["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    model = model_for(w2i, encoder=run_encoder(run), pretrained=False, **run_dims(run)).cuda().eval()
    model.load_state_dict(ck["model"])
    rows = []
    with torch.no_grad():
        for it in demo_items():
            im = torch.from_numpy(load_image(it["image"]) / 255.0).float()
            x = torch.ones(1, 1, HEIGHT, im.shape[1])
            x[0, 0] = im
            enc = model.forward_encoder(x.cuda())
            if greedy_only:
                seq, finished = greedy(model, enc, w2i, MAX_LEN)
                toks = [i2w[t] for t in seq[0].tolist()[1:]]
                fin, k = bool(finished[0]), 0
            else:
                hyps = beam_decode_nbest(model, enc, w2i, MAX_LEN, beam=8)[0]
                hs = []
                for ids, logp, f in hyps:
                    t = [i2w[j] for j in ids]
                    t = t[: t.index("<eos>")] if "<eos>" in t else t
                    hs.append({"lmx": " ".join(w for w in t if w != "<pad>"), "logp": logp, "fin": f})
                k = pick(hs, "barsum")
                toks, fin = hs[k]["lmx"].split(), hs[k]["fin"]
            toks = toks[: toks.index("<eos>")] if "<eos>" in toks else toks
            rows.append({"id": it["id"], "lmx": " ".join(t for t in toks if t != "<pad>"), "n_tokens": len(toks), "hit_max_len": not fin, "decode": mode, "pick": k})
            print(it["id"], len(toks), "tokens", mode, "pick", k, flush=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "decoded.jsonl.part"
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows))
    tmp.rename(out_dir / "decoded.jsonl")


def score_lines(pairs: dict, work: Path) -> dict:
    """{id: (gt_path, pred_path or None)} -> {id: (edit distance, symbols)} with the harness call: musicdiff --ml_training_evaluation, a missing prediction is the harness placeholder."""
    from eval.harness import PLACEHOLDER
    for sub in ("gt", "pred", "out"):
        shutil.rmtree(work / sub, ignore_errors=True)
        (work / sub).mkdir(parents=True)
    ids = list(pairs)
    for k, i in enumerate(ids):
        gt, pred = pairs[i]
        shutil.copy(gt, work / "gt" / f"{k}.musicxml")
        if pred:
            shutil.copy(pred, work / "pred" / f"{k}.musicxml")
        else:
            (work / "pred" / f"{k}.musicxml").write_text(PLACEHOLDER)
    p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt", "--predicted_folder", "pred", "--output_folder", "out"],
                       cwd=work, capture_output=True, text=True, timeout=1800)
    if p.returncode:
        sys.exit(f"musicdiff exited {p.returncode}: {p.stderr[-500:]}")
    rows = list(csv.reader(open(work / "out" / "output.csv"), skipinitialspace=True))
    head, res = rows[0], {}
    for r in rows[1:]:
        if not r or r[0] == "Total:" or r[1] == "gtpath":
            continue
        d = dict(zip(head, r))
        res[ids[int(Path(d["gtpath"]).stem)]] = (int(d["OMR-ED (OMR Edit Distance)"]), int(d["total numsyms (in both scores)"]))
    missing = set(ids) - set(res)
    if missing:
        sys.exit(f"musicdiff dropped {sorted(missing)}")
    return res


def engrave(xml: Path, png: Path) -> str:
    """MusicXML -> one-page PNG with Verovio (the project renderer for drawn lines, train/build_pdmx_lines.py), one system, natural width."""
    import cairosvg
    import verovio
    from PIL import Image
    verovio.enableLog(verovio.LOG_OFF)
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 100000, "pageHeight": 5000, "adjustPageWidth": True, "adjustPageHeight": True, "breaks": "none", "header": "none", "footer": "none",
                   "scale": 60, "pageMarginLeft": 20, "pageMarginRight": 20, "pageMarginTop": 20, "pageMarginBottom": 20})
    if not xml.exists() or not tk.loadData(xml.read_text(errors="replace")) or tk.getPageCount() < 1:
        return "cannot engrave"
    with tempfile.TemporaryDirectory() as d:
        cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=str(Path(d) / "r.png"), background_color="white", scale=1.0)
        Image.open(Path(d) / "r.png").convert("L").save(png, optimize=True)
    return "ok"


def failure_classes(gt: Path, pred: Path) -> tuple[str, list]:
    """Plain-words classes from analysis/error_atlas.compare: count of mistakes per kind, most frequent first (notation elements such as slurs and beams are left out)."""
    from analysis.error_atlas import KINDS, compare
    r = compare(gt, pred if pred.exists() else None)
    c = Counter(e["k"] for e in r["errors"] if not e["k"].startswith("el_"))
    if r.get("failed"):
        return f"line not read: {r['failed']}", []
    if not c:
        el = Counter(e["k"] for e in r["errors"] for _ in range(e.get("n", 1)) if e["k"].startswith("el_"))
        if el:   # only notation marks differ (tuplet marks, slurs, beams, ...): name them
            return "no note-level mistake; marks differ: " + "; ".join(f"{n} x {KINDS[k][1][0].lower() + KINDS[k][1][1:]}" for k, n in el.most_common(3)), []
        return "no note-level mistake found", []
    top = [(KINDS[k][1], n) for k, n in c.most_common(4)]
    return "; ".join(f"{n} x {lab[0].lower() + lab[1:]}" for lab, n in top), [e["t"] for e in r["errors"] if not e["k"].startswith("el_")][:3]


def font(size):
    from PIL import ImageFont
    for f in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def panel(rows: list, out: Path):
    """rows [(caption, png path or None)] -> one PNG, every picture scaled to PANEL_W wide, caption above it."""
    from PIL import Image, ImageDraw
    parts = []
    for cap, p in rows:
        im = Image.open(p).convert("L") if p and Path(p).exists() else Image.new("L", (PANEL_W, 60), 235)
        h = max(20, round(im.height * PANEL_W / im.width))
        parts.append((cap, im.resize((PANEL_W, h), Image.LANCZOS) if p and Path(p).exists() else im))
    H = sum(im.height + 34 for _, im in parts)
    sheet = Image.new("L", (PANEL_W + 20, H + 10), 255)
    d, y = ImageDraw.Draw(sheet), 6
    for cap, im in parts:
        d.text((10, y + 4), cap, fill=0, font=font(20))
        sheet.paste(im, (10, y + 32))
        y += im.height + 34
    sheet.save(out, optimize=True)


def build(run: Path, out_dir: Path):
    from train.predict_smt import _convert_one, run_target
    items = demo_items()
    dec = {r["id"]: r for r in map(json.loads, (out_dir / "decoded.jsonl").read_text().splitlines())}
    target = run_target(run)
    for sub in ("xml", "engraved", "panels"):
        (out_dir / sub).mkdir(exist_ok=True)
    status = {}
    for it in items:   # xml/<id>.musicxml = prediction
        status[it["id"]] = _convert_one((target, dec[it["id"]]["lmx"], str(out_dir / "xml" / f"{it['id']}.musicxml")))
        if status[it["id"]] != "ok":
            (out_dir / "xml" / f"{it['id']}.musicxml").unlink(missing_ok=True)
    scored = [it for it in items if it["gt"]]
    with tempfile.TemporaryDirectory() as w:
        ned = score_lines({it["id"]: (it["gt"], out_dir / "xml" / f"{it['id']}.musicxml" if (out_dir / "xml" / f"{it['id']}.musicxml").exists() else None) for it in scored}, Path(w))
    res = []
    for it in items:
        i, pred = it["id"], out_dir / "xml" / f"{it['id']}.musicxml"
        r = {**it, "convert": status[i], "n_tokens": dec[i]["n_tokens"], "decode": dec[i].get("decode", "greedy"), "hit_max_len": dec[i]["hit_max_len"], "lmx": dec[i]["lmx"]}
        r["pred_engraved"] = engrave(pred, out_dir / "engraved" / f"{i}.pred.png")
        if it["gt"]:
            r["truth_engraved"] = engrave(Path(it["gt"]), out_dir / "engraved" / f"{i}.truth.png") if it["set"] != "twin" else None
            ed, n = ned[i]
            r["ned"], r["ed"], r["symbols"] = ed / n, ed, n
            r["classes"], r["examples"] = failure_classes(Path(it["gt"]), pred)
            if r["classes"] == "no note-level mistake found" and ed:
                r["classes"] += f"; the {ed} remaining edits are marks such as slurs, beams, ornaments or text"
        else:
            r["classes"] = "no true score for an old scan: nothing is scored" + ("; the model did not finish (repeated output up to the length limit)" if r["hit_max_len"] else "")
        rows = [("scan" if it["set"] != "twin" else "clean drawn twin", it["image"])]
        if it["set"] in ("olimpic", "smb"):
            rows.append(("true score, engraved from the truth file", out_dir / "engraved" / f"{i}.truth.png"))
        rows.append(("model output, engraved" + (f"   OMR-NED {r['ned']:.3f}" if "ned" in r else "   (no true score)"), out_dir / "engraved" / f"{i}.pred.png" if r["pred_engraved"] == "ok" else None))
        panel(rows, out_dir / "panels" / f"{i}.png")
        res.append(r)
    (out_dir / "results.json").write_text(json.dumps({"run": str(run), "manifest": json.loads((run / "manifest.json").read_text()), "last_pt_size": (run / "last.pt").stat().st_size, "lines": res}, indent=1))
    write_html(run, out_dir, res)


def write_html(run: Path, out_dir: Path, res: list):
    m = {**json.loads((run / "manifest.json").read_text()), "_run_name": run.name, "_decode": res[0].get("decode", "greedy")}
    pub = out_dir / "public"
    shutil.rmtree(pub, ignore_errors=True)
    (pub / "panels").mkdir(parents=True)
    for r in res:
        if r["set"] != "smb":
            shutil.copy(out_dir / "panels" / f"{r['id']}.png", pub / "panels" / f"{r['id']}.png")
    for name, rows, inline in (("page.html", res, False), ("page_inline.html", res, True)):
        (out_dir / name).write_text(html(m, rows, out_dir / "panels", inline))
    for name, inline in (("page.html", False), ("page_inline.html", True)):
        (pub / name).write_text(html(m, [r for r in res if r["set"] != "smb"], pub / "panels", inline, private_omitted=True))


AUDITED = ("On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. "
           "We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data.")
EXTRA = ("the converter from the model text to MusicXML is outside the scorer hash (mean 0.158 without the added direction symbols); "
         "the numbers with the rerank (0.1337 / 0.1186 / 0.1424) are one run each and the rerank rule was tuned on these lines; "
         "SMB dev2 is not called clean; the encoder was pretrained on IMSLP images.")


def html(m, res, pdir: Path, inline: bool, private_omitted=False) -> str:
    sc = [r for r in res if r["set"] in ("olimpic", "smb")]
    tw = [r for r in res if r["set"] == "twin"]
    mean = lambda rs: sum(r["ed"] for r in rs) / sum(r["symbols"] for r in rs) if rs else float("nan")
    def img(r):
        p = pdir / f"{r['id']}.png"
        src = "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() if inline else f"panels/{r['id']}.png"
        return f'<img src="{src}" alt="{escape(r["id"])}" style="max-width:100%">'
    def card(r):
        head = {"olimpic": "OLiMPiC scanned tuning line", "smb": "SMB dev2 system", "pool": "Old scan, no true score", "twin": "Clean drawn twin"}[r["set"]]
        s = f'<section><h3>{escape(r["id"])} <small>{head}</small></h3><p>{escape(r["why"])}</p>'
        if "ned" in r:
            s += f'<p><b>OMR-NED of this line: {r["ned"]:.3f}</b> ({r["ed"]} edits over {r["symbols"]} symbols)</p>'
        s += f'<p>Failure classes: {escape(r["classes"])}</p>'
        if r.get("note"):
            s += f'<p><i>Note: {escape(r["note"])}</i></p>'
        if r.get("examples"):
            s += "<ul>" + "".join(f"<li>{escape(t)}</li>" for t in r["examples"]) + "</ul>"
        s += img(r) + f'<p class="src">Source: {escape(r["source"])}. Licence: {escape(r["licence"])}. Output: {r["n_tokens"]} tokens, conversion {escape(r["convert"])}.</p></section>'
        return s
    order = [r for r in res if r["set"] != "twin"]
    twin = {r["of"]: r for r in tw}
    body = ""
    for r in order:
        body += card(r)
        if r["id"] in twin:
            body += card(twin[r["id"]])
    note = "<p><i>The 3 SMB systems are left out of this copy: the SMB data is CC-BY-NC with no redistribution. They are in the private bundle.</i></p>" if private_omitted else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Reading scanned piano lines: demo page</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1100px;margin:1em auto;padding:0 1em}}section{{border-top:1px solid #999;padding:.6em 0;break-inside:avoid}}small{{color:#555;font-weight:normal}}.src{{font-size:.8em;color:#444}}</style></head><body>
<h1>Reading scanned piano lines with a small model</h1>
<p>Model: run <b>{escape(m['_run_name'])}</b>, step {m.get('step')}, {m.get('params', 0) / 1e6:.0f} M parameters, target {escape(str(m.get('target')))}, random start (seed) {m.get('seed')}.
Decoding: {escape(m['_decode'])}, one line at a time. Each score is OMR-NED: edits needed to turn the output into the true score, divided by the number of symbols (lower is better).</p>
<p><b>What the numbers say.</b> {escape(AUDITED)}</p>
<p>Also: {escape(EXTRA)}</p>
<p><b>Labels.</b> These are {len([r for r in sc if r['set'] == 'olimpic'])} OLiMPiC lines picked by hand for variety, {len([r for r in sc if r['set'] == 'smb'])} SMB dev2 systems picked by a percentile rule, and 3 old scans with no true score. Tuning data only, never the sealed test set.
They are a sample, not a result: OMR-NED over all {len(sc)} lines with a true score is {mean(sc):.3f} (n = {len(sc)} lines, one model start); on their {len(tw)} clean drawn twins {mean(tw):.3f}. The full-set numbers are in the table of the script. No claim of generalisation.</p>
{note}{body}</body></html>"""


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    run, out_dir = Path(a[0]).resolve(), Path(a[1]).resolve()
    if "--decode-only" in sys.argv:
        return decode(run, out_dir, "--greedy" in sys.argv)
    if not (out_dir / "decoded.jsonl").exists():
        sys.exit(f"{out_dir}/decoded.jsonl missing: run with --decode-only on a GPU python first (docs/demo_1201/REBUILD.sh does both)")
    build(run, out_dir)


if __name__ == "__main__":
    main()
