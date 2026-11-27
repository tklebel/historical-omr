"""Show that the CI tests catch faults: for each planted fault, edit a file, run the named tests, record red or green, restore the file with git.
usage: python3 ops/ci_plant_faults.py   (CPU; about 6 minutes). Must start from a clean tree. Prints the table 'planted | caught by'."""
import os
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
FAULTS = [
    ("scorer number changed: _ned divides by 2*tot (eval/harness.py)", "eval/harness.py", "return sum(p[\"ed\"] for p in pages) / tot if tot else 0.0", "return sum(p[\"ed\"] for p in pages) / (2 * tot) if tot else 0.0", "tests/test_ci_guards.py"),
    ("scan damage flag does nothing: load_image skips maybe_degrade (train/train_smt.py)", "train/train_smt.py", "if age[0] != \"none\":", "if False:", "tests/test_ci_pipeline.py::test_every_flag_changes_what_the_code_sees"),
    ("height ignored: load_image resizes to 256 whatever OMR_SMT_HEIGHT says", "train/train_smt.py", "return cv2.resize(img, (w, HEIGHT), interpolation=cv2.INTER_AREA)", "return cv2.resize(img, (w, 256), interpolation=cv2.INTER_AREA)", "tests/test_ci_pipeline.py::test_every_flag_changes_what_the_code_sees tests/test_ci_pipeline.py::test_the_height_flag_changes_the_tensor_when_it_changes"),
    ("random start ignored: StepBatches drops the seed it is given (train/train_smt.py)", "train/train_smt.py", "self.rows, self.w2i, self.seed, self.bs, self.per_epoch, self.age = rows, w2i, seed, bs,", "self.rows, self.w2i, self.seed, self.bs, self.per_epoch, self.age = rows, w2i, 0, bs,", "tests/test_ci_pipeline.py::test_every_flag_changes_what_the_code_sees"),
    ("--lines ignored: select() returns one line too many", "train/train_smt.py", "rows += [{**r, \"source\": src} for r in pool[:k]]", "rows += [{**r, \"source\": src} for r in pool[:k + 1]]", "tests/test_ci_pipeline.py::test_every_flag_changes_what_the_code_sees"),
    ("model size flag ignored: model_for drops the dims override", "train/train_smt.py", "**{\"d_model\": 256, \"dim_ff\": 256, \"num_dec_layers\": 8, \"attn_heads\": 4, \"use_flash_attn\": True, **dims})", "**{\"d_model\": 256, \"dim_ff\": 256, \"num_dec_layers\": 8, \"attn_heads\": 4, \"use_flash_attn\": False})", "tests/test_ci_pipeline.py::test_tiny_model_learns_one_batch_and_reloads_to_the_same_output"),
    ("tokeniser breaks kern: tokens() stops splitting a note at '·' (train/train_smt.py)", "train/train_smt.py", "parts = note.split(\"·\")", "parts = [note]", "tests/test_ci_pipeline.py::test_every_sample_line_loads_and_survives_the_tokeniser"),
    ("7B labels cover the prompt: encode_train masks nothing (train/train_vlm.py)", "train/train_vlm.py", "labels[i, : last + 3] = -100", "labels[i, : 0] = -100", "tests/test_ci_pipeline.py::test_7b_path_builds_prompt_and_labels_only_on_the_answer"),
    ("weights file added to git", None, None, None, "tests/test_ci_guards.py::test_no_big_files_and_no_weights_are_tracked"),
]
assert not subprocess.run(["git", "status", "--porcelain"], cwd=R, capture_output=True, text=True).stdout.strip(), "start from a clean tree"
env = {**os.environ, "CUDA_VISIBLE_DEVICES": ""}
for name, f, old, new, tests in FAULTS:
    if f:
        p = R / f
        s = p.read_text()
        assert s.count(old) == 1, (name, s.count(old))
        p.write_text(s.replace(old, new))
    else:
        (R / "planted_weights.pt").write_bytes(b"x")
        subprocess.run(["git", "add", "-f", "planted_weights.pt"], cwd=R, check=True)
    try:
        py = str(R / (".venv/bin/python" if "ci_guards" in tests else ".venv-gpu/bin/python"))   # locally the scorer packages are in .venv, transformers in .venv-gpu; CI has one environment
        r = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests.split()], cwd=R, capture_output=True, text=True, env=env, timeout=900)
    finally:
        if f:
            subprocess.run(["git", "checkout", "--", f], cwd=R, check=True)
        else:
            subprocess.run(["git", "rm", "-f", "-q", "--cached", "planted_weights.pt"], cwd=R, check=True)
            (R / "planted_weights.pt").unlink()
    failed = [l.split(" ")[1] for l in r.stdout.splitlines() if l.startswith("FAILED")]
    print(f"| {name} | {'RED: ' + ', '.join(failed) if r.returncode else 'GREEN (NOT CAUGHT)'} |", flush=True)
