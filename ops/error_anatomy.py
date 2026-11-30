"""Where the remaining error sits, for every (run, set) that has a result file and predictions.
Reads data/eval/results/<model>/<set>.<tier>[.sN].json, train/runs/<model>.sN/pred, the manifests and gt files. Writes
docs/reviews/error_anatomy_1130.json and .html. Rerun any time: new result files are picked up.
Extra prediction roots (colon separated, searched after train/runs and data/models/linz_runs): ERROR_ANATOMY_PRED_ROOTS.
Run: systemd-run --user --scope -p MemoryMax=40G /data/nfs/ruggsea/historical-omr/.venv/bin/python ops/error_anatomy.py"""
import json, re, difflib, collections, html, os, glob
from multiprocessing import Pool
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "data/eval/results"
RAW = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
OUT = ROOT / "docs/reviews/error_anatomy_1130"
CACHE = Path("/tmp/error_anatomy_cache.json")
WIDE_PX, HEIGHT = 1024, 256
PITCH = re.compile(r"^[A-G]$|^[A-G][#b]?-?\d$")
DUR = {"1024th", "512th", "256th", "128th", "64th", "32nd", "16th", "eighth", "quarter", "half", "whole", "breve", "long", "maxima", "dot"}
PLUS = re.compile(r"^(dynamics:|wedge:|pedal:)")

def kind(t):
    if PITCH.match(t): return "pitch"
    if t in DUR: return "duration"
    if t == "tuplet:start" or t == "tuplet:stop" or re.match(r"^\d+in\d+$", t): return "tuplet words"
    if t in ("natural", "sharp", "flat", "double-sharp", "flat-flat", "natural-flat", "natural-sharp") or t.startswith("key:"): return "accidental/key"
    if t.startswith(("clef:", "beats:", "beat-type:")) or t == "time": return "clef/time"
    if t.startswith(("beam:", "stem:")): return "beam/stem"
    if PLUS.match(t): return "dynamics/hairpin/pedal"
    if t.startswith("rest"): return "rest"
    if t == "measure": return "barline/measure"
    if t.startswith(("voice:", "staff:")): return "voice/staff"
    if t in ("chord", "backup", "forward"): return "chord/backup/forward"
    if t.startswith(("slur", "tied")): return "slur/tie"
    if t.startswith(("grace", "tremolo", "staccato", "accent", "tenuto", "fermata", "arpeggiate", "trill", "strong-accent", "print-object")): return "ornament/articulation"
    return "other"

def align(truth, pred):
    """Edit counts per token class: substitutions (by truth class), deletions (truth class), insertions (pred class)."""
    ed = collections.Counter()
    sm = difflib.SequenceMatcher(a=truth, b=pred, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal": continue
        n = min(i2 - i1, j2 - j1)
        for t in truth[i1:i1 + n]: ed[kind(t)] += 1
        for t in truth[i1 + n:i2]: ed[kind(t)] += 1
        for t in pred[j1 + n:j2]: ed[kind(t)] += 1
    return ed

def truth_flags(gt):
    if not gt.endswith((".musicxml", ".xml")): return None, None
    x = Path(gt).read_text(errors="ignore")
    return "<time-modification>" in x, bool(re.search(r"<dynamics>|<wedge|<pedal", x))

def image_widths(rows, sizes):
    for r in rows:
        if r["image"] not in sizes:
            w, h = Image.open(r["image"]).size
            sizes[r["image"]] = w * HEIGHT / h
    return sizes

def align_job(args):
    key, items = args   # items: [(pid, truth, pred)]
    tot, ed = collections.Counter(), collections.Counter()
    plus_pred = 0
    for pid, truth, pred in items:
        plus_pred += sum(bool(PLUS.match(t)) for t in pred)
        pred = [t for t in pred if not PLUS.match(t)]
        for t in truth: tot[kind(t)] += 1
        ed.update(align(truth, pred))
    return key, {"truth_tokens": dict(tot), "edits": dict(ed), "plus_tokens_predicted": plus_pred, "lines": len(items)}

def list_results():
    out = []
    for f in sorted(RES.glob("*/*.json")):
        stem = f.name[:-5]
        m = re.match(r"^(.*)\.s(\d+)$", stem)
        seed, stem = (int(m.group(2)), m.group(1)) if m else (0, stem)
        if "." not in stem: continue
        eset, tier = stem.rsplit(".", 1)
        out.append({"file": f, "model": f.parent.name, "set": eset, "tier": tier, "seed": seed, "run": f"{f.parent.name}.s{seed}"})
    return out

EXTRA_PRED_ROOTS = [Path(x) for x in os.environ.get("ERROR_ANATOMY_PRED_ROOTS", "").split(":") if x]   # e.g. /data/nfs/datasets/historical-omr/runs (other accounts)

def find_pred(run, eset, tier):
    for base in (ROOT / "train/runs", ROOT / "data/models/linz_runs", *EXTRA_PRED_ROOTS):
        p = base / run / "pred" / f"{eset}.{tier}.jsonl"
        if p.exists(): return p
    return None

def find_manifest(eset):
    for name in (eset, re.sub(r"-(dev|val)$", "", eset)):
        p = ROOT / "data/eval" / name / "manifest.jsonl"
        if p.exists(): return p
    return None

def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    sizes = cache.setdefault("sizes", {}); flags_cache = cache.setdefault("flags", {}); align_cache = cache.setdefault("align", {})
    jobs, entries, skipped = [], [], []
    for r in list_results():
        res = json.load(open(r["file"]))
        pred_file = find_pred(r["run"], r["set"], r["tier"]); man_file = find_manifest(r["set"])
        if pred_file is None or man_file is None:
            skipped.append({"run": r["run"], "set": r["set"], "tier": r["tier"], "why": "no predictions" if pred_file is None else "no manifest"}); continue
        man = {x["page_id"]: x for x in map(json.loads, man_file.read_text().splitlines())}
        pages = res["pages"]
        preds = {x["page_id"]: x for x in map(json.loads, pred_file.read_text().splitlines())}
        pred_dir = pred_file.parent / pred_file.name[:-6]
        sizes = image_widths([man[p["page_id"]] for p in pages], sizes)
        rows = []
        for p in pages:
            pid = p["page_id"]; m = man[pid]
            if m["gt"] not in flags_cache: flags_cache[m["gt"]] = truth_flags(m["gt"])
            tup, dyn = flags_cache[m["gt"]]
            pr = preds.get(pid)
            failed = pr is None or pr.get("hit_max_len", False) or not (pred_dir / f"{pid}.musicxml").exists()
            rows.append({"page_id": pid, "ed": p["ed"], "n": p["numsyms"], "errors": p["errors"], "tuplet": tup, "dynamics": dyn,
                         "wide": sizes[m["image"]] > WIDE_PX, "failed": failed})
        pooled = sum(x["ed"] for x in rows) / sum(x["n"] for x in rows)
        print(f'{r["run"]:28s} {r["set"]:18s} {r["tier"]:7s} pooled {pooled:.4f} omr_ned {res["omr_ned"]:.4f}')
        assert round(pooled, 4) == round(res["omr_ned"], 4), (r, pooled, res["omr_ned"])
        e = {"run": r["run"], "model": r["model"], "seed": r["seed"], "set": r["set"], "tier": r["tier"], "omr_ned": res["omr_ned"], "pooled": pooled,
             "pages": len(rows), "scored_at": res["scored_at"], "rows": rows}
        has_truth = lambda pid: bool(man[pid].get("source_filename")) and (RAW / (man[pid]["source_filename"] + ".lmx")).exists()
        if "olimpic" in r["set"]:
            key = f'{r["run"]}|{r["set"]}|{r["tier"]}|{res["scored_at"]}|{pred_file.stat().st_size}'
            e["align_key"] = key
            if key not in align_cache:
                items = []
                for p in pages:
                    pid = p["page_id"]
                    if not has_truth(pid): continue
                    truth = (RAW / (man[pid]["source_filename"] + ".lmx")).read_text().split()
                    pr = preds.get(pid)
                    items.append((pid, truth, (pr.get("lmxplus") or pr["lmx"]).split() if pr else []))
                jobs.append((key, items))
        entries.append(e)
    if jobs:
        with Pool(8) as pool:
            for key, v in pool.imap_unordered(align_job, jobs): align_cache[key] = v; print("aligned", key)
    CACHE.write_text(json.dumps(cache))
    entries = [summarise(e, align_cache) for e in entries]
    json.dump({"entries": entries, "skipped": skipped}, open(str(OUT) + ".json", "w"), indent=1)
    Path(str(OUT) + ".html").write_text(render(entries, skipped))
    print("wrote", OUT)

def part(rows, sel):
    s = [x for x in rows if sel(x)]
    ed = sum(x["ed"] for x in s); n = sum(x["n"] for x in s)
    return {"pages": len(s), "ed": ed, "numsyms": n, "pooled": ed / n if n else None}

def summarise(e, align_cache):
    rows = e.pop("rows"); tot_ed = sum(x["ed"] for x in rows); tot_n = sum(x["n"] for x in rows)
    cls = {}
    for name, sel in (("tuplet lines", lambda x: x["tuplet"]), ("dynamics/pedal lines", lambda x: x["dynamics"]),
                      (f"wide lines (>{WIDE_PX}px at h{HEIGHT})", lambda x: x["wide"]), ("failed / length-limit lines", lambda x: x["failed"])):
        if name in ("tuplet lines", "dynamics/pedal lines") and rows[0][("tuplet" if name.startswith("tuplet") else "dynamics")] is None:
            cls[name] = None; continue
        inn = part(rows, sel); out = part(rows, lambda x: not sel(x))
        inn["share_of_error"] = inn["ed"] / tot_ed if tot_ed else 0
        inn["pooled_on_other_lines"] = out["pooled"]
        cls[name] = inn
    cat = collections.Counter()
    for x in rows: cat.update(x["errors"])
    e["line_classes"] = cls
    e["musicdiff_categories"] = {k: {"count": v, "share": v / tot_ed if tot_ed else 0} for k, v in cat.most_common()}
    e["total_ed"] = tot_ed; e["total_numsyms"] = tot_n
    if "align_key" in e:
        a = align_cache[e.pop("align_key")]
        tot_edits = sum(a["edits"].values())
        e["token_classes"] = {k: {"edits": a["edits"].get(k, 0), "share": a["edits"].get(k, 0) / tot_edits if tot_edits else 0, "truth_tokens": a["truth_tokens"].get(k, 0),
                                  "rate": a["edits"].get(k, 0) / a["truth_tokens"][k] if a["truth_tokens"].get(k) else None}
                              for k in sorted(set(a["edits"]) | set(a["truth_tokens"]), key=lambda k: -a["edits"].get(k, 0))}
        e["token_edits_total"] = tot_edits; e["plus_tokens_predicted"] = a["plus_tokens_predicted"]
    return e

def top2(e):
    if "token_classes" in e:
        return [(k, v["share"], v["rate"]) for k, v in list(e["token_classes"].items())[:2]], "token class"
    return [(k.replace("wrong ", ""), v["share"], None) for k, v in list(e["musicdiff_categories"].items())[:2]], "error category"

def pct(x): return "n/a" if x is None else f"{100 * x:.0f}%"
def num(x): return "n/a" if x is None else f"{x:.3f}"

def sentence(e):
    t, what = top2(e)
    s = f'{e["run"]}: pooled error {e["pooled"]:.3f} on {e["pages"]} lines. Largest {what}s: ' + " and ".join(f"{k} ({pct(sh)} of the error" + (f", {num(r)} of its tokens wrong" if r is not None else "") + ")" for k, sh, r in t) + "."
    return s

CSS = open(ROOT / "docs/reviews/clean_drawn_anatomy_1130.html").read().split("</style>")[0] + "</style>" if (ROOT / "docs/reviews/clean_drawn_anatomy_1130.html").exists() else "<style></style>"

def render(entries, skipped):
    h = [CSS.replace("<title>Clean-picture errors</title>", ""), "<title>Error anatomy by model and set</title><div class=wrap><h1>Where the remaining error sits</h1>",
         "<p class=sub>One section per test set. Each row is one trained run. Error is the pooled musicdiff error (edits divided by symbols over all lines), the same number as the result file. "
         "A line class share is the part of all edits that falls on lines of that class. Line classes are read from the true MusicXML. Token classes come from aligning the predicted and true LMX text, so they exist for the OLiMPiC sets only (and only for lines whose LMX truth file exists, 4 lines of the scanned set have none); the dynamics tokens of LMX-plus runs are removed before alignment because the OLiMPiC LMX truth has none.</p>"]
    sets = collections.defaultdict(list)
    for e in entries: sets[(e["set"], e["tier"])].append(e)
    for (s, tier), es in sorted(sets.items()):
        es.sort(key=lambda e: (e["model"], e["seed"]))
        h.append(f"<h2>{html.escape(s)} ({html.escape(tier)})</h2><div class=tw><table><tr><th>run<th>pooled<th>lines<th>tuplet lines<th>dynamics lines<th>wide lines<th>failed lines<th>largest classes</tr>")
        for e in es:
            c = e["line_classes"]
            def cell(k):
                v = c[k] if k in c else None
                return "<td class=mono>n/a" if v is None else f'<td class=mono>{pct(v["share_of_error"])} <span class=mut>({v["pages"]} lines, {num(v["pooled"])})</span>'
            keys = list(c)
            t, _ = top2(e)
            h.append(f'<tr><td class=mono>{html.escape(e["run"])}<td class=mono>{e["pooled"]:.4f}<td class=mono>{e["pages"]}' + "".join(cell(k) for k in keys) + "<td>" + html.escape(", ".join(f"{k} {pct(sh)}" for k, sh, _ in t)) + "</tr>")
        h.append("</table></div><p class=mut>Line class cells: share of all edits, then number of lines in the class and their pooled error. Failed lines are those that hit the length limit or have no converted MusicXML.</p>")
        tk = [e for e in es if "token_classes" in e]
        if tk:
            classes = [k for k in tk[0]["token_classes"]]
            h.append("<h3>Token classes (share of all edits; error rate of the class in brackets)</h3><div class=tw><table><tr><th>run" + "".join(f"<th>{html.escape(k)}" for k in classes) + "</tr>")
            for e in tk:
                h.append(f'<tr><td class=mono>{html.escape(e["run"])}' + "".join(f'<td class=mono>{pct(e["token_classes"][k]["share"])} <span class=mut>({num(e["token_classes"][k]["rate"])})</span>' if k in e["token_classes"] else "<td>" for k in classes) + "</tr>")
            h.append("</table></div>")
        h.append("<h3>MusicDiff error categories (share of all edits)</h3>")
        cats = collections.Counter()
        for e in es:
            for k, v in e["musicdiff_categories"].items(): cats[k] += v["count"]
        cl = [k for k, _ in cats.most_common(9)]
        h.append("<div class=tw><table><tr><th>run" + "".join(f"<th>{html.escape(k.replace('wrong ', ''))}" for k in cl) + "</tr>")
        for e in es:
            h.append(f'<tr><td class=mono>{html.escape(e["run"])}' + "".join(f'<td class=mono>{pct(e["musicdiff_categories"].get(k, {"share": 0})["share"])}' for k in cl) + "</tr>")
        h.append("</table></div><div class=verdict>" + "".join(f"<p>{html.escape(sentence(e))}</p>" for e in es) + "</div>")
    today = [x for x in skipped if (ROOT / "train/runs" / x["run"]).exists() or x["run"].startswith("beat2")]
    if today:
        h.append("<h2>Not analysed</h2><p class=mut>" + html.escape("; ".join(f'{x["run"]} {x["set"]}.{x["tier"]} ({x["why"]})' for x in today)) + "</p>")
    h.append("</div>")
    return "\n".join(h)

if __name__ == "__main__":
    main()
