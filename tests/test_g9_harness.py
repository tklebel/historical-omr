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


def test_sealed_test_refuses_second_look(h):
    h.score("m1", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m1", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    h.score("m1", "toy", "tuning", perfect(h))  # dev tiers can be scored any number of times
    h.score("m1", "toy", "tuning", perfect(h))


def test_renamed_model_same_weights_gets_no_second_look(h):
    h.score("m1", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m1-renamed", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    h.score("m1", "toy", "test", perfect(h, "test"), checkpoint=h._ck2)  # different weights: its own look


def test_test_and_confirm_need_their_keys(h):
    with pytest.raises(h.HarnessRefused, match="checkpoint"):
        h.score("m", "toy", "test", perfect(h, "test"))
    with pytest.raises(h.HarnessRefused, match="checkpoint"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._tmp / "no_such_weights.bin")
    with pytest.raises(h.HarnessRefused, match="stage"):
        h.score("m", "toy", "confirm", {}, checkpoint=h._ck1)


def test_crash_inside_scoring_does_not_consume_the_look_but_is_visible(h, monkeypatch):
    real = h._parse_csv
    monkeypatch.setattr(h, "_parse_csv", lambda p: {k: v for k, v in real(p).items() if k != 2})
    with pytest.raises(h.HarnessRefused, match="no number emitted"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    events = [r["event"] for r in h._read_ledger("test")]
    assert events == ["attempted", "failed"]
    monkeypatch.setattr(h, "_parse_csv", real)
    h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)  # the look was not burned
    assert [r["event"] for r in h._read_ledger("test")][-2:] == ["attempted", "scored"]
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)


def test_concurrent_sealed_calls_only_one_gets_the_look(h):
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    q = ctx.Queue()

    def go():
        try:
            h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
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
    confirm = {}
    for r in [r for r in rows if r["tier"] == "test"]:
        pid, gt = r["page_id"].replace("@test", "@confirm"), Path(r["gt"].replace(".test.", ".confirm."))
        rows.append(dict(r, page_id=pid, gt=str(gt), tier="confirm"))
        confirm[pid] = gt
    (h._tmp / "eval" / "toy" / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    h.score("m", "toy", "confirm", confirm, checkpoint=h._ck1, stage="s1")
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "confirm", confirm, checkpoint=h._ck1, stage="s1")
    h.score("m", "toy", "confirm", confirm, checkpoint=h._ck1, stage="s2")
    h.score("m", "toy", "confirm", confirm, checkpoint=h._ck2, stage="s1")


def _fake(ned_per_page, ids):
    return {"omr_ned": sum(ned_per_page) / len(ned_per_page), "harness_hash": "hhhh", "eval_set": "toy", "tier": "tuning",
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
    h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=same_bytes_elsewhere)
    row = [r for r in h._read_ledger("test") if r["event"] == "scored"][0]
    import hashlib
    assert row["checkpoint_sha256"] == hashlib.sha256(b"weights one").hexdigest()
    with pytest.raises(TypeError):  # the old caller-supplied hash string is gone
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint_sha256="c" * 64)


def _manifest(h):
    path = h._tmp / "eval" / "toy" / "manifest.jsonl"
    return path, [json.loads(l) for l in path.read_text().splitlines()]


def _write(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows))


def test_predictions_for_pages_not_in_the_manifest_are_refused(h):  # M31
    extra = dict(perfect(h), not_in_manifest=h._gt["p0"][0])
    with pytest.raises(h.HarnessRefused, match="not in the manifest"):
        h.score("m", "toy", "tuning", extra)
    with pytest.raises(h.HarnessRefused, match="not in the manifest"):  # a tuning id sent to the test tier
        h.score("m", "toy", "test", dict(perfect(h, "test"), p0=h._gt["p0"][0]), checkpoint=h._ck1)
    assert h._read_ledger("test")[-1]["event"] != "scored"


def test_paired_comparison_over_different_page_sets_is_refused(h):  # M34
    ids = [f"p{i}" for i in range(20)]
    a, b = _fake([0.1] * 20, ids), _fake([0.2] * 19, ids[:19])
    with pytest.raises(h.HarnessRefused, match="same pages"):
        h.paired_bootstrap(a, b)
    with pytest.raises(h.HarnessRefused, match="same pages"):
        h.paired_bootstrap(b, a)
    c = _fake([0.2] * 20, ids[:19] + ["other"])  # same count, one different page
    with pytest.raises(h.HarnessRefused, match="same pages"):
        h.paired_bootstrap(a, c)


@pytest.mark.parametrize("field", ["page_id", "gt", "image_sha256"])
def test_manifest_listing_one_page_in_two_tiers_is_refused(h, field):
    path, rows = _manifest(h)
    for r in rows:
        r["image_sha256"] = f"sha-{r['page_id']}"
    tune, test = rows[0], rows[1]
    test[field] = tune[field]
    _write(path, rows)
    with pytest.raises(h.HarnessRefused, match="two manifest rows"):
        h.load_manifest("toy", "tuning")
    with pytest.raises(h.HarnessRefused, match="two manifest rows"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    assert not [r for r in h._read_ledger("test") if r["event"] == "scored"]


def test_manifest_with_same_gt_bytes_under_two_paths_is_refused(h):
    path, rows = _manifest(h)
    copy = h._tmp / "eval" / "toy" / "copy_of_gt0.musicxml"
    copy.write_bytes(Path(rows[0]["gt"]).read_bytes())
    rows[1]["gt"] = str(copy)
    _write(path, rows)
    with pytest.raises(h.HarnessRefused, match="gt bytes"):
        h.load_manifest("toy", "test")


def test_clean_manifest_still_loads(h):
    assert [len(h.load_manifest("toy", t)) for t in ("tuning", "test")] == [4, 4]


def _swap_gt(h, content):
    path, rows = _manifest(h)
    bad = h._tmp / "eval" / "toy" / "bad_gt.krn"
    bad.write_text(content)
    [r for r in rows if r["page_id"] == "p2"][0]["gt"] = str(bad)
    _write(path, rows)
    return bad


@pytest.mark.parametrize("content", ["", "garbage, not kern", "**kern\n*-\n"])
def test_ground_truth_with_zero_symbols_is_refused_naming_the_page(h, content):
    _swap_gt(h, content)
    preds = perfect(h)
    preds["p2"] = h._tmp / "pred_p2.krn"
    preds["p2"].write_text("**kern\n*clefG2\n4c\n4d\n*-\n")
    with pytest.raises(h.HarnessRefused, match="p2"):
        h.score("m", "toy", "tuning", preds)


def test_empty_ground_truth_in_sealed_tier_does_not_burn_the_look(h):
    path, rows = _manifest(h)
    empty = h._tmp / "eval" / "toy" / "empty_gt.musicxml"
    empty.write_text("")
    [r for r in rows if r["tier"] == "test"][0]["gt"] = str(empty)
    _write(path, rows)
    with pytest.raises(h.HarnessRefused, match="p0@test"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=h._ck1)
    assert not [r for r in h._read_ledger("test") if r["event"] == "scored"]


def _model_dir(tmp_path):
    d = tmp_path / "model"
    (d / "sub").mkdir(parents=True)
    (d / "config.json").write_text("{}")
    (d / "model.safetensors").write_bytes(b"weights")
    (d / "sub" / "tok.json").write_text("tok")
    return d


def test_checkpoint_directory_hash_changes_with_any_file(h, tmp_path):
    d = _model_dir(tmp_path)
    base = h._checkpoint_sha256(d)
    assert base == h._checkpoint_sha256(d) and len(base) == 64
    seen = {base}

    def changed(label):
        new = h._checkpoint_sha256(d)
        assert new not in seen, label
        seen.add(new)
    (d / "model.safetensors").write_bytes(b"weightz"); changed("edited weights")
    (d / "config.json").write_text('{"a":1}'); changed("edited config")
    (d / "sub" / "tok.json").write_text("tok2"); changed("edited nested file")
    (d / "extra.txt").write_text("x"); changed("added file")
    (d / "extra.txt").rename(d / "extra2.txt"); changed("renamed file")
    (d / "config.json").unlink(); changed("removed file")


def test_checkpoint_directory_hash_does_not_depend_on_where_it_lives(h, tmp_path):
    import shutil
    d = _model_dir(tmp_path)
    shutil.copytree(d, tmp_path / "elsewhere")
    assert h._checkpoint_sha256(d) == h._checkpoint_sha256(tmp_path / "elsewhere")


def test_empty_checkpoint_directory_is_refused(h, tmp_path):
    (tmp_path / "empty_dir").mkdir()
    with pytest.raises(h.HarnessRefused, match="no files"):
        h._checkpoint_sha256(tmp_path / "empty_dir")


def test_checkpoint_directory_gets_one_sealed_look(h, tmp_path):
    d = _model_dir(tmp_path)
    h.score("m", "toy", "test", perfect(h, "test"), checkpoint=d)
    with pytest.raises(h.HarnessRefused, match="already opened"):
        h.score("m", "toy", "test", perfect(h, "test"), checkpoint=d)
    (d / "config.json").write_text('{"changed": true}')
    h.score("m", "toy", "test", perfect(h, "test"), checkpoint=d)  # a different model dir: its own look


def test_bootstrap_ci_is_the_2_5_to_97_5_percentile_interval(h):  # N33
    import random
    pages = [{"page_id": str(i), "ed": e, "numsyms": 100} for i, e in enumerate([0, 5, 10, 40, 60, 90] * 5)]
    lo, hi = h.bootstrap_ci(pages, n=2000, seed=0)
    rnd = random.Random(0)
    boot = sorted(h._ned([pages[rnd.randrange(len(pages))] for _ in pages]) for _ in range(2000))
    assert (lo, hi) == (boot[50], boot[1950])
    inside = sum(lo <= b <= hi for b in boot) / len(boot)
    assert 0.94 <= inside <= 0.96, inside  # a 50% interval would hold half of them


@pytest.mark.parametrize("variant", ["comment", "crlf", "date", "mxl"])
def test_same_page_in_two_tiers_is_caught_after_comment_crlf_date_or_mxl_edits(h, variant):
    path, rows = _manifest(h)
    src = Path(rows[0]["gt"])
    copy = h._tmp / "eval" / "toy" / f"variant.{'mxl' if variant == 'mxl' else 'musicxml'}"
    text = src.read_text()
    if variant == "comment":
        copy.write_text(text + "\n<!-- re-export -->")
    elif variant == "crlf":
        copy.write_bytes(text.replace("\n", "\r\n").encode())
    elif variant == "date":
        copy.write_text(text.replace("<software>", "<encoding-date>1999-01-01</encoding-date><software>", 1)
                        if "<software>" in text else text.replace("<work>", "<!--1999-01-01--><work>", 1))
    else:
        m21.converter.parse(str(src)).write("mxl", fp=str(copy))
    assert copy.read_bytes() != src.read_bytes()
    rows[1]["gt"] = str(copy)
    _write(path, rows)
    with pytest.raises(h.HarnessRefused, match="gt music content"):
        h.load_manifest("toy", "test")


@pytest.mark.parametrize("name,content", [
    ("empty_score.musicxml", '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1">'
     '<part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes>'
     '<divisions>1</divisions></attributes></measure></part></score-partwise>'),
    ("clef_only.krn", "**kern\n*clefG2\n*-\n")])
def test_ground_truth_without_notes_is_refused_in_any_format(h, name, content):  # B12
    path, rows = _manifest(h)
    bad = h._tmp / "eval" / "toy" / name
    bad.write_text(content)
    [r for r in rows if r["page_id"] == "p2"][0]["gt"] = str(bad)
    _write(path, rows)
    preds = perfect(h)
    if bad.suffix == ".krn":
        preds["p2"] = h._tmp / "pred_p2.krn"
        preds["p2"].write_text("**kern\n*clefG2\n4c\n*-\n")
    with pytest.raises(h.HarnessRefused, match="p2"):
        h.score("m", "toy", "tuning", preds)


def test_paired_bootstrap_refuses_different_or_missing_harness_hashes(h):  # B14
    ids = [f"p{i}" for i in range(10)]
    a, b = _fake([0.1] * 10, ids), _fake([0.2] * 10, ids)
    del a["harness_hash"], b["harness_hash"]
    with pytest.raises(h.HarnessRefused, match="harness"):
        h.paired_bootstrap(a, b)  # neither carries a hash
    a["harness_hash"], b["harness_hash"] = "aaaa", "bbbb"
    with pytest.raises(h.HarnessRefused, match="'aaaa'.*'bbbb'"):
        h.paired_bootstrap(a, b)
    b["harness_hash"] = "aaaa"
    assert h.paired_bootstrap(a, b)["delta"] < 0


def test_paired_bootstrap_refuses_different_eval_sets_or_tiers(h):
    ids = [f"p{i}" for i in range(10)]
    a, b = _fake([0.1] * 10, ids), _fake([0.2] * 10, ids)  # same page ids, same hash
    b["eval_set"] = "other"
    with pytest.raises(h.HarnessRefused, match="eval set.*'toy'.*'other'"):
        h.paired_bootstrap(a, b)
    b["eval_set"], b["tier"] = "toy", "confirm"
    with pytest.raises(h.HarnessRefused, match="tier.*'tuning'.*'confirm'"):
        h.paired_bootstrap(a, b)
    b["tier"] = "tuning"
    assert h.paired_bootstrap(a, b)["delta"] < 0
