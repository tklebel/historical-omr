"""D-2026-11-09-g: reproduction verdicts in the paper's own metric (TEDn-full, SER-full), tolerance 1.0 point per metric.
Shown failing on a staged ours = paper + 3.0, passing within tolerance; the OMR-NED path is untouched (test_g11_claims.py)."""
import json

from test_g11_claims import cl  # noqa: F401  (fixture)

PAPER = {"TEDn-full": 14.41, "SER-full": 12.04}


def verdict(metric, ours, at="2026-11-09T12:00:00Z"):
    return {"model": "zeus", "eval_set": "syn", "metric": metric, "ours": ours, "theirs": PAPER[metric],
            "tolerance": 1.0, "status": "reproduced", "at": at}   # the stored status is never trusted: recomputed


def setup(cl, kind, ours_ted, ours_ser):
    comp = cl.COMPETITORS
    row = {"eval_set": "syn", "competitor": "zeus", "kind": kind, "tolerance": 1.0, "paper_metrics": PAPER, "source": "t"}
    comp.write_text(comp.read_text() + "\n" + json.dumps(row))
    (cl._tmp / "eval" / "baselines.jsonl").write_text(
        (cl._tmp / "eval" / "baselines.jsonl").read_text() + json.dumps(verdict("TEDn-full", ours_ted)) + "\n"
        + json.dumps(verdict("SER-full", ours_ser)) + "\n")


def test_within_tolerance_reproduced_passes(cl):
    setup(cl, "reproduced", 14.41 + 0.9, 12.04 - 0.5)
    text = cl.render("ours", "confirm")
    assert "refused" not in text and "CLAIM: beats every" in text and "zeus (reproduced" in text.replace("syn/zeus", "zeus")


def test_three_point_mismatch_is_refused(cl):
    setup(cl, "reproduced", 14.41 + 3.0, 12.04)   # staged ours = paper + 3.0 on one metric
    text = cl.render("ours", "confirm")
    assert "NO CLAIM: refused" in text and "TEDn-full" in text and "mismatch" in text


def test_mismatch_kept_quoted_is_accepted_and_reproduced_quoted_is_refused(cl):
    setup(cl, "quoted", 14.41 + 3.0, 12.04)
    assert "NO CLAIM" not in cl.render("ours", "confirm")
    (cl._tmp / "eval" / "baselines.jsonl").write_text("\n".join(json.dumps(v) for v in [
        verdict("TEDn-full", 14.5, "2026-11-09T13:00:00Z"), verdict("SER-full", 12.1, "2026-11-09T13:00:00Z")]) + "\n")
    assert "row says quoted but every metric is reproduced" in cl.render("ours", "confirm")


def test_reproduced_without_verdict_is_refused(cl):
    comp = cl.COMPETITORS
    comp.write_text(comp.read_text() + "\n" + json.dumps({"eval_set": "syn", "competitor": "zeus", "kind": "reproduced",
                    "tolerance": 1.0, "paper_metrics": PAPER, "source": "t"}))
    assert "no verdict" in cl.render("ours", "confirm")


def test_ci95_none_is_refused_not_a_crash(cl):   # T10: sealed manifest without a song column gives ci95 None
    from test_g11_claims import write_result, _result_path, _rewrite
    write_result(cl._tmp, "ours", "setA", [34 if i % 2 else 53 for i in range(40)])
    _rewrite(_result_path(cl, "ours", "setA"), ci95=None)
    cell = [c for c in cl.cells("ours", "confirm") if c["eval_set"] == "setA"][0]
    assert cell["verdict"] == "refused" and "ci95" in cell["refusal"], cell
