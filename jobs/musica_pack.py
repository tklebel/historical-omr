"""Pack what a stage-1 queue needs on a MUSICA site into one tar: a depth-1 git clone of the repo (so the manifests
record the commit), the SMT code, the vocab, the queue's training sources (train.jsonl + G6 files + only the images
train_smt.select() will pick for the largest size), and the olimpic-scanned tuning manifest with its images.
Image paths in the jsonl files are rewritten from this repo's root to the site root.

usage: python jobs/musica_pack.py <queue file> <site root> <out.tar>
"""
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def selected_ids(src: str, n: int) -> set:
    """The ids train_smt.select() takes from src for a share of n lines (same rule: excluded dropped, ids sorted,
    shuffled with Random(0), first n). Larger n contains smaller n."""
    import random
    base = ROOT / "data" / "datasets" / src
    excluded = set(json.loads((base / "leak_check.json").read_text())["excluded"])
    if (base / "work_exclusion.json").exists():
        excluded |= set(json.loads((base / "work_exclusion.json").read_text())["excluded_lines"])
    pool = sorted(r["id"] for r in map(json.loads, open(ROOT / "data" / "datasets" / src / "train.jsonl")) if r["id"] not in excluded)
    random.Random(0).shuffle(pool)
    return set(pool[:n])


def main(queue: str, site_root: str, out: str):
    need = {}   # source -> largest share asked
    for line in Path(queue).read_text().splitlines():
        recipe, n = re.search(r"--recipe (\S+)", line).group(1), int(re.search(r"--lines (\d+)", line).group(1))
        shares = [(s, float(w)) for s, w in (p.split(":") for p in recipe.split(","))]
        for i, (s, w) in enumerate(shares):
            need[s] = max(need.get(s, 0), round(n * w / sum(x for _, x in shares)) + 1)
    old = str(ROOT)
    with tarfile.open(out, "w", format=tarfile.PAX_FORMAT) as tar, tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{ROOT}", f"{d}/repo"], check=True)
        tar.add(f"{d}/repo", "historical-omr")
        tar.add(ROOT / "data/raw/git/smt", "historical-omr/data/raw/git/smt", filter=lambda t: None if "/.git" in t.name else t)

        def add_text(text: str, arc: str):
            b = text.encode()
            info = tarfile.TarInfo(arc)
            info.size = len(b)
            tar.addfile(info, io.BytesIO(b))

        images = 0
        for src, n in need.items():
            base = ROOT / "data" / "datasets" / src
            ids = selected_ids(src, n)
            rows = [r for r in map(json.loads, open(base / "train.jsonl"))]
            add_text("".join(json.dumps(r).replace(old, site_root) + "\n" for r in rows), f"historical-omr/data/datasets/{src}/train.jsonl")
            for name in ("leak_check.json", "work_exclusion.json"):
                if (base / name).exists():
                    tar.add(base / name, f"historical-omr/data/datasets/{src}/{name}")
            for r in rows:
                if r["id"] in ids:
                    tar.add(r["image"], "historical-omr" + r["image"][len(old):])
                    images += 1
        man = ROOT / "data/eval/olimpic-scanned/manifest.jsonl"
        rows = [r for r in map(json.loads, open(man)) if r["tier"] == "tuning"]
        add_text("".join(json.dumps(r).replace(old, site_root) + "\n" for r in rows), "historical-omr/data/eval/olimpic-scanned/manifest.jsonl")
        for r in rows:
            tar.add(r["image"], "historical-omr" + r["image"][len(old):])
    print(json.dumps({"sources": need, "train_images": images, "eval_images": len(rows), "out": out}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
