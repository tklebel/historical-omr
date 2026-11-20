"""G12 proof file: three real worker processes on a temp OMR_DATA (beating, alive but stuck, SIGSTOPped), read through the command line
(`ops/heartbeat.py` report and --escalate). Writes docs/reviews/g12_heartbeat_proof.md. usage: python ops/g12_proof.py"""
import os, signal, subprocess, sys, tempfile, time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
WORKER = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from ops.heartbeat import Heartbeat
hb = Heartbeat(sys.argv[2], worker="w")
mode = sys.argv[3]
for i in range(1, 100000):
    hb.beat(i if mode == "beat" or i <= 5 else 5)   # "stuck" keeps beating but its item count stops at 5
    time.sleep(0.2)
'''


def cli(env, *a):
    return subprocess.run([sys.executable, str(R / "ops/heartbeat.py"), *a], env=env, capture_output=True, text=True, check=True).stdout.strip()


def main():
    tmp = tempfile.mkdtemp(); env = dict(os.environ, OMR_DATA=tmp)
    procs = {n: subprocess.Popen([sys.executable, "-c", WORKER, str(R), n, m], env=env) for n, m in (("beating", "beat"), ("stuck", "stuck"), ("stopped", "beat"))}
    try:
        time.sleep(3)
        os.kill(procs["stopped"].pid, signal.SIGSTOP)
        time.sleep(8)
        rep = cli(env, "0.1", "0.1")                       # window 6 s, flat after 6 s
        esc = cli(env, "0.1", "0.1", "--escalate", "--flat-hours", "0.001")   # 3.6 s
    finally:
        for p in procs.values():
            os.kill(p.pid, signal.SIGKILL); p.wait()
    states = {l.split()[6].split("/")[0]: l.split()[7].rstrip(",") for l in rep.splitlines()}
    flat_found = states["stuck"] == "FLAT" and states["stopped"] == "FLAT"
    false_flat = states["beating"] == "FLAT"
    esc_stages = {l.split()[6].split("/")[0] for l in esc.splitlines()}
    ok_esc = esc_stages == {"stuck", "stopped"}
    out = ["# G12 heartbeat proof", "",
           f"Run {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} by ops/g12_proof.py. Three real worker processes (own temp OMR_DATA), read with `ops/heartbeat.py`.",
           "Case 1 beating worker (item count rises); case 2 stuck worker (alive, beats every 0.2 s, item count stops at 5); case 3 worker stopped with SIGSTOP after 3 s.",
           "Report 8 s after the stop, window 6 s, flat after 6 s:", "", "```", rep, "```", "",
           "Escalation (`--escalate --flat-hours 0.001`, i.e. flat for 3.6 s or more) prints:", "", "```", esc, "```", "",
           f"Escalation lists only the two flat workers: {'yes' if ok_esc else 'NO'}.", "",
           f"G12 FLAT-DETECTED: {'yes' if flat_found else 'no'}", f"G12 FALSE-FLAT: {'yes' if false_flat else 'no'}"]
    (R / "docs/reviews/g12_heartbeat_proof.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


main()
