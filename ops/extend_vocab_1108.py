"""D-2026-11-08-c: vocab_bekern_v2.json (227 tokens) and vocab_both_v2.json (408 tokens) = the current 226 / 407 files plus *clefG^2 at the END (ids 226 and 407).
The 226 / 407 files are NOT touched: the finished size grid and any run added to it stay on them (Manager 2026-11-08), so no table mixes vocabularies.
Proof printed: old entries equal and in order, 100 old lines get the same ids, the new token has the next id. usage: python ops/extend_vocab_1108.py"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))
NEW = ["*clefG^2"]
from train.train_smt import tokens  # noqa: E402

lines = [json.loads(l) for _, l in zip(range(100), open(ROOT / "data/datasets/olimpic-synthetic-norm/train.jsonl"))]
for name in ("vocab_bekern", "vocab_both"):
    old = json.loads((ROOT / "train" / f"{name}.json").read_text())
    w2i = dict(old["w2i"])
    for t in NEW:
        assert t not in w2i, t
        w2i[t] = len(w2i)
    assert sorted(w2i.values()) == list(range(len(w2i)))
    new = {**old, "w2i": w2i}
    n = len(old["w2i"])
    assert list(w2i.items())[:n] == list(old["w2i"].items())   # same entries, same order, same ids
    for r in lines:
        ids_o = [old["w2i"].get(t, old["w2i"]["<unk>"]) for t in tokens(r["ekern"])]
        ids_n = [w2i.get(t, w2i["<unk>"]) for t in tokens(r["ekern"])]
        assert ids_o == ids_n
    p = ROOT / "train" / f"{name}_v2.json"
    tmp = p.with_name("." + p.name + ".tmp")
    tmp.write_text(json.dumps(new, indent=0, ensure_ascii=False) + "\n")
    os.replace(tmp, p)
    print(name, "old", n, "new", len(w2i), "new token ids", {t: w2i[t] for t in NEW}, "100 old lines: same ids, OK")
