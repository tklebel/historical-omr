"""Run upstream train/train_smt.py unchanged, on the lab NFS layout.

train_smt.excluded() reads data/datasets/<src without -lmx>/leak_check.json. On NFS (read 2026-11-30) rendered-128k
exists only as rendered-128k-lmx, holding the same leak_check.json (27,719 excluded, 128,571 kept). This falls back
to the -lmx folder. Nothing else changes. Run from the repo root: python <this file> <train_smt arguments>.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "train"))
sys.argv = ["train/train_smt.py"] + sys.argv[1:]
import train_smt as T  # noqa: E402

_excluded = T.excluded


def excluded(src: str) -> set[str]:
    base = src.removesuffix("-lmx")
    for name in (base, base + "-lmx"):
        if (T.DATASETS / name / "leak_check.json").exists():
            return _excluded(name)
    return _excluded(base)


T.excluded = excluded
T.main()
