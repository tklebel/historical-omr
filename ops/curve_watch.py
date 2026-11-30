"""Score-curve watcher for training runs on Linz (issue #140).

Every round, for each run named on the command line: list step_<N>.pt in the run folder on Linz; every step not yet scored is pulled to
train/runs/<run>.step<N>/last.pt (+ manifest.json), decoded on one free artemis GPU (0-3) and scored on the tuning tier of each set with the
frozen scorer (train/predict_smt.py score), model name "<run>.step<N>", the run's seed. A run whose train.log ends in EXIT_CODE 0 also has its
final last.pt scored, as the last step in metrics.jsonl. After each score curves.json is updated (atomic) and a line goes to curve_watch.log.
Resumable and idempotent: a set counts as done when its result file exists; the pulled .pt is deleted only after every set is scored.

usage: python ops/curve_watch.py <run> [<run> ...] [--once] [--sets olimpic-scanned,smb-dev2,olimpic-drawn] [--sleep 600]
       --fake-step N  (test only, one run): treat that run's Linz last.pt as step N
"""
import argparse
import fcntl
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINZ = "musica-lnz"
LINZ_RUNS = "/scratch/fs201276/rl41113/omr-runs"
PY = "/data/nfs/ruggsea/historical-omr/.venv/bin/python"   # CPU scoring
PY_GPU = "/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python"   # decode (torch + CUDA)
OUT = Path("/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/5a63dbab-6a9d-4e7a-9d6e-6b03501f8e05/scratchpad")
CURVES, LOG = OUT / "curves.json", OUT / "curve_watch.log"
SETS = ["olimpic-scanned", "smb-dev2", "olimpic-drawn"]
MIN_FREE_MIB = 12000


def log(msg: str):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def linz(cmd: str) -> str:
    return subprocess.run(["ssh", LINZ, cmd], check=True, capture_output=True, text=True).stdout


def result_file(model: str, eval_set: str, seed: int) -> Path:
    return ROOT / "data/eval/results" / model / f"{eval_set}.tuning{f'.s{seed}' if seed else ''}.json"


def update_curves(run: str, eval_set: str, step: int, ned: float):
    curves = json.loads(CURVES.read_text()) if CURVES.exists() else {}
    pts = [p for p in curves.setdefault(run, {}).setdefault(eval_set, []) if p[0] != step] + [[step, ned]]
    curves[run][eval_set] = sorted(pts)
    tmp = CURVES.with_suffix(".tmp")
    tmp.write_text(json.dumps(curves, indent=1))
    os.replace(tmp, CURVES)


def pick_gpu():
    """Lock the card (0-3) with the most free memory, at least MIN_FREE_MIB free; one decode per card at a time. Returns (index, lockfile) or None."""
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used,memory.total", "--format=csv,noheader,nounits"], check=True, capture_output=True, text=True).stdout
    allowed = {int(x) for x in os.environ.get("CURVE_GPUS", "0,1,2,3").split(",")}   # Manager 2026-11-30: only a card nothing else uses
    free = sorted(((int(t) - int(u), int(i)) for i, u, t in (l.split(", ") for l in out.strip().splitlines()) if int(i) in allowed and int(t) - int(u) >= MIN_FREE_MIB), reverse=True)   # 21:40Z: card 1 became shared (persona-vector took it after us); a free-memory floor instead of "idle"
    for mib, i in free:
        if mib < MIN_FREE_MIB:
            break
        f = open(f"/tmp/curve_watch_gpu{i}.lock", "w")
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return i, f
        except BlockingIOError:
            f.close()
    return None


def decode(folder: Path, eval_set: str, height: int):
    while (g := pick_gpu()) is None:
        log("no free GPU (0-3, >=12 GB free, unlocked); waiting 60 s")
        time.sleep(60)
    i, lock = g
    t0 = time.time()
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(i), "OMR_SMT_HEIGHT": str(height)}
    with open(folder / "decode.log", "a") as f:   # predict_smt score refuses unless the last line is EXIT_CODE 0
        rc = subprocess.run([PY_GPU, "train/predict_smt.py", "decode", str(folder), eval_set, "tuning"], cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
        f.write(f"EXIT_CODE {rc}\n")
    lock.close()
    if rc:
        raise subprocess.CalledProcessError(rc, ["decode", str(folder), eval_set])
    return i, time.time() - t0


def score(folder: Path, eval_set: str, model: str, seed: int):
    t0 = time.time()
    r = subprocess.run(["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=10G", PY, "train/predict_smt.py", "score", str(folder), eval_set, "tuning", model, str(seed)],
                       cwd=ROOT, check=True, capture_output=True, text=True)
    return time.time() - t0, r.stdout


def pull(run: str, src_name: str, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    for name, dst in [("manifest.json", "manifest.json"), (src_name, "last.pt")]:
        tmp = folder / f".{dst}.part"
        subprocess.run(["rsync", "-q", "--partial", "-e", "ssh", f"{LINZ}:{LINZ_RUNS}/{run}/{name}", str(tmp)], check=True)
        os.replace(tmp, folder / dst)


def process(run: str, step: int, src_name: str, sets: list[str]):
    model, folder = f"{run}.step{step}", ROOT / "train/runs" / f"{run}.step{step}"
    seed = int(json.loads(linz(f"cat {LINZ_RUNS}/{run}/manifest.json"))["seed"])
    todo = [s for s in sets if not result_file(model, s, seed).exists()]
    for s in sets:   # a set scored earlier but missing from curves.json (e.g. a crash between score and update)
        if s not in todo:
            update_curves(run, s, step, json.loads(result_file(model, s, seed).read_text())["omr_ned"])
    if not todo:
        return
    t0 = time.time()
    pull(run, src_name, folder)
    log(f"{run} step {step}: pulled {src_name} in {time.time() - t0:.0f} s, scoring {todo}")
    height = int(json.loads((folder / "manifest.json").read_text()).get("height", 256))
    for s in todo:
        gpu, td = decode(folder, s, height)
        ts, _ = score(folder, s, model, seed)
        ned = json.loads(result_file(model, s, seed).read_text())["omr_ned"]
        update_curves(run, s, step, ned)
        log(f"{run} step {step} {s}: omr_ned {ned:.4f} (decode {td:.0f} s on GPU {gpu}, score {ts:.0f} s)")
    if all(result_file(model, s, seed).exists() for s in sets):
        (folder / "last.pt").unlink()   # predictions and results stay


def round_(runs: list[str], sets: list[str], fake_step: int | None):
    for run in runs:
        listing = linz(f"ls {LINZ_RUNS}/{run} 2>/dev/null || true").split()
        steps = sorted((int(n[5:-3]), n) for n in listing if n.startswith("step_") and n.endswith(".pt") and n[5:-3].isdigit())
        if fake_step is not None:
            steps = [(fake_step, "last.pt")]
        elif "train.log" in listing and "last.pt" in listing and linz(f"tail -n 1 {LINZ_RUNS}/{run}/train.log").split()[:2] == ["EXIT_CODE", "0"]:
            last = int(json.loads(linz(f"tail -n 1 {LINZ_RUNS}/{run}/metrics.jsonl"))["step"])
            if last not in dict(steps):
                steps.append((last, "last.pt"))
        for step, name in steps:
            try:
                process(run, step, name, sets)
            except subprocess.CalledProcessError as e:
                log(f"{run} step {step}: FAILED {e.cmd[:5]} rc={e.returncode} {(e.stderr or '')[-300:] if isinstance(e.stderr, str) else ''}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--sets", default=",".join(SETS))
    ap.add_argument("--sleep", type=int, default=600)
    ap.add_argument("--fake-step", type=int, default=None, help="test only")
    a = ap.parse_args()
    sets = a.sets.split(",")
    while True:
        round_(a.runs, sets, a.fake_step)
        if a.once:
            break
        time.sleep(a.sleep)
