"""Per-set tuplet / chord / density counts from LMX text. usage: python tuplet_share_count.py  (reads sets below, prints markdown)"""
import json, re, sys, numpy as np
R = "/data/nfs/ruggsea/historical-omr/"
S = sys.argv[1] if len(sys.argv) > 1 else None
PITCH = re.compile(r"^[A-G]\d+$"); TUP = re.compile(r"^\d+in\d+$")
ACC = {"sharp", "flat", "double-sharp", "flat-flat", "natural", "natural-flat", "natural-sharp"}
BOUND = {"chord", "rest", "rest:measure", "backup", "forward", "measure"}

def line_stats(t):
    """Per line: counts of notes (pitched, incl. grace and chord), rests, tuplet notes, chord-flagged notes, accidentals, dotted notes."""
    toks = t.split(); ev = []; cur = None; prev = None
    for tk in toks:
        if PITCH.match(tk):
            cur = {"n": 1, "chord": prev == "chord", "tup": 0, "dot": 0, "acc": 0}; ev.append(cur)
        elif tk in ("rest", "rest:measure"):
            cur = {"n": 0, "rest": 1, "tup": 0, "dot": 0, "acc": 0}; ev.append(cur)
        elif tk in BOUND: cur = None
        elif cur is not None:
            if TUP.match(tk): cur["tup"] = 1
            elif tk == "dot": cur["dot"] += 1
            elif tk in ACC: cur["acc"] += 1
        prev = tk
    notes = [e for e in ev if e["n"]]
    keys = [toks[i] for i, x in enumerate(toks) if x.startswith("key:fifths:")]
    times = [(toks[i + 1], toks[i + 2]) for i, x in enumerate(toks) if x == "time" and i + 2 < len(toks)]
    return dict(
        notes=len(notes), rests=sum(1 for e in ev if not e["n"]),
        tup=sum(e["tup"] for e in notes), chord=sum(e["chord"] for e in notes),
        acc=sum(e["acc"] for e in notes), dotn=sum(1 for e in notes if e["dot"]),
        has_tup=any(e["tup"] for e in ev), has_chord=any(e["chord"] for e in notes),
        has_time="time" in toks, has_key=bool(keys),
        change=len(set(keys)) > 1 or len(set(times)) > 1)

def load_train(path, ids=None):
    out = {}
    for l in open(path):
        r = json.loads(l)
        if ids is None or r["id"] in ids: out[r["id"]] = r["lmx"]
    return out

def load_eval(p): return {json.loads(l)["id"]: json.loads(l)["lmx"] for l in open(p)}

def summarize(name, d):
    st = [line_stats(t) for t in d.values()]; n = len(st)
    N = sum(s["notes"] for s in st); per = lambda k: 100 * sum(s[k] for s in st) / N
    nn = np.array([s["notes"] for s in st])
    share = lambda k: 100 * sum(1 for s in st if s[k]) / n
    return dict(set=name, n=n, notes=N, line_tup=share("has_tup"), tup100=per("tup"), line_chord=share("has_chord"),
                chord100=per("chord"), mean_notes=nn.mean(), p90=np.percentile(nn, 90), acc100=per("acc"),
                rest100=100 * sum(s["rests"] for s in st) / N, line_time=share("has_time"), line_key=share("has_key"),
                line_change=share("change"), dot100=per("dotn")), st

if __name__ == "__main__":
    D = R + "data/datasets/"
    lc = json.load(open(D + "olimpic-synthetic-lmxplus/leak_check.json")); we = json.load(open(D + "olimpic-synthetic-lmxplus/work_exclusion.json"))
    allo = load_train(D + "olimpic-synthetic-lmx/train.jsonl")
    usable = set(allo) - set(lc["excluded"]) - set(we["excluded_lines"])
    sets = {"OLiMPiC synthetic train, all": allo,
            "OLiMPiC synthetic train, usable 8,219": {k: v for k, v in allo.items() if k in usable},
            "rendered-128k-lmx": load_train(D + "rendered-128k-lmx/train.jsonl"),
            "rendered-plus-verovio-lmx": load_train(D + "rendered-plus-verovio-lmx/train.jsonl"),
            "rendered-plus-musescore-lmx": load_train(D + "rendered-plus-musescore-lmx/train.jsonl"),
            "EVAL olimpic-scanned tuning": load_eval(S + "/olimpic_tuning.jsonl"),
            "EVAL smb-dev2": load_eval(S + "/smb_dev2.jsonl"),
            "EVAL olimpic-drawn": load_eval(S + "/olimpic_drawn.jsonl")}
    rows = []; allst = {}
    for k, d in sets.items():
        r, st = summarize(k, d); rows.append(r); allst[k] = (list(d), st)
    hdr = ["set", "n lines", "n notes", "lines w/ tuplet %", "tuplet notes /100", "lines w/ chord %", "chord notes /100", "notes/line mean", "notes/line p90",
           "accid /100", "rests /100", "lines w/ time token %", "lines w/ key token %", "lines w/ key or time change %", "dotted notes /100"]
    print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))
    for r in rows:
        print(f"| {r['set']} | {r['n']:,} | {r['notes']:,} | {r['line_tup']:.1f} | {r['tup100']:.2f} | {r['line_chord']:.1f} | {r['chord100']:.2f} | {r['mean_notes']:.1f} | {r['p90']:.0f} | {r['acc100']:.1f} | {r['rest100']:.1f} | {r['line_time']:.1f} | {r['line_key']:.1f} | {r['line_change']:.1f} | {r['dot100']:.1f} |")
    json.dump({k: {"ids": v[0], "tup": [s["tup"] for s in v[1]], "notes": [s["notes"] for s in v[1]]} for k, v in allst.items() if k.startswith("EVAL")}, open(S + "/eval_perline.json", "w"))
