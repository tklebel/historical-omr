"""Writes SIZE.json (shared schema, DATASET_ACCOUNTING_DESIGN.md v2.1 sections 5-8) and appends SIZE_HISTORY.jsonl. usage: python ops/size.py [--no-measure]
One reader of the three sweep ledgers (data/sweep/funnel.tsv = rows, funnel.tsv.acquire.tsv = acquire verdicts, funnel_stage.tsv = stages, last row of an id wins),
merging ops/size_json.py (measure counting), ops/pool_history.py funnel() and ops/funnel_counts.py, which stay in place until step 3.
State rule (section 7): stage in_dataset / cleared -> converted/cleared, except a source with data/datasets/src-<id>/train.jsonl and build_report.json -> in_dataset;
stage converted -> converted/to_check; stage downloaded -> downloaded/to_convert; skip lists and rejected stages -> rejected/<reason>; acquire verdicts otherwise.
The legacy blocks (converted_measured, downloaded_measured, potential_found, pool) are kept in the file so the old board rows keep reading it until trainboard has collect_size.
--no-measure reuses the per-source measures of the existing SIZE.json (for a fast re-run when no converted xml changed)."""
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).absolute().parent.parent
MEASURES_PER_PAGE = 24
count_measures = re.compile(rb"<measure[ >]")
REASON_MAP = {"paid": "licence_not_open", "terms": "licence_not_open", "already_held": "duplicate", "round_trip": "no_converter", "blocked_us": "unreachable",
              "needs_author_email": "no_route", "scans_only": "not_target_kind", "not_symbolic": "not_target_kind", "not_staff_notation": "not_target_kind"}
STATES = ["found", "checked", "downloaded", "converted", "in_dataset", "rejected"]
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tsv(p):
    return list(csv.DictReader(open(ROOT / p, newline=""), delimiter="\t"))


def measures(p, first_part=False):
    b = p.read_bytes()
    if first_part:
        i = b.find(b"<part ")
        j = b.find(b"</part>", i)
        b = b[i:j] if i >= 0 and j > i else b""
    return len(count_measures.findall(b))


def outside_totals():
    """ids whose converted xml is not counted: duplicates (docs/DUPLICATE_SOURCES.tsv), sources whose kern and LMX both fail the round trip (docs/CONVERSION_EXCLUSIONS.tsv)."""
    dup = {l.split("\t")[1] for l in (ROOT / "docs/DUPLICATE_SOURCES.tsv").read_text().splitlines()[1:] if l}
    fmts = defaultdict(set)
    for line in (ROOT / "docs/CONVERSION_EXCLUSIONS.tsv").read_text().splitlines()[1:]:
        f = line.split("\t")
        fmts[f[0]].add(f[1])
    return dup, {i for i, v in fmts.items() if {"kern", "lmx"} <= v}


def measure_converted(skip_ids, reuse):
    per = {}
    for xml_dir in sorted((ROOT / "data/converted").glob("*/xml")):
        sid = xml_dir.parent.name
        if sid in skip_ids:
            continue
        if reuse and sid in reuse:
            per[sid] = reuse[sid]
            continue
        xmls = list(xml_dir.glob("*.musicxml"))
        if not xmls:
            continue
        m = sum(measures(p) for p in xmls)
        m1 = sum(measures(p, True) for p in xmls)
        per[sid] = {"files": len(xmls), "measures": m, "pages": round(m / MEASURES_PER_PAGE), "measures_per_score": m1, "pages_per_score": round(m1 / MEASURES_PER_PAGE)}
    return per


def tree_bytes(d):
    n = b = 0
    for dp, _, fs in os.walk(d):
        for f in fs:
            n += 1
            b += os.path.getsize(os.path.join(dp, f))
    return n, b


def write_ledger(funnel, state, reason):
    """Writes the shared state and reason into data/sweep/funnel.tsv (atomic, flock on funnel.tsv.lock). Called by --write-ledger; step 2 moves this into the writers."""
    import fcntl
    lock = open(ROOT / "data/sweep/funnel.tsv.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    cols = list(funnel[0].keys())
    for c in ("state", "reason"):
        if c not in cols:
            cols.append(c)
    tmp = ROOT / "data/sweep/.funnel.tsv.tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in funnel:
            w.writerow({**r, "state": state[r["id"]], "reason": reason[r["id"]]})
    tmp.replace(ROOT / "data/sweep/funnel.tsv")


def main():
    funnel = tsv("data/sweep/funnel.tsv")
    sib = {r["id"]: r for r in tsv("data/sweep/funnel.tsv.acquire.tsv")}
    stage, raw_path = {}, {}
    for r in tsv("data/sweep/funnel_stage.tsv"):
        stage[r["id"]] = r["stage"]
        if r["stage"] == "downloaded":
            raw_path[r["id"]] = r["evidence"]
    dup_ids, round_trip_fail = outside_totals()
    reuse = None
    if "--no-measure" in sys.argv:
        reuse = json.load(open(ROOT / "SIZE.json"))["converted_measured"]["per_source"]

    # ---- state per row (section 7)
    state, reason = {}, {}
    for r in funnel:
        i = r["id"]
        st, sb = stage.get(i, ""), sib.get(i, {}).get("state", "")
        built = (ROOT / f"data/datasets/src-{i}/train.jsonl").exists() and (ROOT / f"data/datasets/src-{i}/build_report.json").exists()
        if built:
            s, why = "in_dataset", ""
        elif st in ("in_dataset", "cleared"):
            s, why = "converted", "cleared"
        elif st == "converted":
            s, why = "converted", "to_check"
        elif st == "downloaded":
            s, why = "downloaded", "to_convert"
        elif st == "duplicate":
            s, why = "rejected", "duplicate"
        elif st.startswith("rejected:"):
            c = st.split(":", 1)[1]
            s, why = "rejected", REASON_MAP.get(c, c)
        elif sb.startswith("rejected:"):
            c = sb.split(":", 1)[1]
            s, why = "rejected", REASON_MAP.get(c, c)
        elif sb.startswith("deferred:"):
            s, why = "checked", "deferred"
        elif sb == "retry":
            s, why = "found", "retry"
        elif sb in ("to_download", "to_verify", "needs_access"):
            s, why = "checked", sb
        elif sb in ("disputed", "disputed_hand"):
            s, why = "checked", "to_verify"
        elif st == "to_download":
            s, why = "checked", "to_download"
        else:
            s, why = "found", "new"
        state[i], reason[i] = s, why
    if "--write-ledger" in sys.argv:
        write_ledger(funnel, state, reason)
        funnel = tsv("data/sweep/funnel.tsv")
    by_state = Counter(state.values())
    by_reason = defaultdict(Counter)
    for i in state:
        by_reason[state[i]][reason[i] or "-"] += 1
    total = sum(by_state.values())
    assert total == len(funnel), (total, len(funnel))

    # ---- measures (pages), per source
    per = measure_converted(dup_ids | round_trip_fail | {i for i in state if state[i] not in ('downloaded', 'converted', 'in_dataset')}, reuse)
    conv_pages = sum(v["pages_per_score"] for v in per.values())
    conv_files = sum(v["files"] for v in per.values())
    pages_per_file = round(conv_pages / conv_files, 2)
    counted = {i for i in per if state.get(i) in ("converted", "in_dataset")}
    in_pool_rows = len(counted)

    # ---- built and dropped, read from the build reports
    DROP_KEYS = {"dropped_too_few_notes": "too_few_notes", "dropped_unknown_token": "unknown_token", "dropped_render: too wide": "too_wide", "dropped_spines": "spines"}
    built_lines, built_rows, dropped, usable, chunks, kept = 0, 0, Counter(), 0, 0, 0
    unclassified = 0
    for i, s in state.items():
        if s != "in_dataset":
            continue
        d = ROOT / f"data/datasets/src-{i}"
        rep = json.load(open(d / "build_report.json"))
        n = sum(1 for _ in open(d / "train.jsonl"))
        built_rows += 1
        built_lines += n
        chunks += rep.get("chunks", 0)   # a source whose scores are all dropped by spine count writes no chunks key (BCFB, 11-08)
        kept += rep.get("kept", 0)
        for k, v in rep.items():
            if k.startswith("dropped"):
                dropped[DROP_KEYS[k.split(":")[0] if k.startswith("dropped_spines") else k]] += v   # a new dropped_* key in a build report must be named here: KeyError is the alarm
        unclassified += rep.get("chunks", 0) - rep.get("kept", 0) - sum(v for k, v in rep.items() if k.startswith("dropped"))   # chunks the build report neither kept nor gave a drop reason
        lc = d / "leak_check.json"
        usable += n - (json.load(open(lc))["n_excluded"] if lc.exists() else 0)

    # ---- bytes on disk over distinct folders; shared folders
    folders, rows_of = {}, defaultdict(list)
    for i, s in state.items():
        if s in ("downloaded", "converted", "in_dataset") and i in raw_path:
            rows_of[raw_path[i]].append(i)
    rej_folders = [raw_path[i] for i, s in state.items() if s == "rejected" and i in raw_path]
    for p in list(rows_of) + rej_folders:
        if (ROOT / p).is_dir() and p not in folders:
            folders[p] = tree_bytes(ROOT / p)
    disk_bytes = sum(folders[p][1] for p in rows_of if p in folders)
    rej_bytes = sum(folders[p][1] for p in rej_folders if p in folders and p not in rows_of)
    shared = []
    for p, ids in rows_of.items():
        sub = sorted(x.name for x in (ROOT / p).iterdir() if x.is_dir()) if (ROOT / p).is_dir() else []
        olds = []
        for name in sub:
            olds += [str(x.relative_to(ROOT)) for x in (ROOT / "data/raw/github.com").glob(name + "@*")]
        if "humdrum-data-repos" in p and olds:
            shared.append({"folder": p, "rows": ids, "bytes": folders[p][1], "overlaps_older_dirs": olds, "overlap_bytes": sum(tree_bytes(ROOT / o)[1] for o in olds)})
        elif len(ids) > 1:
            shared.append({"folder": p, "rows": ids, "bytes": folders[p][1]})

    # ---- estimates and other units (acquire est_items only; finder items is a guess and is not used)
    def est(i):
        v = sib.get(i, {}).get("est_items", "").replace(",", "").strip()
        return int(v) if v.isdigit() else None
    pot_ids = [i for i in state if state[i] == "found" or (state[i] == "checked" and reason[i] != "deferred")]
    pot_items = sum(e for e in map(est, pot_ids) if e)
    deferred = [i for i in state if reason[i] == "deferred"]
    ext = {p.parent.name: sum(1 for _ in open(p, "rb")) for p in sorted((ROOT / "data/datasets").glob("*/train.jsonl")) if not p.parent.name.startswith("src-")}
    ext_usable = {n: lines - len(json.load(open(ROOT / "data/datasets" / n / "leak_check.json"))["excluded"]) for n, lines in ext.items() if (ROOT / "data/datasets" / n / "leak_check.json").exists()}   # lines minus the leak-chain exclusions

    # ---- per source, orphans, mismatch
    names = {r["id"]: (r["name"] or "").strip() for r in funnel}   # the finder's name of the collection, so the table reads "zenodo.org-ea238335 (Name)"
    by_source = []
    for i, s in state.items():
        if s in ("downloaded", "converted", "in_dataset"):
            e = {"group": i, "name": names[i], "label": f"{i} ({names[i]})", "state": s, "reason": reason[i], "path": raw_path.get(i), "bytes": folders.get(raw_path.get(i), (0, 0))[1]}
            if i in per:
                e["converted"] = per[i]["pages_per_score"]
            if s == "in_dataset":
                e["built"] = sum(1 for _ in open(ROOT / f"data/datasets/src-{i}/train.jsonl"))
            by_source.append(e)
    conv_dirs = {p.parent.name for p in (ROOT / "data/converted").glob("*/xml")}
    ids = set(state)
    orphans = {"folders_without_row": sorted(conv_dirs - ids), "rows_without_folder": sorted(i for i in ids if state[i] in ("converted", "in_dataset") and i not in conv_dirs)}
    mismatch = [r["id"] for r in funnel if r["state"] != state[r["id"]]]
    decided_24h = sum(1 for r in sib.values() if r["decided_at"] >= datetime.fromtimestamp(datetime.now().timestamp() - 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    old = json.load(open(ROOT / "SIZE.json")) if (ROOT / "SIZE.json").exists() else {}
    doc = {
        "project": "historical-omr", "at": now,
        "ledger": {"path": "data/sweep/funnel.tsv", "rows": len(funnel), "sha256": hashlib.sha256((ROOT / "data/sweep/funnel.tsv").read_bytes()).hexdigest(),
                   "writers": ["data/sweep/build_funnel.py", "acquire.py apply", "funnel_stage.tsv appender"], "state_fn": "ops/size.py state rule (ops/state.py in step 2)"},
        "unit": {"name": "pages", "definition": "measures / 24, each measure counted once per score (first part), in data/converted/<id>/xml/*.musicxml", "tokenizer": None, "tokenizer_sha256": None},
        "target": {"value": None, "unit": "pages", "set_by": None, "where": None},
        "built": {"value": built_lines, "unit": "lines", "rows": built_rows, "usable_after_leak_check_v1": usable, "note": "lines in data/datasets/src-<id>/train.jsonl; train_smt drops the leak_check.json exclusions at train time"},
        "converted": {"value": conv_pages, "unit": "pages", "rows": in_pool_rows, "files": conv_files,
                      "note": "sources counted in the value; the 2 converted/to_check sources (vgmusic, midis101) fail the round trip and are outside it; pages_with_lmx_estimate in pool"},
        "dropped": {"unit": "chunks", "total": chunks, "kept": kept, "by_reason": {**dropped, "unclassified": unclassified}, "note": "unclassified = chunks - kept - the dropped_* counts of each build report; the report gives no reason for them (not guessed here)", "source": "build_report.json of the in_dataset sources"},
        "bytes_on_disk": {"value": disk_bytes, "folders": len([p for p in rows_of if p in folders]), "rejected_bytes": rej_bytes, "note": "distinct raw folders of rows in downloaded or later (stage paths); files counted by os.walk"},
        "estimates": {"potential": {"value": round(pot_items * pages_per_file), "unit": "pages", "rows": len(pot_ids), "rows_without_estimate": sum(1 for i in pot_ids if not est(i)),
                                    "method": f"acquire est_items x {pages_per_file} pages/file"}},
        "other_units": {"scan_items": {"rows": len(deferred), "value": sum(e for e in map(est, deferred) if e), "unit": "items", "rows_without_estimate": sum(1 for i in deferred if not est(i))},
                        "training_lines_external": ext, "training_lines_external_usable_after_leak_chain": ext_usable},
        "by_state": {"source": {s: by_state.get(s, 0) for s in STATES}},
        "by_reason": {s: dict(c) for s, c in by_reason.items()},
        "by_source": by_source, "shared_folders": shared, "orphans": orphans,
        "writer_mismatch": {"count": len(mismatch), "ids": mismatch[:20], "note": "funnel.tsv state column against this rule; the ledger is not rewritten in step 1"},
        "changed_24h": {"rows": decided_24h, "source": "acquire decided_at in the last 24 h"},
        # legacy blocks, read by ops/pool_history.py and the board rows until trainboard has collect_size (design section 10)
        "converted_measured": {"pages": sum(v["pages"] for v in per.values()), "pages_counting_each_measure_once_per_score": conv_pages, "files": conv_files, "sources": len(per), "per_source": per},
    }
    for k in ("pool", "downloaded_measured", "potential_found"):
        if k in old:
            doc[k] = old[k]
    for i, v in doc.get("downloaded_measured", {}).get("per_source", {}).items():
        v["stage"] = state.get(i, "not_in_ledger")   # current state names (was the old stage names, 20 rows said in_dataset)
    if "potential_found" in doc:
        doc["potential_found"]["note"] = ("legacy block from ops/size_json.py, board key up_found_not_downloaded_*: only rows in to_download or needs_access with no stage row. estimates.potential is the one to quote: "
                                          "all found rows and all checked rows except deferred scans, from the same acquire est_items; the two overlap and are not additive")
    doc["estimates"]["potential"]["note"] = "the potential number to quote; potential_found is the older, narrower count (see its note)"
    tmp = ROOT / "SIZE.json.tmp"
    tmp.write_text(json.dumps(doc, indent=1) + "\n")
    tmp.replace(ROOT / "SIZE.json")
    with open(ROOT / "SIZE_HISTORY.jsonl", "a") as f:
        f.write(json.dumps({"at": now, "built": built_lines, "converted": conv_pages, "bytes_on_disk": disk_bytes, "by_state": doc["by_state"]["source"]}) + "\n")
    print(now, "built", built_lines, "lines | converted", conv_pages, "pages in", in_pool_rows, "rows, files", conv_files, "| by_state", doc["by_state"]["source"], "sum", sum(doc["by_state"]["source"].values()), "ledger rows", len(funnel))
    print("dropped", doc["dropped"], "| potential", doc["estimates"]["potential"], "| scan_items", doc["other_units"]["scan_items"])
    print("bytes_on_disk", disk_bytes, "folders", doc["bytes_on_disk"]["folders"], "| shared", [(s["folder"], len(s.get("overlaps_older_dirs", []))) for s in shared], "| orphans", {k: len(v) for k, v in orphans.items()}, "| writer_mismatch", len(mismatch))


if __name__ == "__main__":
    main()
