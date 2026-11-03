"""Planted cases for the work matcher of ops/leak_origin_openscore.py: the same song under a different spelling must match, an unrelated
song (same composer, other song; other composer, similar title) must not, and the MuseScore id must match on its own.
Run with the matcher switched off (ops.leak_origin_openscore.CHECK_ENABLED = False) to see these fail."""
import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ops import leak_origin_openscore as L

ROWS = [
    # score_id, tier_pages, composer, title, set, imslp_id, openscore_path
    ("4978397", "calibration=8;confirm=8", "Schumann, Robert", "Allnächtlich im Traume", "Dichterliebe, Op.48", "", ""),
    ("5987851", "calibration=8;tuning=8", "Hensel, Fanny", "Frühling", "6 Lieder, Op.7", "", ""),
]


@pytest.fixture
def works(tmp_path):
    p = tmp_path / "meta.tsv"
    with open(p, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["score_id", "tier_pages", "composer", "title", "set", "imslp_id", "openscore_path"])
        w.writerows(ROWS)
    return L.load_works(p)


def types(works, title, composer, **kw):
    return {t for t, _ in L.match(works, title, composer, **kw)}


def test_same_song_other_spelling_matches(works):
    assert types(works, "XIV Allnaechtlich im Traume", "Robert Schumann (1810-1856)") & {"song_key", "phrase"}
    assert types(works, "Schumann Robert - Dichterliebe Op.48 No.14 - Allnachtlich im Traume", "Robert Schumann") & {"song_key", "phrase"}
    assert types(works, "Frühling Hensel Fanny Mendelssohn", "Fanny (Mendelssohn) Hensel") & {"song_key", "phrase"}


def test_unrelated_song_does_not_match_the_song(works):
    assert not types(works, "Traumerei", "Robert Schumann") & {"song_key", "phrase", "title_only"}
    assert not types(works, "Im Traume", "Johannes Brahms") & {"song_key", "phrase", "title_only"}
    assert not types(works, "Wiegenlied", "Johannes Brahms")


def test_same_set_other_song_is_set_level_only(works):
    t = types(works, "Dichterliebe Op.48 No.1 - Im wunderschönen Monat Mai", "Robert Schumann")
    assert "set_key" in t and not t & {"song_key", "phrase", "title_only"}


def test_musescore_id_matches_without_title(works):
    assert types(works, "", "", ms_id="4978397") == {"id"}
    assert types(works, "", "", ms_id="1") == set()


def test_switched_off_matcher_finds_nothing(works, monkeypatch):
    monkeypatch.setattr(L, "CHECK_ENABLED", False)
    assert types(works, "XIV Allnaechtlich im Traume", "Robert Schumann (1810-1856)") == set()
