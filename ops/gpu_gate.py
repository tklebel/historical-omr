"""A07, no issue = no GPU. Run before every GPU submit: python ops/gpu_gate.py <issue> <prereg.json>   (exit 1 with reasons)."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

STAMPS = Path(__file__).resolve().parent.parent / "data" / "gate_stamps"   # hel has no gh: a host that has it writes the issue state here
STAMP_MAX_AGE = 24 * 3600


def gh_issue(n):
    stamp = STAMPS / f"issue{n}.json"
    if "--stamp" in sys.argv:   # on a host with gh: record the live state
        out = subprocess.run(["gh", "issue", "view", str(n), "--json", "state,title"], capture_output=True, text=True, check=True)
        STAMPS.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps({**json.loads(out.stdout), "at": time.time()}))
    if not shutil.which("gh"):   # no gh here: use the stamp, never an old one
        d = json.loads(stamp.read_text())
        if time.time() - d["at"] > STAMP_MAX_AGE:
            raise RuntimeError(f"stamp {stamp} is older than 24 h")
        return d
    out = subprocess.run(["gh", "issue", "view", str(n), "--json", "state,title"], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def check(issue, prereg_path, lookup=gh_issue):
    why = []
    p = Path(prereg_path)
    if not p.exists():
        why.append(f"no prereg file {p}")
    elif json.loads(p.read_text()).get("issue") != issue:
        why.append(f"{p} names issue {json.loads(p.read_text()).get('issue')}, not {issue}")
    try:
        i = lookup(issue)
    except Exception as e:
        return why + [f"cannot read issue {issue}: {e}"]
    if i["state"] != "OPEN":
        why.append(f"issue {issue} is not open ({i['state']})")
    if not i["title"].startswith("EXP"):
        why.append(f"issue {issue} is not an EXP issue: {i['title']!r}")
    return why


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--stamp"]
    why = check(int(args[0]), args[1])
    print("\n".join(why) or "ok")
    sys.exit(1 if why else 0)
