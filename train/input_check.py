"""Stage 1b input check: every training example as the model gets it (image after load_image, target tokens) must pass
before a run starts. Returns the list of problems (empty = fine). Failure shapes it must catch are in tests/test_input_check.py.
usage: python train/input_check.py <recipe> <lines>   -> counts per problem over the selected lines, exit 1 if any."""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_smt as T  # noqa: E402


def problems(img: np.ndarray, toks: list[str], w2i: dict) -> list[str]:
    out = []
    if img.shape[0] != T.HEIGHT:
        out.append("image height is not 256")
    if img.shape[1] >= T.MAX_W:
        out.append("image squeezed to the 4096 width cap")
    if img.max() - img.min() < 40:
        out.append("image is blank or has no contrast")
    if not toks:
        out.append("empty target")
    if len(toks) + 2 > T.MAX_LEN:
        out.append("target longer than the 1512-token window")
    if any(t not in w2i for t in toks):
        out.append("target has a token outside the vocabulary")
    if T.tokens(T.detokenize(toks)) != toks:
        out.append("target does not round-trip")
    return out


def main(recipe: str, n: int):
    w2i = json.load(open(T.VOCAB))["w2i"]
    count = collections.Counter()
    for r in T.select(recipe, n):
        for p in problems(T.load_image(r["image"], T.STAFF_PAD.get(r["source"], 1.0)), T.tokens(r["ekern"]), w2i):
            count[p] += 1
    print(json.dumps({"lines": n, "problems": dict(count)}))
    sys.exit(1 if count else 0)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
