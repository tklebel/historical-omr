"""Issue #135: upstream's line leak rule (train/leak_check_lines.py) applied to every corpus line of a train_textdec data folder.

Each line: LMX -> MusicXML with the lenient Delinearizer (as train/lmx_target.py) -> music21 -> firewall.keys.interval_ngrams(SYM_N),
then the best containment against every answer in data/firewall/eval_grams.json, judged only when both sides have MIN_GRAMS n-grams
(the leak_check_lines rule). A line matches when its best containment is >= train/select.PSEUDO_LABEL_SYM_THRESHOLD.

Stricter than upstream in one way: a match removes the whole score (every line of it), and so does a line the parser cannot read.
Image-set lines (rendered-128k-lmx, olimpic-synthetic-lmx) are not checked here: they passed upstream's own chain.

Output: <out>.json {"scores": [score keys to drop], "rule", "eval_grams_sha256", counts} and <out>.lines.jsonl (one row per matched or
unparsable line). Feed the .json to `train_textdec.py build --exclude`.

usage: python train/textdec_leak.py <data folder> <out prefix> [workers]   (needs music21 and linearized-musicxml in one venv)
"""
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import MIN_GRAMS, SYM_N, interval_ngrams  # noqa: E402
from train.select import PSEUDO_LABEL_SYM_THRESHOLD  # noqa: E402

GRAMS = ROOT / "data" / "firewall" / "eval_grams.json"
EVAL = {k: {tuple(g) for g in v["grams"]} if isinstance(v, dict) else {tuple(g) for g in v} for k, v in json.loads(GRAMS.read_text()).items()}
INDEX = defaultdict(set)
for k, gs in EVAL.items():
    for g in gs:
        INDEX[g].add(k)
I2W = {i: t for t, i in json.loads((ROOT / "train" / "vocab_lmx.json").read_text())["w2i"].items()}
SEQS = IDX = None


def grams_of(text: str) -> set:
    import music21
    from lmx.linearization.Delinearizer import Delinearizer
    from lmx.symbolic.part_to_score import part_to_score
    d = Delinearizer(errout=io.StringIO())
    d.process_text(text)
    xml = ET.tostring(part_to_score(d.part_element).getroot(), encoding="unicode")
    return interval_ngrams(music21.converter.parse(xml, format="musicxml"), SYM_N)


def check(i: int):
    o, n = int(IDX[i, 0]), int(IDX[i, 1])
    text = " ".join(I2W[int(t)] for t in SEQS[o:o + n])
    try:
        g = grams_of(text)
    except Exception as e:  # noqa: BLE001  as leak_check_lines: a line that cannot be read cannot be cleared
        return i, "unparsable", type(e).__name__, 0
    hits = defaultdict(int)
    for x in g:
        for k in INDEX.get(x, ()):
            hits[k] += 1
    best = max(((c / min(len(g), len(EVAL[k])), k) for k, c in hits.items() if min(len(g), len(EVAL[k])) >= MIN_GRAMS), default=(0.0, None))
    return i, best[0], best[1], len(g)


def init(folder):
    global SEQS, IDX
    SEQS = np.frombuffer((Path(folder) / "seqs.bin").read_bytes(), dtype=np.uint8)
    IDX = np.load(Path(folder) / "index.npy")


def main(folder: str, out: str, workers: int):
    folder = Path(folder)
    meta = json.loads((folder / "meta.json").read_text())
    keys = (folder / "keys.txt").read_text().splitlines()
    idx = np.load(folder / "index.npy")
    todo = [i for i in range(len(idx)) if meta["sources"][idx[i, 3]].startswith("corpus:")]
    print(f"checking {len(todo)} corpus lines against {len(EVAL)} eval answers, {workers} workers", flush=True)
    drop, rows = set(), []
    n = {"lines_checked": len(todo), "lines_matched": 0, "lines_unparsable": 0, "lines_too_short": 0}
    with Pool(workers, initializer=init, initargs=(str(folder),)) as p:
        for k, (i, best, ev, ng) in enumerate(p.imap_unordered(check, todo, chunksize=256)):
            if best == "unparsable":
                n["lines_unparsable"] += 1
                drop.add(keys[i])
                rows.append({"line": i, "key": keys[i], "why": "unparsable", "error": ev})
            elif best >= PSEUDO_LABEL_SYM_THRESHOLD:
                n["lines_matched"] += 1
                drop.add(keys[i])
                rows.append({"line": i, "key": keys[i], "why": "match", "containment": round(best, 4), "eval": ev, "grams": ng})
            elif ng < MIN_GRAMS:
                n["lines_too_short"] += 1
            if k % 100000 == 0:
                print(k, n, flush=True)
    res = {"rule": f"line containment >= {PSEUDO_LABEL_SYM_THRESHOLD} (n={SYM_N}, MIN_GRAMS={MIN_GRAMS}) against eval_grams.json, "
                   "or unparsable; the whole score is dropped", "eval_answers": len(EVAL),
           "eval_grams_sha256": hashlib.sha256(GRAMS.read_bytes()).hexdigest(), "data_folder": str(folder), **n,
           "scores_dropped": len(drop), "scores": sorted(drop)}
    Path(out + ".json").write_text(json.dumps(res))
    Path(out + ".lines.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(json.dumps({k: v for k, v in res.items() if k != "scores"}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 64)
