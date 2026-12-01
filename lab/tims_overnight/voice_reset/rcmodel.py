"""Round C bars + x from homr (plain python).

- rc_line(path): xbar measures of a round C MusicXML, bar length E per measure (time signature in force, else the line's
  most common self-consistent length), validity per bar.
- homr_notes(path): notes of a homr-written MusicXML (E1 output or stored) with imgpos x: per staff list of
  (bar, onset, pitch, x, duration).
- attach_x(ms, hn): align round C notes to homr notes per staff (LCS on step+octave in (bar, onset, pitch) order) and set
  Event.x (median x of matched notes) and Event.hdur (homr durations of matched notes).
"""
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from fractions import Fraction

import xbar


def primary_keys(voices):
    """Primary voice per staff: lowest voice number with any note/rest in that staff."""
    by = defaultdict(list)
    for k, evs in voices.items():
        if any(e.kind != "fwd" for e in evs):
            by[k[0]].append(k)
    return {st: min(ks, key=lambda k: int(k[1]) if k[1].isdigit() else 99) for st, ks in by.items()}


def voice_end(evs):
    return max((e.on + e.dur for e in evs), default=Fraction(0))


def self_consistent(M):
    v = M.voices()
    prim = primary_keys(v)
    if not prim:
        return None
    ends = {voice_end(v[k]) for k in prim.values()}
    if len(ends) != 1:
        return None
    if any(v[k][0].on != 0 or v[k][0].kind == "fwd" for k in prim.values()):
        return None
    return ends.pop()


def line_E(ms):
    ts = xbar.time_sig_lengths(ms)
    c = Counter(e for e in (self_consistent(M) for M in ms) if e)
    mode = max(c, key=lambda e: (c[e], e)) if c else None
    return [t if t is not None else mode for t in ts], mode


def bar_valid(M, E, partial_ok):
    """(ok, reason). Primary voices start at 0 (no leading forward), end together at E (or < E if partial_ok);
    secondary voices end <= that."""
    if E is None:
        return True, "noE"
    v = M.voices()
    prim = primary_keys(v)
    if not prim:
        return True, "empty"
    ends = {voice_end(v[k]) for k in prim.values()}
    if len(ends) != 1 or any(v[k][0].on != 0 or v[k][0].kind == "fwd" for k in prim.values()):
        return False, "primary"
    Ep = ends.pop()
    if any(voice_end(evs) > Ep for k, evs in v.items() if k not in prim.values()):
        return False, "secondary"
    if Ep == E:
        return True, "full"
    if Ep < E and partial_ok:
        return True, "partial"
    return False, "length"


def rc_line(path):
    root, ms = xbar.parse_part(path)
    if ms is None or not all(M.ok for M in ms):
        return root, None, None
    Es, mode = line_E(ms)
    return root, ms, Es


# ---------------- homr notes with x ----------------
def homr_notes(path):
    root = ET.parse(path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))).getroot()
    parts = root.findall("part")
    out = defaultdict(list)
    if len(parts) != 1:
        return out
    div = 1
    for bi, m in enumerate(parts[0].findall("measure")):
        cur, last_on = Fraction(0), Fraction(0)
        for el in m:
            if el.tag == "attributes" and el.find("divisions") is not None:
                div = int(el.find("divisions").text)
            elif el.tag == "backup":
                cur -= Fraction(int(el.find("duration").text), 4 * div)
            elif el.tag == "forward":
                cur += Fraction(int(el.find("duration").text), 4 * div)
            elif el.tag == "note":
                if el.find("grace") is not None:
                    continue
                d = Fraction(int(el.find("duration").text), 4 * div) if el.find("duration") is not None else Fraction(0)
                chord = el.find("chord") is not None
                on = last_on if chord else cur
                x = None
                for ch in el:
                    if ch.tag is ET.Comment:
                        mm = re.search(r"imgpos:\s*(-?\d+)\s*,\s*(-?\d+)", ch.text or "")
                        if mm:
                            x = int(mm.group(1))
                st = el.find("staff")
                p = el.find("pitch")
                if p is not None:
                    out[st.text if st is not None else "1"].append((bi, on, p.find("step").text + p.find("octave").text, x, d))
                if not chord:
                    last_on = on
                    cur = on + d
    for k in out:
        out[k].sort(key=lambda t: (t[0], t[1], t[2]))
    return out


def lcs_pairs(a, b):
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return []
    prev = [0] * (m + 1)
    rows = []
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        Di, Di1 = D[i], D[i + 1]
        ai = a[i]
        for j in range(m - 1, -1, -1):
            Di[j] = Di1[j + 1] + 1 if ai == b[j] else (Di1[j] if Di1[j] >= Di[j + 1] else Di[j + 1])
    i = j = 0
    out = []
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((i, j)); i += 1; j += 1
        elif D[i + 1][j] >= D[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def attach_x(ms, hn):
    """Set e.x and e.hdur on round C note events from homr notes (per staff LCS on pitch). Returns match stats."""
    rc = defaultdict(list)  # staff -> list of (bar, onset, pitch, event)
    for M in ms:
        for e in (e for b in M.blocks for e in b):
            e.x = None
            if e.kind == "note":
                for p in e.pitches:
                    rc[e.staff].append((M.index, e.on, p, e))
    hdur = {}
    n_rc = n_m = 0
    for st, lst in rc.items():
        lst.sort(key=lambda t: (t[0], t[1], t[2]))
        h = hn.get(st, [])
        pairs = lcs_pairs([t[2] for t in lst], [t[2] for t in h])
        n_rc += len(lst); n_m += len(pairs)
        xs = defaultdict(list); ds = defaultdict(list)
        for i, j in pairs:
            e = lst[i][3]
            if h[j][3] is not None:
                xs[id(e)].append(h[j][3])
            ds[id(e)].append(h[j][4])
        for _, _, _, e in lst:
            if xs.get(id(e)):
                v = sorted(xs[id(e)]); e.x = v[len(v) // 2]
            if ds.get(id(e)):
                hdur[id(e)] = Counter(ds[id(e)]).most_common(1)[0][0]
    return {"rc_notes": n_rc, "matched": n_m}, hdur


def align_durations(ms, notes):
    """id(event) -> duration of the matched evidence notes (most common), per staff LCS on step+octave."""
    rc = defaultdict(list)
    for M in ms:
        for e in (e for b in M.blocks for e in b):
            if e.kind == "note":
                for p in e.pitches:
                    rc[e.staff].append((M.index, e.on, p, e))
    out = {}
    for st, lst in rc.items():
        lst.sort(key=lambda t: (t[0], t[1], t[2]))
        h = notes.get(st, [])
        ds = defaultdict(list)
        for i, j in lcs_pairs([t[2] for t in lst], [t[2] for t in h]):
            ds[id(lst[i][3])].append(h[j][4])
        for _, _, _, e in lst:
            if ds.get(id(e)):
                out[id(e)] = Counter(ds[id(e)]).most_common(1)[0][0]
    return out
