import json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "train"))
from height_guard import check_height


def run_with(tmp_path, **m):
    (tmp_path / "manifest.json").write_text(json.dumps(m)); return tmp_path


def test_384_model_decoded_at_256_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="OMR_SMT_HEIGHT=384"):
        check_height(run_with(tmp_path, height=384), 256)


def test_matching_height_passes_and_old_manifest_means_256(tmp_path):
    assert check_height(run_with(tmp_path, height=384), 384) == 384
    p = tmp_path / "old"; p.mkdir()
    assert check_height(run_with(p, steps=1), 256) == 256
    with pytest.raises(SystemExit):
        check_height(p, 384)


@pytest.mark.parametrize("script", ["train_smt.py", "train_vlm.py"])
def test_training_scripts_check_height_on_resume(script):
    """11-25: S2 was resumed at 256 after 186,000 steps at 384 (job script did not pass the height; the manifest keeps the first value).
    The resume branch of both training scripts must call check_height(out, HEIGHT) before it goes on."""
    src = (Path(__file__).resolve().parent.parent / "train" / script).read_text()
    branch = src[src.index("if ck_path.exists():"):]
    branch = branch[:branch.index("log = open(out")]
    assert "check_height(out, HEIGHT)" in branch


def test_resume_at_other_height_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="OMR_SMT_HEIGHT=384"):
        check_height(run_with(tmp_path, height=384, step=186000), 256)
