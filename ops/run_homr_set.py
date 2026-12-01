"""Same as ops/run_homr.py but the eval set comes from env EVAL_SET (drawn twins, SMB dev2). Score with ops/score_set_musicxml.py.
ops/score_tuning_musicxml.py. A crash, timeout or empty output leaves no file = harness placeholder.
usage: python ops/run_homr.py <homr exe> <out dir> [workers] [timeout s] [first n]  (CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=2)"""
import shutil
import os
import queue
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness
exe, out = sys.argv[1], Path(sys.argv[2])
workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 900
first_n = int(sys.argv[5]) if len(sys.argv) > 5 else None
out.mkdir(parents=True, exist_ok=True)
# each running image gets its own 4 cores (onnxruntime sizes its threads by affinity): slots start at core CPU0
CPU0 = int(os.environ.get("CPU0", "100"))
slots = queue.Queue()
for k in range(workers):
    slots.put(f"{CPU0 + 4 * k}-{CPU0 + 4 * k + 3}")
rows = harness.load_manifest(os.environ["EVAL_SET"], os.environ.get("TIER", "tuning"))[:first_n]   # TIER=confirm for the baseline_homr look
SHARD = os.environ.get("SHARD")  # "i/n": this process handles pages i, i+n, ... (several capped units side by side)
if SHARD:
    i, n = map(int, SHARD.split("/"))
    rows = rows[i::n]

def one(r):
    p = r["page_id"]
    if (out / f"{p}.musicxml").exists():  # resumable
        return p, "have"
    work = out / "work" / p  # homr writes <image>.musicxml next to a copy of the image
    work.mkdir(parents=True, exist_ok=True)
    img = work / f"{p}.png"
    shutil.copy(r["image"], img)
    cpus = slots.get()
    try:
        s = subprocess.run(["taskset", "-c", cpus, exe, "--no-title", str(img)], capture_output=True, text=True, timeout=limit, env=dict(os.environ, PYTHONPATH=str(Path(__file__).parent / "ort_limit") + os.pathsep + os.environ.get("PYTHONPATH", ""), ORT_THREADS="4", OMP_NUM_THREADS="4", OMP_WAIT_POLICY="PASSIVE"))   # ops/ort_limit/sitecustomize.py caps onnxruntime threads (Manager 11-24)
        status = f"rc{s.returncode}"
        (out / "logs").mkdir(exist_ok=True)
        (out / "logs" / f"{p}.log").write_text((s.stdout + s.stderr)[-3000:])
    except subprocess.TimeoutExpired:
        status = "timeout"
    finally:
        slots.put(cpus)
    x = work / f"{p}.musicxml"
    if x.exists() and x.stat().st_size > 0:
        x.rename(out / f"{p}.musicxml")
        return p, "ok"
    return p, status + "-nooutput"

with ThreadPoolExecutor(workers) as ex:
    for i, (p, st) in enumerate(ex.map(one, rows)):
        print(i, p, st, flush=True)
