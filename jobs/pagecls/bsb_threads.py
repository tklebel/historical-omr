"""BSB music-book fetch with a thread ladder (manager 2026-10-21): measure the median answer time with 1 thread, then run 3 threads
(total still capped at 0.25 req/s by polite.py). Go back to 1 thread and hold 30 min if the 3-thread median is above 1.5x the 1-thread
median, or a 429/503/timeout comes back (fetch_pages.py exits 3 then). Stops when the fetch prints 'done:'.
Runs under systemd-run --user; fetchers are started and stopped by unit name only. Log: data/pagecls/bsb_threads.log"""
import re, statistics, subprocess, sys, time
from pathlib import Path

R = Path(__file__).resolve().parent.parent.parent
LOG = R / "data/pagecls/bsb_threads.log"
ENV = ["-E", f"PATH={__import__('os').environ['PATH']}", "-E", "TRIP_AFTER=2", "-E", "BOOKS_FILE=data/pagecls/bsb_music_books.txt"]


def say(msg):
    LOG.open("a").write(time.strftime("%FT%TZ ", time.gmtime()) + msg + "\n")


def start(unit, threads):
    subprocess.run(["systemctl", "--user", "reset-failed", unit], capture_output=True)
    subprocess.run(["systemd-run", "--user", f"--unit={unit}", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *ENV, "-p", f"WorkingDirectory={R}", "--collect",
                    str(R / ".venv/bin/python"), "-u", "jobs/pagecls/fetch_pages.py", "bsb_mdz", str(threads), "4"], check=True, capture_output=True)
    say(f"started {unit} with {threads} thread(s)")


def stop(unit):
    subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True)


def journal(unit):
    return subprocess.run(["journalctl", "--user", "-u", unit, "--no-pager", "-o", "cat"], capture_output=True, text=True).stdout


def active(unit):
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", unit]).returncode == 0


def medians(unit):
    return [float(m) for m in re.findall(r"median answer time of the last 20: ([\d.]+) s", journal(unit))]


n = int(sys.argv[1]) if len(sys.argv) > 1 else 1   # unit counter
stop("omr-pagefetch-bsb_mdz5"); say("stopped omr-pagefetch-bsb_mdz5 (old, no latency log)")
while True:
    u1 = f"omr-bsb-t1-{n}"; start(u1, 1)
    while len(medians(u1)) < 2 and active(u1): time.sleep(60)
    base = statistics.median(medians(u1)) if medians(u1) else None
    stop(u1); say(f"1-thread median answer time {base} s (medians of 20: {medians(u1)})")
    if base is None: say("no baseline; stopping"); sys.exit(1)
    u3 = f"omr-bsb-t3-{n}"; start(u3, 3); seen = 0
    while active(u3):
        time.sleep(60)
        m = medians(u3)
        if len(m) > seen:
            seen = len(m); say(f"3 threads: median {m[-1]} s (limit {1.5 * base:.1f})")
            if m[-1] > 1.5 * base: stop(u3); say("median above 1.5x the 1-thread value: back to 1 thread, hold 30 min"); break
    else:
        if "done:" in journal(u3): say("fetch done"); sys.exit(0)
        say("3-thread run ended without done (429/503/timeout or trip): hold 30 min, then 1 thread")
    time.sleep(1800); n += 1
    u1 = f"omr-bsb-t1-{n}"; start(u1, 1)   # one thread to the end if the ladder failed; the caretaker chore watches for 'done:'
    say("running one thread from here; ladder not retried"); sys.exit(0)
