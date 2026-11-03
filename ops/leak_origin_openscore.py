"""Work-level (composer + title) origin check for the OLiMPiC eval/calibration pages (OpenScore Lieder songs, G6E 2026-11-03).

OLiMPiC answers have no header, so firewall/keys.py never had a work key for them. This script
  meta     builds data/firewall/olimpic_work_meta.tsv: every OLiMPiC scanned page song (MuseScore score id = OpenScore file lc<id>) with
           composer, set (edition/opus volume) and title read from the OpenScore Lieder repo tree (paths scores/<composer>/<set>/<title>/lc<id>.*),
           plus the 64 openscore-lieder-camera pages from eval/eval_works.jsonl. Needs the tree json: ops/probe.py
           "https://api.github.com/repos/OpenScore/Lieder/git/trees/main?recursive=1" --out TREE.json
  pdmx     matches those works against every row of PDMX.csv (title, song_name, composer_name, artist_name, MuseScore id)
  sources  matches them against the MusicXML headers and file names of data/converted/<id>/xml for the sources in a list file
  runs     the PDMX lines selected by the stage1b/1c runs (selection code of train/train_smt.py with leak_check.json.v1, as the runs used it,
           ids checked against data_ids_sha of the manifests), matched through their PDMX rows
Match types (strongest first): id (same MuseScore id), song_key (firewall.keys.work_keys of composer+title equal), phrase (whole title
phrase inside the candidate title and the composer surname anywhere in composer/artist/title), title_only (title phrase of >= 3 words,
no composer needed), set_key (work key of the set/opus volume equal). A candidate is only a candidate: the report classifies by reading.
usage: python ops/leak_origin_openscore.py meta TREE.json | pdmx OUT.jsonl | sources OUT.jsonl SRC_LIST | runs OUT.json
       extract OUT_DIR QM... (PDMX mxl of scores) | compare WORK_ID FILE... (symbolic comparison with the answers of a work)
"""
import ast
import csv
import io
import json
import random
import re
import sys
import zipfile
from hashlib import sha256
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import _fold, surname, work_keys  # noqa: E402

META_TSV = ROOT / "data/firewall/olimpic_work_meta.tsv"
PDMX_CSV = ROOT / "data/raw/zenodo.org/15571083@r4/PDMX.csv"
CHECK_ENABLED = True  # tests switch it off to show a planted case failing


def words(s):
    return " ".join(re.findall(r"[a-z0-9]+", _fold(s)))


def lc_works(tree_json):
    """lc<id> -> (composer, set, title, path) from the repo tree paths."""
    out = {}
    for t in json.load(open(tree_json))["tree"]:
        m = re.match(r"scores/([^/]+)/([^/]+)/([^/]+)/lc(\d+)\.mscx$", t["path"])
        if m:
            comp, st, title, i = m.groups()
            out[i] = (comp.replace("_", " "), "" if st == "_" else st.replace("_", " "), re.sub(r"^\d+\s+", "", title.replace("_", " ")), t["path"])
    return out


def olimpic_pages():
    """song id -> {tier: pages}; page ('olimpic-scanned[-calib]/oNNNN') -> song."""
    songs, page_song = {}, {}
    for f, calib in (("data/eval/olimpic-scanned/manifest.jsonl", False), ("data/calibration/olimpic-scanned-calib/manifest.jsonl", True)):
        for line in open(ROOT / f):
            r = json.loads(line)
            song = r["song"] if "song" in r else r["source_filename"].split("/")[1]
            songs.setdefault(song, {}).setdefault(r["tier"], 0)
            songs[song][r["tier"]] += 1
            page_song[("olimpic-scanned-calib" if calib else "olimpic-scanned") + "/" + r["page_id"]] = song
    return songs, page_song


def meta(tree_json):
    works = lc_works(tree_json)
    songs, _ = olimpic_pages()
    rows = []
    for song, tiers in sorted(songs.items()):
        c, s, t, p = works.get(song, ("", "", "", ""))
        rows.append((song, ";".join(f"{k}={v}" for k, v in sorted(tiers.items())), c, t, s, "", p))
    for line in open(ROOT / "eval/eval_works.jsonl"):
        w = json.loads(line)
        if w["eval_set"] == "openscore-lieder-camera":
            st = w["title"] + (", " + w["work_number"] if w["work_number"] and w["work_number"] not in w["title"] else "")
            rows.append((f"lieder-camera/{w['page_id']}", "test=1", w["composer"], w["movement"] or w["title"], st, w["imslp_id"], ""))
    tmp = META_TSV.with_suffix(".tmp")
    with open(tmp, "w") as f:
        f.write("score_id\ttier_pages\tcomposer\ttitle\tset\timslp_id\topenscore_path\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    tmp.rename(META_TSV)
    print(f"{len(rows)} rows, {sum(1 for r in rows if r[2] and r[3])} with composer+title")


# ---- matching -------------------------------------------------------------------------------------------------
def load_works(path=META_TSV):
    out = []
    for r in csv.DictReader(open(path), delimiter="\t"):
        if not (r["composer"] and r["title"]):
            continue
        song_keys = work_keys({"composer": r["composer"], "title": r["title"]})
        # set key: catalogue-level keys of the set only, so a set called "Songs" does not link every song of the composer
        set_keys = {k for k in work_keys({"composer": r["composer"], "title": r["set"]}) if "|title:" not in k} if r["set"] else set()
        out.append({**r, "tw": words(r["title"]), "sn": surname(r["composer"]), "song_keys": song_keys, "set_keys": set_keys})
    return out


def match(works, title, composer, extra="", ms_id=None, subtitle=""):
    """All matches of one candidate against the works -> [(match type, work score_id)]; first matching type per work."""
    out = []
    if not CHECK_ENABLED:
        return out
    cand_title = words(f"{title} {subtitle}")
    cand_all = words(f"{title} {subtitle} {composer} {extra}")
    cand_keys = work_keys({"composer": composer, "title": title}) if composer and title else set()
    for w in works:
        t = None
        if ms_id and ms_id == w["score_id"]:
            t = "id"
        elif w["song_keys"] & cand_keys:
            t = "song_key"
        elif len(w["tw"]) >= 6 and f" {w['tw']} " in f" {cand_title} " and w["sn"] and w["sn"] in cand_all:
            t = "phrase"
        elif len(w["tw"].split()) >= 3 and f" {w['tw']} " in f" {cand_title} ":
            t = "title_only"
        elif w["set_keys"] & cand_keys:
            t = "set_key"
        if t:
            out.append((t, w["score_id"]))
    return out


def pdmx_rows():
    csv.field_size_limit(1 << 30)
    for row in csv.DictReader(open(PDMX_CSV, newline="")):
        m = re.search(r"metadata/\d+/(\d+)\.json", row["metadata"])
        yield row["path"].split("/")[-1].removesuffix(".json"), m.group(1) if m else None, row


def pdmx_row_hits(works, qm, ms_id, row):
    comp = "" if row["composer_name"] == "NA" else row["composer_name"]
    art = "" if row["artist_name"] == "NA" else row["artist_name"]
    titles = list(dict.fromkeys(x for x in (row["title"], row["song_name"]) if x and x != "NA"))
    hits = set()
    for title in titles or [""]:
        hits |= set(match(works, title, comp or art, extra=f"{comp} {art}", ms_id=ms_id, subtitle="" if row["subtitle"] == "NA" else row["subtitle"]))
    base = {"qm": qm, "ms_id": ms_id, "title": row["title"], "song_name": row["song_name"], "composer": row["composer_name"], "artist": row["artist_name"]}
    return [{**base, "type": t, "work": w} for t, w in sorted(hits)], bool(titles)


def pdmx_candidates(works, only_qm=None):
    out, n, n_title = [], 0, 0
    for qm, ms_id, row in pdmx_rows():
        if only_qm is not None and qm not in only_qm:
            continue
        hits, has_title = pdmx_row_hits(works, qm, ms_id, row)
        n += 1
        n_title += has_title
        out += hits
    return out, n, n_title


# ---- converted sources ----------------------------------------------------------------------------------------
def header(path):
    p = Path(path)
    data = p.read_bytes()
    if p.suffix == ".mxl":
        z = zipfile.ZipFile(io.BytesIO(data))
        data = z.read(next(n for n in z.namelist() if n.endswith(".xml") and not n.startswith("META-INF")))
    head = data[:30000].decode("utf8", "ignore")
    g = lambda pat: (re.search(pat, head, re.S) or [None, ""])[1].strip()  # noqa: E731
    return {"work": g(r"<work-title>(.*?)</work-title>"), "mov": g(r"<movement-title>(.*?)</movement-title>"),
            "composer": g(r'<creator[^>]*type="composer"[^>]*>(.*?)</creator>')}


_WORKS = None


def init(works):
    global _WORKS
    _WORKS = works


def check_file(path):
    try:
        h = header(path)
    except (zipfile.BadZipFile, StopIteration, OSError) as e:
        return [{"file": str(path), "type": "unreadable", "work": "", "err": type(e).__name__}], False
    title = h["work"] or h["mov"]
    stem = Path(path).stem.replace("_", " ")
    res = match(_WORKS, title, h["composer"], extra=stem, subtitle=h["mov"] if h["work"] else "")
    if not res:  # file name alone: title phrase in the stem and the composer surname in the stem
        res = [(f"stem_{t}", w) for t, w in match(_WORKS, stem, "") if t != "id"]
    return [{"file": str(path), "type": t, "work": w, "work_title": h["work"], "mov": h["mov"], "composer": h["composer"]} for t, w in res], bool(title or h["composer"])


def sources(out_path, src_list):
    works = load_works()
    res, stats = [], {}
    for sid in [l.strip() for l in open(src_list) if l.strip()]:
        files = sorted(p for p in (ROOT / "data/converted" / sid / "xml").iterdir() if p.suffix in (".musicxml", ".mxl", ".xml"))
        with Pool(8, init, (works,)) as pool:
            outs = pool.map(check_file, files, chunksize=50)
        stats[sid] = (len(files), sum(1 for _, h in outs if h))
        for hits, _ in outs:
            res += [{"source": sid, **h} for h in hits]
        print(sid, stats[sid], len(res), flush=True)
    with open(out_path, "w") as f:
        for r in res:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump(stats, open(str(out_path) + ".stats.json", "w"))


# ---- lines selected by the training runs ---------------------------------------------------------------------
def run_selections():
    """{(lines): [selected ids]} for the pdmx-piano-norm runs, using the v1 leak check the runs used; ids checked against data_ids_sha."""
    src = (ROOT / "train/train_smt.py").read_text()
    ns = {"json": json, "random": random, "sys": sys, "Path": Path, "DATASETS": ROOT / "data/datasets", "MAX_LEN": 1512}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name in ("tokens", "row_tokens", "select"):
            exec(compile(ast.Module([node], []), "train_smt.py", "exec"), ns)
    d = ROOT / "data/datasets/pdmx-piano-norm"
    skip = set(json.loads((d / "leak_check.json.v1").read_text())["excluded"]) | set(json.loads((d / "work_exclusion.json").read_text())["excluded_lines"])
    ns["excluded"] = lambda s: skip
    out = {}
    for m in sorted((ROOT / "train/runs").glob("stage1[bc].pdmx.*/manifest.json")):
        man = json.loads(m.read_text())
        key = (man["recipe"], man["lines"], man["data_ids_sha"])
        if key in out:
            out[key]["runs"].append(m.parent.name)
            continue
        rows = [r for r in ns["select"](man["recipe"], man["lines"]) if len(ns["row_tokens"](r)) + 2 <= ns["MAX_LEN"]]
        ids = [r["id"] for r in rows]
        out[key] = {"runs": [m.parent.name], "ids": ids, "sha_ok": sha256("\n".join(ids).encode()).hexdigest() == man["data_ids_sha"]}
    return out


def runs(out_path):
    works = load_works()
    sel = run_selections()
    qms = {i.split("/")[1].rsplit("_", 1)[0] for v in sel.values() for i in v["ids"]}
    cands, n, n_title = pdmx_candidates(works, only_qm=qms)
    by_qm = {}
    for c in cands:
        by_qm.setdefault(c["qm"], []).append(c)
    titled = {qm for qm, ms, row in pdmx_rows() if qm in qms and any(row[k] not in ("", "NA") for k in ("title", "song_name"))}
    composed = {qm for qm, ms, row in pdmx_rows() if qm in qms and any(row[k] not in ("", "NA") for k in ("composer_name", "artist_name"))}
    res = []
    for (recipe, lines, sha), v in sel.items():
        qm_of = [i.split("/")[1].rsplit("_", 1)[0] for i in v["ids"]]
        res.append({"recipe": recipe, "lines": lines, "runs": v["runs"], "sha_ok": v["sha_ok"], "n_ids": len(v["ids"]), "n_scores": len(set(qm_of)),
                    "lines_without_title": sum(1 for q in qm_of if q not in titled),
                    "lines_without_composer": sum(1 for q in qm_of if q not in composed),
                    "candidate_lines": [{"line": i, **c} for i, q in zip(v["ids"], qm_of) for c in by_qm.get(q, [])]})
    json.dump(res, open(out_path, "w"), ensure_ascii=False)
    for r in res:
        print(r["lines"], r["runs"][:2], "sha_ok", r["sha_ok"], "lines", r["n_ids"], "scores", r["n_scores"], "no_title", r["lines_without_title"], "no_composer", r["lines_without_composer"], "cand lines", len(r["candidate_lines"]))


# ---- reading a candidate: symbolic comparison with the answers of a work ------------------------------------------
def answer_files(work_id):
    """gt files of the pages of one work: OLiMPiC scanned eval + calibration pages of a song id, or one lieder-camera page."""
    if work_id.startswith("files:"):  # comma separated answer files, e.g. MusiCorpus pages
        return [Path(x) for x in work_id[6:].split(",")]
    if work_id.startswith("lieder-camera/"):
        return [ROOT / f"data/eval/openscore-lieder-camera/gt/{work_id.split('/')[1]}.musicxml"]
    out = []
    for f in ("data/eval/olimpic-scanned/manifest.jsonl", "data/calibration/olimpic-scanned-calib/manifest.jsonl"):
        for line in open(ROOT / f):
            r = json.loads(line)
            if (r["song"] if "song" in r else r["source_filename"].split("/")[1]) == work_id:
                out.append(Path(r["gt"]))
    return out


def extract_pdmx(out_dir, qms):
    """Stream PDMX mxl.tar.gz once and write the mxl of the given scores (Qm... ids) to out_dir."""
    import tarfile
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    left = set(qms)
    with tarfile.open(PDMX_CSV.parent / "mxl.tar.gz", "r|gz") as tf:
        for m in tf:
            q = Path(m.name).stem
            if q in left and m.isfile():
                (out_dir / (q + ".mxl")).write_bytes(tf.extractfile(m).read())
                left.discard(q)
                if not left:
                    break
    print("extracted", len(set(qms)) - len(left), "missing", sorted(left))


def compare(work_id, files):
    """For each candidate file: interval 6-gram containment of the work answers in the file (answer-in-file, the leak direction) and the
    file in the answers, plus the first notes of the top line of both. Containment of random different songs is <= 0.18 (firewall/keys.py)."""
    import music21
    from firewall.keys import interval_ngrams, melodic_lines
    ans = [music21.converter.parse(str(p)) for p in answer_files(work_id)]
    ag = set().union(*(interval_ngrams(a) for a in ans))
    first = lambda sc: " ".join(map(str, max(melodic_lines(sc), key=len)[:14])) if melodic_lines(sc) else ""  # noqa: E731
    print(f"work {work_id}: {len(ans)} answer files, {len(ag)} answer 6-grams; answer top line starts: {first(ans[0])}")
    for f in files:
        sc = music21.converter.parse(str(f))
        fg = interval_ngrams(sc)
        both = len(ag & fg)
        print(f"  {Path(f).name[:60]}: file 6-grams {len(fg)}, shared {both}, answer-in-file {both / max(len(ag), 1):.3f}, file-in-answer {both / max(len(fg), 1):.3f}; starts: {first(sc)}")


# ---- MusiCorpus: composer-level search (titles are transcribed cover texts, so composer surname is the usable key) -------------
def musicorpus(out_path, src_list):
    """Every distinct composer of the musicorpus-test / musicorpus-calib pages (eval/eval_works.jsonl, eval/calibration_works.jsonl):
    PDMX rows and converted-source files whose composer/artist/title field holds the surname as a whole word."""
    works = {}
    for f in ("eval/eval_works.jsonl", "eval/calibration_works.jsonl"):
        for line in open(ROOT / f):
            w = json.loads(line)
            if w.get("eval_set") == "musicorpus-test" or w.get("cal_set") == "musicorpus-calib":
                works.setdefault(w["composer"], set()).add(re.sub(r"^\[[^\]]*\]:?\s*", "", w["title"])[:80])
    sn = {c: surname(c) for c in works if surname(c)}
    hits = {c: {"pdmx": [], "sources": []} for c in sn}
    pat = {c: re.compile(rf"(?<![a-z]){re.escape(s)}(?![a-z])") for c, s in sn.items()}
    for qm, ms_id, row in pdmx_rows():
        txt = _fold(" ".join(row[k] for k in ("composer_name", "artist_name", "title", "song_name") if row[k] != "NA"))
        for c, p in pat.items():
            if p.search(txt):
                hits[c]["pdmx"].append([qm, row["title"], row["composer_name"]])
    for sid in [l.strip() for l in open(src_list) if l.strip()]:
        for f in sorted((ROOT / "data/converted" / sid / "xml").iterdir()):
            if f.suffix in (".musicxml", ".mxl", ".xml"):
                try:
                    h = header(f)
                except (zipfile.BadZipFile, StopIteration, OSError):
                    continue
                txt = _fold(f"{h['composer']} {h['work']} {h['mov']}")
                for c, p in pat.items():
                    if p.search(txt):
                        hits[c]["sources"].append([sid, f.name, h["work"] or h["mov"], h["composer"]])
    json.dump({"works": {c: sorted(t) for c, t in works.items()}, "hits": hits}, open(out_path, "w"), ensure_ascii=False, indent=0)
    for c in sorted(hits, key=lambda c: -len(hits[c]["pdmx"])):
        print(f"{c}: surname {sn[c]}, pdmx {len(hits[c]['pdmx'])}, sources {len(hits[c]['sources'])}")


# ---- classification of PDMX candidates (rule applied after reading the candidate lists; exceptions in SAME_SONG_ALIAS) -------------
# alias hits that are the same song although the eval title is longer than the upload title (read: Ellens Gesang III is "Ave Maria";
# Brahms "Wiegenlied" Op.49/4 is the lieder-camera p063 movement, NOT OLiMPiC 6320420 which is Op.91/2 "Geistliches Wiegenlied")
SAME_SONG_ALIAS = {"6389103": r"ave maria", "4982465": r"dithyrambe", "lieder-camera/p063": r"wiegenlied|lullaby|berceuse"}


def opus(text):
    m = re.search(r"\bop(?:us)?\.?\s*(\d+)", _fold(text))
    return m.group(1) if m else None


def classify(c, works_by_id):
    """-> class of one PDMX candidate (dict from pdmx_candidates). Uploads are named "Composer - Set Op.N No.K - Song": the song title is
    matched against the last " - " segment that is not the composer name, so a set that shares words with a song title (Bredon Hill and Other Songs)
    does not count; a different opus number in the upload and in the OpenScore set makes it a collision (Brahms "Sonntag" Op.47/3 vs "Am Sonntag Morgen" Op.49/1)."""
    if c["type"] == "id":
        return "same_score_id"
    w = works_by_id[c["work"]]
    full = words(f"{c['title']} {c['song_name']}")
    segs = [x for x in c["title"].split(" - ") if not (w["sn"] and w["sn"] in words(x))] or [c["title"]]  # drop the composer segment
    song_part = words(segs[-1]) if " - " in c["title"] else full
    comp_ok = bool(w["sn"]) and w["sn"] in words(f"{c['title']} {c['song_name']} {c['composer']} {c['artist']}")
    title_in = f" {w['tw']} " in f" {song_part} "
    alias = c["work"] in SAME_SONG_ALIAS and re.search(SAME_SONG_ALIAS[c["work"]], full)
    op_w, op_c = opus(w["set"]), opus(c["title"])
    if c["type"] == "set_key":
        return "same_set_other_song" if comp_ok else "set_name_collision"
    if comp_ok and op_w and op_c and op_w != op_c:
        return "title_collision"
    if comp_ok and (title_in or alias):
        return "same_song_other_upload"
    if title_in and not comp_ok:
        return "title_collision" if c["composer"] not in ("", "NA") or c["artist"] not in ("", "NA") else "title_only_no_composer"
    return "alias_collision"


def report(cands_path):
    import collections
    works = {w["score_id"]: w for w in load_works()}
    cands = [json.loads(l) for l in open(cands_path)]
    by_pair = {}
    for c in cands:
        by_pair.setdefault((c["qm"], c["work"]), c)  # one row per (score, work); title/song_name variants of the same score collapse
    cls = collections.defaultdict(set)
    for (qm, wk), c in by_pair.items():
        cls[classify(c, works)].add((qm, wk))
    song_class = {"same_score_id", "same_song_other_upload"}
    print("PDMX candidate (score, work) pairs by class; scores / distinct eval works")
    for k, v in sorted(cls.items(), key=lambda kv: -len(kv[1])):
        print(f"  {k}: {len(v)} pairs, {len({q for q, _ in v})} PDMX scores, {len({w for _, w in v})} works")
    sw = set().union(*(cls[k] for k in song_class))
    print(f"same song (id or title+composer): {len({q for q, _ in sw})} PDMX scores, {len({w for _, w in sw})} of {len(works)} eval works "
          f"({len({w for _, w in sw if not w.startswith('lieder-camera')})} of {sum(1 for w in works if not w.startswith('lieder-camera'))} OLiMPiC songs, "
          f"{len({w for _, w in sw if w.startswith('lieder-camera')})} of {sum(1 for w in works if w.startswith('lieder-camera'))} lieder-camera pages)")
    return cls


def main():
    cmd = sys.argv[1]
    if cmd == "meta":
        meta(sys.argv[2])
    elif cmd == "pdmx":
        res, n, n_title = pdmx_candidates(load_works())
        with open(sys.argv[2], "w") as f:
            for r in res:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{n} PDMX rows, {n_title} with a title; {len(res)} candidates")
    elif cmd == "sources":
        sources(sys.argv[2], sys.argv[3])
    elif cmd == "runs":
        runs(sys.argv[2])
    elif cmd == "report":
        report(sys.argv[2])
    elif cmd == "musicorpus":
        musicorpus(sys.argv[2], sys.argv[3])
    elif cmd == "extract":
        extract_pdmx(sys.argv[2], sys.argv[3:])
    elif cmd == "compare":
        compare(sys.argv[2], sys.argv[3:])


if __name__ == "__main__":
    main()
