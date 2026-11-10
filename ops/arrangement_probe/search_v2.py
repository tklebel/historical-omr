"""Round 2 (2) and (4): title/composer search with the two search bugs fixed, and the barrier count.
Bug 1: firewall.keys.surname takes the last token of "Johannes Brahms (Op.49 No.4 1868)" = "1868". Probe-side surname2: drop parenthesised text and every token with a digit, "Last, First" -> Last,
  else the last alphabetic token, then firewall.keys.surname on the cleaned string (canonical spellings kept).
Bug 2: the eval keys of an OLiMPiC song use the SET title ("Op.52"); the PDMX title is "Ave Maria". Each OLiMPiC work's titles are replaced by its song name from the OpenScore path (round 1 mis-split titles that contain commas) plus 'name' of data/raw/git/olimpic-icdar24/app/datasets/splits/data/{train,dev,test}_scores.yaml,
  the song part of the OpenScore path, and for the camera sets the movement names of eval/eval_works.jsonl.
Candidate = pool score (182,842, no dedup, after the work key) whose composer (composer_name, artist_name or the title text) has the work's surname AND whose title matches an alias (bare-title difflib ratio >= 0.75, or
  every distinctive word of the alias in the title).
Barrier B1 = candidate by composer + alias title. Barrier B2 = work_keys (firewall) of the row with the cleaned composer meets an eval key (what the old filter does with the surname bug fixed).
Output out/candidates2.tsv (every candidate with evidence columns), out/barrier.json, out/barrier_sample.tsv (30 seeded drops)."""
import csv, hashlib, json, re, sys, collections
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
for p in (ROOT, ROOT / "ops", ROOT / "train", ROOT / "ops/arrangement_probe"): sys.path.insert(0, str(p))
import difflib
from firewall.keys import surname, work_keys, _fold
from find_versions import eval_work_list, read_pool, bare, distinctive
SPL = ROOT / "data/raw/git/olimpic-icdar24/app/datasets/splits/data"


def surname2(c: str) -> str:
    c = re.sub(r"\([^)]*\)", " ", c or "")
    c = " ".join(t for t in c.split() if not re.search(r"\d", t))
    if "," in c:
        c = c.split(",")[0]
    toks = [t for t in re.findall(r"[^\W\d_]+", c)]
    return surname(" ".join(toks[-1:])) if toks else ""


def works_with_aliases():
    names = {}
    for f in ("train", "dev", "test"):
        for k, v in yaml.safe_load(open(SPL / f"{f}_scores.yaml")).items():
            names[str(k)] = v["name"]
    paths = {str(k): v["path"] for k, v in yaml.safe_load(open(ROOT / "data/raw/github.com/OpenScore__Lieder@38c5db510224/data/scores.yaml")).items()}
    out = []
    for w in eval_work_list():
        if w["id"].startswith("olimpic:"):
            sid = w["id"].split(":")[1]
            song = re.sub(r"^\d+\s+", "", paths[sid].split("/")[-1].replace("_", " ").strip())   # round 1 split the title on commas: "07 The Mermaid's Song, Hob.XXVIa25" gave "Hob.XXVIa25"
            titles = [t.replace("’", "'") for t in [song] + ([names[sid]] if sid in names and names[sid] != song else [])]   # curly apostrophe: _fold drops it, an ASCII one becomes a space
            titles += [x for t in titles for x in re.findall(r"\(([^)]+)\)", t) + [t.split(",")[0]]]   # "Ellens Gesang III, D.839 (Ave Maria)" is also "Ave Maria" and "Ellens Gesang III"
            w = {**w, "titles": list(dict.fromkeys(titles))}
        out.append(w)
    return out


def md5int(s): return int(hashlib.md5(s.encode()).hexdigest(), 16)


def main():
    from render_lines import eval_keys
    ev = eval_keys()
    works = works_with_aliases()
    rows, _ = read_pool()
    rows = [r for r in rows if not r["wk_excluded"]]
    print(len(rows), "pool scores;", sum(r["subset:deduplicated"] == "True" for r in rows), "in the dedup pool", flush=True)
    for r in rows:
        r["_sn"] = {surname2(r["composer_name"]), surname2(r["artist_name"])} - {""}
        r["_tw"] = set(re.findall(r"[a-z]+", _fold((r["title"] + " " + r["song_name"]).replace("’", "'"))))
        r["_pt"] = [bare(re.split(r"\s+-\s+", t.replace("’", "'"))[0]) for t in {r["title"], r["song_name"]} if t not in ("", "NA")]
    by_sn = collections.defaultdict(list)   # index by composer-field/title token and by its 5-letter prefix ("Franz SchubertArr. Robert W. Hudson" has the token "schubertarr")
    for r in rows:
        r["_ct"] = set(re.findall(r"[a-z]+", _fold(" ".join([r["composer_name"], r["artist_name"], r["title"], r["song_name"]]).replace("’", "'"))))
        for t in r["_ct"]:
            by_sn[t].append(r); by_sn["^" + t[:5]].append(r)
    cand = {}
    for w in works:
        sn = surname2(w["composer"])
        if not sn: continue
        for r in {id(x): x for x in by_sn.get(sn, []) + by_sn.get("^" + sn[:5], [])}.values():
            if not any(t == sn or (len(sn) >= 5 and t.startswith(sn)) for t in r["_ct"]):
                continue
            best = 0.0
            for et in w["titles"]:
                eb, ed = bare(et), distinctive(et)
                for pb in r["_pt"]:
                    s = difflib.SequenceMatcher(None, eb, pb).ratio() if eb and pb else 0
                    if ed and ed <= set(pb.split()): s = max(s, 0.9)
                    best = max(best, s)
            if best >= 0.75:
                cand.setdefault(r["mxl"], []).append((w["id"], round(best, 2), r))
    b2 = set()
    for r in rows:
        comp = " ".join(sorted(r["_sn"])) and (r["composer_name"] if surname2(r["composer_name"]) else r["artist_name"])
        keys = set()
        for t in {r["title"], r["song_name"]} - {"", "NA"}:
            keys |= work_keys({"composer": re.sub(r"\([^)]*\)", " ", comp), "title": t})
        if keys & ev: b2.add(r["mxl"])
    with open(OUT / "candidates2.tsv", "w", newline="") as f:
        wr = csv.writer(f, delimiter="\t")
        wr.writerow(["mxl", "work", "ratio", "pdmx_title", "pdmx_song_name", "pdmx_composer", "pdmx_artist", "bars", "notes", "dedup"])
        for m, lst in sorted(cand.items()):
            for wid, s, r in lst:
                wr.writerow([m.lstrip("./"), wid, s, r["title"], r["song_name"], r["composer_name"], r["artist_name"], r["song_length.bars"], r["n_notes"], r["subset:deduplicated"]])
    drops = set(cand) | b2
    dd = {r["mxl"] for r in rows if r["subset:deduplicated"] == "True"}
    res = {"pool": len(rows), "dedup_pool": len(dd), "B1_composer_and_alias_title": len(cand), "B1_in_dedup": len(set(cand) & dd), "B2_work_keys_fixed_surname": len(b2), "B2_in_dedup": len(b2 & dd),
           "union": len(drops), "union_in_dedup": len(drops & dd), "works_with_a_candidate": len({w for l in cand.values() for w, _, _ in l})}
    (OUT / "barrier.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res))
    byid = {r["mxl"]: r for r in rows}
    smp = sorted(drops, key=lambda m: md5int("0barrier" + m))[:30]
    with open(OUT / "barrier_sample.tsv", "w") as f:
        f.write("mxl\tby\tpdmx_title\tcomposer\tmatched_work\n")
        for m in smp:
            r = byid[m]
            f.write(f"{m.lstrip('./')}\t{'B1' if m in cand else ''}{'B2' if m in b2 else ''}\t{r['title'][:50]}\t{r['composer_name'][:30]}\t{(cand[m][0][0] if m in cand else '')[:60]}\n")


main()
