"""G9: frozen, versioned evaluation harness.

One scorer: efficient-musicdiff at the IMSLP leaderboard's pinned commit (OMR-NED, pooled over pages,
plus per-error-type edit counts). Everything that can change a number goes into HARNESS_HASH, which is
stamped on every result.

Guards musicdiff does not have:
- the denominator is the manifest. A missing, empty, truncated or crashing prediction is replaced by an
  unparseable placeholder, which musicdiff scores as NED 1 for that page. If the scored row count still
  differs from the manifest count, no number is emitted.
- the sealed test tier is opened once per (model, eval set); a second look is refused.
- results carry per-archive scores (headline = worst archive), n_seeds, and a bootstrap CI over pages.

A manifest is data/eval/<set>/manifest.jsonl with rows {"page_id", "gt", "archive", "tier"};
tier is tuning | confirm | test. Ground truths are MusicXML/kern paths.
"""
import csv
import hashlib
import importlib.metadata as md
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("OMR_DATA", PROJECT / "data"))
SCORER_COMMIT = "646bef943f58aba093d467900908a3a455e1beed"
PLACEHOLDER = "<score-partwise version=\"4.0\"><!-- no usable prediction -->"  # deliberately unparseable
TIERS = ("tuning", "confirm", "test")
SCORE_TIMEOUT_S = 3600


class HarnessRefused(Exception):
    pass


def _installed_scorer_commit() -> str:
    d = md.distribution("musicdiff")
    direct = d.read_text("direct_url.json")
    return json.loads(direct)["vcs_info"]["commit_id"] if direct else "not-a-vcs-install"


def harness_hash() -> str:
    h = hashlib.sha256()
    for part in (_installed_scorer_commit(), md.version("music21"), md.version("converter21"),
                 Path(__file__).read_bytes(), (PROJECT / "ir" / "score_ir.py").read_bytes()):
        h.update(part if isinstance(part, bytes) else part.encode())
    return h.hexdigest()[:16]


def load_manifest(eval_set: str, tier: str) -> list[dict]:
    assert tier in TIERS, tier
    rows = [json.loads(l) for l in (DATA / "eval" / eval_set / "manifest.jsonl").read_text().splitlines() if l]
    rows = [r for r in rows if r["tier"] == tier]
    if not rows:
        raise HarnessRefused(f"{eval_set}/{tier}: empty manifest")
    return rows


def _check_sealed(model: str, eval_set: str, tier: str):
    if tier != "test":
        return
    log = DATA / "eval" / "sealed_access.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    seen = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    if any(r["model"] == model and r["eval_set"] == eval_set for r in seen):
        raise HarnessRefused(f"sealed test {eval_set} already opened for {model}")
    with open(log, "a") as f:
        f.write(json.dumps({"model": model, "eval_set": eval_set, "at": time.time()}) + "\n")


def _usable(pred: Path | None) -> bool:
    return pred is not None and pred.exists() and pred.stat().st_size > 0


def score(model: str, eval_set: str, tier: str, predictions: dict[str, Path | None],
          n_seeds: int = 1, seed_label: str = "") -> dict:
    """predictions: page_id -> predicted file (None = the model crashed / timed out on that page)."""
    if SCORER_COMMIT != _installed_scorer_commit():
        raise HarnessRefused(f"installed scorer {_installed_scorer_commit()} != pinned {SCORER_COMMIT}")
    rows = load_manifest(eval_set, tier)
    if set(predictions) - {r["page_id"] for r in rows}:
        raise HarnessRefused("predictions for pages that are not in the manifest")
    gt_suffix = {Path(r["gt"]).suffix for r in rows}
    bad = [p for p in predictions.values() if _usable(p) and p.suffix not in gt_suffix]
    if bad:
        raise HarnessRefused(f"{len(bad)} predictions not in the ground-truth format {gt_suffix}; convert first")
    _check_sealed(model, eval_set, tier)

    with tempfile.TemporaryDirectory(dir=DATA / "eval") as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        replaced = 0
        for i, r in enumerate(rows):
            gt = Path(r["gt"])
            shutil.copy(gt, work / "gt" / f"{i}{gt.suffix}")
            pred = predictions.get(r["page_id"])
            if _usable(pred):
                shutil.copy(pred, work / "pred" / f"{i}{gt.suffix}")
            else:
                (work / "pred" / f"{i}{gt.suffix}").write_text(PLACEHOLDER)
                replaced += 1
        proc = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation",
                               "--ground_truth_folder", "gt", "--predicted_folder", "pred",
                               "--output_folder", "out"], cwd=work, capture_output=True, text=True,
                              timeout=SCORE_TIMEOUT_S)
        if proc.returncode != 0:
            raise HarnessRefused(f"musicdiff exited {proc.returncode}: {proc.stderr[-500:]}")
        per_page = _parse_csv(work / "out" / "output.csv")

    if len(per_page) != len(rows):
        raise HarnessRefused(f"scored {len(per_page)} pages, manifest has {len(rows)}: no number emitted")
    pages = []
    for i, r in enumerate(rows):
        p = per_page[i]
        pages.append({"page_id": r["page_id"], "archive": r["archive"], **p})
    result = {
        "model": model, "eval_set": eval_set, "tier": tier, "n_pages": len(pages),
        "n_replaced_by_placeholder": replaced, "n_seeds": n_seeds, "seed_label": seed_label,
        "harness_hash": harness_hash(), "scored_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "omr_ned": _ned(pages), "ci95": bootstrap_ci(pages),
        "per_archive": {a: _ned([p for p in pages if p["archive"] == a]) for a in sorted({p["archive"] for p in pages})},
        "pages": pages,
    }
    result["headline_worst_archive"] = max(result["per_archive"].items(), key=lambda kv: kv[1])
    out = DATA / "eval" / "results" / model / f"{eval_set}.{tier}{('.' + seed_label) if seed_label else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("." + out.name + ".tmp")
    tmp.write_text(json.dumps(result, indent=1))
    os.replace(tmp, out)
    return result


def _parse_csv(path: Path) -> dict[int, dict]:
    """Rows keyed by the page index encoded in the gt filename. The Total row and headers are skipped."""
    out = {}
    with open(path) as f:
        rows = list(csv.reader(f, skipinitialspace=True))
    header = rows[0]
    for row in rows[1:]:
        if not row or row[0] == "Total:" or row[1] == "gtpath":
            continue
        d = dict(zip(header, row))
        idx = int(Path(d["gtpath"]).stem)
        errors = {k[: -len(" OMR-ED")]: int(v) for k, v in d.items()
                  if k.endswith(" OMR-ED") and not k.startswith("OMR-ED") and v.strip().isdigit() and int(v)}
        out[idx] = {"ed": int(d["OMR-ED (OMR Edit Distance)"]),
                    "numsyms": int(d["total numsyms (in both scores)"]), "errors": errors}
    return out


def _ned(pages: list[dict]) -> float:
    tot = sum(p["numsyms"] for p in pages)
    return sum(p["ed"] for p in pages) / tot if tot else 0.0


def bootstrap_ci(pages: list[dict], n: int = 2000, seed: int = 0) -> list[float]:
    rnd = random.Random(seed)
    stats = sorted(_ned([pages[rnd.randrange(len(pages))] for _ in pages]) for _ in range(n))
    return [stats[int(0.025 * n)], stats[int(0.975 * n)]]


def paired_bootstrap(a: dict, b: dict, n: int = 2000, seed: int = 0) -> dict:
    """CI of NED(a) - NED(b) resampling the same pages for both. Negative = a is better."""
    pa, pb = {p["page_id"]: p for p in a["pages"]}, {p["page_id"]: p for p in b["pages"]}
    if pa.keys() != pb.keys():
        raise HarnessRefused("paired comparison needs the same pages")
    ids, rnd = sorted(pa), random.Random(seed)
    diffs = []
    for _ in range(n):
        s = [ids[rnd.randrange(len(ids))] for _ in ids]
        diffs.append(_ned([pa[i] for i in s]) - _ned([pb[i] for i in s]))
    diffs.sort()
    return {"delta": a["omr_ned"] - b["omr_ned"], "ci95": [diffs[int(0.025 * n)], diffs[int(0.975 * n)]]}


# ---- reproduction gate ---------------------------------------------------------------------------------

def reproduction_gate(result: dict, published_ned: float, tolerance: float, source: str) -> dict:
    """A baseline counts as a bar only if our run of it lands within tolerance of its own published number
    on that paper's set. Verdicts are appended to data/eval/baselines.jsonl."""
    verdict = {"model": result["model"], "eval_set": result["eval_set"], "ours": result["omr_ned"],
               "published": published_ned, "tolerance": tolerance, "source": source,
               "status": "reproduced" if abs(result["omr_ned"] - published_ned) <= tolerance else "unreproduced",
               "harness_hash": result["harness_hash"], "at": result["scored_at"]}
    with open(DATA / "eval" / "baselines.jsonl", "a") as f:
        f.write(json.dumps(verdict) + "\n")
    return verdict
