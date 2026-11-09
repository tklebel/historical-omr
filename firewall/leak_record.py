"""Which leak-check versions ran on a line set (finding 6, plan review 2026-11-09). data/datasets/<set>/leak_check.json carries
"versions": {"v1": {...}, "v2": {...}, "v1b": {...}}; each step writes its own entry (atomic). train/leak_check_lines.py (v1) starts the
dict afresh, so a v1 rerun without v2 and v1b afterwards is visible. require() is the chain gate: no CollabScore coverage in v2, or a missing
step, fails.
usage: python firewall/leak_record.py <set>      exit 1 and a reason when a version is missing
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = ("v1", "v2", "v1b")


def write_json(path: Path, obj: dict):
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=0))
    os.replace(tmp, path)


def record(leak_json: Path, step: str, info: dict, fresh: bool = False) -> dict:
    d = json.loads(leak_json.read_text())
    d["versions"] = {} if fresh else d.get("versions", {})
    d["versions"][step] = info
    write_json(leak_json, d)
    return d


def missing(d: dict) -> list:
    v = d.get("versions", {})
    out = [f"{s}: no record" for s in STEPS if s not in v]
    if "v2" in v and not v["v2"].get("collabscore_pages"):
        out.append("v2: its eval answers hold no collabscore page")
    if "v1b" in v and not v["v1b"].get("eval_answers"):
        out.append("v1b: eval_answers missing or 0")
    return out


def require(source: str, root: Path = ROOT / "data" / "datasets"):
    bad = missing(json.loads((root / source / "leak_check.json").read_text()))
    if bad:
        sys.exit(f"{source}: leak check incomplete: " + "; ".join(bad))
    print(f"{source}: leak check versions v1, v2, v1b recorded")


if __name__ == "__main__":
    require(sys.argv[1])
