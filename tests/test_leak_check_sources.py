"""Planted cases for ops/leak_check_sources.py (v2 rule). Each planted copy must be excluded, the unrelated file and the broken
file handled; LEAK_CHECK_DISABLE=1 turns the check off, which must make every planted assertion fail (shown 2026-11-03).
Planted: a CollabScore page (missing from the v1 cache), a short (<40 n-grams) page, a re-voiced copy (all parts of a page merged into one
part, which the per-part rule of v1 cannot see), a copy with only the second half of the measures, plus the original v1 case."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import music21  # noqa: E402
from firewall import leak_v2  # noqa: E402
from ops import leak_check_sources as lc  # noqa: E402

leak_v2.load()
EV = ROOT / "data" / "eval"


def page_with(prefix, lo, hi, min_parts=1):
    """First manifest page of a set whose part n-gram count is in [lo, hi) and whose answer has the right number of parts."""
    cache = json.loads((ROOT / "data" / "firewall" / "eval_grams_v2.json").read_text())
    for line in (EV / prefix / "manifest.jsonl").read_text().splitlines():
        e = json.loads(line)
        n = len(cache["files"][cache["pages"][f"{prefix}/{e['page_id']}"]]["part"])
        if lo <= n < hi and len(music21.converter.parse(e["gt"]).parts) >= min_parts:
            return e["gt"], f"{prefix}/{e['page_id']}"
    raise LookupError(prefix)


def transposed(src, dst, drop="first"):
    s = music21.converter.parse(src).transpose("M3")
    for part in s.parts:
        ms = list(part.getElementsByClass("Measure"))
        for m in (ms[:len(ms) // 2] if drop == "half" else ms[:1]):
            part.remove(m)
    s.write("musicxml", fp=str(dst))


def fragment(src, dst):
    """Only the first quarter of the measures, untransposed: the eval page holds far more n-grams than the file shares."""
    s = music21.converter.parse(src)
    for part in s.parts:
        ms = list(part.getElementsByClass("Measure"))
        for m in ms[max(2, len(ms) // 4):]:
            part.remove(m)
    s.write("musicxml", fp=str(dst))


def one_part(src, dst):
    s = music21.converter.parse(src)
    out = music21.stream.Score(); p = music21.stream.Part()
    for n in s.recurse().notes:
        p.insert(n.getOffsetInHierarchy(s), n)
    out.insert(0, p)
    out.write("musicxml", fp=str(dst))


def unrelated(dst):
    import random
    random.seed(7)
    st = music21.stream.Stream()
    for _ in range(300):
        st.append(music21.note.Note(random.randint(48, 84)))
    st.write("musicxml", fp=str(dst))


def run_check(tmp_path, build):
    xml = tmp_path / "src" / "xml"
    xml.mkdir(parents=True)
    for name, fn in build.items():
        fn(xml / f"{name}.musicxml")
    (xml / "broken.musicxml").write_text("not xml")
    lc.CHECK_ENABLED = not os.environ.get("LEAK_CHECK_DISABLE")
    return lc.run("src", workers=2, root=tmp_path)


def test_planted_copies_excluded_unrelated_kept(tmp_path):
    collab = page_with("collabscore", 60, 10**6)[0]
    short = page_with("olimpic-scanned", 30, 40)[0]
    multi = page_with("openscore-quartets-camera", 60, 10**6, min_parts=2)[0]
    half = page_with("musicorpus-test", 120, 10**6)[0]
    frag = page_with("collabscore", 150, 10**6)[0]
    out = run_check(tmp_path, {
        "fragment": lambda d: fragment(frag, d),
        "collab": lambda d: transposed(collab, d),
        "short": lambda d: transposed(short, d),
        "revoiced": lambda d: one_part(multi, d),
        "half": lambda d: transposed(half, d, "half"),
        "other": unrelated,
    })
    ex = out["excluded"]
    for name in ("collab", "short", "revoiced", "half", "fragment"):
        assert f"{name}.musicxml" in ex, (name, ex)
    assert "other.musicxml" not in ex
    assert ex["broken.musicxml"] == "unparsable" and out["n_unparsable"] == 1
    assert ex["collab.musicxml"][1].startswith("collabscore/")
    assert json.loads((tmp_path / "src" / "leak_check.json").read_text())["n_files"] == 7


def test_revoiced_copy_invisible_to_per_part_rule(tmp_path):
    """The re-voiced copy must not be caught by the part variant alone (this is what v1 had), only by the merged variant."""
    multi, key = page_with("openscore-quartets-camera", 60, 10**6, min_parts=2)
    dst = tmp_path / "r.musicxml"
    one_part(multi, dst)
    fs = leak_v2.file_grams(music21.converter.parse(str(dst)))
    e = next(e for e in leak_v2.EVAL.values() if key in e["keys"])
    best_part = len(e["sets"]["part"] & fs) / len(e["sets"]["part"])
    assert len(e["sets"]["merged"] & fs) / len(e["sets"]["merged"]) >= leak_v2.RULES["T"]
    assert best_part < leak_v2.RULES["T"], best_part


def test_cache_verify_fails_when_an_eval_set_is_missing(tmp_path):
    c = json.loads((ROOT / "data" / "firewall" / "eval_grams_v2.json").read_text())
    c["pages"] = {k: v for k, v in c["pages"].items() if not k.startswith("collabscore/")}
    f = tmp_path / "cache.json"
    f.write_text(json.dumps(c))
    r = subprocess.run([sys.executable, str(ROOT / "firewall" / "eval_grams_v2.py"), "--verify", str(f)], capture_output=True)
    assert r.returncode == 1 and b"172 without a key" in r.stdout
    ok = subprocess.run([sys.executable, str(ROOT / "firewall" / "eval_grams_v2.py"), "--verify"], capture_output=True)
    assert ok.returncode == 0, ok.stdout


# ---- v2b (second audit, 2026-11-03): figures that carry no melody must not make a hit -------------------------------------------------
# The audit found containment 1 of 25 and file_run 6 of 18 sampled hits to be the same music: repeated-note figures and block-chord
# stacks shared by thousands of unrelated files. LEAK_TEST_RULES=v2a runs these two tests against the old rule: both fail there.
RULES_UNDER_TEST = os.environ.get("LEAK_TEST_RULES", "v2b")


def score_from_grams(grams):
    """One part: every gram written out as its 7 notes, one segment after another with a leap in between."""
    st = music21.stream.Part()
    for g in grams:
        pitch = [0]
        for i in g:
            pitch.append(pitch[-1] + i)
        for m in pitch:
            st.append(music21.note.Note(30 + m - min(pitch)))
        st.append(music21.note.Note(100 - len(st) % 3))
    sc = music21.stream.Score()
    sc.insert(0, st)
    return sc


def flagged_under(score, rules):
    leak_v2.use(rules)
    try:
        return lc.check_score(score)[0]
    finally:
        leak_v2.use("v2b")


def repeated_note_grams():
    """Grams of a long eval page that are repeated-note figures (>= 2 zero intervals, more than 2 distinct values, fewer than 3 pitch
    classes): at least half of one variant of the page and 25 grams, so the old containment rule (40% of the page) fires on a file made of them."""
    leak_v2.use("v2b")
    for e in leak_v2.EVAL.values():
        for s in e["sets"].values():
            g = [x for x in s if not leak_v2.trivial(x) and sum(i == 0 for i in x) >= 2 and leak_v2.stack_like(x)]
            if not e["short"] and len(s) >= 40 and len(g) >= 25 and len(g) / len(s) >= 0.5:
                return g
    raise LookupError("no eval page made of repeated-note figures")


def chord_stack_run():
    """13 distinct consecutive grams of a SHORT eval page's merged line (every pitch of the score sorted by onset): a run the old run
    rule (12) counts, that the new rule breaks up because chord voicings repeat up the keyboard in it; its part lines have no such run."""
    leak_v2.use("v2a")
    cand = [(e, i) for e in leak_v2.EVAL.values() if e["short"] and e["seqs"]
            for i in range(len(e["seqs"][-1]) - 13) if len(set(e["seqs"][-1][i:i + 13])) == 13
            and leak_v2.longest_run(e["seqs"][-1][i:i + 13], set(e["seqs"][-1])) >= 12]
    leak_v2.use("v2b")
    for e, i in cand:
        w = e["seqs"][-1][i:i + 13]
        if leak_v2.longest_run(w, set(w), merged=True) < 12 and max(leak_v2.longest_run(s, set(s)) for s in e["seqs"][:-1] or [[]]) < 12:
            return w
    raise LookupError("no eval page with a chord-stack run")


def test_repeated_note_overlap_is_not_a_hit():
    sc = score_from_grams(repeated_note_grams())
    assert flagged_under(sc, "v2a"), "the old rule flags it (containment of the eval page): that is the false positive"
    assert flagged_under(sc, RULES_UNDER_TEST) is None


def test_chord_stack_overlap_is_not_a_hit():
    run = chord_stack_run()
    sc = score_from_grams(run)
    assert flagged_under(sc, "v2a")[0] == "run", "the old run rule flags a 13-gram run on the merged line of a short eval page"
    assert flagged_under(sc, RULES_UNDER_TEST) is None


def test_v2b_still_excludes_a_real_copy_of_a_short_page(tmp_path):
    out = run_check(tmp_path, {"short": lambda d: transposed(page_with("olimpic-scanned", 30, 40)[0], d)})
    assert "short.musicxml" in out["excluded"]
