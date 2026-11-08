import json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "train"))
from predict_smt import check_decoded


def run_dir(tmp_path, log, rows):
    (tmp_path / "pred").mkdir()
    (tmp_path / "pred" / "e.t.jsonl").write_text("".join(json.dumps({"page_id": i}) + "\n" for i in range(rows)))
    if log is not None:
        (tmp_path / "decode.log").write_text(log)
    return tmp_path


def test_complete_decode_passes(tmp_path):
    check_decoded(run_dir(tmp_path, "x\nEXIT_CODE 0\n", 5), "e", "t", 5)


def test_failed_exit_code_refused(tmp_path):
    with pytest.raises(SystemExit):
        check_decoded(run_dir(tmp_path, "x\nEXIT_CODE 1\n", 5), "e", "t", 5)


def test_missing_exit_code_refused(tmp_path):
    with pytest.raises(SystemExit):
        check_decoded(run_dir(tmp_path, "x\n", 5), "e", "t", 5)


def test_missing_log_refused(tmp_path):
    with pytest.raises(SystemExit):
        check_decoded(run_dir(tmp_path, None, 5), "e", "t", 5)


def test_too_few_rows_refused(tmp_path):
    with pytest.raises(SystemExit):
        check_decoded(run_dir(tmp_path, "EXIT_CODE 0\n", 4), "e", "t", 5)


def test_rerun_after_failure_uses_last_exit_code(tmp_path):
    check_decoded(run_dir(tmp_path, "EXIT_CODE 143\nEXIT_CODE 0 (batch 4 rerun)\n", 5), "e", "t", 5)
