"""Evidence tables for a cold reader (Manager item 3): (a) 13 title-found versions, (b) 27 melody-found versions, (c) 15 barrier drops. One row per item with the pool path and the evidence files.
Reads out/versions_hand_r2.tsv (verdict and reason), out/candidates2.tsv (title search rows), out/melody_top100_evidence.tsv, out/barrier_sample.tsv and the extracted scores in out/raw. Writes out/evidence_tables.md."""
import csv, zipfile, io, json
import xml.etree.ElementTree as ET
from pathlib import Path
O = Path(__file__).resolve().parent / "out"
rd = lambda f: list(csv.DictReader(open(O / f), delimiter="\t"))
hand = {r["mxl"]: r for r in rd("versions_hand_r2.tsv")}
cand = {}
for r in rd("candidates2.tsv"): cand.setdefault(r["mxl"], r["work"])
top = {r["mxl"]: r for r in rd("melody_top100_evidence.tsv")}
raw = lambda m: O / "raw" / m


def key_time(m):
    p = raw(m)
    if not p.exists(): return "?", "?"
    with zipfile.ZipFile(p) as z:
        root = ET.fromstring(z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml"))))
    k, t = root.find(".//key/fifths"), root.find(".//time")
    return (k.text if k is not None else "none"), ((t.findtext("beats") + "/" + t.findtext("beat-type")) if t is not None else "none")


def row(m, work, h, how):
    k, t = key_time(m)
    return f"| {work} | `{m}` | {h['title']} | {h['composer']} | {h['bars']} | {k} sharps, {t} | {h['verdict']}: {h['reason']} | {how} |"
HDR = "| eval work | pool score (path in mxl.tar.gz) | PDMX title | PDMX composer | bars | key, time | hand verdict and why | evidence files |\n|---|---|---|---|---|---|---|---|\n"
L = ["#### (a) 13 title-found versions (verdict 'version' where the title search found the score)\n", HDR]
a = [m for m, h in hand.items() if h["verdict"] == "version" and "title" in h["found_by"]]
for m in a: L.append(row(m, cand[m], hand[m], "out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/" + m))
L.append(f"\n{len(a)} rows. The title search also returned one false match, discarded: " + "; ".join(f"`{m}` {h['title']} ({h['reason']})" for m, h in hand.items() if h["verdict"] == "discard" and h["found_by"] == "title") + ".\n")
L += ["\n#### (b) 27 melody-found versions (23 are the God Save the King tune copies, marked GSK; the 4 others are also in table (a))\n", HDR.replace("evidence files", "evidence files (longest shared interval run is in the verdict text)")]
b = [m for m, h in hand.items() if h["verdict"] == "version" and "melody" in h["found_by"]]
for m in b:
    t = top[m]; w = t["eval_work"]
    L.append(row(m, ("GSK " if "god save" in w.lower() else "") + w, hand[m], f"out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank {t['n']}), out/melody_hits.tsv, score copy out/raw/{m}"))
L.append(f"\n{len(b)} rows, {sum('god save' in top[m]['eval_work'].lower() for m in b)} GSK.\n")
verdict = lambda title: "FALSE drop: other quartet (Rasumovsky Op.59 No.1; the eval work is Op.18 No.1)" if "Rasumovsky" in title else ("FALSE drop: Schwanengesang No.4 Serenade, the eval song is Die Stadt (same set)" if "Swan Song" in title else "true version (title and composer name the eval work; see tables (a)/(b) for key and bars)")
L += ["\n#### (c) 15 barrier drops\n", "| pool score (path in mxl.tar.gz) | rule | PDMX title | composer | matched eval work | hand check | evidence files |\n|---|---|---|---|---|---|---|\n"]
n = 0
for r in rd("barrier_sample.tsv"):
    n += 1
    L.append(f"| `{r['mxl']}` | {r['by']} | {r['pdmx_title']} | {r['composer']} | {r['matched_work'] or '(work key B2)'} | {verdict(r['pdmx_title'])} | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |")
L.append(f"\n{n} rows.\n")
(O / "evidence_tables.md").write_text("\n".join(L)); print("\n".join(L))
