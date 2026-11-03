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
