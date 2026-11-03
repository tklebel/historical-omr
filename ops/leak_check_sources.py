"""G6 leak check v2 for a SCORE-level converted source (rebuilt 2026-11-03 after the opus audit found v1 broken; v1 outputs kept as
leak_check.json.v1). Every data/converted/<id>/xml/*.musicxml|.mxl is compared with EVERY eval and calibration answer in
data/firewall/eval_grams_v2.json (all manifests under data/eval and data/calibration, CollabScore included; firewall/eval_grams_v2.py
--verify exits 1 when a manifest page has no key) using firewall/leak_v2.py. The file is EXCLUDED when
  * containment: >= T of the n-grams of an eval page (n=6 interval n-grams, three variants: per part, per part in onset order, whole score
    in onset order) are in the file AND at least K n-grams are shared; for eval pages with >= 40 n-grams;
  * run: for eval pages with < 40 n-grams, the longest stretch of consecutive eval n-grams all present in the file has >= R distinct
    informative n-grams (informative = more than 2 distinct interval values, so repeated notes, scales and trills do not count);
  * file_in_page / file_run (reverse direction, for a short file or fragment that is a piece of a longer eval page, e.g. a tune inside
    a CollabScore page): >= T of the FILE n-grams are in one eval page and >= K shared, or a run of >= R_rev=16 distinct informative n-grams
    (firewall/leak_v2.verdict_all; with R_rev=12 the Ottoman null had 6 of 211 flagged, with 16 none);
  * work key: composer + title of the MusicXML header match an eval or calibration work (firewall.keys.work_keys);
  * unparsable.
Chosen numbers (T=0.4, K=20, R=12), measured 2026-11-03 on three kinds of cases:
  null set = github.com-562a7839 (211 Ottoman files, 0 true leaks assumed) vs all 3,644 eval/calibration answer files: highest
    containment 0.32 (k=20, o0678), highest run 10 distinct n-grams (o1035) -> 0 of 211 files flagged at the chosen numbers;
  planted copies of 500 random answers, transposed a major third: first measure dropped -> containment rule 178 of 178 long pages, run rule
    299 of 322 short pages; second half of the measures kept -> 154 of 178 and 271 of 321 (T=0.5 would catch only 89 of 178);
  46 of 3,644 answer files are too short for the run rule to ever reach R=12 distinct n-grams; a copy of one of them is not detectable by
    n-grams (work keys still apply).
usage: python ops/leak_check_sources.py <source id> [workers]
Output: data/converted/<id>/leak_check.json (atomic); a v1 file is copied to leak_check.json.v1 once, a file written by the v2a rules to
leak_check.json.v2a once. Rule set: v2b, or v2a with LEAK_RULES=v2a (firewall/leak_v2.py).
"""
import json
import os
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall import leak_v2  # noqa: E402
from firewall.keys import work_keys  # noqa: E402
from firewall.pool import eval_work_keys  # noqa: E402

CHECK_ENABLED = True  # tests switch it off to show a planted case failing
EVAL_KEYS = set()


def load_eval():
    leak_v2.load()
    EVAL_KEYS.clear(); EVAL_KEYS.update(eval_work_keys())


def check_score(score):
    """-> (verdict or None, work keys matched). verdict = (rule, score, eval page)."""
    v = leak_v2.verdict_all(score)
    md = score.metadata
    meta = {"composer": (md.composer or "") if md else "", "title": ((md.title or md.movementName or "") if md else "")}
    keys = sorted(work_keys(meta) & EVAL_KEYS) if (meta["composer"] or meta["title"]) else []
    return v, keys


def check(path: str):
    import music21
    try:
        return (path, *check_score(music21.converter.parse(path)), None)
    except Exception as e:  # noqa: BLE001  music21 raises many types on bad files; the file is excluded and counted
        return path, "unparsable", [], type(e).__name__


def run(source: str, workers: int = 12, root: Path = ROOT / "data" / "converted") -> dict:
    d = root / source
    files = sorted(p for p in (d / "xml").iterdir() if p.suffix in (".musicxml", ".mxl"))
    load_eval()
    with Pool(workers) as pool:  # fork: the loaded index is shared
        res = pool.map(check, [str(p) for p in files], chunksize=16)
    excluded, wk = {}, {}
    for path, v, keys, _ in res:
        name = Path(path).name
        if v == "unparsable":
            excluded[name] = "unparsable"
        elif CHECK_ENABLED and v:
            excluded[name] = [v[1], v[2], v[0]]
        if CHECK_ENABLED and keys:
            wk[name] = keys
            excluded.setdefault(name, [1.0, keys[0], "work_key"])
    out = {"version": 2, "rule_version": leak_v2.VERSION, "n_files": len(files), "excluded": excluded, "eval_answer_files": len(leak_v2.EVAL),
           "rules": leak_v2.RULES, "n_unparsable": sum(v == "unparsable" for v in excluded.values()),
           "n_work_key_excluded": len(wk), "work_key_matches": wk}
    out["n_excluded"] = len(excluded)
    path = d / "leak_check.json"
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("version") != 2 and not (d / "leak_check.json.v1").exists():
            shutil.copy2(path, d / "leak_check.json.v1")
        if old.get("version") == 2 and "min_pc" not in old.get("rules", {}) and not (d / "leak_check.json.v2a").exists():
            shutil.copy2(path, d / "leak_check.json.v2a")   # the file the v2a rules wrote (manual exclusions included)
    tmp = d / ".leak_check.json.tmp"
    tmp.write_text(json.dumps(out, indent=0))
    os.replace(tmp, path)
    return out


if __name__ == "__main__":
    o = run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12)
    print(f"{sys.argv[1]} n_files={o['n_files']} n_excluded={o['n_excluded']} n_work_key_excluded={o['n_work_key_excluded']} "
          f"n_unparsable={o['n_unparsable']}")
