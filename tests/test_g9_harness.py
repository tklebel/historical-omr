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
    hm._ck1, hm._ck2 = tmp_path / "w1.bin", tmp_path / "w2.bin"
    hm._ck1.write_bytes(b"weights one")
    hm._ck2.write_bytes(b"weights two")
    return hm


def perfect(h):
    return {pid: gt for pid, (gt, _) in h._gt.items()}


def test_sealed_test_refuses_second_look(h):
    h.score("m1", "toy", "test", perfect(h), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m1", "toy", "test", perfect(h), checkpoint=h._ck1)
    h.score("m1", "toy", "tuning", perfect(h))  # dev tiers can be scored any number of times
    h.score("m1", "toy", "tuning", perfect(h))


def test_renamed_model_same_weights_gets_no_second_look(h):
    h.score("m1", "toy", "test", perfect(h), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m1-renamed", "toy", "test", perfect(h), checkpoint=h._ck1)
    h.score("m1", "toy", "test", perfect(h), checkpoint=h._ck2)  # different weights: its own look


def test_test_and_confirm_need_their_keys(h):
    with pytest.raises(h.HarnessRefused, match="checkpoint"):
        h.score("m", "toy", "test", perfect(h))
    with pytest.raises(h.HarnessRefused, match="checkpoint"):
        h.score("m", "toy", "test", perfect(h), checkpoint=h._tmp / "no_such_weights.bin")
    with pytest.raises(h.HarnessRefused, match="stage"):
        h.score("m", "toy", "confirm", perfect(h), checkpoint=h._ck1)


def test_crash_inside_scoring_does_not_consume_the_look_but_is_visible(h, monkeypatch):
    real = h._parse_csv
    monkeypatch.setattr(h, "_parse_csv", lambda p: {k: v for k, v in real(p).items() if k != 2})
    with pytest.raises(h.HarnessRefused, match="no number emitted"):
        h.score("m", "toy", "test", perfect(h), checkpoint=h._ck1)
    events = [r["event"] for r in h._read_ledger("test")]
    assert events == ["attempted", "failed"]
    monkeypatch.setattr(h, "_parse_csv", real)
    h.score("m", "toy", "test", perfect(h), checkpoint=h._ck1)  # the look was not burned
    assert [r["event"] for r in h._read_ledger("test")][-2:] == ["attempted", "scored"]
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "test", perfect(h), checkpoint=h._ck1)


def test_concurrent_sealed_calls_only_one_gets_the_look(h):
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    q = ctx.Queue()

    def go():
        try:
            h.score("m", "toy", "test", perfect(h), checkpoint=h._ck1)
            q.put("ok")
        except h.HarnessRefused:
            q.put("refused")
    ps = [ctx.Process(target=go) for _ in range(3)]
    [p.start() for p in ps]
    [p.join() for p in ps]
    got = sorted(q.get() for _ in ps)
    assert got == ["ok", "refused", "refused"], got


def test_confirm_once_per_set_stage_checkpoint(h):
    rows = [json.loads(l) for l in (h._tmp / "eval" / "toy" / "manifest.jsonl").read_text().splitlines()]
    rows += [dict(r, tier="confirm") for r in rows if r["tier"] == "tuning"]
    (h._tmp / "eval" / "toy" / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    h.score("m", "toy", "confirm", perfect(h), checkpoint=h._ck1, stage="s1")
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "confirm", perfect(h), checkpoint=h._ck1, stage="s1")
    h.score("m", "toy", "confirm", perfect(h), checkpoint=h._ck1, stage="s2")
    h.score("m", "toy", "confirm", perfect(h), checkpoint=h._ck2, stage="s1")


def _fake(ned_per_page, ids):
    return {"omr_ned": sum(ned_per_page) / len(ned_per_page),
            "pages": [{"page_id": i, "ed": int(e * 100), "numsyms": 100} for i, e in zip(ids, ned_per_page)]}


def test_bootstrap_ci_is_a_real_interval(h):
    pages = [{"page_id": str(i), "ed": e, "numsyms": 100} for i, e in enumerate([0, 10, 20, 30, 40, 50] * 5)]
    lo, hi = h.bootstrap_ci(pages)
    assert lo < h._ned(pages) < hi and hi - lo > 0.02 and 0 < lo and hi < 0.5


def test_paired_bootstrap_sign_and_not_always_a_win(h):
    ids = [f"p{i}" for i in range(20)]
    good = _fake([0.1 + 0.01 * (i % 3) for i in range(20)], ids)
    bad = _fake([0.5 + 0.01 * (i % 3) for i in range(20)], ids)
    worse = h.paired_bootstrap(bad, good)  # bad - good > 0 everywhere
    assert worse["delta"] > 0 and worse["ci95"][0] > 0
    better = h.paired_bootstrap(good, bad)
    assert better["delta"] < 0 and better["ci95"][1] < 0
    same = h.paired_bootstrap(good, good)
    assert same["delta"] == 0 and same["ci95"] == [0.0, 0.0]
    noisy = _fake([0.1 + 0.3 * ((i * 7) % 2) for i in range(20)], ids)
    flat = _fake([0.1 + 0.3 * ((i * 5 + 1) % 2) for i in range(20)], ids)  # same mean, different pages
    lo, hi = h.paired_bootstrap(noisy, flat)["ci95"]
    assert lo < 0 < hi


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
    errs = {}
    for pg in bad["pages"]:
        for k, v in pg["errors"].items():
            errs[k] = errs.get(k, 0) + v
    assert errs and sum(errs.values()) > 0, "octave-shifted notes must show up in per-error-type counts"
    assert any("note" in k.lower() or "pitch" in k.lower() for k in errs), errs


def test_wrong_format_predictions_refused(h):
    p = h._tmp / "x.krn"
    p.write_text("**kern\n*-\n")
    with pytest.raises(h.HarnessRefused, match="format"):
        h.score("m4", "toy", "tuning", dict(perfect(h), p0=p))


def test_wrong_scorer_commit_refused(h, monkeypatch):
    monkeypatch.setattr(h, "SCORER_COMMIT", "0" * 40)
    with pytest.raises(h.HarnessRefused, match="pinned"):
        h.score("m5", "toy", "tuning", perfect(h))


def _octave_shifted(h, tag):
    out = {}
    for pid, (gt, s) in h._gt.items():
        t = copy.deepcopy(s)
        for n in list(t.recurse().notes)[::2]:
            for x in (n.notes if n.isChord else [n]):
                x.pitch.octave += 1
        p = h._tmp / f"{tag}_{pid}.musicxml"
        t.write("musicxml", fp=str(p), makeNotation=False)
        out[pid] = p
    return out


def _musicdiff_total_row(h, preds):
    """Run the pinned musicdiff ourselves on the same files and read its own Total row (ed, numsyms)."""
    import csv
    import subprocess
    import sys
    work = h._tmp / "md_direct"
    for sub in ("gt", "pred", "out"):
        (work / sub).mkdir(parents=True)
    for i, pid in enumerate(sorted(h._gt)):
        (work / "gt" / f"{i}.musicxml").write_bytes(h._gt[pid][0].read_bytes())
        (work / "pred" / f"{i}.musicxml").write_bytes(preds[pid].read_bytes())
    subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                    "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, check=True, capture_output=True)
    rows = list(csv.reader(open(work / "out" / "output.csv"), skipinitialspace=True))
    header = rows[0]
    total = next(r for r in rows[1:] if r and r[0] == "Total:")
    d = dict(zip(header, total))
    return int(d["OMR-ED (OMR Edit Distance)"]), int(d["total numsyms (in both scores)"])


def test_headline_is_pooled_and_equals_musicdiffs_own_total_row(h):
    preds = _octave_shifted(h, "oct")
    ed, numsyms = _musicdiff_total_row(h, preds)
    r = h.score("m", "toy", "tuning", preds)
    assert 0 < ed < numsyms
    assert r["omr_ned"] == pytest.approx(ed / numsyms, abs=1e-12)
    per_page_mean = sum(p["ed"] / p["numsyms"] for p in r["pages"]) / len(r["pages"])
    assert abs(per_page_mean - ed / numsyms) > 0.003, "test data must separate pooled from per-page mean"


def test_harness_hash_changes_when_any_scoring_code_or_version_changes(h, monkeypatch, tmp_path):
    base = h.harness_hash()
    assert base == h.harness_hash() and len(base) == 16
    fake_root = tmp_path / "root"
    (fake_root / "ir").mkdir(parents=True)
    real_ir = (h.PROJECT / "ir" / "score_ir.py").read_bytes()
    (fake_root / "ir" / "score_ir.py").write_bytes(real_ir)
    monkeypatch.setattr(h, "PROJECT", fake_root)
    assert h.harness_hash() == base  # identical copy -> identical stamp
    (fake_root / "ir" / "score_ir.py").write_bytes(real_ir + b"\n# changed\n")
    assert h.harness_hash() != base
    (fake_root / "ir" / "score_ir.py").write_bytes(real_ir)
    other = tmp_path / "harness_copy.py"
    other.write_bytes(open(h.__file__, "rb").read() + b"\n# changed\n")
    monkeypatch.setattr(h, "__file__", str(other))
    assert h.harness_hash() != base
    monkeypatch.undo()
    monkeypatch.setattr(h, "_installed_scorer_commit", lambda: "f" * 40)
    assert h.harness_hash() != base
    monkeypatch.undo()
    monkeypatch.setattr(h.md, "version", lambda name: "0.0.0")
    assert h.harness_hash() != base


def test_result_carries_the_current_harness_hash(h):
    assert h.score("m", "toy", "tuning", perfect(h))["harness_hash"] == h.harness_hash()


def test_per_archive_scores_differ_and_headline_is_the_worst(h):
    preds = perfect(h)
    shifted = _octave_shifted(h, "arch")
    preds.update(p0=shifted["p0"], p1=shifted["p1"])  # archive A broken, archive B perfect
    r = h.score("m", "toy", "tuning", preds)
    assert r["per_archive"]["B"] == 0.0
    assert r["per_archive"]["A"] > r["omr_ned"] > 0
    assert r["headline_worst_archive"][0] == "A" and r["headline_worst_archive"][1] == r["per_archive"]["A"]


def test_sealed_look_is_keyed_on_weight_bytes_not_path_or_caller_string(h):
    same_bytes_elsewhere = h._tmp / "renamed_copy.bin"
    same_bytes_elsewhere.write_bytes(h._ck1.read_bytes())
    h.score("m", "toy", "test", perfect(h), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "test", perfect(h), checkpoint=same_bytes_elsewhere)
    row = [r for r in h._read_ledger("test") if r["event"] == "scored"][0]
    import hashlib
    assert row["checkpoint_sha256"] == hashlib.sha256(b"weights one").hexdigest()
    with pytest.raises(TypeError):  # the old caller-supplied hash string is gone
        h.score("m", "toy", "test", perfect(h), checkpoint_sha256="c" * 64)
