"""eval/ingest_calibration_musicorpus.py refuses (writes nothing) when a calibration page equals an eval page, or when
an OmniOMR calibration book is missing from the excluded-books list; otherwise it writes tier "calibration" pages."""
import hashlib
import importlib
import io
import json
import zipfile

import music21 as m21
import pytest
from PIL import Image


def jpeg(color):
    b = io.BytesIO()
    Image.new("L", (40, 40), color).save(b, "JPEG")
    return b.getvalue()


def musicxml(pitch):
    s = m21.stream.Score([m21.stream.Part([m21.note.Note(pitch), m21.note.Note("D4")])])
    return m21.musicxml.m21ToXml.GeneralObjectExporter(s).parse()


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path / "data"))
    importlib.reload(importlib.import_module("ingest.store"))
    mod = importlib.reload(importlib.import_module("eval.ingest_calibration_musicorpus"))
    monkeypatch.setattr(mod, "SITES", {"CVC.Dolores": 1, "UFAL.OmniOMR": 1})
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "eval").mkdir()
    excl = tmp_path / "excluded.txt"
    excl.write_text("mzk:uuid:BOOK\n")
    monkeypatch.setattr(mod, "EXCLUDED", excl)
    z = tmp_path / "mc.zip"
    with zipfile.ZipFile(z, "w") as f:
        for site, name, color, pitch in (("CVC.Dolores", "D1", 100, "C4"), ("UFAL.OmniOMR", "BOOK_PAGE", 200, "E4")):
            f.writestr(f"musicorpus_v1.0/{site}/splits.json", json.dumps({"validation": [name]}))
            f.writestr(f"musicorpus_v1.0/{site}/{name}/image.jpg", jpeg(color))
            f.writestr(f"musicorpus_v1.0/{site}/{name}/transcription.musicxml", musicxml(pitch))
            f.writestr(f"musicorpus_v1.0/{site}/{name}/metadata.json", json.dumps({"author": "X", "title_description": name}))
    return mod, z, tmp_path


def test_clean_build_writes_calibration_tier(env):
    mod, z, tmp = env
    mod.main(z)
    rows = [json.loads(l) for l in (tmp / "data/calibration/musicorpus-calib/manifest.jsonl").read_text().splitlines()]
    assert [r["tier"] for r in rows] == ["calibration", "calibration"]


def test_page_equal_to_an_eval_page_is_refused(env):
    mod, z, tmp = env
    ev = tmp / "data/eval/someset"
    ev.mkdir(parents=True)
    gt = ev / "p0.musicxml"
    gt.write_text("<other/>")
    ev.joinpath("manifest.jsonl").write_text(json.dumps({"page_id": "p0", "gt": str(gt),
                                                         "image_sha256": hashlib.sha256(jpeg(200)).hexdigest()}) + "\n")
    with pytest.raises(SystemExit, match="identical to an eval page"):
        mod.main(z)
    assert not (tmp / "data/calibration/musicorpus-calib").exists()


def test_omniomr_book_missing_from_exclusions_is_refused(env):
    mod, z, tmp = env
    mod.EXCLUDED.write_text("mzk:uuid:OTHER\n")
    with pytest.raises(SystemExit, match="not in"):
        mod.main(z)
    assert not (tmp / "data/calibration/musicorpus-calib").exists()
