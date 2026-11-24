"""HOMRCLEAN (T202): the mixed index of the clean homr retrain holds no id of exclusion_ids.json.
Planted-id tests first (a planted excluded id must be caught, and must NOT be caught when the exclusion set is empty), then the real indexes."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HC = ROOT / "data/homr_clean"
import pytest

if not (HC / "exclusion_ids.json").exists():   # data/ is not in git; build with data/homr_clean/build_exclusion.py
    pytest.skip("data/homr_clean/exclusion_ids.json not built", allow_module_level=True)
sys.path.insert(0, str(HC))
import filter_index as fi  # noqa: E402


def mixed_index(variant="index"):
    """The final mix as homr's train.py builds it: Lieder(+quartets), GrandStaff, PDMX. Pre-conversion each source file stands for its lines,
    so the id of a line is the id of its source file (homr names every line <stem>-<n>.png / <stem>-vrv-<system>-<part>.png)."""
    lines = []
    for src in ("lieder", "quartets", "pdmx"):
        for row in open(HC / variant / f"{src}.sources.txt"):
            kind, path, _ = row.rstrip("\n").split("\t")
            stem = Path(path).stem
            lines.append(f"datasets/Lieder-main/flat/{stem}-1.png,datasets/Lieder-main/flat/{stem}-1.tokens\n")
    return lines


def planted_lines():
    manifest = [json.loads(l) for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")]
    song = manifest[0]["song"]
    ex = json.loads((HC / "exclusion_ids.json").read_text())
    qm = ex["pdmx"]["title_composer_exact"][0]
    sq = ex["quartets"]["camera_quartets_exact"][0]
    return [f"datasets/Lieder-main/flat/lc{song}-3.png,datasets/Lieder-main/flat/lc{song}-3.tokens\n",
            f"datasets/pdmx/flat/{qm}-vrv-2-1.png,datasets/pdmx/flat/{qm}-vrv-2-1.tokens\n",
            f"datasets/Lieder-main/flat/{sq}-4.png,datasets/Lieder-main/flat/{sq}-4.tokens\n"]


def test_planted_ids_are_caught():
    excl = fi.excluded_ids()
    planted = planted_lines()
    kept, dropped = fi.filter_lines(mixed_index()[:50] + planted, excl)
    assert len(dropped) == 3 and all(p in dropped for p in planted)
    assert not any(p in kept for p in planted)


def test_planted_ids_pass_when_nothing_is_excluded():
    # the test can fail: with an empty exclusion set the planted lines go through
    kept, dropped = fi.filter_lines(planted_lines(), set())
    assert len(kept) == 3 and not dropped


def test_olimpic_180_are_in_exclusion_list():
    manifest = [json.loads(l) for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")]
    songs = {r["song"] for r in manifest if r["tier"] in ("tuning", "confirm")}
    assert len(songs) == 180
    assert {"lc" + s for s in songs} <= fi.excluded_ids()


def test_real_mixed_index_has_no_excluded_id():
    excl = fi.excluded_ids()
    lines = mixed_index("index")
    assert len(lines) > 20000
    hits = [l for l in lines if fi.line_ids(l) & excl]
    assert hits == [], hits[:3]


def test_real_mixed_index_with_siblings_has_no_excluded_id():
    excl = fi.excluded_ids(siblings=True)
    assert [l for l in mixed_index("index_siblings") if fi.line_ids(l) & excl] == []


def test_filtered_conversion_sample_index_has_no_excluded_id():
    # real index lines written by homr's own conversion code on the timing sample (time_conversion.py), filtered like the full index
    f = HC / "conversion_sample_index.txt"
    if not f.exists():
        return
    lines = f.read_text().splitlines(keepends=True)
    assert lines
    kept, _ = fi.filter_lines(lines, fi.excluded_ids())
    assert not any(fi.line_ids(l) & fi.excluded_ids() for l in kept)
