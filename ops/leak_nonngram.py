"""Leak checks that do not use interval n-grams, for the eval answers no n-gram rule can catch (G6D, 2026-11-03).

Background: 34 eval/calibration answer files (54 manifest pages) have too few informative interval n-grams for any rule of
firewall/leak_v2.py to fire, even on an exact copy (LIMITATIONS 2026-11-03). They are listed in docs/UNCATCHABLE_EVAL.tsv
(`list` below rebuilds it). For every candidate score of the converted sources `scan` runs three checks against them:

 (a) content hashes, from a plain MusicXML reader (no music21), see `parse`:
     sha      sha256 of the file bytes.
     norm     sha256 of the normalised content: for each part, for each measure, the sorted list of (onset in quarter notes
              from the measure start, MIDI pitch, duration in quarter notes) of every pitched note. Ignored: header, credits,
              ids, layout (x/y), formatting, voice and staff numbers, ties, stems, beams, dynamics, text, rests. Kept: pitches (unpitched notes by display position)
              (as sounded in the written octave, <transpose> not applied), durations, measure structure, part order.
     trans    the same with every pitch minus the first pitch of the file (transposition invariant).
     window   the answers are page excerpts, so a whole-file hash only finds files that ARE the excerpt. `window` finds the
              excerpt inside a longer score: the answer is turned into a sequence of events (chord pitches, time to next
              onset), merged over all parts or per part, and searched as a contiguous run in the same kinds of sequence of the
              candidate, exact or shifted by a constant number of semitones. The last event's duration is not compared (it
              depends on what follows). A run of L < WEAK_L events is only reported as weak: short runs occur by chance.
 (b) work-key match with firewall.keys.work_keys on title/composer read from the headers (answers with a placeholder or no
     header give no key; OLiMPiC answers have no header at all).
 (c) provenance: the origin ids of the answer (OLiMPiC MuseScore score id from `samples/<id>/...`, MusiCorpus file stem) found
     in the candidate file name or the first 4,000 bytes of the file, and the source (funnel.tsv name/url/notes) matched
     against the names of the origin corpora.

usage: python ops/leak_nonngram.py list                 rebuild docs/UNCATCHABLE_EVAL.tsv from the current rule (needs leak_v2)
       python ops/leak_nonngram.py scan [workers]       scan the 31 sources, write data/firewall/nonngram_hits.json + data/logs/leak_nonngram_1103.log
"""
import hashlib
import io
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TSV = ROOT / "docs" / "UNCATCHABLE_EVAL.tsv"
SOURCES = ROOT / "tmp" / "g6_sources_1103.txt"
EXTRA_SOURCES = ["zenodo.org-c9e653af", "danbinaerin.com-d598873e"]
HITS = ROOT / "data" / "firewall" / "nonngram_hits.json"
LOG = ROOT / "data" / "logs" / "leak_nonngram_1103.log"
FUNNEL = ROOT / "data" / "sweep" / "funnel.tsv"
WEAK_L = 8            # window runs shorter than this are reported as weak
MIN_L = 3             # answers with fewer events than this get no window search
HEADER_BYTES = 4000
ORIGIN_RE = re.compile(r"olimpic|musicorpus|lindat|openscore|musescore|dolores|liceu|cedoc|\buab\b|cvc\.", re.I)
PLACEHOLDER = re.compile(r"sin t[ií]tulo|untitled|transcription|compositor|arreglista|^\s*$|^title$|^composer$", re.I)
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MAX_HITS_KEPT = 40    # per (answer, kind) in the json; counts are always complete


# ---------------------------------------------------------------- reading -------------------------------------------------

def read_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() != ".mxl":
        return data
    z = zipfile.ZipFile(io.BytesIO(data))
    names = z.namelist()
    if "META-INF/container.xml" in names:
        rf = ET.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile")
        if rf is not None and rf.get("full-path") in names:
            return z.read(rf.get("full-path"))
    inner = [n for n in names if n.lower().endswith((".xml", ".musicxml")) and not n.startswith("META-INF")]
    return z.read(inner[0])


def parse(xml: bytes) -> dict:
    """-> {"parts": [[[(onset_q, midi, dur_q), ...] per measure] per part], "meta": {...}}. Raises on unsupported/broken XML."""
    root = ET.fromstring(xml)
    if root.tag != "score-partwise":
        raise ValueError("not score-partwise: " + root.tag)
    parts = []
    for part in root.findall("part"):
        measures, div = [], 1
        for m in part.findall("measure"):
            cursor, prev, notes = 0, 0, []
            for el in m:
                if el.tag == "attributes":
                    d = el.find("divisions")
                    if d is not None and d.text:
                        div = int(float(d.text))
                elif el.tag in ("backup", "forward"):
                    d = int(float(el.findtext("duration") or 0))
                    cursor += d if el.tag == "forward" else -d
                elif el.tag == "note":
                    grace, chord = el.find("grace") is not None, el.find("chord") is not None
                    d = 0 if grace else int(float(el.findtext("duration") or 0))
                    onset = prev if chord else cursor
                    p = el.find("pitch")
                    u = el.find("unpitched")      # percussion: the display position stands in for the pitch
                    if (p is not None or u is not None) and el.find("rest") is None:
                        if p is not None:
                            midi = 12 * (int(p.findtext("octave")) + 1) + STEP[p.findtext("step")] + round(float(p.findtext("alter") or 0))
                        else:
                            midi = 12 * (int(u.findtext("display-octave")) + 1) + STEP[u.findtext("display-step")]
                        notes.append((Fraction(onset, div), midi, Fraction(d, div)))
                    if not chord and not grace:
                        prev = cursor
                        cursor += d
            measures.append(sorted(notes))
        parts.append(measures)
    return {"parts": parts, "meta": header_meta(root)}


def header_meta(root) -> dict:
    title = root.findtext("work/work-title") or ""
    if PLACEHOLDER.search(title):
        title = ""
    mt = root.findtext("movement-title") or ""
    if not title and not PLACEHOLDER.search(mt):
        title = mt
    composer = ""
    for c in root.findall("identification/creator"):
        if c.get("type") == "composer" and c.text and not PLACEHOLDER.search(c.text):
            composer = c.text
    return {"title": title.strip(), "composer": composer.strip()}


def notes_flat(parsed) -> list:
    return [n for part in parsed["parts"] for m in part for n in m]


def n_notes(parsed) -> int:
    return len(notes_flat(parsed))


# ---------------------------------------------------------------- hashes --------------------------------------------------

def _digest(parts, shift: int) -> str:
    s = repr([[[(str(o), p - shift, str(d)) for o, p, d in m] for m in part] for part in parts])
    return hashlib.sha256(s.encode()).hexdigest()


def hashes(parsed) -> dict:
    """norm and trans hashes, see module docstring."""
    first = next((m[0][1] for part in parsed["parts"] for m in part if m), None)
    if first is None:
        return {"norm": None, "trans": None}
    return {"norm": _digest(parsed["parts"], 0), "trans": _digest(parsed["parts"], first)}


# ---------------------------------------------------------------- window sequences ----------------------------------------

def sequences(parsed) -> list[list]:
    """Event sequences [(pitches tuple, quarter notes to the next onset)]: the merge of all parts, then each part alone."""
    def seq(parts):
        at = defaultdict(set)
        for part in parts:
            start = Fraction(0)
            for m in part:
                for o, p, d in m:
                    at[start + o].add(p)
                start += max([o + d for o, p, d in m] + [Fraction(0)])
        ons = sorted(at)
        return [(tuple(sorted(at[o])), (ons[i + 1] - o) if i + 1 < len(ons) else Fraction(0)) for i, o in enumerate(ons)]
    out = [seq(parsed["parts"])]
    if len(parsed["parts"]) > 1:
        out += [seq([p]) for p in parsed["parts"]]
    return out


def first_key(ev):
    return (ev[1], tuple(p - ev[0][0] for p in ev[0]))


def find_windows(cand_seqs, answer_seqs: dict) -> list:
    """answer_seqs {name: sequence}. -> [(name, shift, L, start)] for every place a whole answer sequence occurs in a candidate one."""
    index = defaultdict(list)
    for name, a in answer_seqs.items():
        if len(a) >= MIN_L:
            index[first_key(a[0])].append((name, a))
    hits = []
    for s in cand_seqs:
        for i, ev in enumerate(s):
            for name, a in index.get(first_key(ev), ()):
                L = len(a)
                if i + L > len(s):
                    continue
                shift = ev[0][0] - a[0][0][0]
                if all(s[i + j][0] == tuple(p + shift for p in a[j][0]) and (j == L - 1 or s[i + j][1] == a[j][1]) for j in range(L)):
                    hits.append((name, shift, L, i))
    return hits


# ---------------------------------------------------------------- answers -------------------------------------------------

def make_answer(data: bytes, file: str, pages: list, source_filename: str) -> dict:
    parsed = parse(data)
    toks = set()
    m = re.match(r"samples/(\d+)/", source_filename)
    if m:
        toks.add(m.group(1))
    elif source_filename:
        stem = source_filename.split("/")[-1]
        toks |= {stem, stem.rsplit(".", 1)[0]}
    return {"file": file, "pages": pages, "sha": hashlib.sha256(data).hexdigest(), "parsed": parsed, "hash": hashes(parsed),
            "seqs": sequences(parsed), "tokens": toks, "n_notes": n_notes(parsed)}


def load_answers() -> list[dict]:
    """The rows of docs/UNCATCHABLE_EVAL.tsv, each with its parsed answer, hashes, sequences, metadata and origin tokens."""
    pages = {}
    for kind in ("eval", "calibration"):
        for m in (ROOT / "data" / kind).glob("*/manifest.jsonl"):
            for line in m.read_text().splitlines():
                e = json.loads(line)
                pages[f"{m.parent.name}/{e['page_id']}"] = e
    rows = []
    for r in csv_rows(TSV):
        e = pages[r["manifest_pages"].split(",")[0]]
        rows.append(make_answer(Path(e["gt"]).read_bytes(), r["answer_file"], r["manifest_pages"].split(","), e.get("source_filename", "")))
    return rows


def csv_rows(path: Path) -> list[dict]:
    lines = path.read_text().splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in lines[1:] if l.strip()]


def answer_keys(a) -> set:
    from firewall.keys import work_keys
    meta = a["parsed"]["meta"]
    return work_keys(meta) if meta["title"] else set()


# ---------------------------------------------------------------- one candidate -------------------------------------------

class Index:
    """Everything a candidate is compared with; built once per process."""
    def __init__(self, answers):
        self.answers = answers
        self.by_sha = defaultdict(list)
        self.by_norm = defaultdict(list)
        self.by_trans = defaultdict(list)
        self.by_key = defaultdict(list)
        self.windows = {}
        for i, a in enumerate(answers):
            self.by_sha[a["sha"]].append(i)
            for k, d in (("norm", self.by_norm), ("trans", self.by_trans)):
                if a["hash"][k]:
                    d[a["hash"][k]].append(i)
            for k in answer_keys(a):
                self.by_key[k].append(i)
            for j, s in enumerate(a["seqs"]):
                self.windows[f"{i}:{j}"] = s


def check_file(path: Path, ix: Index, rel: str) -> dict:
    """-> {"error"?, "hits": [{answer, kind, ...}]} for one candidate file."""
    raw = path.read_bytes()
    hits = []
    for i in ix.by_sha.get(hashlib.sha256(raw).hexdigest(), ()):
        hits.append({"answer": i, "kind": "sha"})
    head = raw[:HEADER_BYTES] if path.suffix.lower() != ".mxl" else b""
    try:
        xml = read_bytes(path)
        head = head or xml[:HEADER_BYTES]
        parsed = parse(xml)
    except (ET.ParseError, ValueError, zipfile.BadZipFile, KeyError, TypeError, IndexError) as e:
        return {"error": f"{type(e).__name__}: {e}"[:200], "hits": hits}
    h = hashes(parsed)
    for k, d in (("norm", ix.by_norm), ("trans", ix.by_trans)):
        for i in d.get(h[k], ()) if h[k] else ():
            hits.append({"answer": i, "kind": k})
    if parsed["meta"]["title"]:
        from firewall.keys import work_keys
        for k in work_keys(parsed["meta"]):
            for i in ix.by_key.get(k, ()):
                hits.append({"answer": i, "kind": "workkey", "key": k})
    for name, shift, L, start in find_windows(sequences(parsed), ix.windows):
        i = int(name.split(":")[0])
        hits.append({"answer": i, "kind": "window", "shift": shift, "L": L, "weak": L < WEAK_L, "variant": int(name.split(":")[1])})
    text = rel.encode() + b"\0" + head
    for i, a in enumerate(ix.answers):
        for t in a["tokens"]:
            if t.encode() in text:
                hits.append({"answer": i, "kind": "origin_token", "token": t})
    return {"hits": hits}


_IX = None


def _init(answers_cache):
    global _IX
    _IX = Index(load_answers())


def _work(args):
    sid, path = args
    p = Path(path)
    r = check_file(p, _IX, f"{sid}/{p.name}")
    r.update(source=sid, file=p.name)
    return r


# ---------------------------------------------------------------- list ----------------------------------------------------

def exact_copy_fires(V, fid, union, seqs) -> bool:
    """Would any rule of leak_v2 flag a file whose n-grams are exactly those of answer `fid`? (same four rules as the audit's q7.py:
    containment, short-page run, file-in-page, reverse run)"""
    R = V.RULES
    for r in V.metrics(union):
        if r["fid"] == fid and ((not r["short"] and r["c"] >= R["T"] and r["k"] >= R["K"]) or (r["short"] and r["run"] >= R["R"])):
            return True
    hits = defaultdict(int)
    for g in union:
        for f in {c // 3 for c in V.INDEX.get(g, ())}:
            hits[f] += 1
    k = hits.get(fid, 0)
    if k >= R["K"] and k / len(union) >= R["T"]:
        return True
    return k >= R["R_rev"] and max((V.longest_run(sq, union) for sq in seqs), default=0) >= R["R_rev"]


def build_list():
    """Re-derive the answer files no rule catches as an exact copy (as /tmp audit q7.py did) and write docs/UNCATCHABLE_EVAL.tsv."""
    from firewall import leak_v2 as V
    V.load()
    if hasattr(V, "use"):
        V.use("v2a")   # the rule set the 34 were measured under (2026-11-03 audit); v2b is another worker's change
    R = V.RULES
    pages = {}
    for kind in ("eval", "calibration"):
        for m in (ROOT / "data" / kind).glob("*/manifest.jsonl"):
            for line in m.read_text().splitlines():
                e = json.loads(line)
                pages[f"{m.parent.name}/{e['page_id']}"] = e
    rows = []
    for fid, e in V.EVAL.items():
        union = set().union(*e["sets"].values())
        fired = bool(union) and exact_copy_fires(V, fid, union, e["seqs"])
        if fired:
            continue
        k0 = e["keys"][0]
        parsed = parse(Path(pages[k0]["gt"]).read_bytes())
        informative = {g for g in e["sets"]["part"] if V.informative(g)}
        reason = (f"{len(union)} interval n-grams in all variants, {len(informative)} informative in the part variant; "
                  + ("short page: the run rule needs %d consecutive distinct informative n-grams" % R["R"] if e["short"] else "containment needs %d shared n-grams" % R["K"])
                  + " - an exact copy cannot reach it")
        rows.append((str(Path(pages[k0]["gt"]).relative_to(ROOT)), ",".join(e["keys"]),
                     "; ".join(sorted({f"{k.split('/')[0]} tier={pages[k].get('tier')}" for k in e["keys"]})), n_notes(parsed), len(union), reason))
    rows.sort()
    head = "answer_file\tmanifest_pages\teval_set_tier\tn_notes\tn_ngrams_all_variants\twhy_no_usable_ngrams\n"
    tmp = TSV.with_name(TSV.name + ".tmp")
    tmp.write_text(head + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    tmp.replace(TSV)
    print(len(rows), "answer files,", sum(len(r[1].split(",")) for r in rows), "manifest pages ->", TSV)


# ---------------------------------------------------------------- scan ----------------------------------------------------

def source_ids() -> list[str]:
    return SOURCES.read_text().split() + EXTRA_SOURCES


def funnel_rows(ids) -> dict:
    out = {}
    for line in FUNNEL.read_text().splitlines()[1:]:
        c = line.split("\t")
        if c[0] in ids:
            out[c[0]] = {"name": c[1], "url": c[2], "notes": c[11] if len(c) > 11 else ""}
    return out


def scan(workers=10):
    ids = source_ids()
    answers = load_answers()
    jobs = []
    for sid in ids:
        d = ROOT / "data" / "converted" / sid / "xml"
        jobs += [(sid, str(p)) for p in sorted(d.iterdir()) if p.suffix.lower() in (".musicxml", ".mxl", ".xml")]
    print(len(answers), "answers,", len(jobs), "candidate files in", len(ids), "sources", flush=True)
    per = {sid: {"files": 0, "errors": 0, "error_examples": [], "by_kind": defaultdict(int)} for sid in ids}
    hits = defaultdict(list)           # (answer idx, kind) -> records
    counts = defaultdict(int)          # (answer idx, kind) -> total
    with Pool(workers, initializer=_init, initargs=(None,)) as pool:
        for n, r in enumerate(pool.imap_unordered(_work, jobs, chunksize=16), 1):
            p = per[r["source"]]
            p["files"] += 1
            if "error" in r:
                p["errors"] += 1
                if len(p["error_examples"]) < 3:
                    p["error_examples"].append(f"{r['file']}: {r['error']}")
            for h in r["hits"]:
                if h.get("weak"):
                    h = dict(h, kind="window_weak")
                p["by_kind"][h["kind"]] += 1
                counts[(h["answer"], h["kind"])] += 1
                if len(hits[(h["answer"], h["kind"])]) < MAX_HITS_KEPT:
                    hits[(h["answer"], h["kind"])].append(dict(h, source=r["source"], file=r["file"]))
            if n % 5000 == 0:
                print(n, "files", flush=True)
    funnel = funnel_rows(set(ids))
    origin = {sid: bool(ORIGIN_RE.search(" ".join(f.values()))) for sid, f in funnel.items()}
    kinds = ["sha", "norm", "trans", "window", "window_weak", "workkey", "origin_token"]
    out = {"answers": [], "sources": {}}
    for i, a in enumerate(answers):
        out["answers"].append({"file": a["file"], "pages": a["pages"], "n_notes": a["n_notes"], "n_events": len(a["seqs"][0]),
                               "has_work_key": bool(answer_keys(a)), "tokens": sorted(a["tokens"]),
                               "counts": {k: counts[(i, k)] for k in kinds},
                               "hits": {k: hits[(i, k)] for k in kinds if hits[(i, k)]}})
    for sid in ids:
        out["sources"][sid] = dict(per[sid], by_kind=dict(per[sid]["by_kind"]), funnel=funnel.get(sid), origin_name_match=origin.get(sid, False))
    HITS.parent.mkdir(parents=True, exist_ok=True)
    tmp = HITS.with_name(HITS.name + ".tmp")
    tmp.write_text(json.dumps(out, indent=1, default=str))
    tmp.replace(HITS)
    write_log(out, answers, ids)


def write_log(out, answers, ids):
    L = []
    L.append("per source: files, parse errors, hits by kind (sha norm trans = whole-file copies; window = excerpt inside file, L>=%d; window_weak = shorter run)" % WEAK_L)
    for sid in ids:
        s = out["sources"][sid]
        L.append(f"{sid}\tfiles={s['files']}\terrors={s['errors']}\torigin_name_match={s['origin_name_match']}\thits={s['by_kind']}")
        L += ["    error e.g. " + e for e in s["error_examples"]]
    A = out["answers"]
    def n(kind, strong_only=False):
        return sum(1 for a in A if a["counts"][kind] > 0)
    L.append("")
    L.append(f"answers: {len(A)} files, {sum(len(a['pages']) for a in A)} manifest pages")
    pg = lambda f: sum(len(a["pages"]) for a in A if f(a))
    for kind in ("sha", "norm", "trans", "window", "window_weak", "workkey", "origin_token"):
        L.append(f"actual hits, kind={kind}: files {n(kind)}, pages {pg(lambda a: a['counts'][kind] > 0)}")
    L.append(f"answers an excerpt-window search can run on (>= {MIN_L} events): {sum(a['n_events'] >= MIN_L for a in A)} files; specific (>= {WEAK_L} events): {sum(a['n_events'] >= WEAK_L for a in A)}")
    L.append(f"answers with a usable work key (header title present): {sum(a['has_work_key'] for a in A)}")
    L.append("sources whose funnel name/url/notes match an origin-corpus name: " + (", ".join(s for s in ids if out["sources"][s]["origin_name_match"]) or "none"))
    L.append("answers with at least one hit of any kind except window_weak: " + (", ".join(a["file"].split("/")[-1] for a in A if any(a["counts"][k] for k in ("sha", "norm", "trans", "window", "workkey", "origin_token"))) or "none"))
    L.append("ALL_DONE")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text("\n".join(L) + "\n")
    print("\n".join(L[-12:]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["list"]:
        build_list()
    elif sys.argv[1:2] == ["scan"]:
        scan(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    else:
        sys.exit(__doc__)
