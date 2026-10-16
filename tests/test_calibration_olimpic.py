"""eval/ingest_calibration_olimpic.py leaves out every system of a song that is an eval work (by IMSLP file or by work
key), refuses (writes nothing) when a kept system equals an eval page, and otherwise writes tier "calibration"."""
import hashlib
import importlib
import io
import json
import tarfile

import music21 as m21
import pytest
from PIL import Image


def png(color):
    b = io.BytesIO()
    Image.new("L", (40, 40), color).save(b, "PNG")
    return b.getvalue()


def musicxml(pitch):
    s = m21.stream.Score([m21.stream.Part([m21.note.Note(pitch), m21.note.Note("D4")])])
    return m21.musicxml.m21ToXml.GeneralObjectExporter(s).parse()


SONGS = {"111": ("Schubert,_Franz/_/Erlkönig", "#100", 50, "C4"),
         "222": ("Webern,_Anton/5_Lieder_aus_“Der_siebente_Ring”,_Op.3/2_Im_Windesweben", "#200", 100, "E4"),
         "333": ("Abbott,_Jane/_/Think_of_Today", "#9951", 150, "G4")}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path / "data"))
    importlib.reload(importlib.import_module("ingest.store"))
    importlib.reload(importlib.import_module("eval.ingest_calibration_musicorpus"))
    mod = importlib.reload(importlib.import_module("eval.ingest_calibration_olimpic"))
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "eval").mkdir()
    works = tmp_path / "eval_works.jsonl"
    works.write_text(json.dumps({"composer": "Anton Webern", "firewall_title": "5 Lieder aus Der siebente Ring, Op. 3",
                                 "imslp_id": "IMSLP09951"}) + "\n")
    monkeypatch.setattr(mod, "EVAL_WORKS", works)
    lieder = tmp_path / "lieder"
    (lieder / "data").mkdir(parents=True)
    (lieder / "data/scores.yaml").write_text("".join(f"{sid}:\n  path: {p}\n  imslp: '{im}'\n"
                                                     for sid, (p, im, _, _) in SONGS.items()))
    tar = tmp_path / "olimpic.tar.gz"
    with tarfile.open(tar, "w:gz") as t:
        def add(name, blob):
            info = tarfile.TarInfo("olimpic-1.0-scanned/" + name)
            info.size = len(blob)
            t.addfile(info, io.BytesIO(blob))
        add("samples.dev.txt", b"samples/111/p1-s1\nsamples/222/p1-s1\n")
        add("samples.test.txt", b"samples/333/p1-s1\n")
        for sid, (_, _, color, pitch) in SONGS.items():
            add(f"samples/{sid}/p1-s1.png", png(color))
            add(f"samples/{sid}/p1-s1.musicxml", musicxml(pitch))
    return mod, tar, lieder, tmp_path


def test_songs_of_eval_works_are_left_out_and_the_rest_is_calibration(env):
    mod, tar, lieder, tmp = env
    mod.main(tar, lieder)
    rows = [json.loads(l) for l in (tmp / "data/calibration/olimpic-scanned-calib/manifest.jsonl").read_text().splitlines()]
    assert [(r["source_filename"], r["tier"]) for r in rows] == [("samples/111/p1-s1", "calibration")]
    works = [json.loads(l) for l in (tmp / "eval/calibration_works.jsonl").read_text().splitlines()]
    assert [w["openscore_id"] for w in works] == ["111"]


def test_system_equal_to_an_eval_page_is_refused(env):
    mod, tar, lieder, tmp = env
    ev = tmp / "data/eval/someset"
    ev.mkdir(parents=True)
    gt = ev / "p0.musicxml"
    gt.write_text("<other/>")
    ev.joinpath("manifest.jsonl").write_text(json.dumps({"page_id": "p0", "gt": str(gt),
                                                         "image_sha256": hashlib.sha256(png(50)).hexdigest()}) + "\n")
    with pytest.raises(SystemExit, match="identical to an eval page"):
        mod.main(tar, lieder)
    assert not (tmp / "data/calibration/olimpic-scanned-calib").exists()
