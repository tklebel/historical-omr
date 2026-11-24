"""Restore unmarked tuplets in predicted LMX (T198 TUPRULE). Own code, deterministic, conservative.

Idea: scanned triplets often print no "3". The model then writes the notes at full value and the voice is longer than the bar.
The bar length is known from the backup tokens (the model writes them right), else from the time signature, else from the
other bars of the line. For one voice of one bar that is too long (and has no time-modification token), look for windows of
n consecutive events of the same undotted type (3 -> 3in2, 6 -> 6in4, 5 -> 5in4) that make the voice add up exactly.
Wrap them as the truth LMX writes them: "<n>in<m>" right after the note type of every note of the window (chords too),
"tuplet:start" on the first note and "tuplet:stop" on the last note, after beam/tied tokens. No fit: voice unchanged.

usage: tuplet_restore.py <in.jsonl> <out.jsonl>     (rows with page_id, lmx; other keys kept)
"""
import json, re, sys
from fractions import Fraction as F

TYPES = {"breve": F(2), "whole": F(1), "half": F(1, 2), "quarter": F(1, 4), "eighth": F(1, 8), "16th": F(1, 16),
         "32nd": F(1, 32), "64th": F(1, 64), "128th": F(1, 128), "256th": F(1, 256)}
PITCH = re.compile(r"^[A-G]\d$")
HEAD_MOD = {"print-object:no", "grace", "grace:slash", "chord"}
EARLY = re.compile(r"^(dot|natural|sharp|flat|double-sharp|flat-flat|natural-sharp|stem:.*|staff:\d|beam:.*|tied:.*|\d+in\d+)$")
TUP = re.compile(r"^\d+in\d+$")
# (notes, in-time-of): saving = n*d - normal*d*n/n ... computed as d * (n - normal) per window of n notes of value d
import os
RATIOS = [(3, 2), (6, 4), (5, 4)] + ([(2, 3)] if os.environ.get("TUP_2IN3") else [])
MINWIN = int(os.environ.get("TUP_MINWIN", "1"))  # fix a voice only if at least this many tuplet windows are needed
LOG = []  # one dict per fixed voice (for analysis)
BUDGET = 30000  # search nodes per voice; over budget = leave the voice unchanged


def dur(types_tok, ndots):
    return TYPES[types_tok] * (2 - F(1, 2 ** ndots)) if ndots else TYPES[types_tok]


def split_measures(tokens):
    ms, cur = [], None
    for t in tokens:
        if t == "measure":
            cur = []
            ms.append(cur)
        elif cur is not None:
            cur.append(t)
    return ms


def parse_measure(toks):
    """-> (prefix tokens, segments, backups); segments = lists of token lists; backups[i] = duration of the backup group
    that follows segment i (None if last). Each segment is a list of events; an event is a list of notes; a note is a token list.
    Forward events are ('fwd', duration)."""
    segs, backs, cur_tokens, i = [], [], [], 0
    cur_back = None
    pieces = []  # alternating segment token lists and backup durations
    while i < len(toks):
        if toks[i] == "backup":
            total, bt = F(0), []
            while i + 1 < len(toks) and toks[i] == "backup" and toks[i + 1] in TYPES:
                total += TYPES[toks[i + 1]]
                bt += toks[i:i + 2]
                i += 2
            if not bt:  # stray 'backup' token: keep as plain token
                cur_tokens.append(toks[i])
                i += 1
                continue
            pieces.append(cur_tokens)
            backs.append((total, bt))
            cur_tokens = []
        else:
            cur_tokens.append(toks[i])
            i += 1
    pieces.append(cur_tokens)
    return pieces, backs


def segment_notes(seg):
    """-> (prefix, notes) ; prefix = tokens before the first note head (clef, key, time ... ); note = dict(tokens, start of head)."""
    notes, prefix, i, n = [], [], 0, len(seg)
    while i < n:
        j = i
        while j < n and seg[j] in HEAD_MOD:
            j += 1
        if j < n and (seg[j] == "rest" or PITCH.match(seg[j])):
            k = j + 1
            while k < n:
                m = k
                while m < n and seg[m] in HEAD_MOD:
                    m += 1
                if m < n and (seg[m] == "rest" or PITCH.match(seg[m])):
                    break
                if seg[k] == "forward":
                    break
                k += 1
            notes.append(seg[i:k])
            i = k
        elif seg[i] == "forward":
            k = i
            total = F(0)
            while k + 1 < n and seg[k] == "forward" and seg[k + 1] in TYPES:
                total += TYPES[seg[k + 1]]
                k += 2
            notes.append(("fwd", total, seg[i:k]))
            i = max(k, i + 1)
        else:
            prefix.append(seg[i])
            i += 1
    return prefix, notes


def note_info(note):
    """(is_grace, is_chord, type_token or None, ndots, has_tm)"""
    if isinstance(note, tuple):
        return None
    grace = "grace" in note[:3]
    chord = "chord" in note[:3]
    ty = next((t for t in note if t in TYPES), None)
    ndots = note.count("dot")
    tm = any(TUP.match(t) for t in note)
    return grace, chord, ty, ndots, tm


def build_events(notes):
    """group notes into events (a chord = note + following chord notes); returns list of dict(notes idx list, dur, key, tm, rest)"""
    events = []
    for idx, nt in enumerate(notes):
        if isinstance(nt, tuple):
            events.append({"idx": [idx], "dur": nt[1], "key": None, "tm": False, "fwd": True})
            continue
        grace, chord, ty, nd, tm = note_info(nt)
        if grace:
            continue
        if ty is None:
            events.append({"idx": [idx], "dur": F(0), "key": None, "tm": tm, "fwd": False, "bad": True})
        elif chord and events and not events[-1].get("fwd"):
            events[-1]["idx"].append(idx)
            events[-1]["tm"] |= tm
        else:
            events.append({"idx": [idx], "dur": dur(ty, nd), "key": (ty, nd), "tm": tm, "fwd": False})
    return events


def solve(events, excess):
    """windows over events making sum saving == excess. -> list of (start_event, n, (a, b)) or None; picks by preference."""
    n_ev = len(events)
    onset = [F(0)]
    for e in events:
        onset.append(onset[-1] + e["dur"])
    cands = {}  # start -> list of (n, a, b, saving)
    for s in range(n_ev):
        e = events[s]
        if e["key"] is None or e["key"][1] != 0:
            continue
        for a, b in RATIOS:
            if s + a > n_ev:
                continue
            if all(events[s + t]["key"] == e["key"] and not events[s + t]["tm"] for t in range(a)):
                cands.setdefault(s, []).append((a, b, e["dur"] * (a - b)))
    sols, nodes = [], [0]

    def dfs(pos, saved, chosen):
        nodes[0] += 1
        if len(sols) > 200 or nodes[0] > BUDGET:
            return
        if saved == excess:
            sols.append(list(chosen))
        if saved >= excess if excess > 0 else saved <= excess:
            return
        for s in range(pos, n_ev):
            for a, b, sv in cands.get(s, []):
                span = events[s]["dur"] * b
                true_onset = onset[s] - saved
                if true_onset % span != 0:
                    continue
                if (excess > 0) != (sv > 0) or abs(saved + sv) > abs(excess):
                    continue
                chosen.append((s, a, b))
                dfs(s + a, saved + sv, chosen)
                chosen.pop()

    dfs(0, F(0), [])
    sols = [s for s in sols if s]
    if not sols or nodes[0] > BUDGET:
        return None
    # prefer fewer odd ratios (only 3in2 best), then more windows of 3in2? keep leftmost: sort by (n of non-3in2 windows, starts)
    sols.sort(key=lambda w: (sum(1 for x in w if (x[1], x[2]) != (3, 2)), [x[0] for x in w]))
    return sols[0], len(sols)


def wrap(note, a, b, first, last):
    out = list(note)
    ty = next(i for i, t in enumerate(out) if t in TYPES)
    out.insert(ty + 1, f"{a}in{b}")
    pos = ty + 2
    while pos < len(out) and EARLY.match(out[pos]):
        pos += 1
    ins = (["tuplet:start"] if first else []) + (["tuplet:stop"] if last else [])
    out[pos:pos] = ins
    return out


def fix_measure(toks, time_len, line_len, stats):
    pieces, backs = parse_measure(toks)
    if backs:
        T, src = backs[0][0], "backup"
    elif time_len is not None:
        T, src = time_len, "time"
    elif line_len is not None:
        T, src = line_len, "line"
    else:
        stats["no_T"] += 1
        return toks, 0
    out_tokens, changed = [], 0
    for si, piece in enumerate(pieces):
        prefix, notes = segment_notes(piece)
        events = build_events(notes)
        total = sum((e["dur"] for e in events), F(0))
        stats["segments"] += 1
        if (not events) or any(e.get("bad") for e in events) or total == T or any(e["tm"] for e in events) \
                or any(t in ("rest:measure",) for nt in notes if not isinstance(nt, tuple) for t in nt):
            res = None
        else:
            stats["mismatch_" + src] += 1
            res = solve(events, total - T) if (total > T or "2in3" in str(RATIOS)) else None
        if res is not None and len(res[0]) < MINWIN:
            stats["skipped_minwin"] += 1
            res = None
        if res is None:
            new_piece = piece
        else:
            sol, nsol = res
            stats["fixed_segments"] += 1
            LOG.append(dict(src=src, nsol=nsol, excess=str(total - T), sol=[tuple(w) for w in sol], n_events=len(events)))
            stats["ambiguous"] += nsol > 1
            new_notes = [list(nt) if not isinstance(nt, tuple) else nt for nt in notes]
            for s, a, b in sol:
                stats["windows_%din%d" % (a, b)] += 1
                for t in range(a):
                    ev = events[s + t]
                    for k, ni in enumerate(ev["idx"]):
                        new_notes[ni] = wrap(notes[ni], a, b, t == 0 and k == 0, t == a - 1 and k == 0)
                        stats["tokens_added"] += 1 + (t == 0 and k == 0) + (t == a - 1 and k == 0)
            new_piece = list(prefix)
            for nt in new_notes:
                new_piece += nt[2] if isinstance(nt, tuple) else nt
            changed += 1
        out_tokens += new_piece
        if si < len(backs):
            # re-emit the backup tokens exactly as they were
            out_tokens += backs[si][1]
    return out_tokens, changed


def time_length(tokens):
    """last time signature seen in the measure tokens -> bar length (Fraction) or None"""
    beats = bt = None
    for t in tokens:
        if t.startswith("beats:"):
            beats = int(t[6:])
        elif t.startswith("beat-type:"):
            bt = int(t[10:])
    return F(beats, bt) if beats and bt else None


def fix_line(lmx, stats):
    tokens = lmx.split()
    ms = split_measures(tokens)
    if not ms:
        return lmx
    # bar lengths per measure from backups (first group)
    backs = []
    for m in ms:
        _, b = parse_measure(m)
        backs.append(b[0][0] if b else None)
    known = [b for b in backs if b]
    line_len = max(set(known), key=known.count) if known else None
    tl, out = None, []
    for m in ms:
        tl = time_length(m) or tl
        new, ch = fix_measure(m, tl, line_len, stats)
        stats["measures_changed"] += ch > 0
        out += ["measure"] + new
    return " ".join(out)


def main(src, dst):
    from collections import Counter
    stats = Counter()
    rows = [json.loads(l) for l in open(src)]
    with open(dst + ".tmp", "w") as f:
        for r in rows:
            r2 = dict(r)
            r2["lmx"] = fix_line(r["lmx"], stats)
            r2["tupfix_changed"] = r2["lmx"] != r["lmx"]
            f.write(json.dumps(r2) + "\n")
    import os
    os.replace(dst + ".tmp", dst)
    print(json.dumps(dict(stats)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
