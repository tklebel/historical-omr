"""G7 shortcut probe on the real calibration sets: can paper tone, paper noise, ink tone, contrast or tint predict a
property of the human answer, across songs/works? (eval/shortcut_probe.py; nothing here reads a model output.)

Answer properties, read from the ground-truth MusicXML with music21:
  key_sign  first key signature: flats / none / sharps
  triple    first time signature numerator in 3, 6, 9, 12 (else duple)
  dense     notes per measure above the set median
Groups: OLiMPiC song id; MusiCorpus source item (folder name without the page suffix). A class with fewer than
MIN_CLASS rows is dropped for that property. Images are shrunk to at most 1000 px on the long side before features.
Output: data/reports/shortcut_probe.{json,md} (atomic).

usage: python ops/shortcut_report.py
"""
import json
import os
import sys
from pathlib import Path

import music21 as m21
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.shortcut_probe import FEATURES, MARGIN, nuisance_features, probe  # noqa: E402
from ingest import store  # noqa: E402

SETS = {"olimpic-scanned-calib": lambda r: r["source_filename"].split("/")[1],
        "musicorpus-calib": lambda r: r["source_filename"].rsplit(".", 1)[0]}
MIN_CLASS = 20
OUT = store.ROOT / "reports" / "shortcut_probe"


def answer_properties(gt: str) -> dict:
    s = m21.converter.parse(gt)
    ks = next(iter(s.recurse().getElementsByClass(m21.key.KeySignature)), None)
    ts = next(iter(s.recurse().getElementsByClass(m21.meter.TimeSignature)), None)
    measures = max(len(p.getElementsByClass(m21.stream.Measure)) for p in s.parts) if s.parts else 0
    return {"key_sign": None if ks is None else int(np.sign(ks.sharps)) + 1,
            "triple": None if ts is None else int(ts.numerator in (3, 6, 9, 12)),
            "notes_per_measure": len(s.recurse().notes) / measures if measures else None}


def features(path: str) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    im.thumbnail((1000, 1000))
    return nuisance_features(np.asarray(im))


def main():
    out = {"margin": MARGIN, "min_class": MIN_CLASS, "features": FEATURES, "sets": {}}
    for name, group_of in SETS.items():
        rows = [json.loads(l) for l in (store.ROOT / "calibration" / name / "manifest.jsonl").read_text().splitlines()]
        X, props, groups, unparsable = [], [], [], 0
        for r in rows:
            try:
                p = answer_properties(r["gt"])
            except Exception as e:  # noqa: BLE001  music21 raises many types on bad MusicXML; counted, not hidden
                print("unparsable", r["page_id"], type(e).__name__, flush=True)
                unparsable += 1
                continue
            X.append(features(r["image"]))
            props.append(p)
            groups.append(group_of(r))
        X, groups = np.array(X), np.array(groups)
        med = np.median([p["notes_per_measure"] for p in props if p["notes_per_measure"] is not None])
        for p in props:
            p["dense"] = None if p["notes_per_measure"] is None else int(p["notes_per_measure"] > med)
        res = {"n_pages": len(rows), "n_unparsable": unparsable, "properties": {}}
        for prop in ("key_sign", "triple", "dense"):
            y = np.array([-1 if p[prop] is None else p[prop] for p in props])
            classes = [c for c in np.unique(y[y >= 0]) if (y == c).sum() >= MIN_CLASS]
            keep = np.isin(y, classes)
            if len(classes) < 2:
                res["properties"][prop] = {"skipped": f"fewer than 2 classes with >= {MIN_CLASS} rows"}
                continue
            remap = {c: i for i, c in enumerate(classes)}
            r = probe(X[keep], np.array([remap[c] for c in y[keep]]), groups[keep])
            r["class_counts"] = {int(c): int((y == c).sum()) for c in classes}
            res["properties"][prop] = r
            print(name, prop, r, flush=True)
        out["sets"][name] = res
    md = ["# Shortcut probe on the calibration sets", "",
          f"Can paper/ink tone, paper noise, contrast or tint predict a property of the answer, across groups? "
          f"Flagged iff the 95% CI lower bound of balanced accuracy is above chance + {MARGIN}.", "",
          "| set | property | rows | groups | balanced acc (95% CI) | chance | flagged |", "|---|---|---|---|---|---|---|"]
    for name, res in out["sets"].items():
        for prop, r in res["properties"].items():
            md.append(f"| {name} | {prop} | " + (f"- | - | {r['skipped']} | - | - |" if "skipped" in r else
                      f"{r['n']} | {r['n_groups']} | {r['balanced_acc']:.3f} ({r['ci95'][0]:.3f}-{r['ci95'][1]:.3f}) "
                      f"| {r['chance']:.3f} | {'YES' if r['shortcut'] else 'no'} |"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for ext, text in (("json", json.dumps(out, indent=1, default=float)), ("md", "\n".join(md) + "\n")):
        tmp = OUT.with_name(f".{OUT.name}.{ext}.tmp")
        tmp.write_text(text)
        os.replace(tmp, OUT.with_suffix("." + ext))
    print("wrote", OUT.with_suffix(".md"))


if __name__ == "__main__":
    main()
