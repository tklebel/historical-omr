import json
import re

import pytest

from train import normalise_dialect as nd
from train.normalise_dialect import normalise

DIALECT_ONLY = re.compile(r"X|k+|\*met\(C\|?\)|\*staff\d+|.*[<>].*")   # differ by convention, not by music (< > also inside L<, [<)


def test_rules():
    assert normalise("8·g·#·X\t4·cc·-·X·L") == "8·g·#\t4·cc·-·L"
    assert normalise("*met(C)\t*met(C|)") == "*met(c)\t*met(c|)"
    assert normalise("**ekern_1.0\t**ekern_1.0\n*staff2\t*staff1\n4·c\t4·e") == "**ekern_1.0\t**ekern_1.0\n4·c\t4·e"
    assert normalise("8·aa·-·<·L\t32·ccc·k\t16·d·Jk") == "8·aa·-·L\t32·ccc·K\t16·d·Jk"
    assert normalise("8·a·L<\t8·b·[>\t32·c·kk\t8·d·LK<") == "8·a·L\t8·b·[\t32·c·KK\t8·d·LK"
    assert normalise("=:|!\t==:|!") == "=:|!\t==:|!"   # barlines untouched


def tokens_of(source, n=3000):
    out = set()
    for line, _ in zip(open(f"data/datasets/{source}/train.jsonl"), range(n)):
        for rec in json.loads(line)["ekern"].split("\n"):
            for field in rec.split("\t"):
                for note in field.split(" "):
                    out |= set(note.split("·")) if not field.startswith(("*", "=")) else {field}
    return out


@pytest.mark.parametrize("source", ["grandstaff", "olimpic-synthetic"])
def test_no_dialect_tokens_left(source):
    left = {t for t in tokens_of(f"{source}-norm") if DIALECT_ONLY.fullmatch(t)}
    assert not left, f"{source}-norm still has {sorted(left)}"
