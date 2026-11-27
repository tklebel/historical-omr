"""CI guards: the sample scores as recorded, the scoring code is the pinned one, no big files, no weights in git."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_sample_scores_0_1344():
    out = subprocess.run([sys.executable, str(ROOT / "ops/score_sample.py"), str(ROOT / "samples/olimpic_scanned_20")],
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-1500:]
    assert re.search(r"OMR-NED 0\.1344 on 20 lines", out.stdout), out.stdout


def scorer_source_hash():
    """Hash of the scoring code's own files. (The full harness_hash also reads tool versions that exist only in the lab: hum2xml, the LMX venv.)"""
    from eval import harness
    h = hashlib.sha256()
    for f in ["eval/harness.py", "ir/score_ir.py", *harness.CONVERTER_FILES]:
        h.update(f.encode() + b"\0" + (ROOT / f).read_bytes() + b"\0")
    return h.hexdigest()[:16]


def test_scoring_code_is_the_pinned_one():
    pinned = json.loads((ROOT / "tests/pinned_scorer_source.json").read_text())
    assert scorer_source_hash() == pinned["source_hash"], (
        "eval/harness.py, ir/score_ir.py or a converter changed: every stored result is keyed on the harness hash. "
        "Do not edit them for an experiment; if the change is decided (DECISIONS.md), pin the new value in tests/pinned_scorer_source.json.")


def test_no_big_files_and_no_weights_are_tracked():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    big = [f for f in files if f and (ROOT / f).is_file() and (ROOT / f).stat().st_size > 5_000_000]
    assert not big, f"files over 5 MB tracked: {big}"
    weights = [f for f in files if re.search(r"\.(pt|pth|safetensors|ckpt|onnx|bin)$", f)]
    assert not weights, f"weights tracked: {weights}"
