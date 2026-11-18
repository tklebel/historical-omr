"""Decode the full tuning tier of one run three ways (old bf16, new bf16, new fp32) into pseudo run dirs tmp/dec3/<mode>/ (issue 39).
usage: CUDA_VISIBLE_DEVICES=3 .venv-gpu/bin/python ops/decode_three.py RUN   then score each with train/predict_smt.py score"""
import contextlib, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
import torch
import train.predict_smt as P
import train.fast_decode as F

run = Path(sys.argv[1]).resolve()
real_autocast = torch.autocast
for mode in ("oldbf16", "newbf16", "newfp32"):
    d = ROOT / "tmp/dec3" / mode
    if (d / "decode.log").exists() and "EXIT_CODE 0" in (d / "decode.log").read_text():
        continue
    (d / "pred").mkdir(parents=True, exist_ok=True)
    for f in ("last.pt", "manifest.json"):
        if not (d / f).exists():
            (d / f).symlink_to(run / f)
    (d / "pred" / "olimpic-scanned.tuning.jsonl").unlink(missing_ok=True)
    F.greedy_orig = getattr(F, "greedy_orig", F.greedy)
    if mode == "oldbf16":
        F.greedy = lambda model, enc, w2i, max_len, **k: P.decode_slow(model, enc, w2i, max_len)
    else:
        F.greedy = F.greedy_orig
    torch.autocast = (lambda *a, **k: contextlib.nullcontext()) if mode == "newfp32" else real_autocast
    t = time.time(); torch.cuda.synchronize()
    P.decode(d, "olimpic-scanned", "tuning")
    torch.cuda.synchronize()
    (d / "decode.log").write_text(f"seconds {time.time() - t:.1f}\nEXIT_CODE 0\n")
    print(mode, f"{time.time() - t:.1f} s", flush=True)
