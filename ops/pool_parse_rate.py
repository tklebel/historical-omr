"""Parse rate of the page reader on a manifest of pool pages (T117). A page 'parsed' when at least one system was found, read, converted
and the joined page MusicXML loads with music21 (what musicdiff uses). Every other page is put in exactly one failure class.
usage: python ops/pool_parse_rate.py <manifest.jsonl> <systems.json> <systems.<run>.jsonl> <pred_dir> <out.json>   (run with the .venv python)"""
import json, sys
from collections import Counter
from pathlib import Path
man = [json.loads(l) for l in open(sys.argv[1])]
systems = json.load(open(sys.argv[2]))
reads = {}
for l in open(sys.argv[3]):
    r = json.loads(l); reads[r["key"]] = r
pred = Path(sys.argv[4])
from music21 import converter
rows = []
for m in man:
    pid = m["page_id"]; s = systems.get(pid)
    row = {"page_id": pid, "library": m["library"]}
    if s is None:
        row["class"] = "finder_not_run"
    elif s["status"] == "finder_failed":
        row["class"] = "finder_failed: " + s.get("error", "")[:60]
    elif not s["systems"]:
        row["class"] = "no_systems_found"
    else:
        n = len(s["systems"]); ks = [reads.get(f"{pid}#{k}") for k in range(n)]
        row["systems"] = n
        row["systems_hit_max_len"] = sum(1 for r in ks if r and r["hit_max_len"])
        x = pred / f"{pid}.musicxml"
        if not x.exists():
            row["class"] = "no_system_converted"
        else:
            try:
                converter.parse(str(x)); row["class"] = "parsed"
            except Exception as e:  # noqa: BLE001  the point of the check is to record what fails
                row["class"] = "joined_xml_not_loadable: " + type(e).__name__
    rows.append(row)
c = Counter(r["class"].split(":")[0] for r in rows)
out = {"n_pages": len(rows), "parsed": c["parsed"], "classes": dict(c),
       "parsed_pages_with_some_system_at_length_limit": sum(1 for r in rows if r["class"] == "parsed" and r.get("systems_hit_max_len")),
       "by_library": {lib: {"pages": sum(1 for r in rows if r["library"] == lib), "parsed": sum(1 for r in rows if r["library"] == lib and r["class"] == "parsed")} for lib in sorted({r["library"] for r in rows})},
       "systems_per_parsed_page_median": sorted(r["systems"] for r in rows if r["class"] == "parsed")[c["parsed"] // 2] if c["parsed"] else None,
       "rows": rows}
Path(sys.argv[5]).write_text(json.dumps(out, indent=1))
print({k: v for k, v in out.items() if k != "rows"})
