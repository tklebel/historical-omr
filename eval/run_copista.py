"""Run copista (kobimusic/copisteria v1.3.4, unmodified) on page images, for issues #24 (28m) and #25 (2m).

Per page: `python -I -m copisteria.pipeline <image> --out <tmp> --detector <28m|2m>` from the copisteria venv
(data/tools/copisteria-venv; weights linked into its models/ folder, see STATE 2026-10-11), on CPU, as the model card
runs it. The pipeline's page.musicxml becomes <out_dir>/<page>.musicxml. CPU baselines log wall time only (DECISIONS
"Track compute"): one runs.jsonl row per page with wall seconds, exit code and the stderr tail. Pages run in parallel,
WORKERS processes with THREADS torch threads each. Resumable: a page with an output or a recorded row is skipped.

usage: python eval/run_copista.py <28m|2m> <out_dir> <image> [<image> ...]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VENV_PY = Path(__file__).resolve().parent.parent / "data" / "tools" / "copisteria-venv" / "bin" / "python"
WORKERS, THREADS = 12, 4
PAGE_TIMEOUT_S = 1800


def run_page(detector: str, img: Path, out_dir: Path) -> dict:
    env = dict(os.environ, OMP_NUM_THREADS=str(THREADS), MKL_NUM_THREADS=str(THREADS))
    with tempfile.TemporaryDirectory() as tmp:
        t0 = time.time()
        try:
            r = subprocess.run([str(VENV_PY), "-I", "-m", "copisteria.pipeline", str(img.resolve()), "--out", tmp,
                                "--detector", detector, "--device", "cpu"], capture_output=True, text=True,
                               timeout=PAGE_TIMEOUT_S, env=env, cwd=tmp)
            rc, err = r.returncode, r.stderr[-500:]
        except subprocess.TimeoutExpired:
            rc, err = "timeout", f"no output after {PAGE_TIMEOUT_S} s"
        wall = time.time() - t0
        produced = Path(tmp) / f"{img.stem}.musicxml"
        if rc == 0 and produced.exists():
            shutil.copyfile(produced, out_dir / f"{img.stem}.musicxml")
    return {"page": img.stem, "rc": rc, "musicxml": (out_dir / f"{img.stem}.musicxml").exists(),
            "wall_s": round(wall, 1), "stderr_tail": err if rc != 0 else ""}


def main():
    detector, out_dir, images = sys.argv[1], Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]]
    assert detector in ("28m", "2m"), detector
    out_dir.mkdir(parents=True, exist_ok=True)
    log = out_dir / "runs.jsonl"
    done = {json.loads(l)["page"] for l in log.read_text().splitlines()} if log.exists() else set()
    todo = [i for i in images if i.stem not in done and not (out_dir / f"{i.stem}.musicxml").exists()]
    print(f"{len(images)} pages, {len(todo)} to run", flush=True)
    with ThreadPoolExecutor(WORKERS) as ex, open(log, "a") as f:
        for row in ex.map(lambda i: run_page(detector, i, out_dir), todo):
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(row["page"], row["rc"], row["wall_s"], flush=True)


if __name__ == "__main__":
    main()
