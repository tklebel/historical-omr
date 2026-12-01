"""Count broken measures under the three bar-sum rules on the same inputs (docs/reviews/barsum_unify_1201.md).
usage: python ops/barsum_compare.py [PRED.jsonl]   (default: greedy answers of hero1.mix50.s0.step96000 on OLiMPiC scanned tuning, and the true scores)
  tim    = ops/beam_rerank.py before the unification (Tim, #53): every bar, a staff absent from the bar counts 0, pickup only in the first bar
  alina  = train/lmx_rewards.py before the unification (#138): inner bars only, mode over inner bars of the longest voice
  shared = train/barsum.py
The two old rules are copied here unchanged, only so that the counts can be reproduced."""
import json
import os
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import barsum  # noqa: E402
import lmx_rewards as L  # noqa: E402

RAW = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
DEFAULT_PRED = "/data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.step96000/pred/olimpic-scanned.tuning.jsonl"


def parse(text):
    return L.parse(L.strip_directions(text.split()))


def tim(ms):
    """True = broken, False = ok, None = no bar length."""
    mode = barsum.bar_length([ms])
    staffs = {e["staff"] for m in ms for e in m["events"] if e["kind"] in ("note", "rest")}
    out = []
    for k, m in enumerate(ms):
        E = m["time"] if m["time"] is not None else mode
        if E is None:
            out.append(None)
            continue
        sl = barsum.staff_lengths(m, E)
        v = [sl.get(s, F(0)) for s in staffs]
        out.append(not (all(x == E for x in v) or (k == 0 and len(set(v)) == 1 and 0 < v[0] < E)))
    return out


def alina(ms):
    out = [None] * len(ms)   # first and last bar are not checked
    inner = ms[1:-1]
    if not inner:
        return out
    lens = [max(barsum.voice_lengths(m).values(), default=F(0)) for m in inner]
    mode = Counter(x for x in lens if x > 0).most_common(1)[0][0] if any(x > 0 for x in lens) else None
    for k, m in enumerate(inner, start=1):
        bar = m["time"] if m["time"] is not None else mode
        if bar is None:
            continue
        out[k] = any(v > bar for v in barsum.voice_lengths(m, bar).values()) or any(x < bar for x in barsum.staff_lengths(m, bar).values())
    return out


def shared(ms):
    return [None if s is None else s != "ok" for s in barsum.bar_status(ms)]


def count(name, d):
    res = {"tim": [0, 0, 0], "alina": [0, 0, 0], "shared": [0, 0, 0]}   # broken bars, checked bars, lines with a broken bar
    disagree = Counter()
    for text in d.values():
        ms = parse(text)
        flags = {"tim": tim(ms), "alina": alina(ms), "shared": shared(ms)}
        for r, f in flags.items():
            b = sum(bool(x) for x in f)
            res[r][0] += b
            res[r][1] += sum(x is not None for x in f)
            res[r][2] += b > 0
        for k, (t, a, s) in enumerate(zip(flags["tim"], flags["alina"], flags["shared"])):
            if bool(t) != bool(a):
                disagree["tim_vs_alina", "first" if k == 0 else "last" if k == len(ms) - 1 else "inner"] += 1
            if bool(s) != bool(t):
                disagree["shared_vs_tim"] += 1
            if bool(s) != bool(a) and a is not None:
                disagree["shared_vs_alina_inner"] += 1
    print(f"{name}: {len(d)} lines")
    for r, (b, n, l) in res.items():
        print(f"  {r:7s} broken bars {b} of {n} checked ({100 * b / n:.1f}%), lines with one {l}")
    print("  disagreements:", dict(disagree))


if __name__ == "__main__":
    pred = {json.loads(l)["page_id"]: json.loads(l)["lmx"] for l in open(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PRED)}
    man = [json.loads(l) for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")]
    truth = {m["page_id"]: (RAW / (m["source_filename"] + ".lmx")).read_text() for m in man if m["tier"] == "tuning" and (RAW / (m["source_filename"] + ".lmx")).exists()}
    count("predictions", pred)
    count("true scores", truth)
