"""G9 proofs: sealed test refuses a second look; crashed/truncated/empty predictions keep the denominator
(scored as NED 1); a page musicdiff drops stops the number; a broken baseline fails the reproduction gate."""
import copy
import importlib
import json

import music21 as m21
import pytest

WORKS = ["bach/bwv66.6", "bach/bwv7.7", "bach/bwv10.7", "bach/bwv11.6"]


@pytest.fixture
def h(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import eval.harness as hm
    hm = importlib.reload(hm)
    d = tmp_path / "eval" / "toy"
    d.mkdir(parents=True)
    rows, hm._gt = [], {}
    for i, w in enumerate(WORKS):
        s = m21.converter.parse(m21.corpus.getWork(w))
        gt = d / f"gt{i}.musicxml"
        s.write("musicxml", fp=str(gt), makeNotation=False)
        hm._gt[f"p{i}"] = (gt, s)
        for tier in ("tuning", "test"):
            rows.append({"page_id": f"p{i}", "gt": str(gt), "archive": "A" if i < 2 else "B", "tier": tier})
    (d / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    hm._tmp = tmp_path
    return hm


def perfect(h):
    return {pid: gt for pid, (gt, _) in h._gt.items()}


def test_sealed_test_refuses_second_look(h):
    h.score("m1", "toy", "test", perfect(h))
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m1", "toy", "test", perfect(h))
    h.score("m1", "toy", "tuning", perfect(h))  # dev tiers can be scored any number of times
    h.score("m1", "toy", "tuning", perfect(h))


def test_crash_truncated_empty_keep_the_denominator(h):
    preds = perfect(h)
    trunc = h._tmp / "trunc.musicxml"
    trunc.write_text(preds["p1"].read_text()[:3000])
    empty = h._tmp / "empty.musicxml"
    empty.write_text("")
    preds.update({"p0": None, "p1": trunc, "p2": empty})  # crash, truncated, empty
    r = h.score("m2", "toy", "tuning", preds)
    assert r["n_pages"] == 4 and r["n_replaced_by_placeholder"] == 2
    by = {p["page_id"]: p for p in r["pages"]}
    for pid in ("p0", "p1", "p2"):
        assert by[pid]["ed"] > 0 and by[pid]["ed"] == by[pid]["numsyms"], (pid, by[pid])  # NED 1
    assert by["p3"]["ed"] == 0
    assert r["headline_worst_archive"][0] == "A"


def test_dropped_page_means_no_number(h, monkeypatch):
    real = h._parse_csv
    monkeypatch.setattr(h, "_parse_csv", lambda p: {k: v for k, v in real(p).items() if k != 2})
    with pytest.raises(h.HarnessRefused, match="no number emitted"):
        h.score("m3", "toy", "tuning", perfect(h))


def test_broken_baseline_fails_reproduction_gate(h):
    good = h.score("base", "toy", "tuning", perfect(h))
    assert h.reproduction_gate(good, 0.0, 0.01, "toy paper T1")["status"] == "reproduced"
    broken = {}
    for pid, (gt, s) in h._gt.items():  # e.g. wrong input resolution -> many wrong pitches
        t = copy.deepcopy(s)
        for n in list(t.recurse().notes)[::3]:
            for x in (n.notes if n.isChord else [n]):
                x.pitch.octave += 1
        p = h._tmp / f"broken_{pid}.musicxml"
        t.write("musicxml", fp=str(p), makeNotation=False)
        broken[pid] = p
    bad = h.score("base-broken", "toy", "tuning", broken)
    assert h.reproduction_gate(bad, 0.0, 0.01, "toy paper T1")["status"] == "unreproduced"


def test_wrong_format_predictions_refused(h):
    p = h._tmp / "x.krn"
    p.write_text("**kern\n*-\n")
    with pytest.raises(h.HarnessRefused, match="format"):
        h.score("m4", "toy", "tuning", dict(perfect(h), p0=p))


def test_wrong_scorer_commit_refused(h, monkeypatch):
    monkeypatch.setattr(h, "SCORER_COMMIT", "0" * 40)
    with pytest.raises(h.HarnessRefused, match="pinned"):
        h.score("m5", "toy", "tuning", perfect(h))
