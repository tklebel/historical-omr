"""G9: frozen, versioned evaluation harness.

One scorer: efficient-musicdiff at the IMSLP leaderboard's pinned commit (OMR-NED, pooled over pages,
plus per-error-type edit counts). Everything that can change a number goes into HARNESS_HASH, which is
stamped on every result.

Guards musicdiff does not have:
- the denominator is the manifest. A missing, empty, truncated or crashing prediction is replaced by an
  unparseable placeholder, which musicdiff scores as NED 1 for that page. If the scored row count still
  differs from the manifest count, no number is emitted.
- the sealed test tier is opened once per (eval set, checkpoint_sha256). The harness hashes the weights file
  itself (`checkpoint=<path>`), so neither renaming a model nor typing a different hash buys a second look.
  `checkpoint` is required for tiers "test" and "confirm".
  The check -> score -> record sequence runs under an exclusive flock on sealed_access.lock, so two
  concurrent calls cannot both pass. Every attempt first writes an "attempted" row (a crash is visible),
  then exactly one "scored" row once a number exists, or a "failed" row on an exception. RULE: only a
  "scored" row consumes the look; an attempt that crashed or was refused inside musicdiff does NOT.
- the confirm tier is scored once per (eval_set, stage, checkpoint_sha256): `stage` and `checkpoint`
  are required, and a second confirm scoring of the same triple is refused (same lock/ledger scheme,
  confirm_access.jsonl). Tuning is unlimited.
- a manifest listing the same page (id, ground-truth path, bytes, image sha, or parsed music content) twice,
  in any tiers, is refused at load; the content key survives comments, CRLF, dates and MusicXML/.mxl re-exports.
  Sole exception: two pages of one score with the same notes (a refrain printed twice), declared with
  "same_music_as" and in the same tier; their image and ground-truth bytes must still differ.
  A ground truth that is an empty file, that musicdiff drops, or that has no notes once parsed (any
  format) is refused naming the page; it is never scored (Transcoda's own scorer read 33 of 112 valid GT
  pages as empty and scored them NED 100).
- results carry gt_hash (hash of the ground-truth bytes they were scored against); paired_bootstrap refuses two
  results with different gt_hash.
- results carry per-archive scores (headline = worst archive), n_seeds, and a bootstrap CI over pages.

A manifest is data/eval/<set>/manifest.jsonl with rows {"page_id", "gt", "archive", "tier"};
tier is tuning | confirm | test. Ground truths are MusicXML/kern paths.

TODO (pending): TEDn (tree edit distance) is not implemented; only OMR-NED and its per-error-type counts are.
"""
import csv
import fcntl
import hashlib
import importlib.metadata as md
import inspect
import json
import os
import random
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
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
    all_rows = [json.loads(l) for l in (DATA / "eval" / eval_set / "manifest.jsonl").read_text().splitlines() if l]
    rows = [r for r in all_rows if r["tier"] == tier]
    if not rows:
        raise HarnessRefused(f"{eval_set}/{tier}: empty manifest")
    _refuse_shared_pages(all_rows, eval_set)
    _refuse_pages_in_another_tier_elsewhere(all_rows, eval_set)
    return rows


def _parsed_gt(path: Path):
    import converter21
    import music21
    converter21.register()
    return music21.converter.parse(str(path), forceSource=True)


def _compute_facts(path: Path) -> dict:
    score = _parsed_gt(path)
    h = hashlib.sha256()
    for part in list(score.parts) or [score]:
        h.update(b"|part|")
        for n in part.recurse().notes:  # rests are left out: kern and MusicXML exports of one page differ in rests
            h.update(f"{float(n.getOffsetInHierarchy(part)):.4f}:{float(n.quarterLength):.4f}:"
                     f"{','.join(p.nameWithOctave for p in n.pitches)};".encode())
    return {"key": h.hexdigest(), "notes": len(score.recurse().notes)}


def _facts_version() -> str:
    """Changes when the parser libraries or the code that derives the facts change, so a cached fact is never
    reused after the rule that produced it moved."""
    h = hashlib.sha256()
    for part in (md.version("music21"), md.version("converter21"), inspect.getsource(_parsed_gt),
                 inspect.getsource(_compute_facts)):
        h.update(part.encode() + b"\0")
    return h.hexdigest()[:16]


def _gt_facts(path: Path) -> dict:
    """{"key", "notes"} of a ground truth, parsed once and cached under DATA/cache/gt_facts/, one file per
    (file bytes, _facts_version()); never inside the ground-truth folder.
    key: hash of the music itself (per part: offset, duration, pitches of every note and chord; no rests), so a
    comment, line endings, an encoding date, a .mxl re-export or a rest difference give the same key.
    notes: number of notes and chords. Rests are not counted: music21 invents a whole rest for an empty
    measure, so a score with rests only (or nothing) is not a page we can score."""
    cache_file = DATA / "cache" / "gt_facts" / f"{hashlib.sha256(path.read_bytes()).hexdigest()}-{_facts_version()}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())
    facts = _compute_facts(path)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_file.with_name(f".{cache_file.name}.{os.getpid()}.{threading.get_ident()}.{secrets.token_hex(4)}.tmp")
    tmp.write_text(json.dumps(facts))
    os.replace(tmp, cache_file)
    return facts


def _ground_truth_hash(rows: list[dict]) -> str:
    h = hashlib.sha256()
    for r in sorted(rows, key=lambda r: r["page_id"]):
        h.update(f"{r['page_id']}:{hashlib.sha256(Path(r['gt']).read_bytes()).hexdigest()};".encode())
    return h.hexdigest()[:16]


def _refuse_shared_pages(rows: list[dict], eval_set: str):
    """The same page (id, ground-truth file, bytes or parsed music, image sha) must not sit in two rows of a
    manifest: a page in tuning and in test would leak the sealed set into tuning. Checked over ALL tiers at every load."""
    seen = {}
    for r in rows:
        keys = [("page_id", r["page_id"]), ("gt path", str(Path(r["gt"]).resolve())),
                ("gt bytes", hashlib.sha256(Path(r["gt"]).read_bytes()).hexdigest())]
        if r.get("image_sha256"):
            keys.append(("image sha256", r["image_sha256"]))
        keys += _music_key(r)
        for k in keys:
            if k in seen and k[0] == "gt music content" and _declared_repeat(r, seen[k]):
                continue
            if k in seen:
                raise HarnessRefused(f"{eval_set}: {k[0]} {k[1]!r} appears in two manifest rows "
                                     f"(pages {seen[k]['page_id']!r} [{seen[k]['tier']}] and "
                                     f"{r['page_id']!r} [{r['tier']}])")
            seen[k] = r


def _declared_repeat(a: dict, b: dict) -> bool:
    """Two different pages of one score with the same notes (a refrain printed twice), declared in the manifest with
    "same_music_as": <page_id> and in the same tier. Their image and ground-truth bytes must still differ."""
    return a["tier"] == b["tier"] and (a.get("same_music_as") == b["page_id"] or b.get("same_music_as") == a["page_id"])


def _page_keys(r: dict) -> list[tuple]:
    keys = [("gt path", str(Path(r["gt"]).resolve())), ("gt bytes", hashlib.sha256(Path(r["gt"]).read_bytes()).hexdigest())]
    if r.get("image_sha256"):
        keys.append(("image sha256", r["image_sha256"]))
    return keys + _music_key(r)  # same music re-exported (a comment, .mxl) is the same page


def _music_key(r: dict) -> list[tuple]:
    """[("gt music content", key)] for a page whose ground truth has notes; [] for an empty or note-less one, which
    is refused with its own message at scoring time, not as a duplicate of another empty page."""
    if not Path(r["gt"]).stat().st_size:
        return []
    try:
        facts = _gt_facts(Path(r["gt"]))
    except Exception as e:
        raise HarnessRefused(f"ground truth of page {r['page_id']!r} cannot be parsed ({r['gt']}): {e!r}"[:400]) from e
    return [("gt music content", facts["key"])] if facts["notes"] else []


def _refuse_pages_in_another_tier_elsewhere(rows: list[dict], eval_set: str):
    """A page may not be test (or confirm) in one eval set and tuning in another: that leaks the sealed page
    into training. Every other manifest under data/eval/ is checked for a shared GT file, GT sha256 or image
    sha256 sitting in a DIFFERENT tier. The same tier in two sets is allowed."""
    mine = {}
    for r in rows:
        for k in _page_keys(r):
            mine.setdefault(k, set()).add(r["tier"])
    for other in sorted((DATA / "eval").glob("*/manifest.jsonl")):
        other_set = other.parent.name
        if other_set == eval_set:
            continue
        for line in other.read_text().splitlines():
            if not line:
                continue
            r = json.loads(line)
            for k in _page_keys(r):
                if k in mine and r["tier"] not in mine[k]:
                    raise HarnessRefused(f"{eval_set}: {k[0]} {k[1]!r} is tier {sorted(mine[k])} here but tier "
                                         f"{r['tier']!r} in eval set {other_set!r} (page {r['page_id']!r})")


_LEDGER = {"test": "sealed_access.jsonl", "confirm": "confirm_access.jsonl"}


def _ledger_path(tier: str) -> Path:
    return DATA / "eval" / _LEDGER[tier]


def _read_ledger(tier: str) -> list[dict]:
    log = _ledger_path(tier)
    return [json.loads(l) for l in log.read_text().splitlines() if l] if log.exists() else []


def _append_ledger(tier: str, row: dict):
    with open(_ledger_path(tier), "a") as f:
        f.write(json.dumps({**row, "at": time.time()}) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _look_key(tier: str, eval_set: str, stage: str | None, sha: str) -> dict:
    return {"eval_set": eval_set, "checkpoint_sha256": sha, **({"stage": stage} if tier == "confirm" else {})}


def _checkpoint_sha256(checkpoint) -> str:
    """Hash of a weights file, or of a model directory: every file under it in sorted relative-path order,
    each contributing its path and its bytes (so renaming, adding, removing or editing any file changes it).
    LIMIT: this only fixes WHICH checkpoint the look is charged to. Nothing proves the predictions passed
    to score() were produced by that checkpoint; a caller can hash one model and submit another's output.
    The sealed look is per distinct checkpoint hash, so that honesty is the caller's."""
    path = Path(checkpoint) if checkpoint is not None else None
    if path is None or not (path.is_file() or path.is_dir()):
        raise HarnessRefused(f"needs checkpoint=<weights file or model directory>, got {checkpoint!r}")
    files = [path] if path.is_file() else sorted(f for f in path.rglob("*") if f.is_file())
    if not files:
        raise HarnessRefused(f"checkpoint directory {path} contains no files")
    h = hashlib.sha256()
    for f in files:
        if path.is_dir():
            rel = f.relative_to(path).as_posix().encode()
            h.update(len(rel).to_bytes(8, "big") + rel + f.stat().st_size.to_bytes(8, "big"))
        with open(f, "rb") as fh:
            while chunk := fh.read(1 << 24):
                h.update(chunk)
    return h.hexdigest()


def _usable(pred: Path | None) -> bool:
    return pred is not None and pred.exists() and pred.stat().st_size > 0


def score(model: str, eval_set: str, tier: str, predictions: dict[str, Path | None],
          n_seeds: int = 1, seed_label: str = "", checkpoint: Path | str | None = None,
          stage: str | None = None) -> dict:
    """predictions: page_id -> predicted file (None = the model crashed / timed out on that page).
    Tiers test and confirm are limited-look: see the module docstring."""
    if tier not in _LEDGER:
        return _score(model, eval_set, tier, predictions, n_seeds, seed_label)
    sha = _checkpoint_sha256(checkpoint)
    if tier == "confirm" and not stage:
        raise HarnessRefused("tier confirm needs a stage")
    (DATA / "eval").mkdir(parents=True, exist_ok=True)
    key = _look_key(tier, eval_set, stage, sha)
    with open(DATA / "eval" / f"{_LEDGER[tier].split('.')[0]}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # held for the whole check -> score -> record sequence
        if any(r.get("event") == "scored" and {k: r.get(k) for k in key} == key for r in _read_ledger(tier)):
            raise HarnessRefused(f"{tier} {key} already opened (a look was already consumed)")
        _append_ledger(tier, {"event": "attempted", "model": model, **key})
        try:
            result = _score(model, eval_set, tier, predictions, n_seeds, seed_label)
        except BaseException as e:
            _append_ledger(tier, {"event": "failed", "model": model, **key, "error": repr(e)[:300]})
            raise
        _append_ledger(tier, {"event": "scored", "model": model, **key, "omr_ned": result["omr_ned"]})
        return result


def _score(model: str, eval_set: str, tier: str, predictions: dict[str, Path | None],
           n_seeds: int, seed_label: str) -> dict:
    if SCORER_COMMIT != _installed_scorer_commit():
        raise HarnessRefused(f"installed scorer {_installed_scorer_commit()} != pinned {SCORER_COMMIT}")
    rows = load_manifest(eval_set, tier)
    if set(predictions) - {r["page_id"] for r in rows}:
        raise HarnessRefused("predictions for pages that are not in the manifest")
    for r in rows:
        if Path(r["gt"]).stat().st_size == 0:
            raise HarnessRefused(f"ground truth for page {r['page_id']!r} is an empty file: {r['gt']}")
    no_music = [r["page_id"] for r in rows if _gt_facts(Path(r["gt"]))["notes"] == 0]
    if no_music:
        raise HarnessRefused(f"ground truth has no notes for pages {no_music[:10]}: refused, not scored")
    gt_suffix = {Path(r["gt"]).suffix for r in rows}
    bad = [p for p in predictions.values() if _usable(p) and p.suffix not in gt_suffix]
    if bad:
        raise HarnessRefused(f"{len(bad)} predictions not in the ground-truth format {gt_suffix}; convert first")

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
        # musicdiff silently drops a page whose ground truth it cannot parse
        dropped = [r["page_id"] for i, r in enumerate(rows) if i not in per_page]
        raise HarnessRefused(f"scored {len(per_page)} pages, manifest has {len(rows)}: no number emitted; "
                             f"musicdiff dropped pages {dropped[:10]} (ground truth unparseable?)")
    empty_gt = [r["page_id"] for i, r in enumerate(rows) if per_page[i]["gt_numsyms"] == 0]
    if empty_gt:
        raise HarnessRefused(f"ground truth parses to 0 symbols for pages {empty_gt[:10]}: refused, not scored")
    pages = []
    for i, r in enumerate(rows):
        p = per_page[i]
        pages.append({"page_id": r["page_id"], "archive": r["archive"], **p})
    result = {
        "model": model, "eval_set": eval_set, "tier": tier, "n_pages": len(pages),
        "n_replaced_by_placeholder": replaced, "n_seeds": n_seeds, "seed_label": seed_label,
        "harness_hash": harness_hash(), "gt_hash": _ground_truth_hash(rows), "scored_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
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
        out[idx] = {"ed": int(d["OMR-ED (OMR Edit Distance)"]), "gt_numsyms": int(d["gt numsyms"]),
                    "numsyms": int(d["total numsyms (in both scores)"]), "errors": errors}
    return out


def _ned(pages: list[dict]) -> float:
    tot = sum(p["numsyms"] for p in pages)
    return sum(p["ed"] for p in pages) / tot if tot else 0.0


def bootstrap_ci(pages: list[dict], n: int = 2000, seed: int = 0) -> list[float]:
    rnd = random.Random(seed)
    stats = sorted(_ned([pages[rnd.randrange(len(pages))] for _ in pages]) for _ in range(n))
    return [stats[int(0.025 * n)], stats[int(0.975 * n)]]


_FIELD_NAMES = {"eval_set": "eval sets", "tier": "tiers", "gt_hash": "ground truths (gt_hash)"}


def paired_bootstrap(a: dict, b: dict, n: int = 2000, seed: int = 0) -> dict:
    """CI of NED(a) - NED(b) resampling the same pages for both. Negative = a is better."""
    if not a.get("harness_hash") or a.get("harness_hash") != b.get("harness_hash"):
        raise HarnessRefused(f"paired comparison across harness versions: {a.get('model')} scored with "
                             f"{a.get('harness_hash')!r}, {b.get('model')} with {b.get('harness_hash')!r}")
    for field in ("eval_set", "tier", "gt_hash"):
        if a.get(field) != b.get(field):
            raise HarnessRefused(f"paired comparison across different {_FIELD_NAMES[field]}: "
                                 f"{a.get(field)!r} vs {b.get(field)!r}")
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
               "harness_hash": result["harness_hash"], "gt_hash": result.get("gt_hash"), "at": result["scored_at"],
               "verdict_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(DATA / "eval" / "baselines.jsonl", "a") as f:
        f.write(json.dumps(verdict) + "\n")
    return verdict
