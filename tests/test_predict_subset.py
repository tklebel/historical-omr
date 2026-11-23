import json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from train import predict_smt as p

M = "\n".join(json.dumps({"page_id": i, "tier": t, "image": f"{i}.png"}) for i, t in [("a", "tuning"), ("b", "tuning"), ("c", "tuning"), ("d", "confirm")])


def test_no_ids_file_gives_the_whole_tier_minus_done():
    assert [r["page_id"] for r in p.select_rows(M, "tuning", {"b"}, None)] == ["a", "c"]


def test_ids_file_keeps_only_listed_pages(tmp_path):
    f = tmp_path / "ids.txt"; f.write_text("c\na\n\n")
    assert [r["page_id"] for r in p.select_rows(M, "tuning", set(), str(f))] == ["a", "c"]


def test_id_outside_the_tier_stops_the_run(tmp_path):
    f = tmp_path / "ids.txt"; f.write_text("a\nd\n")
    with pytest.raises(SystemExit):
        p.select_rows(M, "tuning", set(), str(f))
