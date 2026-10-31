"""--target lmx in train_smt.py / predict_smt.py (needs .venv-gpu: cv2, torch). Run: .venv-gpu/bin/python -m pytest tests/test_target_lmx.py"""
import json
import subprocess
import sys
import types
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import train.kern_target  # noqa: E402,F401  (pins the `train` package before train_smt puts smt's own train.py first on sys.path)
sys.path.insert(0, str(ROOT / "train"))
import lmx_target as L
import train_smt as T

BASE_COMMIT = "9d24b051"   # last commit before --target existed


def baseline_train_smt():
    src = subprocess.run(["git", "show", f"{BASE_COMMIT}:train/train_smt.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    mod = types.ModuleType("train_smt_baseline")
    mod.__file__ = str(ROOT / "train/train_smt.py")
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def smoke_rows(n=8):
    return [json.loads(l) for l in (ROOT / "data/datasets/smoke-grandstaff/train.jsonl").read_text().splitlines()[:n]]


def lmx_rows(n=50):
    return [json.loads(l) for _, l in zip(range(n), open(L.OUT_DIR / "train.jsonl"))]


def test_kern_batch_identical_to_baseline():
    old = baseline_train_smt()
    w2i = json.loads(T.VOCAB.read_text())["w2i"]
    rows = smoke_rows()
    for r in rows:
        assert T.row_tokens(r) == old.tokens(r["ekern"]) == T.tokens(r["ekern"])
    for a, b in zip(T.batch(rows, w2i, train=False), old.batch(rows, w2i, train=False)):
        assert torch.equal(a, b)


def test_lmx_row_to_ids_and_back():
    w2i = json.loads(T.VOCAB_LMX.read_text())["w2i"]
    i2w = {i: t for t, i in w2i.items()}
    rows = lmx_rows(4)
    _, dec_in, labels = T.batch(rows, w2i, train=False, target="lmx")
    for r, ids, di in zip(rows, labels.tolist(), dec_in.tolist()):
        assert di[0] == w2i["<bos>"]
        toks = [i2w[i] for i in ids]
        assert toks[toks.index("<eos>"):] == ["<eos>"] + ["<pad>"] * (len(toks) - toks.index("<eos>") - 1)
        assert " ".join(toks[: toks.index("<eos>")]) == " ".join(r["lmx"].split())
    assert all(w2i["<unk>"] not in [w2i.get(t, w2i["<unk>"]) for t in T.row_tokens(r, "lmx")] for r in lmx_rows(2000))


def test_garbage_prediction_is_counted_as_failed_line(tmp_path, monkeypatch):
    import predict_smt as P
    from eval import harness
    good = lmx_rows(1)[0]["lmx"]
    run = tmp_path / "run"
    (run / "pred").mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"target": "lmx"}))
    preds = {"good": good, "garbage": "measure measure quarter C9 voice:x beam:end beam:end"}   # converts in lenient mode, not in strict
    (run / "pred/set.tier.jsonl").write_text("".join(json.dumps({"page_id": k, "lmx": v, "n_tokens": 1, "hit_max_len": False}) + "\n" for k, v in preds.items()))
    seen = {}
    monkeypatch.setattr(harness, "load_manifest", lambda e, t: [{"page_id": k} for k in preds])
    monkeypatch.setattr(harness, "score", lambda *a, **k: seen.update(files=a[3]) or {"n_pages": 2, "omr_ned": 0.5, "ci95": [0, 1], "n_replaced_by_placeholder": 1})
    P.score(run, "set", "tier", "m", 1)
    summary = json.loads((run / "score.set.tier.json").read_text())
    assert seen["files"]["garbage"] is None and seen["files"]["good"] is not None
    assert summary["n_failed_lines"] == 1 and summary["target"] == "lmx"
