"""Round 2 (3): title-independent melody search of the one-part pool (182,842 scores) for each of the 221 eval works.
Fast reader (xml.etree, no music21) used on BOTH sides so they compare like with like: per part, two lines of pitches: DOC = notes in document order (chord = highest note;
rests skipped; voice 1 of a measure, then voice 2 after <backup>, like music21 recurse), SKY = top voice (highest pitch among the notes that start at the same time).
Interval lines -> 6-grams (as the chain) and 8-interval runs with >= 3 distinct values. Per eval work: all gt pages of the work, all parts, both lines.
Hit statistic per (score, work): c6 = shared 6-grams, c8 = shared 8-runs, f = c6 / min(|score 6-grams|, |work 6-grams|) (the chain's v1 measure; v1 needs f >= 0.25 and >= 20 grams in the smaller set).
f8 = c8 / min(8-runs of the score, 8-runs of the work). Kept here: every pair with c8 >= 3, f8 >= 0.10, c6 >= 4, f >= 0.10 and at least 8 grams in the smaller set (looser than v1 on all counts: v1 needs f >= 0.25 and 20 grams). Output out/melody_hits.tsv; out/melody_eval_sizes.json.
usage: melody_search.py [--limit N]   (6 workers)"""
import collections, json, sys, tarfile, time, zipfile, io
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
for p in (ROOT, ROOT / "ops", ROOT / "train", ROOT / "ops/arrangement_probe"): sys.path.insert(0, str(p))
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def lines_of(xml: bytes):
    root = ET.fromstring(xml)
    out = []
    for part in root.iter("part"):
        doc, sky, base = [], {}, 0
        div = 1
        for m in part.findall("measure"):
            cur, top, last_on = 0, 0, 0
            for e in m:
                t = e.tag
                if t == "attributes":
                    d = e.find("divisions")
                    if d is not None: div = max(1, int(float(d.text)))
                elif t == "note":
                    chord = e.find("chord") is not None
                    grace = e.find("grace") is not None
                    dur = e.find("duration")
                    dd = 0 if (grace or dur is None) else int(float(dur.text))
                    p = e.find("pitch")
                    if p is not None:
                        midi = 12 * (int(p.find("octave").text) + 1) + STEP[p.find("step").text] + int(float(p.findtext("alter") or 0))
                        if chord:
                            if doc: doc[-1] = max(doc[-1], midi)
                            on = last_on
                        else:
                            doc.append(midi); on = cur
                        last_on = on
                        k = base + on * 1.0 / div
                        sky[k] = max(sky.get(k, -1), midi)
                    if not chord:
                        last_on = cur
                        cur += dd
                        top = max(top, cur)
                elif t == "backup":
                    cur -= int(float(e.findtext("duration") or 0))
                elif t == "forward":
                    cur += int(float(e.findtext("duration") or 0)); top = max(top, cur)
            base += top * 1.0 / div
        out.append(doc); out.append([sky[k] for k in sorted(sky)])
    return out


def grams(lines):
    g6, g8 = set(), set()
    for l in lines:
        if len(l) < 2: continue
        iv = [b - a for a, b in zip(l, l[1:])]
        g6 |= {hash(tuple(iv[i:i + 6])) for i in range(len(iv) - 5)}
        g8 |= {hash(tuple(iv[i:i + 8])) for i in range(len(iv) - 7) if len(set(iv[i:i + 8])) >= 3}
    return g6, g8


def eval_pages():
    from find_versions import eval_work_list
    works = eval_work_list()
    pages = collections.defaultdict(list)
    man = {}
    for es in ("openscore-lieder-camera", "openscore-quartets-camera", "collabscore"):
        for l in open(ROOT / f"data/eval/{es}/manifest.jsonl"):
            r = json.loads(l); man[(es, r["page_id"])] = r["gt"]
    for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl"):
        r = json.loads(l); pages[f"olimpic:{r['song']}"].append(r["gt"])
    for l in open(ROOT / "eval/eval_works.jsonl"):
        r = json.loads(l)
        if r["eval_set"] in ("openscore-lieder-camera", "openscore-quartets-camera"):
            pages[f"{r['eval_set']}:{r['firewall_title']}"].append(man[(r["eval_set"], r["page_id"])])
        elif r["eval_set"] == "collabscore":
            pages[f"collabscore:{r['composer']}:{r['firewall_title'].strip('[]')}"].append(man[("collabscore", r["page_id"])])
    return [w["id"] for w in works], {k: sorted(set(v)) for k, v in pages.items()}


IDX6, IDX8, N6, N8 = {}, {}, [], []


def init(i6, i8, n6, n8):
    global IDX6, IDX8, N6, N8
    IDX6, IDX8, N6, N8 = i6, i8, n6, n8


def score_one(item):
    name, data = item
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml")))
        g6, g8 = grams(lines_of(xml))
    except Exception as e:  # noqa: BLE001  unreadable pool score: counted by the caller
        return name, "error:" + type(e).__name__, 0
    c6, c8 = collections.Counter(), collections.Counter()
    for g in g6:
        for w in IDX6.get(g, ()): c6[w] += 1
    for g in g8:
        for w in IDX8.get(g, ()): c8[w] += 1
    hits = []
    for w, a in c8.items():
        b = c6.get(w, 0)
        m6, m8 = min(len(g6), N6[w]), min(len(g8), N8[w])
        if a >= 3 and b >= 4 and m6 >= 8 and b / m6 >= 0.10 and a / m8 >= 0.10:
            hits.append((w, b, a, len(g6), N6[w], round(b / m6, 3), len(g8), N8[w], round(a / m8, 3)))
    return name, hits, len(g6)


def build_eval(ids, pages):
    sets6, sets8 = [], []
    for w in ids:
        a6, a8 = set(), set()
        for p in pages.get(w, []):
            x, y = grams(lines_of(Path(p).read_bytes())); a6 |= x; a8 |= y
        sets6.append(a6); sets8.append(a8)
    i6, i8 = collections.defaultdict(list), collections.defaultdict(list)
    for w, (a, b) in enumerate(zip(sets6, sets8)):
        for g in a: i6[g].append(w)
        for g in b: i8[g].append(w)
    return dict(i6), dict(i8), [len(s) for s in sets6], [len(s) for s in sets8]


def main():
    from find_versions import read_pool
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    ids, pages = eval_pages()
    i6, i8, n6, n8 = build_eval(ids, pages)
    sizes = {w: {"pages": len(pages.get(w, [])), "grams6": a, "runs8": b} for w, a, b in zip(ids, n6, n8)}
    (OUT / "melody_eval_sizes.json").write_text(json.dumps(sizes, indent=0))
    print(len(ids), "eval works;", sum(1 for s in sizes.values() if s["grams6"] == 0), "with no 6-gram", flush=True)
    rows, _ = read_pool()
    pool = {r["mxl"].lstrip("./") for r in rows if not r["wk_excluded"]}
    print(len(pool), "pool scores", flush=True)

    def members():
        n = 0
        with tarfile.open(ROOT / "data/raw/zenodo.org/15571083@r4/mxl.tar.gz", "r|gz") as tar:
            for m in tar:
                if m.name.lstrip("./") in pool:
                    yield m.name.lstrip("./"), tar.extractfile(m).read()
                    n += 1
                    if limit and n >= limit: return
    tmp = OUT / ".melody_hits.tsv.tmp"
    seen = errs = nhit = 0
    t0 = time.time()
    with Pool(6, initializer=init, initargs=(i6, i8, n6, n8)) as p, open(tmp, "w") as f:
        f.write("mxl\twork\tc6\tc8\tn6_score\tn6_work\tf\tn8_score\tn8_work\tf8\n")
        for name, hits, n in p.imap_unordered(score_one, members(), chunksize=32):
            seen += 1
            if isinstance(hits, str): errs += 1; continue
            for w, c6, c8, ns, nw, fr, n8s, n8w, f8 in hits:
                f.write(f"{name}\t{ids[w]}\t{c6}\t{c8}\t{ns}\t{nw}\t{fr}\t{n8s}\t{n8w}\t{f8}\n"); nhit += 1
            if seen % 20000 == 0: print(seen, "scores", nhit, "hit rows", errs, "errors", round(time.time() - t0), "s", flush=True)
    tmp.replace(OUT / "melody_hits.tsv")
    print("done", seen, "scores", errs, "unreadable,", nhit, "hit rows; pool", len(pool), flush=True)


if __name__ == "__main__":
    main()
