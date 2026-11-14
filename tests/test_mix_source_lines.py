import json, glob
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "data/datasets"


def test_mix_has_no_excluded_line_and_no_duplicate():
    rows = [json.loads(l) for l in open(R / "src-mix-32k/train.jsonl")]
    ex = set()
    for f in glob.glob(str(R / "src-*/leak_check.json")):
        ex |= set(json.load(open(f))["excluded"])
    assert len(rows) >= 32000 and len({r["id"] for r in rows}) == len(rows)
    assert not [r for r in rows if r["id"] in ex]
