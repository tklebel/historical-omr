"""T70 measurement: how many of the actual training lines of each reported model match an eval answer under v1c (docs/reviews/training_exposure_1110.md).
The 8,000 lines of every OLiMPiC-synthetic run are rebuilt with train_smt.select()'s own rule (ids sorted, random.Random(0).shuffle, first 8,000, after leak_check.json + work_exclusion.json of data/datasets/olimpic-synthetic)
and checked against data_ids_sha of the run manifests. Steps (argv[1]):
  prep    write data/datasets/scratch-v1c-train8000 (lmx rows) and scratch-v1c-train8000-norm (kern runs' rows) with the selected ids, in selection order, plus ids sha check against the manifests
  count   read the v1c --detail files and print the per-model lines (needs argv[2:] = lmx85 lmx92 norm85 norm92 full85 full92 detail json paths)
"""
import glob
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "datasets"


def select_ids(n: int = 8000):
    ex = set(json.loads((D / "olimpic-synthetic" / "leak_check.json").read_text())["excluded"]) | set(json.loads((D / "olimpic-synthetic" / "work_exclusion.json").read_text())["excluded_lines"])
    pool = sorted((r["id"] for r in map(json.loads, open(D / "olimpic-synthetic" / "train.jsonl")) if r["id"] not in ex))
    # train_smt.select sorts the row dicts by id, then shuffles: same order as sorting ids
    random.Random(0).shuffle(pool)
    return pool[:n], len(pool)


def sha(ids):
    return hashlib.sha256("\n".join(ids).encode()).hexdigest()


def manifest_shas():
    out = {}
    for m in glob.glob(str(ROOT / "data/runs/**/manifest.json"), recursive=True) + glob.glob(str(ROOT / "train/runs/format2.olimpic8k.*/manifest.json")) + glob.glob(str(ROOT / "data/runs/*/manifest.json")):
        d = json.load(open(m))
        if d.get("data_ids_sha"):
            out[m.replace(str(ROOT) + "/", "").replace("/manifest.json", "")] = (d["data_ids_sha"], d.get("lines_used"), d.get("recipe"), d.get("target"))
    return out


def prep():
    ids, pool = select_ids()
    print("pool", pool, "selected", len(ids), "sha", sha(ids)[:20])
    print("prefix 2000 sha", sha(ids[:2000])[:12], "prefix 4000 sha", sha(ids[:4000])[:12])
    for src, name in (("olimpic-synthetic-lmx", "scratch-v1c-train8000"), ("olimpic-synthetic-norm", "scratch-v1c-train8000-norm")):
        rows = {r["id"]: r for r in map(json.loads, open(D / src / "train.jsonl"))}
        out = D / name
        out.mkdir(exist_ok=True)
        with open(out / "train.jsonl", "w") as f:
            for i in ids:
                f.write(json.dumps(rows[i]) + "\n")
        (out / "leak_check.json").write_text(json.dumps({"excluded": {}, "versions": {}}))
        print(name, len(ids), "rows written")
    json.dump(ids, open(ROOT / "data" / "datasets" / "scratch-v1c-train8000" / "ids.json", "w"))
    ms = manifest_shas()
    from collections import Counter
    print(Counter((v[0][:12], v[1]) for v in ms.values()).most_common())


def work_of(page: str) -> str:
    """Eval work of a page key 'dataset/page_id': olimpic song; OpenScore IMSLP file id; collabscore score id; otherwise the page itself."""
    ds, pid = page.split("/", 1)
    if ds.startswith("olimpic-scanned"):
        song = WORK.setdefault("olimpic", {k: json.loads(l)["song"] for k in ["x"] for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl") for k in [json.loads(l)["page_id"]]})
        return "olimpic:" + song.get(pid, pid)
    for kind in ("eval", "calibration"):
        mf = ROOT / "data" / kind / ds / "manifest.jsonl"
        if mf.exists():
            m = WORK.setdefault(ds, {json.loads(l)["page_id"]: json.loads(l).get("source_filename", "") for l in open(mf)})
            sf = m.get(pid, "")
            if ds.startswith("openscore"):
                return ds + ":" + sf.split("-")[0].split("_")[0]
            if ds.startswith("collabscore"):
                return ds + ":" + sf.split("/")[0]
            return ds + ":" + (sf or pid)
    return page


WORK = {}


def summarize(det: dict, ids: list, key_to_pages: dict):
    res = {}
    for trig in ("any", "nonformula"):
        m = [i for i in ids if det[i][0] == "match" and (trig == "any" or not det[i][3])]
        rule = {"run": 0, "views": 0, "hist": 0}
        works, pages = set(), set()
        for i in m:
            r = next(x for x in ("run", "views", "hist") if det[i][1].get(x))
            rule[r] += 1
            for p in key_to_pages[det[i][1][r]]:
                pages.add(p)
                works.add(work_of(p))
        res[trig] = (len(m), rule, len(works), len(pages))
    return res


def count(paths):
    names = ["lmx85", "lmx92", "norm85", "norm92", "full85", "full92"]
    det = {n: json.load(open(p)) for n, p in zip(names, paths)}
    ids = json.load(open(D / "scratch-v1c-train8000" / "ids.json"))
    cache = json.loads((ROOT / "data/firewall/eval_grams_v2.json").read_text())["pages"]
    key_to_pages = {}
    for page, shakey in cache.items():
        key_to_pages.setdefault(shakey, []).append(page)
    full_ids = list(det["full85"])
    out = {}
    for label, dn, sub in (("8000 lmx", "lmx", ids), ("8000 lmx prefix 4000", "lmx", ids[:4000]), ("8000 lmx prefix 2000", "lmx", ids[:2000]), ("8000 norm (kern runs)", "norm", ids), ("14390 full (Zeus)", "full", full_ids)):
        for h in ("85", "92"):
            out[(label, h)] = summarize(det[dn + h], sub, key_to_pages) | {"M": len(sub)}
    for (label, h), r in out.items():
        for trig in ("any", "nonformula"):
            n, rule, nw, npg = r[trig]
            print(f"[{label}] hist 0.{h}, trigger {trig}: {n} of {r['M']} lines; run {rule['run']} / views {rule['views']} / histogram {rule['hist']}; distinct eval works {nw} ({npg} pages)")
    json.dump({f"{k[0]}|{k[1]}": v for k, v in out.items()}, open(sys.argv[-1] if sys.argv[-1].endswith("out.json") else "/dev/null", "w"))
    return out


if __name__ == "__main__":
    {"prep": prep, "count": lambda: count(sys.argv[2:8])}[sys.argv[1]]()
