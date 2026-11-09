"""Second dev set (D-2026-11-06-c): OpenScore Lieder + Quartets camera pages cut into single-system lines, split by WORK.

Pages: data/eval/openscore-{lieder,quartets}-camera (full page image + full page MusicXML). Each page is cut into systems with
eval/system_cut.py; a page is KEPT only when every system has the staves the ground truth has and the barlines counted over the
systems add up to the measure count of the ground truth (the only alignment evidence there is); other pages are dropped and listed
in pages.tsv with the reason. Per kept system: crop of the (deskewed) page image + the MusicXML of the measure range
(attributes of the earlier measures carried into the first one). Lines without notes and lines whose notes repeat an earlier line of
the manifest are left out (the harness refuses repeated music). Split: G6 work clusters (firewall.keys.work_keys over composer + title
of eval/eval_works.jsonl, linked pages share a cluster); a cluster is never cut; per eval set, clusters in hash order go to tier
"confirm" until it holds >= CONFIRM_SHARE of the lines, the rest is tier "tuning" (same tier names as olimpic-scanned).

Output (staging, not under data/eval: eval_grams_v2 --verify would fail on an eval manifest it has no key for):
data/datasets/openscore-dev2/{images/,gt/,manifest.jsonl,works.jsonl,pages.tsv}. manifest.jsonl rows carry the olimpic-scanned fields
(page_id, gt, image, image_sha256, archive, tier, source_filename) + eval_set_of_origin, page, system, measures, staves, work (cluster id).
usage: python eval/ingest_openscore_dev2.py [--check]     (--check only re-verifies the files on disk)
"""
import copy
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval import system_cut  # noqa: E402
from firewall.keys import work_keys  # noqa: E402

DATA = ROOT / "data"
OUT = DATA / "datasets" / "openscore-dev2"
SETS = {"lieder": "openscore-lieder-camera", "quartets": "openscore-quartets-camera"}
CONFIRM_SHARE = 0.3
ATTR_ORDER = ["divisions", "key", "time", "staves", "part-symbol", "instruments", "clef", "staff-details", "transpose"]


# ---- MusicXML measure range -----------------------------------------------------------------------------------------

def _attr_state(part, upto):
    """Latest divisions/key/time/staves/transpose/clef-per-number seen in the measures before `upto`."""
    state = {}
    for m in part.findall("measure")[:upto]:
        for a in m.findall("attributes"):
            for ch in a:
                if ch.tag == "clef":
                    state[("clef", ch.get("number", "1"))] = ch
                elif ch.tag in ATTR_ORDER:
                    state[(ch.tag, "")] = ch
    return state


def slice_musicxml(src: Path, a: int, b: int, dst: Path):
    """Write the measures [a, b) of every part of src to dst, with the attributes in force at measure a."""
    tree = ET.parse(src)
    root = tree.getroot()
    for part in root.findall("part"):
        ms = part.findall("measure")
        state = _attr_state(part, a)
        for i, m in enumerate(ms):
            if not a <= i < b:
                part.remove(m)
        first = part.findall("measure")[0]
        lead = next((c for c in first if c.tag == "attributes"), None)
        if lead is None:
            lead = ET.Element("attributes")
            first.insert(0, lead)
        have = {(c.tag, c.get("number", "1") if c.tag == "clef" else "") for c in lead}
        for key, el in state.items():
            if key not in have:
                lead.append(copy.deepcopy(el))
        lead[:] = sorted(lead, key=lambda c: (ATTR_ORDER.index(c.tag) if c.tag in ATTR_ORDER else 99, c.get("number", "")))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tree.write(dst, encoding="utf-8", xml_declaration=True)


def gt_shape(path: Path):
    """(measures in the first part, total staves over parts) of a MusicXML file."""
    root = ET.parse(path).getroot()
    parts = root.findall("part")
    staves = sum(int((p.find(".//attributes/staves").text) if p.find(".//attributes/staves") is not None else 1) for p in parts)
    return len(parts[0].findall("measure")), staves


# ---- one page -----------------------------------------------------------------------------------------------------

def cut_one(job):
    set_key, row = job
    pid = row["page_id"]
    n_measures, n_staves = gt_shape(Path(row["gt"]))
    gray = cv2.imread(row["image"], 0)
    sy, how = system_cut.cut_page(gray, n_staves, n_measures)
    if sy is None:
        return {"set": set_key, "page": pid, "status": "dropped", "why": how, "lines": []}
    gray, _ = system_cut.deskew(gray)
    h = gray.shape[0]
    lines, start = [], 0
    for k, s in enumerate(sy):
        sp = s["spacing"]
        top = int(max(0, (sy[k - 1]["bottom"] + s["top"]) / 2 if k else s["top"] - 6 * sp))
        bot = int(min(h, (s["bottom"] + sy[k + 1]["top"]) / 2 if k + 1 < len(sy) else s["bottom"] + 6 * sp))
        lid = f"{set_key[0]}{pid}s{k}"
        img = OUT / "images" / f"{lid}.png"
        img.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(img), gray[top:bot])
        nb = len(s["bars"])
        gt = OUT / "gt" / f"{lid}.musicxml"
        slice_musicxml(Path(row["gt"]), start, start + nb, gt)
        lines.append({"page_id": lid, "gt": str(gt), "image": str(img), "image_sha256": hashlib.sha256(img.read_bytes()).hexdigest(),
                      "archive": SETS[set_key], "source_filename": row["source_filename"], "page": pid, "system": k,
                      "measures": nb, "staves": n_staves, "config": how})
        start += nb
    return {"set": set_key, "page": pid, "status": "kept", "why": f"config {how}", "lines": lines}


# ---- work clusters and split --------------------------------------------------------------------------------------

def work_clusters(works: list[dict]) -> dict[tuple, str]:
    """(eval set, page_id) -> cluster id; pages that share a work key (G6 key 1) share a cluster (union-find)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w in works:
        node = (w["eval_set"], w["page_id"])
        find(node)
        for k in work_keys({"composer": w["composer"], "title": w["firewall_title"]}):
            parent[find(node)] = find(("key", k))
    groups = defaultdict(list)
    for w in works:
        groups[find((w["eval_set"], w["page_id"]))].append(w)
    out = {}
    for ws in groups.values():
        cid = hashlib.sha1(json.dumps(sorted((w["eval_set"], w["page_id"]) for w in ws)).encode()).hexdigest()[:8]
        for w in ws:
            out[(w["eval_set"], w["page_id"])] = cid
    return out


def assign_tiers(lines: list[dict], share=CONFIRM_SHARE) -> dict[str, str]:
    """cluster id -> tier. Per eval set, clusters in sha1 order go to confirm until it holds >= share of the set's lines."""
    tiers = {}
    for ev in sorted({l["archive"] for l in lines}):
        mine = [l for l in lines if l["archive"] == ev]
        per = defaultdict(int)
        for l in mine:
            per[l["work"]] += 1
        got = 0
        for cid in sorted(per, key=lambda c: hashlib.sha1(c.encode()).hexdigest()):
            if got < share * len(mine):
                tiers[cid], got = "confirm", got + per[cid]
            else:
                tiers[cid] = "tuning"
    return tiers


# ---- checker --------------------------------------------------------------------------------------------------------

def check_manifest(rows: list[dict], works: dict[str, dict]):
    """Raise AssertionError unless: unique page ids, no work in two tiers, every row's work is the one the work keys of its source page
    give (recomputed from `works`, so a hand-edited tier or cluster is caught), files exist and the image sha matches."""
    ids = [r["page_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate page_id"
    tiers_of = defaultdict(set)
    for r in rows:
        tiers_of[r["work"]].add(r["tier"])
    both = {w: t for w, t in tiers_of.items() if len(t) > 1}
    assert not both, f"work in two tiers: {both}"
    clusters = work_clusters(list(works.values()))
    for r in rows:
        assert r["tier"] in ("tuning", "confirm"), r["tier"]
        assert clusters[(r["archive"], r["page"])] == r["work"], f"{r['page_id']}: work id does not match the work keys"
        assert Path(r["gt"]).is_file() and Path(r["image"]).is_file(), f"{r['page_id']}: file missing"
        assert hashlib.sha256(Path(r["image"]).read_bytes()).hexdigest() == r["image_sha256"], f"{r['page_id']}: image sha"
    return True


def load(out=OUT):
    rows = [json.loads(l) for l in (out / "manifest.jsonl").read_text().splitlines()]
    works = {f"{w['eval_set']}/{w['page_id']}": w for w in map(json.loads, (out / "works.jsonl").read_text().splitlines())}
    return rows, works


def counts(rows):
    c = defaultdict(lambda: defaultdict(lambda: [0, set(), set()]))
    for r in rows:
        x = c[r["archive"]][r["tier"]]
        x[0] += 1
        x[1].add(r["work"])
        x[2].add((r["archive"], r["page"]))
    return {ev: {t: {"lines": x[0], "works": len(x[1]), "pages": len(x[2])} for t, x in d.items()} for ev, d in c.items()}


def main():
    all_works = [json.loads(l) for l in (ROOT / "eval" / "eval_works.jsonl").read_text().splitlines()]
    works = {f"{w['eval_set']}/{w['page_id']}": w for w in all_works if w["eval_set"] in SETS.values()}
    clusters = work_clusters(list(works.values()))
    if OUT.exists():   # build from scratch every time: images/gt are derived, the manifest is rewritten atomically below
        shutil.rmtree(OUT / "images", ignore_errors=True)
        shutil.rmtree(OUT / "gt", ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(k, json.loads(l)) for k, ev in SETS.items() for l in (DATA / "eval" / ev / "manifest.jsonl").read_text().splitlines()]
    with Pool(8) as p:
        pages = p.map(cut_one, jobs, chunksize=4)
    lines = []
    for pg in pages:
        ev = SETS[pg["set"]]
        for l in pg["lines"]:
            l["work"] = clusters[(ev, pg["page"])]
            lines.append(l)
    # lines without notes, then repeated music (first kept; tuning/confirm are decided after, so a repeat inside one work stays in it)
    from eval.harness import _gt_facts
    kept, seen, dropped = [], {}, defaultdict(int)
    for l in sorted(lines, key=lambda l: (l["work"], l["page_id"])):
        facts = _gt_facts(Path(l["gt"]))
        if not facts["notes"]:
            dropped["no_notes"] += 1
        elif facts["key"] in seen:
            dropped["repeated_music"] += 1
        else:
            seen[facts["key"]] = l["page_id"]
            kept.append(l)
            continue
        Path(l["gt"]).unlink()
        Path(l["image"]).unlink()
    tiers = assign_tiers(kept)
    for l in kept:
        l["tier"] = tiers[l["work"]]
    kept.sort(key=lambda l: (l["tier"] != "tuning", l["archive"], l["page_id"]))
    with open(OUT / "pages.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["eval_set", "page_id", "status", "why", "lines"])
        for pg in pages:
            w.writerow([SETS[pg["set"]], pg["page"], pg["status"], pg["why"], len(pg["lines"])])
    (OUT / "works.jsonl.tmp").write_text("".join(json.dumps(v) + "\n" for v in works.values()))
    os.replace(OUT / "works.jsonl.tmp", OUT / "works.jsonl")
    (OUT / "manifest.jsonl.tmp").write_text("".join(json.dumps(r) + "\n" for r in kept))
    os.replace(OUT / "manifest.jsonl.tmp", OUT / "manifest.jsonl")
    print("pages kept/dropped:", {s: [sum(p["set"] == s and p["status"] == k for p in pages) for k in ("kept", "dropped")] for s in SETS},
          "lines left out:", dict(dropped))
    return check()


def check():
    rows, works = load()
    check_manifest(rows, works)
    c = counts(rows)
    print(json.dumps(c, indent=1))
    return c


if __name__ == "__main__":
    check() if sys.argv[1:] == ["--check"] else main()
