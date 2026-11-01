"""Launch ops/convert_sources.py for every source, one systemd unit each (omr-conv-<n>, 16G memory cap, no swap, no core dumps).
Limits (Ruggero, 2026-11-01): at most 12 units at once, at most 24 converter workers in total, at most 2 big (>=8000 files) sources at once,
and no launch while /proc/pressure/io or /proc/pressure/cpu has avg60 > 5 (wait 60 s, ask again).
usage: python ops/convert_all.py [--only id,id] [--multipart]   Safe to rerun: finished inputs are skipped by convert_sources.py."""
import argparse
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MAX_UNITS, MAX_WORKERS, MAX_BIG, BIG = 12, 24, 2, 8000


def pressure_ok():
    for kind in ("io", "cpu"):
        avg60 = float(open(f"/proc/pressure/{kind}").readline().split("avg60=")[1].split()[0])
        if avg60 > 5:
            return False, f"{kind} avg60={avg60}"
    return True, ""


def state(unit):
    out = subprocess.run(["systemctl", "--user", "show", unit, "-p", "ActiveState,Result"], capture_output=True, text=True).stdout
    return dict(l.split("=", 1) for l in out.splitlines())


def source_ids():
    ids = {p.name for p in (ROOT / "data/converted").iterdir() if p.is_dir() and not p.name.startswith("_")}
    import csv
    ids |= {r["id"] for r in csv.DictReader(open(ROOT / "data/sweep/funnel_stage.tsv"), delimiter="\t") if r["stage"] == "downloaded"}
    return sorted(ids)


def size_of(sid):
    xml = ROOT / "data/converted" / sid / "xml"
    return sum(1 for _ in xml.glob("*.musicxml")) if xml.is_dir() else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--skip", default="", help="ids already running")
    ap.add_argument("--start-n", type=int, default=0, help="unit numbering offset")
    ap.add_argument("--multipart", action="store_true", help="run convert_sources.py --multipart as units omr-mp-<n> (docs/MULTIPART.md)")
    a = ap.parse_args()
    ids = [i for i in (a.only.split(",") if a.only else source_ids()) if i not in a.skip.split(",")]
    queue = sorted(((size_of(i), i) for i in ids), reverse=True)
    (ROOT / "data/logs/convert").mkdir(parents=True, exist_ok=True)
    running = {}  # unit -> (id, workers, big)
    n = a.start_n
    prefix, suffix = ("omr-mp", ".mp") if a.multipart else ("omr-conv", "")
    while queue or running:
        for unit in list(running):
            st = state(unit)
            if st.get("ActiveState") in ("active", "activating", "deactivating"):
                continue
            print(f"{time.strftime('%H:%M:%SZ', time.gmtime())} {running[unit][0]} {st.get('ActiveState')} {st.get('Result', 'success (unit gone)')}", flush=True)
            del running[unit]
        if queue and len(running) < MAX_UNITS:
            ok, why = pressure_ok()
            used, used_big = sum(r[1] for r in running.values()), sum(r[2] for r in running.values())
            pick = next((q for q in queue if used + (4 if q[0] >= BIG else 2 if q[0] >= 2000 else 1) <= MAX_WORKERS
                         and (q[0] < BIG or used_big < MAX_BIG)), None)  # first source that fits, so a blocked big one does not stall the rest
            if pick and ok:
                size, sid = pick
                workers, big = (4 if size >= BIG else 2 if size >= 2000 else 1), size >= BIG
                n += 1
                unit, log = f"{prefix}-{n}", ROOT / "data/logs/convert" / f"{sid}{suffix}.log"
                subprocess.run(["systemd-run", "--user", "--unit", unit, "-p", "MemoryMax=16G", "-p", "MemorySwapMax=0", "-p", "LimitCORE=0",
                                "-p", f"StandardOutput=append:{log}", "-p", f"StandardError=append:{log}", f"--working-directory={ROOT}",
                                str(ROOT / ".venv/bin/python"), "ops/convert_sources.py", sid, "--workers", str(workers)] + (["--multipart"] if a.multipart else []), check=True, capture_output=True)
                running[unit] = (sid, workers, big)
                queue.remove(pick)
                print(f"launched {unit} {sid} ({size} xml, {workers} workers)", flush=True)
                time.sleep(5)
                continue
            if not ok:
                print(f"waiting: pressure {why}", flush=True)
        time.sleep(30)


if __name__ == "__main__":
    main()
