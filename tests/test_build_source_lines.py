"""build_source_lines: a file listed in leak_check.json "excluded" never reaches train.jsonl; a source not in_dataset is refused.
Set BUILD_SOURCE_LINES to run the tests against another copy of the module (used to show them failing on an unfixed copy)."""
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MOD = Path(os.environ.get("BUILD_SOURCE_LINES", ROOT / "train/build_source_lines.py"))
REAL = ROOT / "data/converted/abc.sourceforge.net-b3af50ff/xml"
TUNES = ["ashover_tune10.musicxml", "ashover_tune11.musicxml", "ashover_tune12.musicxml"]


@pytest.fixture
def bsl(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("bsl_under_test", MOD)
    m = importlib.util.module_from_spec(spec)
    sys.modules["bsl_under_test"] = m
    spec.loader.exec_module(m)
    monkeypatch.setattr(m, "CONVERTED", tmp_path / "converted")
    monkeypatch.setattr(m, "OUT_ROOT", tmp_path / "datasets")
    monkeypatch.setattr(m, "FUNNEL", tmp_path / "funnel.tsv")
    monkeypatch.setattr(m, "MANUAL", tmp_path / "manual.tsv")
    (tmp_path / "manual.tsv").write_text("source\tfile\teval_page\tfound_by\twhy\tdate\n")
    return m


def plant(m, tmp_path, name, stage, excluded=(), work_key=()):
    xml = tmp_path / "converted" / name / "xml"
    xml.mkdir(parents=True)
    (xml.parent / "kern_mp").mkdir()
    for t in TUNES:
        shutil.copy(REAL / t, xml / t)
        shutil.copy(REAL.parent / "kern_mp" / (Path(t).stem + ".ekern"), xml.parent / "kern_mp")
    (tmp_path / "converted" / name / "leak_check.json").write_text(json.dumps(
        {"excluded": {f: [1.0, "p", "manual"] for f in excluded}, "work_key_matches": {f: ["k"] for f in work_key}}))
    with open(tmp_path / "funnel.tsv", "a") as f:
        f.write(f"{name}\tconverted\tx\n{name}\t{stage}\tx\n")


def rows(m, tmp_path, name):
    return [json.loads(l) for l in open(tmp_path / "datasets" / f"src-{name}" / "train.jsonl")]


def test_excluded_file_not_in_train(bsl, tmp_path):
    plant(bsl, tmp_path, "planted", "in_dataset", excluded=[TUNES[1]], work_key=[TUNES[2]])
    bsl.main(["--source", "planted", "--workers", "1"])
    got = rows(bsl, tmp_path, "planted")
    assert got, "the kept tune produced no rows"
    ids = " ".join(r["id"] for r in got)
    assert "ashover_tune10" in ids
    assert "ashover_tune11" not in ids and "ashover_tune12" not in ids
    rep = json.loads((tmp_path / "datasets/src-planted/build_report.json").read_text())
    assert rep["leak_excluded"] == 1 and rep["leak_work_key"] == 1 and rep["selected"] == 1


def test_not_in_dataset_refused(bsl, tmp_path):
    plant(bsl, tmp_path, "notyet", "converted")
    with pytest.raises(SystemExit, match="not in_dataset"):
        bsl.main(["--source", "notyet", "--workers", "1"])
    assert not (tmp_path / "datasets/src-notyet").exists()


def test_last_funnel_row_decides(bsl, tmp_path):
    plant(bsl, tmp_path, "regressed", "in_dataset")
    with open(tmp_path / "funnel.tsv", "a") as f:
        f.write("regressed\tconverted\tx\n")
    with pytest.raises(SystemExit):
        bsl.main(["--source", "regressed"])


def test_two_spine_chunks_equal_pdmx_builder(bsl):
    import build_pdmx_lines as pdmx
    d = ROOT / "data/converted/raw.githubusercontent.com-2f40d99e/kern"
    f = sorted(d.glob("*.ekern"))[0]
    e = f.read_text()
    assert len(e.split("\n", 1)[0].split("\t")) == 2
    want = pdmx.chunks(e, "x")
    assert want and bsl.chunks(e, "x", 2) == want
