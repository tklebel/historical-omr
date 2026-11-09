"""LMX (linearised MusicXML, Mayer et al. ICDAR 2024) targets for the OLiMPiC synthetic lines (issue #34, stage 2 format ablation).

The authors' own LMX sits next to every sample (samples/<song>/<page>-s<k>.lmx). The `lmx` package (Delinearizer) lives in its own
venv, called by subprocess so the training venvs stay clean (override with env LMX_PYTHON).

  python train/lmx_target.py build            data/datasets/olimpic-synthetic-lmx/train.jsonl + train/vocab_lmx.json
  python train/lmx_target.py roundtrip [n]    LMX file -> MusicXML vs the sample's own .musicxml, pooled NED -> data/reports/lmx_target_roundtrip.json
"""
import collections
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
NORM = ROOT / "data/datasets/olimpic-synthetic-norm/train.jsonl"
OUT_DIR = ROOT / "data/datasets/olimpic-synthetic-lmx"
VOCAB = ROOT / "train/vocab_lmx.json"
MAX_LEN = 1512  # train_smt.MAX_LEN
# D-2026-11-09-f: one conversion rule for every reported LMX row. False = lenient, as the OLiMPiC authors' default Delinearizer
# (unknown or misplaced tokens are skipped, the line is still scored); True = any token error turns the line into a placeholder.
# Read by the scoring path (train/predict_smt.py) and by eval/harness.py, which puts its value into harness_hash.
LMX_STRICT = False
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(Path(__file__).resolve().parent.parent / "data/tools/lmxenv/bin/python"))


def tokens(lmx_text):
    return lmx_text.split()


def lmx_to_musicxml(text, out_path, strict=None):
    """'ok' (file written) or a short failure reason (no file). Never raises on bad model output.
    The Delinearizer skips tokens it does not know, so a lenient run (default) still returns 'ok' for a slightly wrong line;
    it fails only when the text does not start with 'measure' or yields no note or rest. strict=True also fails on any token error.
    strict=None (the scoring path) means the module rule LMX_STRICT."""
    strict = LMX_STRICT if strict is None else strict
    out_path = Path(out_path)
    if out_path.exists():
        out_path.unlink()
    if not tokens(text):
        return "empty"
    if tokens(text)[0] != "measure":
        return "does not start with 'measure'"
    try:
        p = subprocess.run([LMX_PYTHON, str(Path(__file__).resolve()), "--delinearize", str(out_path), "strict" if strict else "lenient"],
                           input=text, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "timeout"
    if p.returncode != 0 or not out_path.exists():
        lines = (p.stderr.strip().splitlines() or ["no stderr"])
        out_path.unlink(missing_ok=True)
        return f"delinearize failed: {lines[-1][:150]}"
    return "ok"


def _delinearize_worker(out_path, mode):  # runs inside the lmx venv
    import io
    from lmx.linearization.Delinearizer import Delinearizer
    from lmx.symbolic.part_to_score import part_to_score
    errs = io.StringIO()
    d = Delinearizer(errout=errs)
    d.process_text(sys.stdin.read())
    if mode == "strict" and errs.getvalue():
        sys.exit("token errors: " + errs.getvalue().splitlines()[0])
    if d.part_element.find(".//note") is None:
        sys.exit("no notes or rests produced: " + (errs.getvalue().splitlines() or ["no token errors"])[0])
    tmp = out_path + ".tmp"
    part_to_score(d.part_element).write(tmp, encoding="utf-8", xml_declaration=True)
    os.replace(tmp, out_path)


def sample_lmx(sample_id):
    return " ".join((RAW / (sample_id + ".lmx")).read_text().split())


def write_atomic(path, text):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def build():
    rows = [json.loads(l) for l in NORM.read_text().splitlines()]
    for r in rows:
        r["lmx"] = sample_lmx(r["id"])
        r["lmx_tokens"] = len(tokens(r["lmx"]))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_atomic(OUT_DIR / "train.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    special = json.loads((ROOT / "train/vocab_bekern.json").read_text())["w2i"]
    w2i = {t: special[t] for t in ("<pad>", "<bos>", "<eos>", "<unk>")}
    assert sorted(w2i.values()) == [0, 1, 2, 3], w2i
    for t in sorted({t for r in rows for t in tokens(r["lmx"])} - set(w2i)):
        w2i[t] = len(w2i)
    write_atomic(VOCAB, json.dumps({"w2i": w2i}, indent=0, ensure_ascii=False))
    lens = sorted((r["lmx_tokens"] for r in rows), reverse=True)
    print(f"rows {len(rows)}  vocab {len(w2i)}  10 longest {lens[:10]}  over {MAX_LEN} (+2 for bos/eos): "
          f"{sum(l + 2 > MAX_LEN for l in lens)}")


def roundtrip(n=200, seed=0):
    from eval.harness import _parse_csv
    rows = [json.loads(l) for l in (OUT_DIR / "train.jsonl").read_text().splitlines()]
    rows = random.Random(seed).sample(rows, n)
    failures = collections.Counter()
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        ok_ids = {}
        for i, r in enumerate(rows):
            how = lmx_to_musicxml(r["lmx"], work / "pred" / f"{i}.musicxml")
            if how != "ok":
                failures[re.sub(r"\d+", "N", how)] += 1
                continue
            shutil.copy(RAW / (r["id"] + ".musicxml"), work / "gt" / f"{i}.musicxml")
            ok_ids[i] = r["id"]
        subprocess.run([str(ROOT / ".venv/bin/python"), "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                        "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, check=True, capture_output=True)
        per = _parse_csv(work / "out" / "output.csv")
    ed, syms = sum(p["ed"] for p in per.values()), sum(p["numsyms"] for p in per.values())
    cats = collections.Counter()
    for p in per.values():
        cats.update(p.get("errors", {}))
    report = {"rows_tried": n, "seed": seed, "converted": len(ok_ids), "failed_by_reason": dict(failures),
              "scored": len(per), "unscored_after_convert": len(ok_ids) - len(per),
              "pooled_ned": ed / syms if syms else None, "sum_ed": ed, "sum_numsyms": syms,
              "rows_with_ed_0": sum(p["ed"] == 0 for p in per.values()),
              "error_categories": dict(cats.most_common()),
              "worst": [(ok_ids.get(i), p["ed"], p["numsyms"]) for i, p in sorted(per.items(), key=lambda kv: -kv[1]["ed"])[:8]]}
    (ROOT / "data/reports").mkdir(exist_ok=True)
    write_atomic(ROOT / "data/reports/lmx_target_roundtrip.json", json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "--delinearize":
        _delinearize_worker(sys.argv[2], sys.argv[3])
    else:
        sys.path.insert(0, str(ROOT))
        build() if sys.argv[1] == "build" else roundtrip(*map(int, sys.argv[2:3]))
