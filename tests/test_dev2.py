"""Second dev set manifest checker (eval/ingest_openscore_dev2.py): must accept the real manifest and reject a planted work in two tiers."""
import copy
import pytest
from eval import ingest_openscore_dev2 as D

pytestmark = pytest.mark.skipif(not (D.OUT / "manifest.jsonl").exists(), reason="dev2 manifest not built")


def test_real_manifest_passes():
    rows, works = D.load()
    assert D.check_manifest(rows, works)


def test_work_in_two_tiers_is_rejected():
    rows, works = D.load()
    bad = copy.deepcopy(rows)
    w = bad[0]["work"]
    other = next(r for r in bad if r["work"] == w and r is not bad[0])
    other["tier"] = "confirm" if bad[0]["tier"] == "tuning" else "tuning"
    with pytest.raises(AssertionError, match="work in two tiers"):
        D.check_manifest(bad, works)


def test_wrong_cluster_id_is_rejected():
    rows, works = D.load()
    bad = copy.deepcopy(rows)
    bad[0]["work"] = "deadbeef"
    with pytest.raises(AssertionError):
        D.check_manifest(bad, works)
