"""ops/render_lines.py: 4 staves stay 4 staves, a system under the note threshold is dropped, the same input gives the same ids.
Verovio route only (MuseScore needs Xvfb); run: .venv/bin/python -m pytest tests/test_render_lines.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
import render_lines as R  # noqa: E402


def score(n_parts: int, n_measures: int = 8) -> bytes:
    plist = "".join(f'<score-part id="P{p}"><part-name>Part {p}</part-name></score-part>' for p in range(1, n_parts + 1))
    steps = "CDEFGAB"
    body = ""
    for p in range(1, n_parts + 1):
        ms = ""
        for m in range(1, n_measures + 1):
            attrs = '<attributes><divisions>1</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes>' if m == 1 else ""
            notes = "".join(f"<note><pitch><step>{steps[(m + k + p) % 7]}</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><type>quarter</type></note>" for k in range(4))
            ms += f'<measure number="{m}">{attrs}{notes}</measure>'
        body += f'<part id="P{p}">{ms}</part>'
    return f'<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><part-list>{plist}</part-list>{body}</score-partwise>'.encode()


def run(xml, min_notes, cid="QmAAtest"):
    with tempfile.TemporaryDirectory() as d:
        return R.process_score(xml, cid, "verovio", min_notes, Path(d), strict=True)


def test_four_staves_kept():
    rows, c, _ = run(score(4), min_notes=1)
    assert rows, dict(c)
    for r in rows:
        assert r["ekern"].split("\n")[0] == "\t".join(["**ekern_1.0"] * 4)
        assert r["staves"] == 4 and r["lmx"] is None


def test_system_below_note_threshold_is_dropped():
    rows, c, _ = run(score(1), min_notes=10 ** 6)
    assert rows == [] and c["dropped_below_note_threshold"] > 0 and c["systems_candidates"] > 0
    rows, c, _ = run(score(1), min_notes=1)
    assert rows and c["dropped_below_note_threshold"] == 0


def test_same_input_same_ids():
    a, _, _ = run(score(1), 1)
    b, _, _ = run(score(1), 1)
    assert [r["id"] for r in a] == [r["id"] for r in b] and [r["ekern"] for r in a] == [r["ekern"] for r in b]
    assert a[0]["lmx"].startswith("measure")


# ---- cap / nested / reuse / subset (no renderer needed) ----

def test_nested_systems_are_a_prefix_as_the_cap_grows():
    for cid in ("QmAA", "QmBB", "QmCC"):
        for n in (5, 9, 30, 120):
            ranked = sorted(range(n), key=lambda i: R.md5int(f"{cid}{i}"))
            for c in (4, 8, 22, 26):
                assert R.pick_systems(cid, n, c, True) == sorted(ranked[:c])
                assert set(R.pick_systems(cid, n, c, True)) <= set(R.pick_systems(cid, n, c + 1, True))
    assert R.pick_systems("QmAA", 6, 8, True) == list(range(6))
    assert R.pick_systems("QmAA", 20, 8, False) == [i * 20 // 8 for i in range(8)]   # default mode unchanged (cap-8 32k set)


def test_is_done_reuse_rule():
    e = lambda n, cap=None: {**({} if cap is None else {"cap": cap}), "by": {"verovio": {"counts": {"systems_total": n}}}}
    assert R.is_done(e(5), 22) and R.is_done(e(8), 22)      # old entry without cap = cap 8, all systems rendered
    assert not R.is_done(e(9), 22) and not R.is_done(e(30), 22)
    assert R.is_done(e(30, 22), 22) and not R.is_done(e(30, 22), 26)


def fake_set(d: Path, n=400):
    import json
    rows, bad = [], {}
    for i in range(n):
        ren = "musescore" if i % 2 else "verovio"
        staves = 1 + (i % 5 == 0)
        rows.append({"id": f"{ren}/Qm{i}/s0", "score": f"Qm{i}", "image": "x", "ekern": "\t".join(["**ekern_1.0"] * staves) + "\n*-\n", "lmx": "m", "lmx_tokens": 1})
        if i % 7 == 0:
            bad[rows[-1]["id"]] = [0.5, "x"]
    (d / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "leak_check.json").write_text(json.dumps({"excluded": bad}))
    return {r["id"] for r in rows}, set(bad)


def test_subset_deterministic_exact_size_only_usable_stratified():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        allids, bad = fake_set(d)
        info = R.write_subset(d, 100, 0)
        got = (d / "subsets/0k_ids.txt").read_text().split()
        assert len(got) == len(set(got)) == 100 == info["ids"]
        assert set(got) <= allids - bad
        again = R.write_subset(d, 100, 0)
        assert (d / "subsets/0k_ids.txt").read_text().split() == got
        R.write_subset(d, 100, 1)
        assert (d / "subsets/0k_ids.txt").read_text().split() != got
        for key, (took, have) in info["by_stratum"].items():
            assert abs(took - 100 * have / info["usable"]) < 1      # proportional to the usable lines of the stratum


def test_reuse_from_copies_entries_and_images_and_rewrites_paths():
    import json
    with tempfile.TemporaryDirectory(dir=R.ROOT / "tmp") as t:
        src, out = Path(t) / "src", Path(t) / "out"
        (src / "images/verovio/ab").mkdir(parents=True); out.mkdir()
        (src / "images/verovio/ab/Qm_s0.png").write_bytes(b"png")
        rel = lambda p: str(p.relative_to(R.ROOT))
        mk = lambda n: {"score": f"mxl/ab/{n}.mxl", "by": {"verovio": {"counts": {"systems_total": n}, "rows": [{"id": f"verovio/Qm{n}/s0", "image": rel(src / "images/verovio/ab/Qm_s0.png")}]}}}
        (src / "journal.jsonl").write_text(json.dumps(mk(5)) + "\n" + json.dumps(mk(30)) + "\n")
        n = R.reuse_from(src, out, 22)
        got = [json.loads(l) for l in open(out / "journal.jsonl")]
        assert n == 1 and [g["score"] for g in got] == ["mxl/ab/5.mxl"]       # the 30-system score needs a re-render
        img = got[0]["by"]["verovio"]["rows"][0]["image"]
        assert img.startswith(rel(out)) and (R.ROOT / img).read_bytes() == b"png"
        assert R.reuse_from(src, out, 22) == 0                                  # idempotent
        assert (src / "images/verovio/ab/Qm_s0.png").exists()                   # source untouched
