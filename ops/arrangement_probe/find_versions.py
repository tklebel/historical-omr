"""Arrangement-leak probe, step 1 (ledger T64): eval works and their candidate other versions in the PDMX one-part pool.

Eval works: the 180 OLiMPiC-scanned songs of data/eval/olimpic-scanned/manifest.jsonl (tuning 100, confirm 80), the 10 works of
openscore-lieder-camera and the 7 of openscore-quartets-camera (eval/eval_works.jsonl). All 197 are searched; SAMPLE RULE: the order in which
versions are rendered and the cap of 3 versions per work is md5(f"0{work id}{mxl}") (seed 0), nothing else is chosen.
Pool: ops/render_lines.select_scores copied WITHOUT the deduplication filter (the 182,845 one-part scores of D-2026-11-10-e); rows
dropped by the eval work key (ops/render_lines.eval_keys) are kept in the output with wk_excluded=1, because that is rule 4 of the chain.
Match: composer surname (firewall.keys.surname) is a word of PDMX composer_name / artist_name / title, and the folded title shares words
with the eval title (difflib ratio >= 0.6 on the bare title or all distinctive words contained). Evidence columns for reading by hand.
Output: ops/arrangement_probe/out/candidates.tsv, pool_counts.json (read-only on all inputs).
"""
import csv
import difflib
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ops"))
sys.path.insert(0, str(ROOT / "train"))
from firewall.keys import CATALOGUE, GENERIC_TITLE_WORDS, ARRANGEMENT_WORDS, _fold, surname, work_keys  # noqa: E402
from eval.ingest_calibration_olimpic import eval_works, song_meta  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
PDMX = ROOT / "data/raw/zenodo.org/15571083@r4"
csv.field_size_limit(1 << 30)


def md5int(s):
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


def bare(title):
    t = _fold(title)
    for pat, _ in CATALOGUE:
        t = re.sub(pat, " ", t)
    return " ".join(w for w in re.findall(r"[a-z]+", t) if w not in ARRANGEMENT_WORDS)


def distinctive(title):
    return {w for w in bare(title).split() if len(w) > 2 and w not in GENERIC_TITLE_WORDS}


def eval_work_list():
    works = []
    meta = song_meta(ROOT / "data/raw/github.com/OpenScore__Lieder@38c5db510224")
    seen = {}
    for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl"):
        r = json.loads(l)
        seen.setdefault(r["song"], r["tier"])
    for sid, tier in seen.items():
        m = meta[sid]
        song = re.sub(r"^\d+\s+", "", m["title"].split(",")[-1].strip()) if "," in m["title"] else m["title"]
        works.append({"id": f"olimpic:{sid}", "group": f"olimpic-{tier}", "composer": m["composer"], "titles": [song]})
    rows = [json.loads(l) for l in open(ROOT / "eval/eval_works.jsonl")]
    for es in ("openscore-lieder-camera", "openscore-quartets-camera"):
        by = defaultdict(set)
        for r in rows:
            if r["eval_set"] == es:
                by[(r["composer"], r["firewall_title"])].add(r.get("movement") or "")
        for (c, t), mv in sorted(by.items()):
            works.append({"id": f"{es}:{t}", "group": es, "composer": c, "titles": [t] + [m for m in mv if m]})
    for r in rows:
        pass
    by = defaultdict(set)
    for r in rows:
        if r["eval_set"] == "collabscore":
            by[r["composer"]].add(r["firewall_title"].strip("[]"))
    for c, ts in sorted(by.items()):
        for t in sorted(ts):
            works.append({"id": f"collabscore:{c}:{t}", "group": "collabscore", "composer": c, "titles": [t]})
    return works


def read_pool():
    from render_lines import eval_keys  # noqa: E402  (imports the builder, read-only)
    ev = eval_keys()
    rows, c = [], Counter()
    for r in csv.DictReader(open(PDMX / "PDMX.csv", newline="")):
        c["pdmx_rows"] += 1
        if r["n_tracks"] != "1":
            continue
        c["tracks_ok"] += 1
        if r["license_conflict"] != "False" or r["subset:all_valid"] != "True":
            c["dropped_license_or_invalid"] += 1
            continue
        wk = set()
        for title in {r["title"], r["song_name"]} - {"", "NA"}:
            wk |= work_keys({"composer": r["composer_name"] or r["artist_name"], "title": title})
        r["wk_excluded"] = int(bool(wk & ev))
        c["excluded_eval_work"] += r["wk_excluded"]
        c["pool_no_dedup_after_wk"] += 1 - r["wk_excluded"]
        c["dedup_flag_true_in_pool"] += (r["subset:deduplicated"] == "True") and not r["wk_excluded"]
        rows.append(r)
    return rows, c


def main():
    OUT.mkdir(exist_ok=True)
    works = eval_work_list()
    rows, c = read_pool()
    (OUT / "pool_counts.json").write_text(json.dumps(dict(c), indent=1))
    print(json.dumps(dict(c)))
    by_word = defaultdict(list)
    for r in rows:
        txt = " ".join([r["composer_name"], r["artist_name"], r["title"], r["song_name"]])
        for w in set(re.findall(r"[a-z]+", _fold(txt))):
            by_word[w].append(r)
    for r in rows:
        r["_pw"] = set(bare(r["title"] + " " + r["song_name"]).split())
    out = []
    for w in works:
        sn = surname(w["composer"])
        cands = {}
        for r in by_word.get(sn, []) if sn else []:
            ptitles = [t for t in {r["title"], r["song_name"]} if t not in ("", "NA")]
            best = 0.0
            for et in w["titles"]:
                eb, ed = bare(et), distinctive(et)
                for pt in ptitles:
                    pb = bare(re.split(r"\s+-\s+", pt)[0])
                    s = difflib.SequenceMatcher(None, eb, pb).ratio() if eb and pb else 0
                    if ed and ed <= set(pb.split()):
                        s = max(s, 0.9)
                    best = max(best, s)
            if best >= 0.75:
                cands[r["mxl"]] = (best, r)
        ed_all = [distinctive(t) for t in w["titles"]]
        for r in rows:   # second pass: title only (>= 3 distinctive words all in the PDMX title, composer field empty or different), flagged by ratio 0.5
            if r["mxl"] in cands or r["composer_name"] not in ("", "NA") and r["artist_name"] not in ("", "NA") and sn in _fold(r["composer_name"] + r["artist_name"] + r["title"]):
                continue
            pw = r["_pw"]
            if any(len(ed) >= 3 and ed <= pw for ed in ed_all):
                cands[r["mxl"]] = (0.5, r)
        for mxl, (s, r) in cands.items():
            out.append([w["id"], w["group"], w["composer"], " | ".join(w["titles"]), f"{s:.2f}", r["title"], r["song_name"], r["composer_name"], r["artist_name"],
                        r["song_length.bars"], r["n_notes"], r["subset:deduplicated"], r["wk_excluded"], r["mxl"].lstrip("./"),
                        md5int(f"0{w['id']}{r['mxl']}") % 10**8])
    hdr = ["work", "group", "eval_composer", "eval_titles", "ratio", "pdmx_title", "pdmx_song_name", "pdmx_composer", "pdmx_artist", "bars", "notes",
           "dedup_flag", "wk_excluded", "mxl", "seed_rank"]
    tmp = OUT / ".candidates.tsv.tmp"
    with open(tmp, "w", newline="") as f:
        wr = csv.writer(f, delimiter="\t")
        wr.writerow(hdr)
        wr.writerows(sorted(out, key=lambda x: (x[0], -float(x[4]))))
    tmp.replace(OUT / "candidates.tsv")
    print(len(works), "works;", len(out), "candidate rows;", len({o[0] for o in out}), "works with a candidate")


if __name__ == "__main__":
    main()
