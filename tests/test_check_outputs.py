import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(d):
    return subprocess.run([sys.executable, str(ROOT / "ops/check_outputs.py"), str(d)], capture_output=True, text=True).returncode


def test_gap_in_outputs_fails_and_complete_passes(tmp_path):
    (tmp_path / "images").mkdir()
    rows = []
    for i in range(3):
        p = tmp_path / "images" / f"{i}.png"
        p.write_bytes(b"x")
        rows.append({"id": str(i), "image": str(p)})
    (tmp_path / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert run(tmp_path) == 0
    (tmp_path / "images" / "1.png").unlink()   # staged gap: a row whose image was overwritten or lost
    assert run(tmp_path) == 1


def test_manifest_img_gap_fails(tmp_path):
    (tmp_path / "img").mkdir()
    rows = []
    for i in range(3):
        (tmp_path / "img" / f"{i}.jpg").write_bytes(b"x")
        rows.append({"item": str(i), "src": f"/x/{i}.jpg"})
    (tmp_path / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert run(tmp_path) == 0
    (tmp_path / "img" / "2.jpg").unlink()
    assert run(tmp_path) == 1
