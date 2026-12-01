"""Scorer for the long RL runs of issue #163 (copy of the pattern of ops/curve_watch.py, for the six runs grpo.long.<arm>.<start> only).

Every round: for each start, pull the metrics of arm A, list the kept weights of B and C (step_<N>.pt, model only, GPU-hours in step_<N>.json) and score each one
on OLiMPiC scanned tuning and SMB dev2 with the frozen scorer (train/predict_smt.py decode + score), model name grpo.long.<arm>.<start>.step<N>.
Arm A is scored lazily: for each kept B/C weight the A weight nearest in active GPU time (wall seconds between metric lines, gaps over 300 s = restarts dropped) is scored too,
once arm A has reached that time. One decode at a time on one card of CURVE_GPUS (default 0,1,2,3, flock /tmp/curve_watch_gpu<i>.lock, 12 GB free); CPU scoring under MemoryMax=10G.
Prints one RESULT line per weight with both sets scored. Idempotent: a set counts as done when its result file exists. Never touches the hero runs.

usage: python ops/grpo_long_watch.py [--once] [--sleep 600]      (env CURVE_GPUS=0,1 to limit the cards)
"""
import argparse
import fcntl
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINZ, LINZ_RUNS = "musica-lnz", "/scratch/fs201276/rl41113/omr-runs"
PY, PY_GPU = ROOT / ".venv/bin/python", ROOT / ".venv-gpu/bin/python"
OUT = ROOT / "data/ops/grpo_long"
CACHE, LOG, CURVES = OUT / "cache", OUT / "watch.log", OUT / "curves.json"
SETS = ["olimpic-scanned", "smb-dev2"]
STARTS = {"musvit40k.ft.s1": 40000, "beat2.agerender.s0": 256000}
SEEDS = {"musvit40k.ft.s1": 1, "beat2.agerender.s0": 0}   # seed in each start manifest (arm B/C manifests carry seed 0: the scorer file name uses the start seed, as for A)
GPUS = [int(g) for g in os.environ.get("CURVE_GPUS", "0,1,2,3").split(",")]
MIN_FREE_MIB = 12000


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def linz(cmd):
    return subprocess.run(["ssh", LINZ, cmd], check=True, capture_output=True, text=True).stdout


def fetch(run, name, dst):
    tmp = dst.with_name(f".{dst.name}.part")
    subprocess.run(["rsync", "-q", "--partial", "-e", "ssh", f"{LINZ}:{LINZ_RUNS}/{run}/{name}", str(tmp)], check=True)
    os.replace(tmp, dst)


def result_file(model, eval_set, seed):
    return ROOT / "data/eval/results" / model / f"{eval_set}.tuning{f'.s{seed}' if seed else ''}.json"


def ned(model, eval_set, seed):
    f = result_file(model, eval_set, seed)
    return json.loads(f.read_text())["omr_ned"] if f.exists() else None


# (host, cards) in order of preference; Ruggero 2026-12-01 ("use any lab gpu for today"): idle H100s on hel, mokosh, pippi, freja and callisto 2-3, then artemis.
CARDS = [(h, i) for i in (0, 1) for h in ("hel", "mokosh", "pippi", "freja")] + [("callisto", 2), ("callisto", 3)] + [("local", i) for i in GPUS]
_next = [0]
_lock = threading.Lock()
_curves_lock = threading.Lock()

REMOTE = """cd {root}; exec 9>/tmp/curve_watch_gpu{i}.lock; flock -n 9 || exit 99
free=$(nvidia-smi -i {i} --query-gpu=memory.free --format=csv,noheader,nounits); [ "$free" -ge {mib} ] || exit 98
CUDA_VISIBLE_DEVICES={i} OMR_SMT_HEIGHT={h} {py} train/predict_smt.py decode {folder} {s} tuning >> {folder}/decode.log 2>&1; rc=$?
echo EXIT_CODE $rc >> {folder}/decode.log; exit $rc"""


def decode(folder, eval_set, height):
    """Try the cards in turn (flock per host and card, 12 GB free); 99 = locked, 98 = not enough free memory, anything else is the decode's own exit code."""
    while True:
        with _lock:
            start = _next[0]
            _next[0] += 1
        for k in range(len(CARDS)):
            host, i = CARDS[(start + k) % len(CARDS)]
            cmd = REMOTE.format(root=ROOT, i=i, mib=MIN_FREE_MIB, h=height, py=PY_GPU, folder=folder, s=eval_set)
            argv = ["bash", "-c", cmd] if host == "local" else ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, cmd]
            rc = subprocess.run(argv, capture_output=True).returncode
            if rc in (98, 99, 255):
                continue
            if rc:
                raise subprocess.CalledProcessError(rc, ["decode", str(folder), eval_set, host])
            log(f"{folder.name} {eval_set}: decoded on {host} card {i}")
            return
        log("no free card on any host; waiting 60 s")
        time.sleep(60)


def score(folder, eval_set, model, seed):
    subprocess.run(["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=10G", str(PY), "train/predict_smt.py", "score", str(folder), eval_set, "tuning", model, str(seed)],
                   cwd=ROOT, check=True, capture_output=True, text=True)


def metrics(run):
    dst = CACHE / f"{run}.metrics.jsonl"
    fetch(run, "metrics.jsonl", dst)
    return [json.loads(l) for l in dst.read_text().splitlines() if l.strip()]


def active_hours_A(rows):
    """{step: active GPU-hours since the start of arm A}; gaps over 300 s between metric lines are restarts and do not count."""
    out, acc, prev = {}, 0.0, None
    for r in rows:
        if "t" not in r:
            continue
        if prev is not None and r["t"] - prev < 300:
            acc += r["t"] - prev
        prev = r["t"]
        out[r["step"]] = acc / 3600
    return out


def reward50(rows, step):
    rs = [r["reward"] for r in rows if r.get("kind") == "train" and step - 49 <= r["step"] <= step and "reward" in r]
    return sum(rs) / len(rs) if rs else None


def listing(run):
    return linz(f"ls {LINZ_RUNS}/{run} 2>/dev/null || true").split()


def kept(run):
    return sorted(int(n[5:-3]) for n in listing(run) if n.startswith("step_") and n.endswith(".pt") and n[5:-3].isdigit())


def update_curves(model, run, step, hours, rew, o, s):
    with _curves_lock:   # several weights finish at once
        curves = json.loads(CURVES.read_text()) if CURVES.exists() else {}
        curves.setdefault(run, {})[str(step)] = {"model": model, "gpu_hours": hours, "reward50": rew, "olimpic": o, "smb": s}
        tmp = CURVES.with_suffix(".tmp")
        tmp.write_text(json.dumps(curves, indent=1, sort_keys=True))
        os.replace(tmp, CURVES)


def process(run, step, hours, rew):
    """Pull one kept weight, score both sets, print a RESULT line."""
    arm, start = run.split(".")[2], run.split(".", 3)[3]
    model, folder = f"{run}.step{step}", ROOT / "train/runs" / f"{run}.step{step}"
    seed = SEEDS[start]
    todo = [s for s in SETS if not result_file(model, s, seed).exists()]
    if todo:
        folder.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        fetch(run, "manifest.json", folder / "manifest.json")
        fetch(run, f"step_{step}.pt", folder / "last.pt")
        log(f"{model}: pulled in {time.time() - t0:.0f} s, scoring {todo}")
        height = int(json.loads((folder / "manifest.json").read_text()).get("height", 256))
        for s in todo:
            t0 = time.time()
            decode(folder, s, height)
            score(folder, s, model, seed)
            log(f"{model} {s}: omr_ned {ned(model, s, seed):.4f} ({time.time() - t0:.0f} s)")
        (folder / "last.pt").unlink(missing_ok=True)
    o, s = ned(model, "olimpic-scanned", seed), ned(model, "smb-dev2", seed)
    update_curves(model, run, step, hours, rew, o, s)
    return o, s, bool(todo)


def round_():
    tasks = {}   # model -> (run, step, hours, reward, paired note)
    for start, start_step in STARTS.items():
        runA = f"grpo.long.A.{start}"
        try:
            rowsA = metrics(runA)
        except subprocess.CalledProcessError:
            rowsA = []
        hA = active_hours_A(rowsA)
        stepsA = kept(runA) if rowsA else []
        reachedA = max(hA.values()) if hA else 0.0
        for arm in ("B", "C", "Cs"):
            run = f"grpo.long.{arm}.{start}"
            try:
                rows = metrics(run)
                steps = kept(run)
            except subprocess.CalledProcessError:
                continue
            for step in steps:
                try:
                    hours = json.loads(linz(f"cat {LINZ_RUNS}/{run}/step_{step}.json"))["gpu_hours"]
                except subprocess.CalledProcessError:
                    continue   # json not written yet
                tasks[f"{run}.step{step}"] = (run, step, hours, reward50(rows, step), None)
                if stepsA and reachedA >= hours:   # the A weight nearest in active GPU time
                    a = min(stepsA, key=lambda n: abs(hA.get(n, 1e9) - hours))
                    tasks.setdefault(f"{runA}.step{a}", (runA, a, hA[a], None, f"paired with {arm} step {step}"))
    todo = list(tasks.values())

    def one(t):
        run, step, hours, rew, note = t
        try:
            o, s, new = process(run, step, hours, rew)
            if not new:
                return
            if rew is not None:
                log(f"RESULT {run} step {step} gpu_h {hours:.2f} reward50 {rew:.4f} olimpic {o:.4f} smb {s:.4f}")
            else:
                log(f"RESULT {run} step {step} ({note}) active_h {hours:.2f} olimpic {o:.4f} smb {s:.4f}")
        except subprocess.CalledProcessError as e:
            log(f"{run} step {step}: FAILED {e.cmd[:5]} rc={e.returncode} {(e.stderr or '')[-300:] if isinstance(e.stderr, str) else ''}")

    with ThreadPoolExecutor(max_workers=int(os.environ.get("WORKERS", "4"))) as ex:
        list(ex.map(one, todo))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--sleep", type=int, default=600)
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    while True:
        round_()
        if a.once:
            break
        time.sleep(a.sleep)
