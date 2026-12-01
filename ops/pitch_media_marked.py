"""Mark the mistakes of homr and ours on the rendered scores: musicdiff's own note-level diff (the one behind OMR-NED), its mark_diffs colours every wrong, extra
(and changed) item red in the predicted score; items missing from the prediction are red in the TRUTH score. Writes <folder>/{homr,ours}_marked.{musicxml,svg} and
truth_missing_vs_{homr,ours}.svg, and the counts (errors_marked = coloured notes and rests in the prediction, missing_marked in the truth, errors = diff cost) into numbers.json.
usage: .venv/bin/python ops/pitch_media_marked.py docs/pitch_media/<example> [...]"""
import json, sys, tempfile
import music21 as m21
import verovio
from pathlib import Path
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
from musicdiff.detaillevel import DetailLevel
from musicdiff.visualization import Visualization

def svg_pages(xml, dst, w=2400):
    tk = verovio.toolkit(); verovio.enableLog(verovio.LOG_OFF)
    tk.setOptions({"pageWidth": w, "pageHeight": 2000, "adjustPageHeight": True, "scale": 45, "header": "none", "footer": "none", "breaks": "encoded" if "page" in str(xml) else "auto"})
    assert tk.loadData(Path(xml).read_text(errors="replace")), xml
    for p in range(1, tk.getPageCount() + 1): Path(str(dst) if p == 1 else str(dst).replace(".svg", f"_p{p}.svg")).write_text(tk.renderToSVG(p))

def coloured(score):
    return sum(1 for n in score.recurse().notesAndRests if getattr(n.style, "color", None) in ("red", "#FF0000", "#ff0000"))

for folder in map(Path, sys.argv[1:]):
    num = json.loads((folder / "numbers.json").read_text()); key = {}
    for w in ("homr", "ours"):
        key[w] = next((k for k in num if k.startswith(w) and isinstance(num[k], dict)), f"{w}_marks"); num.setdefault(key[w], {})
    for who in ("homr", "ours"):
        truth = m21.converter.parse(folder / "truth.musicxml"); pred = m21.converter.parse(folder / f"{who}.musicxml")
        diff, cost = Comparison.annotated_scores_diff(AnnScore(truth, DetailLevel.Default), AnnScore(pred, DetailLevel.Default))
        Visualization.mark_diffs(truth, pred, diff)
        for sc in (truth, pred):   # drop the explanatory text boxes, keep the colours
            for te in list(sc.recurse().getElementsByClass(m21.expressions.TextExpression)): sc.remove(te, recurse=True)
        pred.write("musicxml", folder / f"{who}_marked.musicxml"); truth.write("musicxml", folder / f"truth_missing_vs_{who}.musicxml")
        svg_pages(folder / f"{who}_marked.musicxml", folder / f"{who}_marked.svg"); svg_pages(folder / f"truth_missing_vs_{who}.musicxml", folder / f"truth_missing_vs_{who}.svg")
        num[key[who]]["errors_marked"] = coloured(pred); num[key[who]]["missing_marked_in_truth"] = coloured(truth); num[key[who]]["diff_cost_check"] = cost
        print(folder.name, who, "cost", cost, "marked in pred", coloured(pred), "in truth", coloured(truth))
    num["marked_note"] = "errors_marked: notes and rests drawn red in <who>_marked.svg (wrong or extra, from musicdiff mark_diffs); missing_marked_in_truth: red in truth_missing_vs_<who>.svg. Other kinds of error (slurs, dynamics, clefs ...) are counted in errors but not always coloured notes."
    (folder / "numbers.json").write_text(json.dumps(num, indent=1))
