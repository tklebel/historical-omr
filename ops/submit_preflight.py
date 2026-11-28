"""Run before every sbatch of a queue file: python ops/submit_preflight.py <queue file> <the sbatch arguments as you will type them>
Refuses (exit 1) when the queue file asks for a picture height other than 256 and the --export of the submit line does not set
OMR_SMT_HEIGHT to that height. The height is read from a '#height=N' line in the queue file or from 'h<N>' in its file name.
Why: 2026-11-28 job 229210 was meant to be the height-384 rerun; its submit line had no OMR_SMT_HEIGHT=384, so it trained at 256 (5.8 H100-h)."""
import re
import sys
from pathlib import Path


def wanted_height(queue: Path) -> int:
    m = re.search(r"^#height=(\d+)", queue.read_text(), re.M) or re.search(r"h(\d{3})", queue.name)
    return int(m.group(1)) if m else 256


def exported_height(sbatch_args: list[str]) -> int | None:
    for i, a in enumerate(sbatch_args):
        value = a.split("=", 1)[1] if a.startswith("--export=") else sbatch_args[i + 1] if a == "--export" and i + 1 < len(sbatch_args) else ""
        m = re.search(r"OMR_SMT_HEIGHT=(\d+)", value)
        if m:
            return int(m.group(1))
    return None


def check(queue: Path, sbatch_args: list[str]) -> list[str]:
    want, got = wanted_height(Path(queue)), exported_height(sbatch_args)
    if want == 256 and got in (None, 256):
        return []
    return [] if got == want else [f"{queue} needs height {want}; the submit line exports OMR_SMT_HEIGHT={got}"]


if __name__ == "__main__":
    why = check(Path(sys.argv[1]), sys.argv[2:])
    print("\n".join(why) or "ok")
    sys.exit(1 if why else 0)
