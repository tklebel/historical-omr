"""Measure a leak rule version (firewall/leak_v2.py: v2a, v2b, or any override) on the three things the second audit (2026-11-03) used:
  (a) recall on planted copies: 140 eval answers (20 random pages of each eval/calibration set, seed 4; olimpic-scanned left out because
      olimpic-scanned-calib has the same answers), 17-18 alterations each (exact, transposed, octave, respelled, 5/8 meter, parts reordered,
      re-voiced, simplified, grace notes, ornaments removed, first 10/25/50/75% of the measures, pitch noise 5/10%, grace every 12th note,
      and the copy embedded in an unrelated Ottoman file), header removed. Caught = a rule fires for the page that was copied.
  (b) precision on the audit's hit sample (docs/leak_rule_eval/audit2_q3_hits.jsonl: 80 hits of the v2a rules, 25 per rule). The audit
      read them by hand; those labels were not saved, so a hit counts as the same music when the longest common run of
      (interval, rhythm ratio) between file and eval page is >= 13 notes (lcs_rhy), which gives the audit's counts within 2 per rule
      (see the printed table). Work-key hits are not n-gram hits and are left out.
  (c) flags on the three null sets (docs/leak_rule_eval/audit2_null_files.tsv: 3,358 files of github.com-212e032d, github.com-7e8f1aeb,
      humdrum.org-afb95972 that the v2a rules did not flag, so a flag here is a new false positive; v2b can only flag fewer).
usage (run on artemis under systemd-run, 10 workers):
  python ops/leak_rule_eval.py build [cache_dir]           parse and store the n-gram sets (slow, once)   default cache /tmp/leak_rule_eval
  python ops/leak_rule_eval.py eval v2a v2b "v2b:min_pc=3" [--cache DIR] [--detail]   one summary row per spec, tables with --detail
Spec = rule set name, optionally ":key=value,key=value" overriding RULES (K, T, R, R_rev, min_pc, max_period, filter_counts).
"""
import copy
import glob
import json
import math
import pickle
import random
import sys
import zlib
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall import leak_v2 as V  # noqa: E402
from firewall.eval_grams_v2 import CACHE, pages  # noqa: E402

CONVERTED = ROOT / "data" / "converted"
DOCS = ROOT / "docs" / "leak_rule_eval"
EMBED = sorted(glob.glob(str(CONVERTED / "github.com-562a7839" / "xml" / "*")))   # unrelated Ottoman files
SAME_MUSIC_LCS = 13
GROUPS = {"invariant": ("exact", "transpose_M3", "octave_up2", "respell", "meter_5_8", "reorder_parts"),
          "arrangement": ("revoice", "simplify", "grace_added", "ornaments_removed", "pitch_noise5", "pitch_noise10", "grace_every12"),
          "partial": ("part10", "part25", "part50", "part75"), "embedded": ("embedded",)}


# ---------------------------------------------------------------- the planted alterations (from the audit's q4.py / q4n.py)
def transforms():
    import music21

    def strip(s):
        s.metadata = music21.metadata.Metadata()
        return s

    def respell(s):
        for n in s.recurse().notes:
            for p in n.pitches:
                if p.accidental is not None and p.accidental.alter != 0:
                    e = p.getEnharmonic()
                    if e is not None and e.midi == p.midi:
                        p.name, p.octave = e.name, e.octave
        for ks in s.recurse().getElementsByClass("KeySignature"):
            if ks.sharps is not None:
                ks.sharps = -ks.sharps
        return s

    def meter_5_8(s):
        out = music21.stream.Score()
        for part in s.parts:
            p = music21.stream.Part(); p.append(music21.meter.TimeSignature("5/8"))
            for n in part.flatten().notesAndRests:
                p.append(copy.deepcopy(n))
            out.insert(0, p.makeMeasures())
        return out

    def reorder_parts(s):
        out = music21.stream.Score()
        for p in reversed(list(s.parts)):
            out.insert(0, copy.deepcopy(p))
        return out

    def revoice(s):   # every chord: top note an octave down
        for n in s.recurse().notes:
            if isinstance(n, music21.chord.Chord) and len(n.pitches) > 1:
                max(n.pitches, key=lambda p: p.midi).octave -= 1
        return s

    def simplify(s):   # first part only, chords to their top note
        out = music21.stream.Score(); p = copy.deepcopy(s.parts[0])
        for c in list(p.recurse().getElementsByClass("Chord")):
            n = music21.note.Note(max(c.pitches, key=lambda x: x.midi)); n.duration = c.duration
            c.activeSite.replace(c, n)
        out.insert(0, p)
        return out

    def grace_every(k):
        def f(s):
            for part in s.parts:
                for i, n in enumerate(list(part.recurse().notes)):
                    if i % k == k - 1 and isinstance(n, music21.note.Note) and not n.duration.isGrace:
                        n.activeSite.insert(n.offset, music21.note.Note(n.pitch.midi + 2).getGrace())
            return s
        return f

    def ornaments_removed(s):
        changed = 0
        for n in list(s.recurse().notes):
            if n.duration.isGrace:
                n.activeSite.remove(n); changed += 1
        return s if changed else None   # nothing to remove: not a test

    def partial(frac):
        def f(s):
            for part in s.parts:
                ms = list(part.getElementsByClass("Measure"))
                for m in ms[max(1, math.ceil(frac * len(ms))):]:
                    part.remove(m)
            return s
        return f

    def noise(rate, tag):
        def f(s):
            rnd = random.Random(zlib.crc32(tag.encode()))
            for n in s.recurse().notes:
                if rnd.random() < rate:
                    d = rnd.choice([-2, -1, 1, 2])
                    for p in n.pitches:
                        p.midi = p.midi + d
            return s
        return f

    return strip, {
        "exact": lambda s: s, "transpose_M3": lambda s: s.transpose("M3"), "octave_up2": lambda s: s.transpose(24), "respell": respell,
        "meter_5_8": meter_5_8, "reorder_parts": reorder_parts, "revoice": revoice, "simplify": simplify,
        "grace_added": grace_every(4), "ornaments_removed": ornaments_removed, "part10": partial(.10), "part25": partial(.25),
        "part50": partial(.50), "part75": partial(.75), "pitch_noise5": noise(.05, "pitch_noise5"),
        "pitch_noise10": noise(.10, "pitch_noise10"), "grace_every12": grace_every(12)}


def planted_job(a):
    import music21
    key, path, fid, seed = a
    strip, tf = transforms()
    s0 = music21.converter.parse(path)
    out = []
    for name in [*tf, "embedded"]:
        try:   # music21 raises many types on odd scores; the alteration is skipped for that answer and counted (n per alteration is printed)
            if name == "embedded":
                fs, seqs = V.file_sets(strip(copy.deepcopy(s0)))
                fe, se = V.file_sets(music21.converter.parse(random.Random(seed).choice(EMBED)))
                fs, seqs = fs | fe, seqs + se
            else:
                v = tf[name](copy.deepcopy(s0))
                if v is None:
                    continue
                fs, seqs = V.file_sets(strip(v))
        except Exception as e:  # noqa: BLE001
            print("skipped", key, name, type(e).__name__, flush=True)
            continue
        out.append(dict(key=key, var=name, fid=fid, short=V.EVAL[fid]["short"], fs=fs, seqs=seqs))
    return out


def sample_job(a):
    import music21
    source, name = a
    fs, seqs = V.file_sets(music21.converter.parse(str(CONVERTED / source / "xml" / name)))
    return fs, seqs


def build(cache_dir: Path, workers=10):
    cache_dir.mkdir(parents=True, exist_ok=True)
    V.load()
    cache = json.loads(CACHE.read_text())
    sha2fid = {sha: fid for fid, (sha, _) in enumerate(sorted(cache["files"].items()))}
    by_set = {}
    for k, p in pages():
        if not k.startswith("olimpic-scanned/"):
            by_set.setdefault(k.split("/")[0], []).append((k, p))
    random.seed(4)
    todo = []
    for st, l in sorted(by_set.items()):
        for i, (k, p) in enumerate(random.sample(l, 20)):
            todo.append((k, p, sha2fid[cache["pages"][k]], i))
    q3 = [json.loads(l) for l in (DOCS / "audit2_q3_hits.jsonl").read_text().splitlines()]
    q3 = [r for r in q3 if r["rule"] != "work_key"]
    nulls = [l.split("\t") for l in (DOCS / "audit2_null_files.tsv").read_text().splitlines()[1:]]
    with Pool(workers) as pool:
        planted = [r for rs in pool.imap_unordered(planted_job, todo) for r in rs]
        print("planted", len(planted), "from", len(todo), "answers", flush=True)
        sets = pool.map(sample_job, [(r["s"], r["f"]) for r in q3], chunksize=2)
        q3 = [dict(r, fs=fs, seqs=sq) for r, (fs, sq) in zip(q3, sets)]
        for r in q3:
            r["fid"] = next(f for f, e in V.EVAL.items() if r["page"] in e["keys"])
            r["same"] = (r.get("lcs_rhy") or 0) >= SAME_MUSIC_LCS
        res = pool.map(sample_job, [tuple(n) for n in nulls], chunksize=8)
        null = [dict(source=s, file=f, fs=fs, seqs=sq) for (s, f), (fs, sq) in zip(nulls, res)]
    for name, obj in (("planted", planted), ("q3", q3), ("null", null)):
        tmp = cache_dir / f".{name}.pkl.tmp"
        tmp.write_bytes(pickle.dumps(obj))
        tmp.replace(cache_dir / f"{name}.pkl")
    print("built", len(planted), len(q3), len(null))


# ---------------------------------------------------------------- evaluation
DATA = {}


def fired_job(args):
    kind, i = args
    r = DATA[kind][i]
    f = V.fired(r["fs"], r["seqs"]) if r["fs"] else {}
    return {"own": sorted(f.get(r.get("fid"), {})), "any": sorted({x for d in f.values() for x in d}), "pages": len(f)}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - h), 2), round(min(1, c + h), 2))


def parse_spec(spec: str):
    name, _, ov = spec.partition(":")
    o = {}
    for kv in filter(None, ov.split(",")):
        k, v = kv.split("=")
        o[k] = {"True": True, "False": False}.get(v) if v in ("True", "False") else (float(v) if "." in v else int(v))
    return name, o


def evaluate(spec: str, pool) -> dict:
    name, ov = parse_spec(spec)
    V.use(name, **ov)   # the pool is forked per spec so that workers see these rules
    with Pool(10) as pool:
        res = {kind: pool.map(fired_job, [(kind, i) for i in range(len(DATA[kind]))], chunksize=8) for kind in DATA}
    planted = defaultdict(list)
    for r, x in zip(DATA["planted"], res["planted"]):
        planted[r["var"]].append((r, x))
    q3 = defaultdict(list)
    for r, x in zip(DATA["q3"], res["q3"]):
        q3[r["rule"]].append((r, x))
    null = defaultdict(list)
    for r, x in zip(DATA["null"], res["null"]):
        null[r["source"]].append(x)
    return {"spec": spec, "rules": dict(V.RULES), "planted": planted, "q3": q3, "null": null}


def group_recall(planted, names, short=None):
    l = [(r, x) for n in names for r, x in planted.get(n, []) if short is None or r["short"] == short]
    k = sum(bool(x["own"]) for _, x in l)
    return k, len(l)


def summary_row(ev) -> str:
    cells = []
    rows = []
    for g, names in GROUPS.items():
        k, n = group_recall(ev["planted"], names)
        cells.append(f"{k / n:.3f}"); rows.append(k / n if n else 0)
    per_var = {v: sum(bool(x["own"]) for _, x in l) / len(l) for v, l in ev["planted"].items()}
    worst = min(per_var, key=per_var.get)
    tp = fp = 0
    q = []
    for rule in ("containment", "run", "file_in_page", "file_run"):
        l = ev["q3"][rule]
        kept = [r for r, x in l if x["any"]]
        tp += sum(r["same"] for r in kept); fp += sum(not r["same"] for r in kept)
        q.append(f"{sum(r['same'] for r in kept)}/{len(kept)}")
    nflag = sum(bool(x["any"]) for xs in ev["null"].values() for x in xs)
    return (f"| {ev['spec']} | {' | '.join(cells)} | {worst} {per_var[worst]:.2f} | {' | '.join(q)} | {tp}/{tp + fp} | {nflag} |")


def detail(ev) -> str:
    out = [f"\n### {ev['spec']}  rules {ev['rules']}\n", "recall on planted copies (own page caught; Wilson 95%)\n",
           "| alteration | n | caught | recall | CI | long pages | short pages |", "|---|---|---|---|---|---|---|"]
    for v, l in ev["planted"].items():
        k = sum(bool(x["own"]) for _, x in l)
        lo = [(r, x) for r, x in l if not r["short"]]; sh = [(r, x) for r, x in l if r["short"]]
        f = lambda z: f"{sum(bool(x['own']) for _, x in z)}/{len(z)}"  # noqa: E731
        out.append(f"| {v} | {len(l)} | {k} | {k / len(l):.3f} | {wilson(k, len(l))} | {f(lo)} | {f(sh)} |")
    out += ["\nprecision on the audit hit sample (same music = lcs_rhy >= 13); old = hits of the v2a rules", "",
            "| old rule | hits in sample | same music (proxy) | still flagged | of those same music | same music lost |", "|---|---|---|---|---|---|"]
    for rule, l in ev["q3"].items():
        kept = [r for r, x in l if x["any"]]
        out.append(f"| {rule} | {len(l)} | {sum(r['same'] for r, _ in l)} | {len(kept)} | {sum(r['same'] for r in kept)} | "
                   f"{sum(r['same'] for r, x in l if not x['any'])} |")
    out += ["\nnull sets (files the v2a rules did not flag; flags = new false positives)", "", "| source | files | flagged | by rule |", "|---|---|---|---|"]
    for s, xs in ev["null"].items():
        by = defaultdict(int)
        for x in xs:
            for r in x["any"]:
                by[r] += 1
        out.append(f"| {s} | {len(xs)} | {sum(bool(x['any']) for x in xs)} | {dict(by)} |")
    return "\n".join(out)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cache_dir = Path(a[a.index("--cache") + 1]) if "--cache" in a else Path("/tmp/leak_rule_eval")
    if a[0] == "build":
        return build(cache_dir)
    specs = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] != "--cache"]
    V.load()
    for kind in ("planted", "q3", "null"):
        DATA[kind] = pickle.loads((cache_dir / f"{kind}.pkl").read_bytes())
    print("| spec | invariant | arrangement | partial | embedded | worst alteration | containment same/flagged | run | file_in_page | file_run | all same/flagged | null flags |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    evs = []
    for spec in specs:
        ev = evaluate(spec, None)
        evs.append(ev)
        print(summary_row(ev), flush=True)
    if "--detail" in a:
        for ev in evs:
            print(detail(ev))


if __name__ == "__main__":
    main()
