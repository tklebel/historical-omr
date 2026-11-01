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


def test_kern_lmx_switches_targets_at_the_switch_step():
    ds = T.StepBatches(ROWS[:64], W2I, 0, 16, target="kern-lmx", switch_step=10)
    assert [ds.target_for(k) for k in (0, 9, 10, 39999)] == ["kern", "kern", "lmx", "lmx"]
    first = [t for row in ds[0][1].tolist() for t in row]   # decoder inputs of the whole batch at step 0
    late = [t for row in ds[10][1].tolist() for t in row]
    assert W2I["<sep>"] not in first + late
    special = {W2I["<pad>"], W2I["<bos>"], W2I["<eos>"]}
    lmx_ids = {W2I[t] for r in ROWS[:64] for t in r["lmx"].split()}
    assert set(first) - special <= {W2I[t] for r in ROWS[:64] for t in T.tokens(r["ekern"])}
    assert set(late) - special <= lmx_ids
    assert not (set(first) - special) & lmx_ids   # kern step shows no LMX-only token
