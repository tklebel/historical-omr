"""G5: round-trip suite over a directory of score files -> per-file and per-group difference table.

usage: python -m ir.roundtrip_report <dir | music21> <out_prefix> [--cap 400] [--parse-timeout 30]
Group = parent folder (era / collection). For each file and each view (musicxml, kern): the difference
categories from ir.roundtrip (unrepresentable counts show as "unrep:<class>"), or an error string.
Files that do not parse within --parse-timeout seconds are listed as skipped, never silently dropped.
With 'music21' as the directory, the bundled corpus is used (round-robin across groups up to --cap).
"""
import argparse
import json
import signal
import tempfile
from collections import Counter, defaultdict
from itertools import zip_longest
from multiprocessing import Pool
from pathlib import Path

import music21 as m21

from ir import score_ir as ir

EXTS = {".xml", ".mxl", ".musicxml", ".krn"}
VIEWS = ["musicxml", "kern"]
VIEW_TIMEOUT = 180


class Timeout(Exception):
    pass


def _alarm(seconds):
    def handler(*_):
        raise Timeout(f"> {seconds}s")
    signal.signal(signal.SIGALRM, handler)
    signal.alarm(seconds)


def list_files(root, cap):
    paths = ([Path(p) for p in m21.corpus.getCorePaths()] if root == "music21"
             else sorted(p for p in Path(root).rglob("*") if p.suffix.lower() in EXTS))
    paths = sorted(p for p in paths if p.suffix.lower() in EXTS)
    groups = defaultdict(list)
    for p in paths:
        groups[p.parent.name].append(p)
    picked = [p for row in zip_longest(*groups.values()) for p in row if p]  # round-robin over groups
    return picked[:cap], len(paths)


def one_file(args):
    path, parse_timeout = args
    import converter21
    converter21.register()
    rec = {"file": str(path), "group": path.parent.name, "views": {}}
    try:
        _alarm(parse_timeout)
        score = m21.converter.parse(str(path))
        rec["unrepresentable"] = ir.from_score(score)["unrepresentable"]
        signal.alarm(0)
    except Exception as e:  # recorded in the report, which lists it as skipped
        signal.alarm(0)
        rec["skipped"] = f"{type(e).__name__}: {str(e)[:120]}"
        return rec
    for view in VIEWS:
        try:
            _alarm(VIEW_TIMEOUT)
            with tempfile.TemporaryDirectory() as d:
                rec["views"][view] = {"diff": dict(ir.roundtrip(path, view, Path(d)))}
        except Exception as e:
            rec["views"][view] = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
        finally:
            signal.alarm(0)
    return rec


def _summed(counts) -> Counter:
    total = Counter()
    for c in counts:
        total.update(c)
    return total


def summarise(recs, n_found):
    tried = [r for r in recs if "skipped" not in r]
    s = {"files_found": n_found, "files_selected": len(recs), "files_parsed": len(tried),
         "files_skipped": [{"file": r["file"], "why": r["skipped"]} for r in recs if "skipped" in r]}
    for v in VIEWS:
        ok = [r["views"][v] for r in tried]
        s[f"{v}_identical"] = sum(1 for x in ok if x.get("diff") == {})
        s[f"{v}_different"] = sum(1 for x in ok if x.get("diff"))
        s[f"{v}_errors"] = sum(1 for x in ok if "error" in x)
    s["top_differences"] = {v: _summed(r["views"][v].get("diff", {}) for r in tried).most_common(10) for v in VIEWS}
    files_hit = {v: Counter(k for r in tried for k in r["views"][v].get("diff", {})) for v in VIEWS}
    s["top_differences"] = {v: [(k, n, files_hit[v][k]) for k, n in s["top_differences"][v]] for v in VIEWS}
    s["top_unrepresentable"] = _summed(r["unrepresentable"] for r in tried).most_common(10)
    groups = defaultdict(list)
    for r in tried:
        groups[r["group"]].append(r)
    s["groups"] = {g: {"files": len(rs), "unrepresentable": sum(sum(r["unrepresentable"].values()) for r in rs),
                       **{f"{v}_identical": sum(1 for r in rs if r["views"][v].get("diff") == {}) for v in VIEWS}}
                   for g, rs in sorted(groups.items())}
    return s


def markdown(s):
    L = ["# G5 round-trip report", "",
         f"files found {s['files_found']}, selected {s['files_selected']}, parsed {s['files_parsed']}, "
         f"skipped {len(s['files_skipped'])}", "",
         "| view | identical | different | errors |", "|---|---|---|---|"]
    L += [f"| {v} | {s[v + '_identical']} | {s[v + '_different']} | {s[v + '_errors']} |" for v in VIEWS]
    for v in VIEWS:
        L += ["", f"## top difference categories, {v} (total count; files affected)"]
        L += [f"- {k}: {n} ({f} files)" for k, n, f in s["top_differences"][v]] or ["- none"]
    L += ["", "## top unrepresentable classes in the source files (count)"]
    L += [f"- {k}: {n}" for k, n in s["top_unrepresentable"]]
    L += ["", "## per group (parent folder)", "", "| group | files | unrepresentable | musicxml identical | kern identical |",
          "|---|---|---|---|---|"]
    L += [f"| {g} | {x['files']} | {x['unrepresentable']} | {x['musicxml_identical']} | {x['kern_identical']} |"
          for g, x in s["groups"].items()]
    if s["files_skipped"]:
        L += ["", "## skipped"] + [f"- {x['file']}: {x['why']}" for x in s["files_skipped"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("out_prefix")
    ap.add_argument("--cap", type=int, default=400)
    ap.add_argument("--parse-timeout", type=int, default=30)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    files, n_found = list_files(a.root, a.cap)
    with Pool(a.procs) as pool:
        recs = pool.map(one_file, [(f, a.parse_timeout) for f in files], chunksize=1)
    out = Path(a.out_prefix)
    out.parent.mkdir(parents=True, exist_ok=True)
    s = summarise(recs, n_found)
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"summary": s, "files": recs}, indent=1))
    tmp.replace(out.with_suffix(".json"))
    out.with_suffix(".md").write_text(markdown(s))
    print(markdown(s))


if __name__ == "__main__":
    main()
