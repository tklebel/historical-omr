"""MusicXML bar model for round C (LMX-delinearized) outputs: parse a part into measures -> voice blocks -> events, and
write back changed durations (type/dots/time-modification/tuplet marks; divisions rescaled when needed).
Plain python (ElementTree), no music21.

Event: one chord/note, a rest, or a forward gap of a voice block. Fields: kind ('note'|'rest'|'fwd'), els (note elements
or the forward element), dur (Fraction of a whole note), on (onset in the bar), voice key (staff, voice), pitches.
"""
import copy
import xml.etree.ElementTree as ET
from fractions import Fraction

TYPES = {"breve": Fraction(2), "whole": Fraction(1), "half": Fraction(1, 2), "quarter": Fraction(1, 4),
         "eighth": Fraction(1, 8), "16th": Fraction(1, 16), "32nd": Fraction(1, 32), "64th": Fraction(1, 64),
         "128th": Fraction(1, 128)}
TYPE_OF = {v: k for k, v in TYPES.items()}


def spell(d):
    """Fraction (whole notes) -> (type, dots, tuplet actual, normal) or None. Plain, dotted, double-dotted, triplets,
    dotted triplets, quintuplets (5:4), sextuplets written as triplets of the half value."""
    for (a, n) in ((1, 1), (3, 2), (5, 4), (7, 4)):
        base = d * a / n
        for dots, f in ((0, Fraction(1)), (1, Fraction(3, 2)), (2, Fraction(7, 4))):
            b = base / f
            if b in TYPE_OF:
                return TYPE_OF[b], dots, a, n
    return None


class Event:
    __slots__ = ("kind", "els", "dur", "on", "voice", "pitches", "x", "staff", "tup")

    def __init__(self, kind, els, dur, on, voice, pitches, staff, tup):
        self.kind, self.els, self.dur, self.on, self.voice = kind, els, dur, on, voice
        self.pitches, self.staff, self.tup = pitches, staff, tup
        self.x = None


def pitch_of(n):
    p = n.find("pitch")
    if p is None:
        return None
    return p.find("step").text + p.find("octave").text


class Measure:
    def __init__(self, el, div, index):
        self.el, self.div, self.index = el, div, index
        self.blocks = []  # list of lists of events (one per voice block between backups)
        self.ok = True
        self.parse()

    def parse(self):
        div = self.div
        cur, last_on = Fraction(0), Fraction(0)
        block = []
        for ch in list(self.el):
            if ch.tag == "attributes" and ch.find("divisions") is not None:
                div = int(ch.find("divisions").text)
                self.div = div
            elif ch.tag == "backup":
                cur -= Fraction(int(ch.find("duration").text), 4 * div)
                if block:
                    self.blocks.append(block)
                block = []
            elif ch.tag == "forward":
                d = Fraction(int(ch.find("duration").text), 4 * div)
                block.append(Event("fwd", [ch], d, cur, None, [], None, False))
                cur += d
            elif ch.tag == "note":
                if ch.find("grace") is not None or ch.find("cue") is not None:
                    continue
                if ch.find("duration") is None:
                    self.ok = False
                    continue
                d = Fraction(int(ch.find("duration").text), 4 * div)
                st = ch.find("staff"); vo = ch.find("voice")
                key = (st.text if st is not None else "1", vo.text if vo is not None else "1")
                if ch.find("chord") is not None and block and block[-1].kind == "note":
                    block[-1].els.append(ch)
                    p = pitch_of(ch)
                    if p:
                        block[-1].pitches.append(p)
                    continue
                kind = "rest" if ch.find("rest") is not None else "note"
                ev = Event(kind, [ch], d, cur, key, [pitch_of(ch)] if kind == "note" and pitch_of(ch) else [], key[0],
                           ch.find("time-modification") is not None)
                block.append(ev)
                last_on = cur
                cur += d
        if block:
            self.blocks.append(block)
        # forward events take the voice of the next (or previous) event in their block
        for b in self.blocks:
            keys = [e.voice for e in b if e.voice is not None]
            if not keys:
                self.ok = False
                continue
            nxt = None
            for e in reversed(b):
                if e.voice is not None:
                    nxt = e.voice
                elif nxt is not None:
                    e.voice = nxt; e.staff = nxt[0]
            for e in b:
                if e.voice is None:
                    e.voice = keys[-1]; e.staff = keys[-1][0]
            if len(set(keys)) > 1:  # a block mixing voices is unusual; keep but mark
                self.ok = self.ok and True
        # every voice block starts at the bar start (LMX writes late starts as explicit forwards); a block that the
        # source places elsewhere (a wrongly sized <backup>) is shifted to 0. orig_start keeps where it was.
        self.orig_start = []
        for b in self.blocks:
            s0 = b[0].on if b else Fraction(0)
            self.orig_start.append(s0)
            for e in b:
                e.on -= s0

    def shifted(self):
        return any(s != 0 for s in self.orig_start)

    def voices(self):
        """voice key -> list of events in onset order (all blocks of that voice)."""
        out = {}
        for b in self.blocks:
            for e in b:
                out.setdefault(e.voice, []).append(e)
        for k in out:
            out[k].sort(key=lambda e: e.on)
        return out

    def block_start(self, b):
        return b[0].on if b else Fraction(0)


def parse_part(path):
    root = ET.parse(path).getroot()
    parts = root.findall("part")
    if len(parts) != 1:
        return root, None
    div = 1
    ms = []
    for i, m in enumerate(parts[0].findall("measure")):
        M = Measure(m, div, i)
        div = M.div
        ms.append(M)
    return root, ms


def time_sig_lengths(ms):
    """Bar length from the time signature in force per measure (None where none)."""
    out, cur = [], None
    for M in ms:
        for at in M.el.findall("attributes"):
            t = at.find("time")
            if t is not None and t.find("beats") is not None:
                try:
                    cur = Fraction(int(t.find("beats").text), int(t.find("beat-type").text))
                except ValueError:
                    pass
        out.append(cur)
    return out


# ---------------- writing ----------------
def needed_factor(durs, div):
    """Smallest integer f so that every duration * 4 * div * f is an integer."""
    import math
    f = 1
    for d in durs:
        q = d * 4 * div * f
        if q.denominator != 1:
            f *= q.denominator // math.gcd(q.denominator, 1)
            q = d * 4 * div * f
            assert q.denominator == 1
    return f


def rescale_part(ms, f):
    """Multiply divisions and every duration in the part by f."""
    if f == 1:
        return
    for M in ms:
        for ch in M.el.iter():
            if ch.tag == "divisions":
                ch.text = str(int(ch.text) * f)
            elif ch.tag == "duration":
                ch.text = str(int(ch.text) * f)
        M.div *= f


NOTE_ORDER = ["grace", "cue", "chord", "pitch", "unpitched", "rest", "duration", "tie", "instrument", "footnote", "level",
              "voice", "type", "dot", "accidental", "time-modification", "stem", "notehead", "notehead-text", "staff",
              "beam", "notations", "lyric", "play", "listen"]


def _reorder(n):
    kids = list(n)
    rank = {t: i for i, t in enumerate(NOTE_ORDER)}
    kids.sort(key=lambda k: rank.get(k.tag, len(rank)))
    for k in list(n):
        n.remove(k)
    for k in kids:
        n.append(k)


def set_note_duration(n, d, div):
    sp = spell(d)
    n.find("duration").text = str(int(d * 4 * div))
    if sp is None:
        return False
    typ, dots, a, nn = sp
    t = n.find("type")
    if t is None:
        t = ET.SubElement(n, "type")
    t.text = typ
    for dot in n.findall("dot"):
        n.remove(dot)
    for _ in range(dots):
        ET.SubElement(n, "dot")
    tm = n.find("time-modification")
    if tm is not None:
        n.remove(tm)
    no = n.find("notations")
    if no is not None:
        for tu in no.findall("tuplet"):
            no.remove(tu)
    if a != 1:
        tm = ET.SubElement(n, "time-modification")
        ET.SubElement(tm, "actual-notes").text = str(a)
        ET.SubElement(tm, "normal-notes").text = str(nn)
    _reorder(n)
    return True


def mark_tuplets(M):
    """Tuplet start/stop notations per voice: a run of tuplet events (same ratio) starts at a run start and stops when the
    run's accumulated time reaches a whole number of normal units (beat grid)."""
    for key, evs in M.voices().items():
        run = []
        acc = Fraction(0)
        for e in evs:
            if e.kind == "fwd":
                run, acc = [], Fraction(0)
                continue
            n = e.els[0]
            tm = n.find("time-modification")
            if tm is None:
                run, acc = [], Fraction(0)
                continue
            a = int(tm.find("actual-notes").text); nn = int(tm.find("normal-notes").text)
            run.append(e); acc += e.dur * a / nn
            # complete when acc (in normal-note time) is a multiple of the run's first type value times nn
            base = TYPES[n.find("type").text] if n.find("type") is not None and n.find("type").text in TYPES else e.dur
            if acc % (base * nn) == 0 or (e.dur * len(run) * a / nn) % Fraction(1, 4) == 0:
                for i, r in enumerate(run):
                    for el in r.els[:1]:
                        no = el.find("notations")
                        if no is None:
                            no = ET.SubElement(el, "notations")
                        for tu in no.findall("tuplet"):
                            no.remove(tu)
                        if i == 0:
                            ET.SubElement(no, "tuplet", type="start", bracket="no")
                        if i == len(run) - 1:
                            ET.SubElement(no, "tuplet", type="stop")
                        _reorder(el)
                run, acc = [], Fraction(0)


def rebuild_measure(M, new_dur):
    """In-place rewrite: new_dur maps id(event) -> new duration (whole notes). Changed notes get duration/type/dots/
    time-modification; forward events get their new length; the backups between voice blocks are replaced by one net
    cursor move so that every block keeps its original start. Other elements stay where they are.
    Returns False if a duration cannot be spelled. Call rescale_part first if divisions are too coarse."""
    div = M.div
    ok = True
    kids = list(M.el)
    pos = {id(k): i for i, k in enumerate(kids)}
    # 1. durations
    for b in M.blocks:
        for e in b:
            if id(e) not in new_dur:
                continue
            d = new_dur[id(e)]
            if e.kind == "fwd":
                e.els[0].find("duration").text = str(int(d * 4 * div))
            else:
                for n in e.els:
                    ok &= set_note_duration(n, d, div)
    # 2. cursor moves between blocks
    for bi in range(len(M.blocks) - 1):
        b, nb = M.blocks[bi], M.blocks[bi + 1]
        end = b[0].on + sum(new_dur.get(id(e), e.dur) for e in b)
        start_next = nb[0].on
        last_el = max(pos[id(el)] for e in b for el in e.els)
        first_next = min(pos[id(el)] for e in nb for el in e.els)
        between = [k for k in kids[last_el + 1:first_next] if k.tag in ("backup", "forward")]
        # the forward that opens the next block is an event of that block, not a cursor move
        between = [k for k in between if not any(k is el for e in nb for el in e.els)]
        if not between:
            continue
        net = end - start_next
        anchor = between[0]
        for k in between[1:]:
            M.el.remove(k)
        if net > 0:
            anchor.tag = "backup"; anchor.find("duration").text = str(int(net * 4 * div))
        elif net < 0:
            anchor.tag = "forward"; anchor.find("duration").text = str(int(-net * 4 * div))
        else:
            M.el.remove(anchor)
    # 3. onsets and durations of the model
    for b in M.blocks:
        cur = b[0].on
        for e in b:
            e.dur = new_dur.get(id(e), e.dur)
            e.on = cur
            cur += e.dur
    if new_dur:
        mark_tuplets(M)
    return ok
