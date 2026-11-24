"""T0 (docs/reviews/t0_cut_prereg_1124.md): join the K halves, build the mixed prediction sets and score them with the frozen harness.
Arms (all score the full 1,396-line tuning set; the 932 lines outside data/t0/work/lines464.txt always keep their plain prediction):
  P  the 464 lines from the plain predictions (data/runs/lenient/matched.s<X>/pred/olimpic-scanned.tuning.jsonl)
  C  the 464 lines from arm C (data/t0/pred/C.s<X>.jsonl)
  K  the 464 lines from K1 + K2 joined (join_halves); a line with no cut takes arm C's text; a failed join counts as no output
Model names t0.<arm>.s<X>, tier tuning, lenient conversion as in train/predict_smt.score. Writes data/t0/work/score.<arm>.s<X>.json
(headline, CI, per-line ed / gt_numsyms over the 464 lines). Each scoring adds a row to the tuning ledger (the k of the selection effect grows).
usage (CPU, .venv): .venv/bin/python ops/t0_score.py P,C,K 0,1,2        .venv/bin/python ops/t0_score.py table   (mean over the starts)"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT)]
T0 = ROOT / "data" / "t0"
EVAL, TIER = "olimpic-scanned", "tuning"
HEADER = ("key:", "time:", "clef:", "staff:")


def join_halves(text1: str, hit1: bool, text2: str, hit2: bool) -> str | None:
    """half 1 as decoded + ' ' + half 2 without its header (after its first 'measure', every directly following key:*, time:*, clef:* or
    staff:<n> token). None (no output) if a half hit the length limit or a text does not start with 'measure'; nothing is repaired."""
    t1, t2 = text1.split(), text2.split()
    if hit1 or hit2 or not t1 or not t2 or t1[0] != "measure" or t2[0] != "measure":
        return None
    i = 1
    while i < len(t2) and t2[i].startswith(HEADER):
        i += 1
    return " ".join(t1 + ["measure"] + t2[i:]) if i < len(t2) else " ".join(t1)


def rows(path: Path) -> dict:
    return {r["page_id"]: r for r in map(json.loads, path.read_text().splitlines())} if path.exists() else {}


def build_texts(arm: str, start: int) -> dict:
    """{page_id: LMX text} for the 1,396 tuning lines; '' (fails conversion, counted as a placeholder) where there is no output."""
    plain = {p: r["lmx"] for p, r in rows(ROOT / f"data/runs/lenient/matched.s{start}/pred/{EVAL}.{TIER}.jsonl").items()}
    if arm == "P":
        return plain
    long_ids = (T0 / "work" / "lines464.txt").read_text().split()
    C = rows(T0 / "pred" / f"C.s{start}.jsonl")
    K1, K2 = rows(T0 / "pred" / f"K1.s{start}.jsonl"), rows(T0 / "pred" / f"K2.s{start}.jsonl")
    texts = dict(plain)
    for p in long_ids:
        if arm == "C" or p not in K1:   # a line with no cut is scored as arm C's line
            texts[p] = C[p]["lmx"]
        else:
            texts[p] = join_halves(K1[p]["lmx"], K1[p]["hit_max_len"], K2[p]["lmx"], K2[p]["hit_max_len"]) or ""
    return texts


def score_arm(arm: str, start: int):
    from eval import harness
    from train.predict_smt import convert_lines
    manifest = harness.load_manifest(EVAL, TIER)
    texts = build_texts(arm, start)
    assert set(texts) == {r["page_id"] for r in manifest}, f"{arm}.s{start}: predictions do not cover the manifest"
    xml_dir = T0 / "xml" / f"{arm}.s{start}"
    xml_dir.mkdir(parents=True, exist_ok=True)
    how = convert_lines("lmx", texts, xml_dir)
    files = {r["page_id"]: (xml_dir / f"{r['page_id']}.musicxml" if (xml_dir / f"{r['page_id']}.musicxml").exists() else None) for r in manifest}
    res = harness.score(f"t0.{arm}.s{start}", EVAL, TIER, files)
    long_ids = set((T0 / "work" / "lines464.txt").read_text().split())
    per_line = {p["page_id"]: p["ed"] / max(1, p["gt_numsyms"]) for p in res["pages"] if p["page_id"] in long_ids}
    summary = {"arm": arm, "start": start, "omr_ned": res["omr_ned"], "ci95": res["ci95"], "harness_hash": res["harness_hash"],
               "long_mean_ed_per_gt": sum(per_line.values()) / len(per_line), "n_long": len(per_line),
               "n_failed_lines": sum(f is None for f in files.values()), "conversion": {v: list(how.values()).count(v) for v in set(how.values())}}
    out = T0 / "work" / f"score.{arm}.s{start}.json"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps({**summary, "per_line": per_line}, indent=1))
    os.replace(tmp, out)
    print(json.dumps(summary))


def table():
    import numpy as np
    for arm in "PCK":
        r = [json.loads((T0 / "work" / f"score.{arm}.s{s}.json").read_text()) for s in range(3)]
        print(arm, "headline per start", [round(x["omr_ned"], 4) for x in r], "mean", round(float(np.mean([x["omr_ned"] for x in r])), 4),
              "| long-464 ed/gt mean", round(float(np.mean([x["long_mean_ed_per_gt"] for x in r])), 4))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    else:
        for s in sys.argv[2].split(","):
            for a in sys.argv[1].split(","):
                score_arm(a, int(s))
