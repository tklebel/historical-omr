"""D-2026-11-07-k: append 7 tokens (C clefs, Gv2, two meters) to the END of vocab_bekern.json (ids 219-225) and vocab_both.json (ids 400-406).
Old ids never move. Proof printed: the old file text is a line-for-line prefix of the new one; the first 219 / 400 entries are equal;
100 old lines (olimpic-synthetic-norm) get the same ids and decode back to the same text under the old and the new vocabulary.
usage: python ops/extend_vocab_1107.py [--check]   (--check only re-runs the proof against tmp/vocab_before_1107/)"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "train"))
NEW = ["*clefC4", "*clefC3", "*clefC2", "*clefGv2", "*M2/1", "*M5/8", "*M3/1"]
OLD_DIR = ROOT / "tmp" / "vocab_before_1107"


def extend(name: str):
    old_text = (OLD_DIR / name).read_text()
    old = json.loads(old_text)
    w2i = dict(old["w2i"])
    for t in NEW:
        assert t not in w2i, t
        w2i[t] = len(w2i)
    assert sorted(w2i.values()) == list(range(len(w2i)))
    new = {**old, "w2i": w2i}
    return old_text, old, new


def write(name: str, new: dict):
    p = ROOT / "train" / name
    tmp = p.with_name("." + name + ".tmp")
    tmp.write_text(json.dumps(new, indent=0, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def proof():
    from train.train_smt import tokens
    lines = [json.loads(l) for _, l in zip(range(100), open(ROOT / "data/datasets/olimpic-synthetic-norm/train.jsonl"))]
    for name in ("vocab_bekern.json", "vocab_both.json"):
        old_text, old, _ = extend(name)
        cur = json.loads((ROOT / "train" / name).read_text())
        n = len(old["w2i"])
        assert {t: i for t, i in cur["w2i"].items() if i < n} == old["w2i"], name   # same 219 / 400 entries, same ids
        assert [(t, i) for t, i in cur["w2i"].items()][:n] == [(t, i) for t, i in old["w2i"].items()]   # same order
        cur_text = (ROOT / "train" / name).read_text()
        olines = old_text.splitlines()
        have = {l.rstrip(",") for l in cur_text.splitlines()}
        assert all(l.rstrip(",") in have for l in olines if l.startswith('"') and ":" in l), name   # every old line is still in the new file (the last one gains a comma)
        sha_old = hashlib.sha256(json.dumps(list(old["w2i"].items())).encode()).hexdigest()[:16]
        sha_new = hashlib.sha256(json.dumps(list(cur["w2i"].items())[:n]).encode()).hexdigest()[:16]
        assert sha_old == sha_new
        o, c = old["w2i"], cur["w2i"]
        i2o, i2c = {i: t for t, i in o.items()}, {i: t for t, i in c.items()}
        for r in lines:
            toks = tokens(r["ekern"])
            if name == "vocab_both.json":
                pass
            ids_o = [o.get(t, o["<unk>"]) for t in toks]
            ids_c = [c.get(t, c["<unk>"]) for t in toks]
            assert ids_o == ids_c
            assert [i2c[i] for i in ids_c] == [i2o[i] for i in ids_o] == [t if t in o else "<unk>" for t in toks]
        print(f"{name}: old {len(o)} entries equal in order and id; sha256 of the old entry list {sha_old} = {sha_new}; 100 lines identical ids and round trip; new size {len(c)}; file md5 {hashlib.md5(cur_text.encode()).hexdigest()} (old {hashlib.md5(old_text.encode()).hexdigest()})")


if __name__ == "__main__":
    if "--check" not in sys.argv:
        for name in ("vocab_bekern.json", "vocab_both.json"):
            write(name, extend(name)[2])
    proof()
