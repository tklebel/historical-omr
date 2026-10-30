import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import lmx_target as L

DS = L.OUT_DIR / "train.jsonl"


def first_row():
    return json.loads(DS.read_text().splitlines()[0])


def parses_with_music21(path):
    code = "import sys, music21; s = music21.converter.parse(sys.argv[1]); assert len(s.flatten().notes) > 0"
    return subprocess.run([str(ROOT / ".venv/bin/python"), "-c", code, str(path)], capture_output=True).returncode == 0


def test_real_row_converts_to_parseable_musicxml(tmp_path):
    out = tmp_path / "a.musicxml"
    assert L.lmx_to_musicxml(first_row()["lmx"], out) == "ok"
    assert parses_with_music21(out)


def test_garbage_returns_reason_and_no_file(tmp_path):
    for bad, strict in [("", False), ("hello world 123", False), ("measure hello world 123", False),
                        ("measure measure quarter C9 voice:x beam:end beam:end", True)]:
        out = tmp_path / "b.musicxml"
        why = L.lmx_to_musicxml(bad, out, strict=strict)
        assert why != "ok" and isinstance(why, str) and not out.exists(), (bad, why)


def test_vocab_unique_ids_and_full_coverage():
    w2i = json.loads(L.VOCAB.read_text())["w2i"]
    ids = list(w2i.values())
    assert len(ids) == len(set(ids))
    assert [w2i[t] for t in ("<pad>", "<bos>", "<eos>", "<unk>")] == [0, 1, 2, 3]
    assert list(w2i.values()) == list(range(len(w2i)))
    used = {t for l in DS.read_text().splitlines() for t in L.tokens(json.loads(l)["lmx"])}
    assert used <= set(w2i), sorted(used - set(w2i))[:5]


def test_ids_equal_norm_ids_in_order():
    ids = [json.loads(l)["id"] for l in DS.read_text().splitlines()]
    assert ids == [json.loads(l)["id"] for l in L.NORM.read_text().splitlines()]
    assert len(ids) == 14390


def test_lmx_tokens_field_matches():
    r = first_row()
    assert r["lmx_tokens"] == len(L.tokens(r["lmx"])) and "  " not in r["lmx"]
