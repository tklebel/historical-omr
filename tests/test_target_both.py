import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
import train.train_smt as T
from train.predict_smt import split_both

ROWS = T.select("olimpic-synthetic-lmx:1", 300)
W2I = json.loads(T.VOCAB_BOTH.read_text())["w2i"]


def test_row_is_kern_sep_lmx():
    r = ROWS[0]
    toks = T.row_tokens(r, "both")
    assert toks == T.tokens(r["ekern"]) + ["<sep>"] + r["lmx"].split()
    assert toks.count("<sep>") == 1


def test_no_unknown_token_in_300_rows():
    unk = {t for r in ROWS for t in T.row_tokens(r, "both") if t not in W2I}
    assert not unk, sorted(unk)[:10]


def test_split_round_trip_and_missing_sep():
    r = ROWS[1]
    k, l = split_both(T.row_tokens(r, "both"))
    assert k == T.tokens(r["ekern"]) and l == r["lmx"].split()
    assert split_both(["a", "b"]) == (["a", "b"], [])   # unfinished kern part: empty LMX part, fails conversion
