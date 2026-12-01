"""Build docs/pitch_media/benchmarks.json and benchmarks.md: one table of systems against the benchmarks (final-slide table, 2026-12-01).
Numbers of our scorer (frozen harness 47ede4e5) are read from data/eval/results/<folder>/<set>.tuning[.sN].json when the file exists, so the table
can be rebuilt as runs land. Paper and leaderboard numbers are typed below with their source. Metrics are never converted.
usage: python ops/benchmarks_table.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "data/eval/results"
COLS = [
    ("olimpic_scanned", "OLiMPiC scanned tuning, 1,396 lines (OMR-NED, our scorer)"),
    ("smb_dev2", "SMB dev2, 909 systems (OMR-NED, our scorer)"),
    ("drawn", "OLiMPiC drawn twins, 1,392 lines (OMR-NED, our scorer)"),
    ("lieder_pages", "Lieder camera pages (OMR-NED, page level)"),
    ("quartets_pages", "Quartets camera pages (OMR-NED, page level)"),
    ("imslp_piano", "IMSLP piano leaderboard, 32 pages (their OMR-NED)"),
    ("olimpic_official", "Official OLiMPiC scanned test, 1,493 systems (their SER)"),
]
SET_OF = {"olimpic_scanned": "olimpic-scanned", "smb_dev2": "smb-dev2", "drawn": "olimpic-drawn",
          "lieder_pages": "openscore-lieder-camera-dev", "quartets_pages": "openscore-quartets-camera-dev"}
UNIT = {"olimpic_scanned": "lines", "smb_dev2": "systems", "drawn": "lines", "lieder_pages": "pages", "quartets_pages": "pages"}


def load(folder, col, seed=""):
    f = RES / folder / f"{SET_OF[col]}.tuning{('.' + seed) if seed else ''}.json"
    return json.loads(f.read_text()) if f.exists() else None


def ours(folders, col, label):
    """folders: one result folder per start; seed file suffixes as the result folders name them."""
    vals, n, src = [], None, []
    for fo in folders:
        j = None
        for seed in ("", "s1", "s2"):
            j = load(fo, col, seed)
            if j:
                break
        if j:
            assert j["harness_hash"].startswith("47ede4e5")
            vals.append(j["omr_ned"]); n = j["n_pages"]; src.append(f"data/eval/results/{fo}")
    if not vals:
        return {"status": "not run", "text": "not run"}
    mean = sum(vals) / len(vals)
    txt = f"{mean:.4f}" + (f" mean of {len(vals)} starts ({' / '.join(f'{v:.4f}' for v in vals)})" if len(vals) > 1 else " (1 start)")
    return {"status": "number", "value": round(mean, 4), "values": [round(v, 4) for v in vals], "n": n, "unit": UNIT[col],
            "text": f"{txt}, n={n:,} {UNIT[col]}", "source": src, "ours": True, "like_for_like": True, "label": label}


def theirs(folder, col, note="our run, not audited", lfl=True):
    j = load(folder, col)
    if not j:
        return {"status": "not run", "text": "not run"}
    ci = j.get("ci95")
    cis = f", ci95 {ci[0]:.3f} to {ci[1]:.3f}" if ci else ""
    return {"status": "number", "value": round(j["omr_ned"], 4), "n": j["n_pages"], "unit": UNIT[col], "ci95": ci, "harness": j["harness_hash"][:8],
            "text": f"{j['omr_ned']:.4f}, n={j['n_pages']:,} {UNIT[col]}, 1 run{cis}; {note}" + ("" if j["harness_hash"].startswith("47ede4e5") else f" (scorer {j['harness_hash'][:8]})"),
            "source": f"data/eval/results/{folder}/{SET_OF[col]}.tuning.json", "like_for_like": lfl and j["harness_hash"].startswith("47ede4e5")}


def paper(value, text, source, metric="OMR-NED", lfl=False):
    return {"status": "number", "value": value, "text": text, "source": source, "metric": metric, "like_for_like": lfl}


def nr(why="not run"):
    return {"status": why, "text": why}


NP = "no public number"
NC = "not comparable (metric)"

FULL = [f"hero1.mix50.s{k}.avgB.beam8rerank.vreset" for k in range(3)]
SINGLE = [f"hero1.mix50.s{k}.step96000" for k in range(3)]
LB = "https://huggingface.co/datasets/guang-yang/IMSLP-Piano-Scores-leaderboard-results (results.csv, read 2026-12-01)"

ROWS = [
    {"system": "Ours, full stack (averaged weights 96k-256k, beam 8 + bar-sum rerank, voice reset)", "key": "ours_full", "params_m": "94",
     "note": "85M MuSViT encoder + 8-layer decoder; one system per call; piano only",
     "cells": {
         "olimpic_scanned": ours(FULL, "olimpic_scanned", "ours_full"), "smb_dev2": ours(FULL, "smb_dev2", "ours_full"),
         "drawn": ours(FULL, "drawn", "ours_full"),
         "lieder_pages": {**theirs("hero1.mix50.s0.step96000.beam8rerank.pr", "lieder_pages", "ours: step 96k beam 8 rerank, no averaging or reset, homr staff cutter in front"), "ours": True},
         "quartets_pages": {**theirs("hero1.mix50.s0.step96000.beam8rerank.pr", "quartets_pages", "ours; four parts do not fit our piano output format"), "ours": True},
         "imslp_piano": nr("submission pending (decided 2026-12-01, one submission, name cs2omr-dev-checkpoint)"),
         "olimpic_official": nr("not run (our scorer has no SER; opening that split needs a decision)")}},
    {"system": "Ours, single weight (step 96k, greedy)", "key": "ours_single", "params_m": "94", "note": "same model, no averaging, no rerank",
     "cells": {
         "olimpic_scanned": ours(SINGLE, "olimpic_scanned", "ours_single"), "smb_dev2": ours(SINGLE, "smb_dev2", "ours_single"),
         "drawn": ours(SINGLE, "drawn", "ours_single"),
         "lieder_pages": {**theirs("hero1.mix50.s0.step96000.pr", "lieder_pages", "ours, greedy"), "ours": True},
         "quartets_pages": {**theirs("hero1.mix50.s0.step96000.pr", "quartets_pages", "ours, greedy; four parts do not fit our format"), "ours": True},
         "imslp_piano": nr("not run"), "olimpic_official": nr("not run")}},
    {"system": "homr 0.7.1", "key": "homr", "params_m": "not stated (TrOMR-style transformer plus 3 ONNX nets)", "note": "released program, run unmodified on CPU; trained on OpenScore Lieder, GrandStaff, PDMX, so it may have seen our test music",
     "cells": {
         "olimpic_scanned": theirs("homr-0.7.1", "olimpic_scanned"), "smb_dev2": theirs("homr-0.7.1", "smb_dev2"),
         "drawn": theirs("homr-0.7.1", "drawn"),
         "lieder_pages": theirs("homr-0.7.1", "lieder_pages", "our run on our 24 development pages, its own cutter and reader"),
         "quartets_pages": theirs("homr-0.7.1", "quartets_pages", "our run on our 82 development pages"),
         "imslp_piano": paper(0.9050, "0.9050, 32 pages, 1 run (submitted by vanshc; probably a setup failure, our lines give 0.2016)", LB),
         "olimpic_official": nr(NP)}},
    {"system": "copista-28m 1.3.4", "key": "copista28", "params_m": "30.7 (28.7 detector + 2.03 evidence model)", "note": "released, unmodified; trained on PDMX, which holds 45 of 64 Lieder works",
     "cells": {
         "olimpic_scanned": theirs("copista-28m-1.3.4", "olimpic_scanned"), "smb_dev2": theirs("copista-28m-1.3.4", "smb_dev2"),
         "drawn": theirs("copista-28m-1.3.4", "drawn"),
         "lieder_pages": theirs("copista-28m-1.3.4", "lieder_pages", "our run on our 24 development pages"),
         "quartets_pages": theirs("copista-28m-1.3.4", "quartets_pages", "our run on our 82 development pages"),
         "imslp_piano": paper(0.1643, "0.1643, 32 pages, 1 run (hidude562, copista-28m-1.3.4)", LB),
         "olimpic_official": nr(NP)}},
    {"system": "copista-2m 1.3.4", "key": "copista2", "params_m": "4.0 (1.94 detector + 2.03 evidence model)", "note": "released, unmodified",
     "cells": {
         "olimpic_scanned": theirs("copista-2m-1.3.4", "olimpic_scanned"), "smb_dev2": nr(), "drawn": nr(),
         "lieder_pages": nr("not run on our development pages (0.1826 on the 64 test pages, older scorer a54b911a, not the same pages)"),
         "quartets_pages": nr("not run on our development pages (0.1127 on the 252 test pages, older scorer a54b911a, not the same pages)"),
         "imslp_piano": paper(0.2200, "0.2200, 32 pages, 1 run (hidude562, copista-2m-1.3.4)", LB),
         "olimpic_official": nr(NP)}},
    {"system": "Zeus (OLiMPiC authors)", "key": "zeus", "params_m": "about 7 (27 MB archive, our arithmetic)", "note": "released weights, line reader, LMX output",
     "cells": {
         "olimpic_scanned": {**theirs("zeus-olimpic-1.0.lenient", "olimpic_scanned", "our run, lenient converter, not audited"),
                             "text": "0.2494, n=1,396 lines, 1 run, ci95 0.205 to 0.292; our run, not audited (0.2503 strict, older scorer 6150e6e2)"},
         "smb_dev2": theirs("zeus-olimpic-1.0", "smb_dev2"), "drawn": theirs("zeus-olimpic-1.0", "drawn"),
         "lieder_pages": nr("not run (line reader, no page chain)"), "quartets_pages": nr("not run (line reader)"),
         "imslp_piano": nr(NP),
         "olimpic_official": paper(17.72, "SER 17.72 (TEDn 18.40), 1,493 systems, with augmentation, paper", "arXiv 2403.13763 Table 3", metric="SER")}},
    {"system": "SMT++ fp-grandstaff (PRAIG)", "key": "smtpp", "params_m": "about 11 (43.7 MB checkpoint, our arithmetic)", "note": "released weights, trained on full pages of FP-GrandStaff, fed single lines at width 1800 by us",
     "cells": {
         "olimpic_scanned": theirs("smtpp-fp-grandstaff", "olimpic_scanned", "our run, not audited"), "smb_dev2": nr(),
         "drawn": nr(),
         "lieder_pages": nr(NP), "quartets_pages": paper(0.947, "0.947, 252 pages, Legato paper (SMT++ on camera Quartets); different pages from ours", "arXiv 2506.19065", lfl=False),
         "imslp_piano": nr(NP),
         "olimpic_official": nr(NP)}},
    {"system": "SMT (SMB paper, trained on SMB)", "key": "smt_smb", "params_m": "not stated", "note": "5-fold cross validation on SMB, region level, in-domain training",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": paper(0.574, "0.574 OMR-NED (SER 31.4), region level, 5-fold in domain; not our 909 systems", "arXiv 2506.10488 Table 2", lfl=False),
         "drawn": nr(NP), "lieder_pages": nr(NP), "quartets_pages": nr(NP), "imslp_piano": nr(NP), "olimpic_official": nr(NP)}},
    {"system": "Transcoda 59M", "key": "transcoda", "params_m": "59", "note": "page model, fed single lines by us",
     "cells": {
         "olimpic_scanned": theirs("transcoda-59M-zeroshot-v1", "olimpic_scanned", "our run on single lines, not audited"),
         "smb_dev2": nr(), "drawn": nr(), "lieder_pages": nr(), "quartets_pages": nr(),
         "imslp_piano": paper(0.5008, "0.5008, 32 pages, 1 run (hms-0331, third-party submission)", LB), "olimpic_official": nr(NP)}},
    {"system": "Audiveris 5.9.0", "key": "audiveris", "params_m": "n/a (not a neural network)", "note": "classical program",
     "cells": {
         "olimpic_scanned": theirs("audiveris-5.9.0", "olimpic_scanned", "our run, 307 crashes counted 1.0"),
         "smb_dev2": nr(), "drawn": nr(),
         "lieder_pages": nr("not run on our development pages (0.605 on the 64 test pages, older scorer a54b911a)"),
         "quartets_pages": nr("not run on our development pages (0.7713 on the 252 test pages, older scorer a54b911a)"),
         "imslp_piano": paper(0.715, "0.715, 32 pages, Legato 2 paper", "arXiv 2607.05769"), "olimpic_official": nr(NP)}},
    {"system": "Legato 1", "key": "legato1", "params_m": "940 (836 frozen encoder + 107 decoder and projector)", "note": "whole pages; weights gated, encoder refused to us (EU)",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP),
         "lieder_pages": paper(0.449, "0.449, all 64 pages (paper); not our 24 pages", "arXiv 2506.19065 Table 1"),
         "quartets_pages": paper(0.582, "0.582, all 252 pages (paper)", "arXiv 2506.19065 Table 1"),
         "imslp_piano": paper(0.4419, "0.4419, 32 pages, 1 run (leaderboard; paper 0.443)", LB), "olimpic_official": nr(NP)}},
    {"system": "Legato 2", "key": "legato2", "params_m": "about 950 (836 frozen encoder + 114 decoder, plus 26 detector)", "note": "whole pages; weights gated, access pending",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP),
         "lieder_pages": paper(0.436, "0.436, all 64 pages (paper)", "arXiv 2607.05769 Table 1"),
         "quartets_pages": paper(0.316, "0.316, all 252 pages (paper)", "arXiv 2607.05769 Table 1"),
         "imslp_piano": paper(0.342, "0.342, 32 pages (paper only, not on the board)", "arXiv 2607.05769"), "olimpic_official": nr(NP)}},
    {"system": "U-MusT", "key": "umust", "params_m": "about 350 (our arithmetic, not stated)", "note": "non-commercial weights, manual access; trained on OLiMPiC + GrandStaff + 433,920 YouTube score-audio pairs",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP), "lieder_pages": nr(NP), "quartets_pages": nr(NP), "imslp_piano": nr(NP),
         "olimpic_official": paper(13.67, "SER 13.67, 1,493 systems (multitask with MIDI-to-audio, paper)", "arXiv 2505.12863 Table VII", metric="SER")}},
    {"system": "rokot-omr-2b", "key": "rokot", "params_m": "2,000", "note": "page pipeline not released; CC BY-NC",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP), "lieder_pages": nr(NP), "quartets_pages": nr(NP),
         "imslp_piano": paper(0.4409, "0.4409, 32 pages, best of 9 submissions (nticaric)", LB), "olimpic_official": nr(NP)}},
    {"system": "Cecilia-OMR", "key": "cecilia", "params_m": "about 2,000", "note": "trained on the other OpenScore works, so in domain for Lieder and Quartets",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP),
         "lieder_pages": paper(0.2270, "0.2270, all 64 pages (paper, in domain)", "arXiv 2611.27465"),
         "quartets_pages": paper(0.2307, "0.2307, all 252 pages (paper, in domain)", "arXiv 2611.27465"),
         "imslp_piano": nr(NP), "olimpic_official": nr(NP)}},
    {"system": "MuSViT page reader (PRAIG)", "key": "musvit", "params_m": "about 101 (85 encoder + 16 decoder)", "note": "our encoder comes from this model",
     "cells": {
         "olimpic_scanned": nr(NP), "smb_dev2": nr(NP), "drawn": nr(NP), "lieder_pages": nr(NP), "quartets_pages": nr(NP), "imslp_piano": nr(NP),
         "olimpic_official": nr(NP + " (reports SER 11.3 on 117 Polish pages, a different set)")}},
]

CONTEXT = {
    "imslp_leaderboard_better_than_copista": "Tanin 0.1232 and Tanin_V1 0.1271 (MrCanopus, undocumented, no weights); NSOMR-AR8-A2-SB 0.1991 (Arpeggiate, no weights). Source: " + LB,
    "copista_28m_olimpic_with_our_fixes": "0.2085 with extra parts dropped (our amendment, n=1), 0.2459 with a crop; unmodified is 0.2841 (docs/reviews/copista_crop_fix_1124.md)",
}

FOOTNOTES = [
    "Development lines. Every number of ours is on our own tuning sets, which we also used to pick the model. It is not a test on fresh data.",
    "Piano and keyboard only today. The output format has no part marker, so four-part music (Quartets) does not fit. The format can be extended with a part marker for multi-part music.",
    "IMSLP exposure. The pretrained encoder (MuSViT) saw 9.7 million IMSLP pages, and the scanned lines and the camera pages come from IMSLP scans, so familiarity with the pictures cannot be excluded. The drawn twins are the control for this.",
    "Other systems may have seen our test music. homr and copista trained on OpenScore and PDMX material that overlaps ours.",
    "One run per number unless the cell gives n starts. Numbers of other systems marked our run are single runs of the released weights with our scorer, not audited. Paper and leaderboard numbers are copied and never converted: SER, OMR-NED on other pages and OMR-NED on our lines are different quantities.",
    "Size: ours is 94M parameters. copista-28m is 30.7M, Zeus about 7M, SMT++ about 11M (all smaller than ours, all weaker on our lines). Legato is about 950M (10 times larger), Cecilia and rokot about 2B (20 times larger).",
]


def mark_bold(rows):
    """Bold ours only where it is the best like-for-like number of the column (same set, same scorer, same level)."""
    for col, _ in COLS:
        cand = [(r["key"], c["value"]) for r in rows for c in [r["cells"][col]] if c.get("status") == "number" and c.get("like_for_like")]
        for r in rows:
            c = r["cells"][col]
            c["bold"] = False
            if c.get("ours") and c.get("like_for_like") and c.get("status") == "number":
                others = [v for k, v in cand if not k.startswith("ours")]
                c["bold"] = bool(others) and c["value"] < min(others) and r["key"] == "ours_full"


def main():
    mark_bold(ROWS)
    out = ROOT / "docs/pitch_media"
    (out / "benchmarks.json").write_text(json.dumps({"date": "2026-12-01", "columns": dict(COLS), "rows": ROWS, "context": CONTEXT, "footnotes": FOOTNOTES}, indent=1))
    md = ["# Final benchmark table (2026-12-01)", "",
          "Lower is better for every OMR-NED cell. Bold = ours, best like-for-like (same set, same scorer, same level). Each cell: number, n, source in benchmarks.json.",
          "", "| System | Params (M) | " + " | ".join(t for _, t in COLS) + " |", "|---|---|" + "---|" * len(COLS)]
    for r in ROWS:
        cells = []
        for col, _ in COLS:
            c = r["cells"][col]
            t = c["text"].replace("|", "/")
            cells.append(f"**{t}**" if c.get("bold") else t)
        md.append(f"| {r['system']} | {r['params_m']} | " + " | ".join(cells) + " |")
    md += ["", "Context", ""] + [f"- {k}: {v}" for k, v in CONTEXT.items()] + ["", "Footnotes for the slide", ""] + [f"{i}. {t}" for i, t in enumerate(FOOTNOTES, 1)]
    (out / "benchmarks.md").write_text("\n".join(md) + "\n")
    print("written", out / "benchmarks.json")


if __name__ == "__main__":
    main()
