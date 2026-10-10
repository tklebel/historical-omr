"""Build registry/places.jsonl: one row per place (host) that holds digitised notated music, merged from every
discovery input, with the best status and page estimate known so far and where each came from.

Inputs, strongest evidence first:
  registry/sweep/measured*.jsonl   counts we queried from the live API (count x median pages per item)
  registry/sources/*.yaml          full download recipes (laptop + artemis)
  registry/sweep/candidates.jsonl  drafted rows from the systematic sweep (b1-b6); their page numbers are kept as
                                   draft_est_pages only, never counted: many are whole-library totals or guesses
  handoff/registry/group_*.jsonl, handoff/sources_checked.jsonl   laptop discovery lists
  registry/sweep/rism_new_hosts.jsonl   hosts linked from RISM records (856$u), with their RISM source counts
  registry/sweep/resolved_prefixes.jsonl   resolver links (nbn-resolving, doi, handle ...) mapped to their holder
  registry/sweep/overrides.jsonl   corrections checked by hand; applied last, they overwrite

usage: python registry/build_places.py   -> registry/places.jsonl + a summary line
"""
import glob
import json
from pathlib import Path
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
SWEEP = ROOT / "registry" / "sweep"
RESOLVERS = ("nbn-resolving", "purl.org", "doi.org", "handle.net", "resolver.obvsg.at", "permalink.obvsg.at",
             "permalink.snl.ch", "ark.", "urn.ub.")
SHARED_HOSTS = ("huggingface.co", "github.com", "zenodo.org", "gitlab.com", "arxiv.org")
SMALL_RISM = 10   # a host that only RISM knows, linked from fewer sources than this, is too small to matter


def host(url: str) -> str:
    url = (url or "").strip()
    return urlsplit(url if "://" in url else "https://" + url).netloc.lower().removeprefix("www.")


def jsonl(path) -> list[dict]:
    out = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


def pages(v):
    """Integer page estimate, or None when a drafted row put prose or a range there."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    if isinstance(v, str) and v.replace(",", "").strip().isdigit():
        return int(v.replace(",", ""))
    return None


places: dict[str, dict] = {}


def add(h: str, origin: str, **fields):
    if not h:
        return
    p = places.setdefault(h, {"host": h, "origins": []})
    if origin not in p["origins"]:
        p["origins"].append(origin)
    for k, v in fields.items():
        if v not in (None, "", "unknown") and p.get(k) in (None, "", "unknown"):
            p[k] = v


# strongest first, because add() never overwrites a filled field
for f in sorted(glob.glob(str(SWEEP / "measured*.jsonl"))):
    for r in jsonl(f):
        if r.get("est_pages") is not None:
            add(host(r.get("host") or r.get("query_url")), "measured", name=r.get("name"), status=r.get("status"),
                status_reason=r.get("status_reason"), est_pages=r["est_pages"], est_basis=r.get("est_method"),
                count_items=r.get("count_items"), count_date=r.get("count_query_date"), measured=True)
        else:
            add(host(r.get("host") or r.get("query_url")), "measured", name=r.get("name"), status=r.get("status"),
                status_reason=r.get("status_reason"), count_pending=r.get("est_method") or r.get("notes"))
for f in sorted(glob.glob(str(ROOT / "registry" / "sources" / "*.yaml"))):
    y = yaml.safe_load(open(f))
    en = y.get("enumerate") or {}
    walled = y.get("walled")
    add(host(y.get("url")), "recipe", name=y.get("name"), row_file=str(Path(f).relative_to(ROOT)),
        status="walled" if walled else "usable_now", status_reason=walled or "download recipe written",
        count_items=en.get("count_measured"), count_date=en.get("count_query_date"))
for r in jsonl(SWEEP / "candidates.jsonl"):
    add(r["host"], "sweep:" + r["batch"], name=r.get("name"), url=r.get("url"), kind=r.get("kind"), country=r.get("country"),
        content=r.get("content"), status=r.get("status"), status_reason=r.get("status_reason"),
        draft_est_pages=r.get("est_pages"), draft_est_basis=r.get("est_basis"))
for f in sorted(glob.glob(str(ROOT / "handoff" / "registry" / "group_*.jsonl"))) + [ROOT / "handoff" / "sources_checked.jsonl"]:
    for r in jsonl(f):
        add(host(r.get("url")), "laptop:" + Path(f).stem, name=r.get("name"), url=r.get("url"), kind=r.get("kind"),
            country=r.get("country"), notation=r.get("notation"),
            laptop_est_items=r.get("est_items"))
for r in jsonl(SWEEP / "rism_new_hosts.jsonl"):
    if any(k in r["host"] for k in RESOLVERS):
        continue
    add(r["host"].removeprefix("www."), "rism", rism_sources=r["sources"], url=r["examples"][0])
if (SWEEP / "resolved_prefixes.jsonl").exists():
    for r in jsonl(SWEEP / "resolved_prefixes.jsonl"):
        if r.get("holder_host"):
            h = r["holder_host"].removeprefix("www.")
            p = places.get(h)
            add(h, "rism-resolver", name=r.get("holder_name"), url=r.get("final_url"))
            places[h]["rism_sources"] = places[h].get("rism_sources", 0) + r["sources"]

# RISM lower bound: each holding library's digitised RISM sources x their median extent (300 field), credited to the
# library's main scan host; used only where the place has no measured count. Never double counted: one host per library.
rism_holders = SWEEP / "rism_holders.jsonl"
rism_pages: dict[str, int] = {}
for r in jsonl(rism_holders) if rism_holders.exists() else []:
    if r.get("est_pages") and r["hosts"]:
        h = next(iter(r["hosts"]))
        rism_pages[h] = rism_pages.get(h, 0) + r["est_pages"]
for h, n in rism_pages.items():
    p = places.get(h)
    if p is not None and p.get("est_pages") is None and p.get("status") != "not_worth":
        p["est_pages"] = n
        p["est_basis"] = "lower bound from RISM: digitised RISM sources of the libraries whose scans are here x median extent in their RISM records (registry/rism_holders.py)"
        p["count_from_rism"] = True

# corrections checked by hand overwrite everything above
if (SWEEP / "overrides.jsonl").exists():
    for r in jsonl(SWEEP / "overrides.jsonl"):
        add(r["host"], "override")
        places[r["host"]].update({k: v for k, v in r.items() if k != "host"})

# ground truth (registry/sweep/ground_truth.jsonl): pages of REAL scans that already have a symbolic transcription.
# exact_scan = transcribed from / aligned to that very scan (training-grade); same_work_other_edition = same piece from
# another source (weaker). Rendered images (synthetic_render) are not scans: listed per place, never in page totals.
gt_file = SWEEP / "ground_truth.jsonl"
for r in jsonl(gt_file) if gt_file.exists() else []:
    h = host(r["host"])
    if h in SHARED_HOSTS:   # one place per dataset repo, not one for all of huggingface.co
        h = h + "/" + "/".join(urlsplit(r.get("url") or "https://" + r["host"]).path.strip("/").split("/")[:3])
    add(h, "ground_truth", name=r.get("name"), url=r.get("url"), status="needs_access" if r.get("access") in ("gated", "on_request", "none") else
        "usable_now" if r.get("access") == "open" else None)
    p = places[h]
    if p.get("status") == "not_worth" and r.get("real_scan") and r.get("match") == "exact_scan":
        p["status"] = "usable_now" if r.get("access") == "open" else "needs_access"
        p["status_reason"] = f"real scans with exact ground truth ({r.get('name')}); was not_worth as a scan host"
    p.setdefault("ground_truth", []).append({k: r.get(k) for k in ("name", "gt_format", "gt_source", "alignment", "match",
                                                                    "real_scan", "pages", "notation", "licence", "access")})
    if r.get("real_scan") and r.get("pages") and r.get("match") in ("exact_scan", "same_work_other_edition"):
        key = "gt_exact_pages" if r["match"] == "exact_scan" else "gt_other_edition_pages"
        p[key] = p.get(key, 0) + int(r["pages"])

for p in places.values():
    gt = (p.get("gt_exact_pages") or 0) + (p.get("gt_other_edition_pages") or 0)
    if gt and (p.get("est_pages") or 0) < gt:   # a dataset place: its own GT pages are its page count
        p["est_pages"], p["est_basis"] = gt, p.get("est_basis") or "pages with ground truth (registry/sweep/ground_truth.jsonl)"
    if p.get("est_pages") is not None:
        p["scan_only_pages"] = p["est_pages"] - gt

for p in places.values():
    if p.get("status") is None and p["origins"] == ["rism"] and p.get("rism_sources", 0) < SMALL_RISM:
        p["status"] = "not_worth"
        p["status_reason"] = f"only {p['rism_sources']} RISM source records link here (< {SMALL_RISM}); too small to set up"
    p["counted"] = p.get("est_pages") is not None

rows = sorted(places.values(), key=lambda p: (-(p.get("est_pages") or 0), p["host"]))
(ROOT / "registry" / "places.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows))
additive = [r for r in rows if not r.get("not_additive")]
summary = {"a_pages_with_exact_ground_truth_by_status": {s: sum(r.get("gt_exact_pages") or 0 for r in additive if r.get("status") == s)
                                                        for s in ("usable_now", "needs_access", "walled")},
           "a2_pages_with_other_edition_ground_truth_by_status": {s: sum(r.get("gt_other_edition_pages") or 0 for r in additive if r.get("status") == s)
                                                                 for s in ("usable_now", "needs_access", "walled")},
           "b_scan_only_pages_by_status": {s: sum(r.get("scan_only_pages") or 0 for r in additive if r.get("status") == s)
                                           for s in ("usable_now", "needs_access", "walled")},
           "places": len(rows), "with_status": sum(1 for r in rows if r.get("status")),
           "counted": sum(r["counted"] for r in rows),
           "est_pages_total_additive": sum(r.get("est_pages") or 0 for r in rows if not r.get("not_additive")),
           "est_pages_additive_by_status": {s: sum(r.get("est_pages") or 0 for r in rows if r.get("status") == s and not r.get("not_additive"))
                                            for s in ("usable_now", "needs_access", "walled", "not_worth")},
           "by_status": {s: sum(1 for r in rows if r.get("status") == s) for s in
                         ("usable_now", "needs_access", "walled", "not_worth", None)}}
print(json.dumps(summary))
