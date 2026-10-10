"""G9 proofs: sealed test refuses a second look; crashed/truncated/empty predictions keep the denominator
(scored as NED 1); a page musicdiff drops stops the number; a broken baseline fails the reproduction gate."""
import copy
import importlib
import json
import shutil
from pathlib import Path

import music21 as m21
import pytest

WORKS = ["bach/bwv66.6", "bach/bwv7.7", "bach/bwv10.7", "bach/bwv11.6"]
SEALED_WORKS = ["bach/bwv13.6", "bach/bwv26.6", "bach/bwv32.6", "bach/bwv36.8"]  # other pages: a sealed copy of a
CONFIRM_WORKS = ["bach/bwv40.3", "bach/bwv44.7", "bach/bwv48.7", "bach/bwv57.8"]  # tuning page would now be refused


def _write_work(work, path):
    m21.converter.parse(m21.corpus.getWork(work)).write("musicxml", fp=str(path), makeNotation=False)


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """Every ground-truth file written and parsed once (with the harness's content-key cache warmed), then copied per test."""
    import eval.harness as hm
    d = tmp_path_factory.mktemp("gt_template")
    scores = {}
    for i, w in enumerate(WORKS):
        scores[i] = m21.converter.parse(m21.corpus.getWork(w))
        scores[i].write("musicxml", fp=str(d / f"gt{i}.musicxml"), makeNotation=False)
    for i in range(4):
        _write_work(SEALED_WORKS[i], d / f"gt{i}.test.musicxml")
        _write_work(CONFIRM_WORKS[i], d / f"gt{i}.confirm.musicxml")
    for f in d.glob("*.musicxml"):
        hm._gt_facts(f)
    return d, scores


@pytest.fixture
def h(tmp_path, monkeypatch, template):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import eval.harness as hm
    hm = importlib.reload(hm)
    d = tmp_path / "eval" / "toy"
    shutil.copytree(template[0], d)
    rows, hm._gt, hm._gt_test = [], {}, {}
    for i in range(4):
        gt, tgt = d / f"gt{i}.musicxml", d / f"gt{i}.test.musicxml"  # sealed pages: own id, own file, own music
        hm._gt[f"p{i}"] = (gt, template[1][i])
        hm._gt_test[f"p{i}@test"] = tgt
        rows.append({"page_id": f"p{i}", "gt": str(gt), "archive": "A" if i < 2 else "B", "tier": "tuning"})
        rows.append({"page_id": f"p{i}@test", "gt": str(tgt), "archive": "A" if i < 2 else "B", "tier": "test"})
    (d / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    hm._tmp = tmp_path
    hm._ck1, hm._ck2 = tmp_path / "w1.bin", tmp_path / "w2.bin"
    hm._ck1.write_bytes(b"weights one")
    hm._ck2.write_bytes(b"weights two")
    return hm


def perfect(h, tier="tuning"):
    if tier == "tuning":
        return {pid: gt for pid, (gt, _) in h._gt.items()}
    return dict(h._gt_test)  # sealed tiers use their own page ids

def _manifest(h):
    path = h._tmp / "eval" / "toy" / "manifest.jsonl"
    return path, [json.loads(l) for l in path.read_text().splitlines()]


def _write(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows))


def load(h, tag):
    try:
        h.load_manifest("toy", "test"); print(f"\n{tag}: ACCEPTED (both tiers load)")
    except h.HarnessRefused as e: print(f"\n{tag}: REFUSED {str(e)[:120]}")

def put_test_copy(h, score, name):
    path, rows = _manifest(h)
    f = h._tmp / "eval" / "toy" / name
    score.write("musicxml", fp=str(f), makeNotation=False) if name.endswith(".musicxml") else score.write(name.rsplit('.',1)[1] if not name.endswith('.krn') else 'humdrum', fp=str(f))
    [r for r in rows if r["page_id"] == "p1@test"][0]["gt"] = str(f)
    _write(path, rows)

def test_nd_one_note_changed(h):
    s = copy.deepcopy(h._gt["p1"][1]); n = list(s.recurse().notes)[5]; n.pitch = n.pitch.transpose(2) if n.isNote else n
    put_test_copy(h, s, "nd1.musicxml"); load(h, "ND1 test copy of tuning p1 with one pitch corrected")

def test_nd_extra_measure(h):
    s = copy.deepcopy(h._gt["p1"][1])
    for p in s.parts:
        ms = list(p.getElementsByClass("Measure")); p.remove(ms[-1])
    put_test_copy(h, s, "nd2.musicxml"); load(h, "ND2 test copy = tuning p1 minus its last measure (page crop)")

def test_nd_parts_reordered(h):
    s = copy.deepcopy(h._gt["p1"][1]); parts = list(s.parts)
    for p in parts: s.remove(p)
    for p in reversed(parts): s.insert(0, p)
    put_test_copy(h, s, "nd3.musicxml"); load(h, "ND3 test copy = tuning p1 with part order reversed")

def test_nd_kern(h):
    s = copy.deepcopy(h._gt["p1"][1])
    put_test_copy(h, s, "nd4.krn"); load(h, "ND4 test copy = tuning p1 exported as kern")

def test_nd_tie_split(h):
    s = copy.deepcopy(h._gt["p1"][1])
    # re-notate a half note as two tied quarters
    import music21 as m
    for n in s.recurse().notes:
        if n.quarterLength == 2 and n.isNote:
            m_ = n.activeSite; off = n.offset; q1 = m.note.Note(n.pitch, quarterLength=1); q2 = m.note.Note(n.pitch, quarterLength=1)
            q1.tie = m.tie.Tie("start"); q2.tie = m.tie.Tie("stop"); m_.remove(n); m_.insert(off, q1); m_.insert(off+1, q2); break
    put_test_copy(h, s, "nd5.musicxml"); load(h, "ND5 test copy = tuning p1 with one half note written as 2 tied quarters")

def test_stale_sidecar(h, monkeypatch):
    import music21 as m
    f = h._gt["p1"][0]
    real = h._gt_facts(f)
    monkeypatch.setattr(h, "_parsed_gt", lambda p: m.stream.Score())   # a later parser / key rule that would see nothing
    again = h._gt_facts(f)
    print(f"\nSIDECAR after parser change: cached {again == real}, notes {again['notes']} (fresh parse would give 0)")

def test_sidecar_threads(h, tmp_path):
    import threading, music21 as m
    d = tmp_path / "gtdir"; d.mkdir()
    for i in range(8): shutil.copy(h._gt[f"p{i%4}"][0], d / f"g{i}.musicxml"); (d / f"g{i}.musicxml").open("a").write(f"<!-- {i} -->")
    errs = []
    def go(i):
        try: h._gt_facts(d / f"g{i}.musicxml")
        except Exception as e: errs.append(type(e).__name__)
    ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    cache = json.loads((d / ".gt_facts.json").read_text())
    print(f"\nSIDECAR 8 threads, 8 files: errors {errs}, entries kept {len(cache)} of 8")

EMPTY = {
 "rests_only.musicxml": '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes><note><rest/><duration>4</duration><type>whole</type></note></measure></part></score-partwise>',
 "rests_only.krn": "**kern\n*clefG2\n*M4/4\n=1\n1r\n*-\n",
 "header_only.krn": "**kern\n*-\n",
 "no_parts.musicxml": '<?xml version="1.0"?><score-partwise version="4.0"><part-list/></score-partwise>',
 "grace_only.musicxml": '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes><note><grace/><pitch><step>C</step><octave>4</octave></pitch><type>eighth</type></note></measure></part></score-partwise>',
 "invisible_notes.musicxml": '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes><note print-object="no"><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note></measure></part></score-partwise>',
 "whitespace.musicxml": "   \n\n",
 "bom_empty.krn": "﻿",
}
@pytest.mark.parametrize("name", list(EMPTY))
def test_empty_gt(h, name):
    path, rows = _manifest(h)
    bad = h._tmp / "eval" / "toy" / name; bad.write_text(EMPTY[name])
    [r for r in rows if r["page_id"] == "p2"][0]["gt"] = str(bad); _write(path, rows)
    preds = perfect(h)
    if bad.suffix == ".krn":
        preds = {k: v for k, v in preds.items() if k != "p2"}  # p2 crash -> placeholder
    try:
        r = h.score("m", "toy", "tuning", preds); pg = [p for p in r["pages"] if p["page_id"] == "p2"][0]
        print(f"\nEMPTY {name}: SCORED gt_numsyms={pg['gt_numsyms']} ed={pg['ed']} numsyms={pg['numsyms']}")
    except h.HarnessRefused as e: print(f"\nEMPTY {name}: REFUSED {str(e)[:110]}")
    except Exception as e: print(f"\nEMPTY {name}: CRASH {type(e).__name__} {str(e)[:110]}")
