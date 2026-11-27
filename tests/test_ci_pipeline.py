"""CI tests (CPU, no lab data, no GPU; run on every pull request, .github/workflows/ci.yml). Each test runs tests/ci_probe.py in a fresh
process at image height 64, because train_smt reads the height from the environment when it is imported.
They protect: how lines are loaded, that LMX and kern survive the tokeniser, that the training code path builds a model that learns
and saves, that the 7B path builds its prompt and labels, and that every flag an issue can name changes what the code sees."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(not (ROOT / "data/raw/git/smt/smt_model").exists(), reason="needs the SMT code checkout in data/raw/git/smt (CI clones it)")


def probe(mode, height="64"):
    r = subprocess.run([sys.executable, str(ROOT / "tests/ci_probe.py"), mode], capture_output=True, text=True, timeout=900,
                       env={**os.environ, "OMR_SMT_HEIGHT": height, "CUDA_VISIBLE_DEVICES": ""})
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_sample_line_loads_and_survives_the_tokeniser():
    assert probe("tokens") == {"kern": 8, "lmx": 8, "first_line_tokens": [60, 57]}


def test_tiny_model_learns_one_batch_and_reloads_to_the_same_output():
    r = probe("overfit")
    assert r["last_loss"] < 0.2 * r["first_loss"], r        # loss falls
    assert r["params"] == 6_141_384, r                       # decoder 1 layer, ff 64, 2 heads, vocab 72: the config fixes the count
    assert r["reload_same_output"] is True


def test_every_flag_changes_what_the_code_sees():
    r = probe("flags")
    assert r["lines"] == {"3": 3, "5": 5, "8": 8}                      # --lines N gives N items
    assert r["height_in_tensor"] == [64, 64]                            # OMR_SMT_HEIGHT reaches the image tensor
    assert r["same_seed_same_batch"] is True                            # a resume replays the same batch
    assert r["other_seed_other_batch"] is True                          # another random start gives another first batch
    assert r["damage_report"] == [8, 8]                                 # the line train.log now prints: all 8 pictures damaged at share 1.0
    assert r["damage_changes_batch"] is True                            # --age on makes the batch differ from off


def test_the_height_flag_changes_the_tensor_when_it_changes():
    assert probe("flags", "96")["height_in_tensor"] == [96, 96]


def test_7b_path_builds_prompt_and_labels_only_on_the_answer():
    pytest.importorskip("transformers")
    r = probe("vlm")
    assert set(r) == {"kern", "lmx"} and all(min(v["answer_tokens"]) > 3 for v in r.values())


def test_default_run_builds_the_same_batches_as_before():
    """One-batch equality: the first 3 training batches of the sample (height 64, seed 0, no damage, LMX) hash to the value the loader gave before the
    CI changes of 2026-11-27 (model_for dims override, damage_report): the changes do not touch the training path."""
    r = probe("batchhash")
    assert r["token_sha256"] == "580d764ccbc4e57b"
    assert r["pictures"] == [[[4, 1, 64, 362], 1.0], [[4, 1, 64, 421], 0.9], [[4, 1, 64, 421], 1.0]]
