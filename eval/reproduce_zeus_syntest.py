"""Reproduction of Zeus Table 3 (Mayer et al., arXiv 2403.13763) on the OLiMPiC 1.0 SYNTHETIC TEST split.
Not one of our eval sets: no manifest, no ledger, no harness.py score(). Authors' scripts only:
SER = zeus/ser_metric.py (their file, imported), TEDn = eval/tedn.py -> app/evaluation/TEDn_lmx_xml.py (their code).
  decode (zeus-venv): data/tools/zeus-venv/bin/python -I eval/reproduce_zeus_syntest.py decode RUN_DIR [--limit N]
  score  (.venv)    : .venv/bin/python eval/reproduce_zeus_syntest.py score RUN_DIR
Decode options as the authors' zeus.py: height 192 (model options), greedy, max length 700, no max width, batch 64, no transforms."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DS = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
MODEL = ROOT / "data/tools/zeus-olimpic-1.0/model/zeus-olimpic-1.0-2024-02-12.model"


def ids():
    return (DS / "samples.test.txt").read_text().split()


def decode(run: Path, limit):
    from zeus import InferenceOptions, Zeus
    run.mkdir(parents=True, exist_ok=True)
    out = run / "pred.jsonl"
    done = {json.loads(l)["sample"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [s for s in ids()[:limit] if s not in done]
    model = Zeus.load(MODEL)
    opts = InferenceOptions(batch_size=64, max_image_width=None)
    with open(out, "a") as f:
        for b in range(0, len(todo), 64):
            chunk = todo[b:b + 64]
            for s, lmx in zip(chunk, model.predict([(DS / f"{s}.png").read_bytes() for s in chunk], opts)):
                f.write(json.dumps({"sample": s, "lmx": " ".join(lmx.split())}) + "\n")
            f.flush()
            print(b + len(chunk), "/", len(todo), flush=True)


def score(run: Path):
    sys.path.insert(0, str(ROOT / "data/raw/git/olimpic-icdar24/zeus"))   # their ser_metric.py; only after decode (their zeus.py shadows the package)
    import ser_metric
    from eval.tedn import tedn_set
    preds = {}
    for l in open(run / "pred.jsonl"):
        j = json.loads(l)
        preds[j["sample"]] = j["lmx"]
    sel = [s for s in ids() if s in preds]
    gold_lmx = [(DS / f"{s}.lmx").read_text() for s in sel]
    ser = ser_metric.ser_metric(gold_lmx, [preds[s] for s in sel])
    res = {"n_lines": len(sel), "n_test_lines": len(ids()), "SER_full": ser["SER"], "SER_notuplets": ser["SERnotuplets"]}
    for flavor in ("full", "lmx"):
        t = tedn_set({s: preds[s] for s in sel}, {s: str(DS / f"{s}.musicxml") for s in sel}, flavor, workers=16)
        res[f"TEDn_{flavor}"] = 100 * t["pooled"]
    (run / "result.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["decode", "score"])
    ap.add_argument("run", type=Path)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT))
    decode(a.run, a.limit) if a.cmd == "decode" else score(a.run)
