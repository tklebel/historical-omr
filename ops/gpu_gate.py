"""A07, no issue = no GPU. Run before every GPU submit: python ops/gpu_gate.py <issue> <prereg.json>   (exit 1 with reasons)."""
import json
import subprocess
import sys
from pathlib import Path


def gh_issue(n):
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
    why = check(int(sys.argv[1]), sys.argv[2])
    print("\n".join(why) or "ok")
    sys.exit(1 if why else 0)
