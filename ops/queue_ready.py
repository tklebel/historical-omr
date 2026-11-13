"""queue_ready.tsv: the ready list of catalogues for the crawl scheduler (CRAWL_RESILIENCE_SPEC section 4), derived from ops/catalogues.tsv.
Ready = a catalogue with an accepted listing spec not yet listed, partial/counted/unreached rows needing a swarm cell, and unreachable rows whose retry_after has passed.
usage: python ops/queue_ready.py [--streams 6]   writes ops/queue_ready.tsv (host, state, items_left_est, why); exit 0 when ready >= 2 x streams, exit 4 when a refill is needed:
the refill is `pi-grid.py add data/sweep/catalogue-complete-1113 <cells>` for the unreached rows plus ops/ingest_complete.py; "exhausted" is declared only with the denominator
(catalogues searched, entries seen) written from FUNNEL_COMPLETENESS.json."""
import csv, datetime, json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
streams = int(sys.argv[sys.argv.index("--streams") + 1]) if "--streams" in sys.argv else 6
TOK_PER_ITEM = 300   # assumption, not measured: one listing entry (title, composer, id, link) is about 300 Qwen tokens; used only to rank the refill list
today = datetime.date.today().isoformat()
rows = list(csv.DictReader(open(R / "ops/catalogues.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01"))
out = []
for r in rows:
    tot = int(r["entries_total_known"].replace(",", "")) if r["entries_total_known"].replace(",", "").isdigit() else 0
    seen = int(r["entries_seen"]) if r["entries_seen"].isdigit() else 0
    st = r["status"]
    if st in ("partial", "counted"):
        out.append((r["name"], st, max(0, tot - seen), "listing not complete"))
    elif st == "unreached":
        out.append((r["name"], st, tot, r["why_unreached"][:80]))
    elif st == "unreachable" and r["retry_after"] and r["retry_after"] <= today:
        out.append((r["name"], "retry_due", tot, f"retry_after {r['retry_after']}"))
out.sort(key=lambda x: -x[2])
with open(R / "ops/queue_ready.tsv", "w") as f:
    f.write("host\tstate\titems_left_est\test_tokens\twhy\n")
    for x in out: f.write("\t".join(map(str, (*x[:3], x[2] * TOK_PER_ITEM, x[3]))) + "\n")
fc = json.load(open(R / "FUNNEL_COMPLETENESS.json"))
print(f"ready {len(out)} (need {2 * streams}); denominator: {fc['catalogs_n']} catalogues, {fc['catalogs_enumerated_n']} enumerated, gaps_open {fc['gaps_open']}")
sys.exit(0 if len(out) >= 2 * streams else 4)
