"""Writes FUNNEL_COMPLETENESS.json (T96): counts per funnel state, non-terminal candidates, catalogues enumerated and unreached.
Candidates: data/sweep/funnel.tsv.acquire.tsv (one row per candidate, state) + stage rows of data/sweep/funnel_stage.tsv (last row per id wins; a row counts only
if its evidence path exists, as in ops/funnel_counts.py). Catalogues: ops/catalogues.tsv (hand-kept, one row per catalogue, evidence_path must exist).
non_terminal = candidates in found / checked / downloaded with no retry_after in the future (a past date is not a date). Exit 1 when non_terminal > 0 or a catalogue row
is 'unreached' without a why or a queued grid. usage: python ops/funnel_completeness.py"""
import csv
import collections
import datetime
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
now = datetime.datetime.now(datetime.timezone.utc)
cands = {r["id"]: r for r in csv.DictReader(open(root / "data/sweep/funnel.tsv.acquire.tsv"), delimiter="\t")}
stage = {}
for r in csv.DictReader(open(root / "data/sweep/funnel_stage.tsv"), delimiter="\t"):
    assert r["id"] in cands, r
    ev = root / r["evidence"]
    if ev.exists() or (root / "data/quarantine" / ev.name).exists():
        stage[r["id"]] = r["stage"]
BEFORE_DATASET = {"to_verify": "checked", "cleared": "checked", "retry": "checked", "needs_access": "checked"}


def state(i, r):
    s = r["state"]
    if s == "to_download":
        return stage.get(i, "found")                    # to_download with no stage evidence = not even downloaded
    if i in stage and s.startswith("rejected:") is False and s in ("cleared", "duplicate"):
        return stage[i]
    return BEFORE_DATASET.get(s, s)


def future(date: str) -> bool:
    try:
        return datetime.datetime.fromisoformat(date.replace("Z", "+00:00").replace(" ", "T")).replace(tzinfo=datetime.timezone.utc) > now
    except ValueError:
        return False


rows = {i: state(i, r) for i, r in cands.items()}
counts = dict(collections.Counter(rows.values()))
non_terminal = sorted(i for i, s in rows.items() if s in ("found", "checked", "downloaded") and not future(cands[i]["retry_after"]))
cat = []
cf = root / "ops/catalogues.tsv"
if cf.exists():
    cat = list(csv.DictReader(open(cf), delimiter="\t"))
    for c in cat:
        assert (root / c["evidence_path"]).exists() or c["status"] == "unreached", c
def closed(c):
    """T97: a catalogue is closed when enumerated or counted with its total read from a fetched page (total_source is a URL), refused by robots, unreachable with a retry date in 'retry_after',
    or searched with no total and a stated reason (no_total_stated with a note in 'how'). Everything else (unreached, partial without a fetched total) is a gap."""
    st, url = c["status"], c.get("total_source", "")
    if st == "enumerated":   # listed item by item: share listed against the total the listing itself reported
        return float(c["share_enumerated"] or 0) >= 0.99
    if st in ("enumerated", "counted") or (st == "partial" and url.startswith("http") and c["entries_total_known"].isdigit()):
        return url.startswith("http") and c["entries_total_known"].isdigit()
    if st == "refused_robots":
        return True
    if st == "unreachable":
        return bool(c.get("retry_after"))
    return st == "no_total_stated" and len(c.get("how", "")) > 40


gaps = [c for c in cat if not closed(c)]
unreached = [c for c in cat if c["status"] != "enumerated"]
bad = [c["name"] for c in unreached if not c.get("why_unreached") and not c.get("grid")]
out = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "candidates": len(cands), "counts_per_state": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
       "non_terminal": len(non_terminal), "non_terminal_ids": non_terminal,
       "catalogs_enumerated": [c for c in cat if c["status"] == "enumerated"],
       "catalogs_n": len(cat), "catalogs_enumerated_n": sum(c["status"] == "enumerated" for c in cat),
       "catalogs_by_status": dict(__import__("collections").Counter(c["status"] for c in cat)),
       "walled_needs_ruggero": [{"name": c["name"], "why": c["why_unreached"]} for c in cat if c["status"] == "refused_robots" and c["why_unreached"].startswith("anti-bot wall")],   # terminal: a page 403 wall, stays shut
       "gaps_open": len(gaps), "gaps_open_by_status": dict(__import__("collections").Counter(c["status"] for c in gaps)), "gap_names": [c["name"] for c in gaps],
       "unreached": unreached, "unreached_without_reason_or_grid": bad}
import subprocess as _sp, sys as _sys
_sp.run([_sys.executable, str(root / "ops/funnel_lanes.py")], check=True, stdout=_sp.DEVNULL)
_L = json.loads((root / "data/sweep/funnel_lanes_summary.json").read_text())
out["lanes"] = {"funnel_rows": sum(1 for _ in open(root / "data/sweep/funnel_lanes.tsv")) - 1, "walled_hosts": _L["walled_hosts"], "catalogues": _L["catalogues"], "catalogue_cc_lane": _L["catalogue_cc_lane"], "catalogue_live_lane": _L["catalogue_live_lane"]}
out["statement"] = (f"{out['catalogs_enumerated_n']} of {out['catalogs_n']} catalogues are fully enumerated, {out['gaps_open']} gaps are open, {out['non_terminal']} non-terminal candidate rows. "
    + ("Not all sources are collected: no claim of completeness is made." if out["non_terminal"] or out["catalogs_enumerated_n"] < out["catalogs_n"] else "All catalogues enumerated and no non-terminal rows."))
tmp = root / "FUNNEL_COMPLETENESS.json.tmp"
tmp.write_text(json.dumps(out, indent=1))
tmp.replace(root / "FUNNEL_COMPLETENESS.json")
print(json.dumps({k: out[k] for k in ("candidates", "counts_per_state", "non_terminal", "catalogs_n", "catalogs_enumerated_n")}))
sys.exit(0 if not non_terminal and not bad and cat and not gaps else 1)
