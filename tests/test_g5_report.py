"""G5 report aggregation: category counts are summed over files, not overwritten by the last file."""
from ir import roundtrip_report as rr


def _rec(name, group, mx_diff, kern_diff, unrep):
    return {"file": name, "group": group, "unrepresentable": unrep,
            "views": {"musicxml": {"diff": mx_diff}, "kern": {"diff": kern_diff}}}


RECS = [_rec("a", "g1", {"pitches": 3, "unrep:spanner:Slur": 2}, {}, {"spanner:Slur": 2, "Repeat": 1}),
        _rec("b", "g1", {"pitches": 5}, {"tie": 1}, {"spanner:Slur": 4}),
        _rec("c", "g2", {"pitches": 7, "tie": 1}, {"tie": 2}, {"spanner:Slur": 1})]


def test_difference_counts_are_summed_over_files():
    s = rr.summarise(RECS, n_found=3)
    mx = {k: (n, f) for k, n, f in s["top_differences"]["musicxml"]}
    assert mx["pitches"] == (15, 3) and mx["unrep:spanner:Slur"] == (2, 1) and mx["tie"] == (1, 1)
    kern = {k: (n, f) for k, n, f in s["top_differences"]["kern"]}
    assert kern["tie"] == (3, 2)


def test_unrepresentable_counts_are_summed_over_files():
    s = rr.summarise(RECS, n_found=3)
    assert dict(s["top_unrepresentable"]) == {"spanner:Slur": 7, "Repeat": 1}
    assert s["top_unrepresentable"][0] == ("spanner:Slur", 7)


def test_identical_and_different_file_counts():
    s = rr.summarise(RECS + [_rec("d", "g2", {}, {}, {})], n_found=4)
    assert s["musicxml_identical"] == 1 and s["musicxml_different"] == 3 and s["kern_identical"] == 2
