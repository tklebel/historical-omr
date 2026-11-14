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


def test_mix_has_no_repeated_ekern_text():   # audit 2026-11-14: 333 rows repeated another row's text
    rows = [json.loads(l) for l in open(R / "src-mix-32k/train.jsonl")]
    assert len({r["ekern"] for r in rows}) == len(rows)


def test_every_source_in_the_mix_had_the_v1b_pass():   # audit 2026-11-14: abc.sourceforge had none
    srcs = {json.loads(l)["source"] for l in open(R / "src-mix-32k/train.jsonl")}
    assert srcs and all("v1b" in json.load(open(R / s / "leak_check.json")) or (R / s / "leak_check_v1b.json").exists() for s in srcs)
