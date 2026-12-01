"""Issue #170: run train/<script>.py (grpo_smt or tuprl_diag) on the lab NFS layout. Same fallback as run_train_smt.py:
train_smt.excluded() looks for data/datasets/<src without -lmx>/leak_check.json; rendered-128k exists only as rendered-128k-lmx
with the same leak_check.json. usage (repo root): python run170.py <grpo_smt|tuprl_diag> <arguments>"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "train"))
name = sys.argv[1]
sys.argv = [f"train/{name}.py"] + sys.argv[2:]
import train_smt as T  # noqa: E402

_excluded = T.excluded


def excluded(src: str) -> set[str]:
    base = src.removesuffix("-lmx")
    for n in (base, base + "-lmx"):
        if (T.DATASETS / n / "leak_check.json").exists():
            return _excluded(n)
    return _excluded(base)


T.excluded = excluded
importlib.import_module(name).main()
