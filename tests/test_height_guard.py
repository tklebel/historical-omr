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
