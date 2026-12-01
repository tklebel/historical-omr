"""Build the data files of the error atlas tool from analysis/error_atlas.py output.

usage: python analysis/error_atlas_site.py BUILD_DIR SITE_DIR MODEL=PRED_DIR:RESULT_JSON [...]
  BUILD_DIR   holds records.jsonl and meta.json from analysis/error_atlas.py
  SITE_DIR    gets data/summary.js and data/chunk_NNN.js (40 lines each: scan as base64 JPEG, MusicXML with note ids,
              mistakes per model); the tool page (index.html) is copied in by hand
  RESULT_JSON the harness result file of the same predictions, for the per-line OMR-NED shown in the tool
"""
import base64
import re
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.error_atlas import ELEMENTS, KINDS, MANIFEST, read  # noqa: E402

CHUNK = 40
def display_order():
    """KINDS order with the kinds added later shown next to their relatives (the TSV keeps the KINDS order)."""
    after = {"tuplet_lost": ["tuplet_lost_hidden", "tremolo_lost"], "note_extra": ["staff_swap"]}
    moved = {k for v in after.values() for k in v}
    order = []
    for k in KINDS:
        if k in moved:
            continue
        order.append(k)
        order += [x for x in after.get(k, []) if x in KINDS]
    return order


def units(e):
    """Count of a record in its unit: marks for element records, true notes or rests when it names true ones, else predicted ones."""
    return e.get("n") or (len(e["g"]) if e["g"] else max(len(e["p"]), 1))


def label_of(m):
    """Short display name of a model id: homr-0.7.1 -> homr 0.7.1, smt-beat2.agerender.s0 -> round C s0, textmind40k.s1 -> textmind40k s1."""
    if m.startswith("homr"):
        return "homr " + m.split("-", 1)[1]
    m2 = re.sub(r"^smt-", "", m)
    if m2.startswith(("beat2.agerender.", "beat3.agerender.")):
        return "round C " + m2.rsplit(".", 1)[1]
    m2, dec = (m2.split(".beam", 1)[0], " " + m2.split(".beam", 1)[1].split(".")[0].split("rerank")[0].join(["beam", ""]).replace("beam8", "rerank" if "rerank" in m2 else "beam8")) if ".beam" in m2 else (m2, "")
    m2 = re.sub(r"\.s(\d+)(?=$|\.)", r" s\1", m2)
    m2 = re.sub(r"\.avg([A-Z])$", r" avg", m2)
    return re.sub(r"\.step(\d+)$", lambda x: f" @{int(x.group(1)) // 1000}k", m2) + dec + (" + voice reset" if m.endswith(".vreset") else "")


def family_of(m):
    if m.startswith("homr"):
        return "homr"
    if m.startswith("smt-beat") or m.startswith("beat"):
        return "roundc"
    if any(x in m for x in ("musvit", "hero", "both40k", "combo40k")):
        return "musvit"
    return "convnext"


SET_LABEL = {"olimpic-scanned": "OLiMPiC scanned · tuning", "smb-dev2": "SMB dev2 · real scans, system level"}


def staff_lines(a):
    dark = a < 160
    rows = dark.mean(1)
    cand = np.where(rows > 0.6 * rows.max())[0]
    lines, cur = [], []
    for r in cand:
        if cur and r - cur[-1] > 2:
            lines.append(float(np.mean(cur))); cur = []
        cur.append(r)
    if cur:
        lines.append(float(np.mean(cur)))
    staves, i = [], 0
    while i + 4 < len(lines):
        gaps = np.diff(lines[i:i + 5])
        if gaps.max() - gaps.min() <= max(3, 0.25 * gaps.mean()):
            staves.append(lines[i:i + 5]); i += 5
        else:
            i += 1
    return staves


def bar_spans(a, n_bars):
    """x positions (fractions of the width) of the n_bars + 1 barlines of the piano system, or None when the
    detection does not find exactly that many. Tries several thresholds. Heuristic, for pointing at a bar only."""
    st = staff_lines(a)
    if len(st) < 2:
        return None
    top, bot = st[-2], st[-1]
    sp = float(np.mean(np.diff(top)))
    y0, y1 = int(top[0]), int(bot[-1])
    for dark_t in (140, 170, 110):
        col = (a[y0:y1 + 1] < dark_t).mean(0)
        for thr in (0.85, 0.93, 0.75, 0.65):
            xs = np.where(col > thr)[0]
            grp, cur = [], []
            for x in xs:
                if cur and x - cur[-1] > 2:
                    grp.append(cur); cur = []
                cur.append(x)
            if cur:
                grp.append(cur)
            bars = [float(np.mean(g)) for g in grp if len(g) < sp]
            merged = []
            for b in bars:
                if merged and b - merged[-1] < 1.5 * sp:
                    merged[-1] = b
                else:
                    merged.append(b)
            if len(merged) == n_bars + 1:
                w = a.shape[1]
                return {"x": [round(b / w, 4) for b in merged], "y": [round(max(0, y0 - 5 * sp) / a.shape[0], 4),
                                                                       round(min(a.shape[0], y1 + 5 * sp) / a.shape[0], 4)]}
    return None


def main():
    build, site = Path(sys.argv[1]), Path(sys.argv[2])
    specs = {}
    for a in sys.argv[3:]:
        name, rest = a.split("=", 1)
        pred, res = rest.split(":", 1)
        specs[name] = (Path(pred), Path(res))
    models = list(specs)
    (site / "data").mkdir(parents=True, exist_ok=True)
    rows = [r for r in map(json.loads, MANIFEST.read_text().splitlines()) if r["tier"] == "tuning"]
    recs = defaultdict(dict)
    for l in open(build / "records.jsonl"):
        r = json.loads(l)
        recs[r["page_id"]][r["model"]] = r
    res = {m: json.load(open(specs[m][1])) for m in models}
    ned = {m: {p["page_id"]: (p["ed"], p["numsyms"]) for p in res[m]["pages"]} for m in models}
    mdcls = {m: {p["page_id"]: {**p["errors"], "_ed": p["ed"], "_numsyms": p["numsyms"]} for p in res[m]["pages"]} for m in models}
    pooled = {m: round(res[m]["omr_ned"], 4) for m in models}

    kind_order = list(KINDS)
    inst = {k: {m: [] for m in models + ["both"]} for k in kind_order}
    totals = {k: {m: 0 for m in models + ["both"]} for k in kind_order}
    el_tot = {e: {"gt": 0, **{m: 0 for m in models}} for e in ELEMENTS}
    line_meta = []
    stats = {m: Counter() for m in models}
    bar_found = 0
    both_total = 0   # distinct true notes wrong in both models
    no_time = 0      # true lines that print no time signature
    chunk, chunk_no = [], 0

    def flush():
        nonlocal chunk, chunk_no
        if not chunk:
            return
        (site / "data" / f"chunk_{chunk_no:03d}.js").write_text("ATLAS_CHUNK(" + json.dumps({"chunk": chunk_no, "lines": chunk}, separators=(",", ":")) + ");\n")
        chunk, chunk_no = [], chunk_no + 1

    for li, row in enumerate(rows):
        pid = row["page_id"]
        im = Image.open(row["image"]).convert("L")
        a = np.asarray(im)
        G = read(Path(row["gt"]))
        spans = bar_spans(a, G["n_bars"])
        no_time += not G["head"].get("time")
        bar_found += spans is not None
        small = im.copy()
        small.thumbnail((1800, 600))
        buf = io.BytesIO()
        small.save(buf, "JPEG", quality=62, optimize=True)
        line = {"id": pid, "song": row.get("song"), "img": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
                "img_w": small.width, "img_h": small.height, "spans": spans, "bars": [b["number"] for b in G["bars"]],
                "xml": {"gt": G["xml"]}, "err": {}, "el": {"gt": [dict(c) for c in G["elements"]]}, "ned": {}, "notes": G and sum(len(b["notes"]) for b in G["bars"])}
        for e in ELEMENTS:
            el_tot[e]["gt"] += sum(c.get(e, 0) for c in G["elements"])
        wrong_ids = {}
        for m in models:
            r = recs[pid][m]
            pf = specs[m][0] / f"{pid}.musicxml"
            line["xml"][m] = read(pf)["xml"] if pf.exists() and not r.get("failed", "").startswith("prediction unreadable") else None
            line["err"][m] = r["errors"]
            line.setdefault("map", {})[m] = r.get("bar_map")
            line["el"][m] = r.get("pred_elements", [])
            line["failed"] = line.get("failed", {}); line["failed"][m] = r.get("failed")
            line.setdefault("md", {})[m] = mdcls[m].get(pid, {})
            ed, ns = ned[m].get(pid, (None, None))
            line["ned"][m] = round(ed / ns, 4) if ns else None
            for e in ELEMENTS:
                el_tot[e][m] += sum(c.get(e, 0) for c in r.get("pred_elements", []))
            stats[m]["ok"] += r["stats"].get("gt_notes_ok", 0)
            stats[m]["wrong"] += r["stats"].get("gt_notes_wrong", 0)
            stats[m]["failed_notes"] += r["n_gt_notes"] if r.get("failed") else 0
            stats[m]["notes"] += r["n_gt_notes"]
            groups = defaultdict(lambda: [0, ""])
            wrong_ids[m] = {}          # true note id -> (kind, staff, bar)
            el_miss = {}
            for ei, e in enumerate(r["errors"]):
                n = units(e)
                key = (e["k"], e["s"], e["b"])
                if not groups[key][1]:
                    groups[key][1] = e["t"]
                groups[key][0] += n
                totals[e["k"]][m] += n
                for gid in e["g"]:
                    wrong_ids[m][gid] = (e["k"], e["s"], e["b"])
                if e["k"].startswith("el_missing:"):
                    el_miss[(e["k"], e["b"])] = n
            wrong_ids[m]["__el"] = el_miss
            for (k, s, b), (n, t) in groups.items():
                inst[k][m].append([li, s, b, n, t])
        if len(models) >= 2:   # "both": true notes wrong in every model (any kinds); listed under each model's kind
            els = [wrong_ids[m].pop("__el") for m in models]
            common = set.intersection(*(set(wrong_ids[m]) for m in models))
            both_total += len(common)
            grp = defaultdict(lambda: [0, Counter()])
            for gid in sorted(common):
                ks = [wrong_ids[m][gid] for m in models]
                labels = tuple(KINDS[k[0]][1].lower() for k in ks)
                for k in sorted(set(ks)):
                    grp[k][0] += 1
                    grp[k][1][labels] += 1
            for (k, st_, b), (n, combos) in grp.items():
                parts = []
                for labels, c in combos.most_common(3):
                    if len(set(labels)) == 1:
                        parts.append(f"{labels[0]} in all ({c})")
                    elif len(models) == 2:
                        parts.append(f"{label_of(models[0])}: {labels[0]}, {label_of(models[1])}: {labels[1]} ({c})")
                    else:
                        parts.append(" / ".join(sorted(set(labels))) + f" ({c})")
                inst[k]["both"].append([li, st_, b, n, "; ".join(parts)])
                totals[k]["both"] += n
            for key in sorted(set.intersection(*(set(e) for e in els))):   # notation marks missing in every model: the smallest shortfall
                n = min(e[key] for e in els)
                inst[key[0]]["both"].append([li, 0, key[1], n, f"{n} missing in all"])
                totals[key[0]]["both"] += n
        line_meta.append({"id": pid, "song": row.get("song"), "chunk": chunk_no, "notes": line["notes"],
                          "ned": line["ned"], "n_bars": G["n_bars"], "spans": spans is not None,
                          "n_err": {m: sum(units(e) for e in line["err"][m] if not e["k"].startswith("el_")) for m in models}})
        chunk.append(line)
        if len(chunk) == CHUNK:
            flush()
    flush()
    for k in inst:
        for m in inst[k]:
            inst[k][m].sort(key=lambda x: -x[3])
    summary = {"models": models, "labels": {m: label_of(m) for m in models}, "family": {m: family_of(m) for m in models}, "kinds": {k: {"cat": KINDS[k][0], "label": KINDS[k][1]} for k in display_order()}, "elements": ELEMENTS,
               "lines": line_meta, "inst": inst, "totals": totals, "el_tot": el_tot,
               "stats": {m: dict(v) for m, v in stats.items()}, "pooled_ned": pooled,
               "never": {m: [e for e in ELEMENTS if el_tot[e][m] == 0 and el_tot[e]["gt"] > 0] for m in models}, "bar_spans_found": bar_found, "n_lines": len(rows), "chunk_size": CHUNK,
               "set": MANIFEST.parent.name, "set_label": SET_LABEL.get(MANIFEST.parent.name, MANIFEST.parent.name),
               "both_total": both_total, "no_time_lines": no_time}
    (site / "data" / "summary.js").write_text("ATLAS_SUMMARY(" + json.dumps(summary, separators=(",", ":")) + ");\n")
    print("lines", len(rows), "chunks", chunk_no, "bar spans found", bar_found, "stats", {m: dict(v) for m, v in stats.items()})


if __name__ == "__main__":
    main()
