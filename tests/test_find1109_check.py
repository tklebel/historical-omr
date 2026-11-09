"""find-1109 check: a DEFER row never makes a cell accepted; a good source row and a good NONE row do."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check1109", ROOT / "data/sweep/find-1109/check.py")
chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)

START = "2026-11-09T00:00:00Z"
H = "name\turl\ttranscribed\tformat\taccess\tlicence\titems\titems_url\tnote\n"


def setup(tmp_path, monkeypatch, probed):
    (tmp_path / "data/polite").mkdir(parents=True)
    log = [{"task": "T.cell", "t": "2026-11-09T01:00:00Z", "status": 200, "url": u} for u in probed]
    (tmp_path / "data/polite/probe_log.jsonl").write_text("\n".join(map(json.dumps, log)) + "\n")
    monkeypatch.setattr(chk.fc, "ROOT", tmp_path)
    monkeypatch.setattr(chk, "holder_names", lambda cell: ["examplelib"])


def run(tmp_path, body):
    part = tmp_path / "part.tsv"; part.write_text(H + body)
    return chk.main(str(part), START, "T.cell")


def test_defer_rejected(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ["https://a.example.org/x", "https://b.example.org/y"])
    why = run(tmp_path, "DEFER\t\t\t\t\t\t\t\thttps://a.example.org/x ; https://b.example.org/y\n")
    assert any("DEFER" in w for w in why)


def test_good_source_accepted(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ["https://scores.example.org/coll"])
    assert run(tmp_path, "Example scores\thttps://scores.example.org/coll\tyes\tMEI\tdownload\tCC BY 4.0\t\t\tlicence read on landing page\n") == []


def test_none_row(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ["https://examplelib.example.org/search?q=music", "https://examplelib.example.org/about"])
    note = "ExampleLib catalogue searched: https://examplelib.example.org/search?q=music ; https://examplelib.example.org/about"
    assert run(tmp_path, f"NONE\t\t\t\t\t\t\t\t{note}\n") == []
    assert run(tmp_path, "NONE\t\t\t\t\t\t\t\tnothing there\n") != []                                     # no probes cited
    assert run(tmp_path, note.replace("ExampleLib", "Other").join(["NONE\t\t\t\t\t\t\t\t", "\n"])) != []   # holder not named
