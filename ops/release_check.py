"""Checks for the hackathon release folder (plan: docs/reviews/hackathon_release_layout_1124.md). Local build only: release_build/ (gitignored).
usage: python3 ops/release_check.py table|benory|files|counts|reader|readme|recall   exit 0 = pass, else the first failure is printed."""
import csv, glob, os, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
B = R / "release_build"
TIER = {"A": 3836, "C": 6326, "D": 9107, "E": 12494, "DEB": 237}   # D-2026-11-24-f numbers after benory moved to E (cold audit 11-24); sum 32,000
COLS = "source_id name home_page_url licence_label licence_text_where_written quote lines_in_src_mix_32k tier what_the_release_holds notice_note verified_how credit_line".split()
LABELS = {"licence not stated", "notice restricts", "custom terms: see source page", "mixed: see per-folder licence"}


def table():
    rows = list(csv.DictReader(open(B / "table/sources.tsv"), delimiter="\t"))
    assert rows and list(rows[0]) == COLS, f"columns must be {COLS}"
    got = {t: sum(int(r["lines_in_src_mix_32k"]) for r in rows if r["tier"] == t) for t in TIER}
    assert got == TIER, f"tier sums {got} != {TIER}"
    assert sum(got.values()) == 32000
    for r in rows:
        assert r["tier"] in TIER, r["source_id"]
        assert r["quote"].strip() or r["tier"] == "E", f"{r['source_id']}: quote missing"
        assert r["verified_how"] in {"local file", "web page read once", "not verified"}, r["source_id"]
        if r["tier"] == "E": assert r["licence_label"] in {"licence not stated", "notice restricts", "mixed: see per-folder licence"}, r["source_id"]
        if r["tier"] == "D": assert r["licence_label"] == "custom terms: see source page" and r["what_the_release_holds"] == "link-only", r["source_id"]
        if r["tier"] in ("D", "E"): assert r["what_the_release_holds"] == "link-only", r["source_id"]
    print("table ok", got, len(rows), "rows")


def benory():
    t = (R / "docs/reviews/benory_scores_1124.md").read_text()
    m = re.search(r"^SCORES: (\d+) checked of (\d+); (\d+) cleared, (\d+) link-only", t, re.M)
    assert m and int(m[1]) == int(m[2]) and int(m[3]) + int(m[4]) == int(m[2]), "need 'SCORES: N checked of N; X cleared, Y link-only' with X+Y=N"
    assert re.search(r"^VERDICT: ", t, re.M)
    print("benory ok", m.group(0))


def folders():
    return sorted(p for d in ("data-open", "data-nc") for p in (B / d).iterdir() if p.is_dir())


def files():
    assert (B / "data-nc/README-NC.md").exists() and (B / "README.md").exists() and (B / "LICENSE").exists()
    fs = folders(); assert fs, "no source folders"
    for p in fs:
        lic = [f for f in os.listdir(p) if f.upper().startswith("LICENSE") or f.upper().startswith("LICENCE")]
        assert len(lic) == 1, f"{p.name}: need exactly one licence file, has {lic}"
        assert (p / "CREDITS.md").exists() and (p / "lines.jsonl").exists(), f"{p.name}: CREDITS.md and lines.jsonl needed"
        if p.parent.name == "data-nc": assert (p / "CHANGES.md").exists(), f"{p.name}: CHANGES.md needed"
    print("files ok", len(fs), "source folders, one licence file each")


def counts():
    n = lambda d: sum(sum(1 for _ in open(p / "lines.jsonl")) for p in (B / d).iterdir() if p.is_dir())
    rows = list(csv.DictReader(open(B / "table/sources.tsv"), delimiter="\t"))
    want_open = sum(int(r["lines_in_src_mix_32k"]) for r in rows if r["what_the_release_holds"] == "copied")
    want_nc = sum(int(r["lines_in_src_mix_32k"]) for r in rows if r["what_the_release_holds"] == "copied-in-NC-folder")
    assert n("data-open") == want_open == TIER["A"], f"open folders {n('data-open')} lines, table says {want_open}, tier A {TIER['A']}"
    assert n("data-nc") == want_nc <= TIER["C"] + TIER["DEB"], f"nc folders {n('data-nc')} lines, table says {want_nc}, limit {TIER['C'] + TIER['DEB']}"
    print("counts ok: open", n("data-open"), "nc", n("data-nc"))


def readme():
    t = (B / "README.md").read_text()
    assert "You are responsible for having the right to use each source; several allow research use only." in t
    print("readme ok")


def recall():
    t = (R / "docs/reviews/model_recall_test_1124.md").read_text()
    assert re.search(r"^RECALL: \d+ of \d+ training lines reproduced from near-empty input; \d+ of \d+ training images matched", t, re.M), "need the RECALL line"
    assert re.search(r"^VERDICT: ", t, re.M)
    print("recall ok")


def reader():
    t = (R / "docs/reviews/hackathon_release_second_reader.md").read_text()
    assert re.search(r"^VERDICT: PASS", t, re.M), "second reader has not passed it"
    print("reader ok")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
