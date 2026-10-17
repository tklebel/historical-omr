"""One ekern dialect for every training source (issue #28 amendment, 2026-10-17). GrandStaff (native kern) and OLiMPiC
synthetic (MusicXML -> musicxml2hum) write the same printed music differently; a mix then teaches two conventions for
one image style. Each rule below changes only how a symbol is written, and each was measured to leave the MusicXML that
train/kern_target.ekern_to_musicxml makes unchanged (STATE.md 2026-10-17 ~21:1xZ):
  - drop the explicit-accidental mark X (OLiMPiC: every printed accidental; GrandStaff: courtesy ones only);
    300 scanned dev answers, roundtrip NED 0.06647 with and without it, identical error counts.
  - *met(C) -> *met(c), *met(C|) -> *met(c|) (OLiMPiC and most GrandStaff lines write lower case).
  - drop *staff1 / *staff2 lines (left over in 323 GrandStaff lines; the converter adds its own).
  - drop the marks < and > (alone or inside beam/tie parts: L<, [>), and write lone partial-beam hooks k, kk as K, KK
    (OLiMPiC's form). `check` converts 500 changed lines per source (seed 0) before and after and counts identical
    MusicXML; the same comparison tells apart 63/63 one-pitch and 81/81 one-beam changes.
    Measured 2026-10-17: GrandStaff 500/500 identical (7,412 lines changed), OLiMPiC 498/500 (10,471 changed); the 2
    differ by 1-2 printed flats: X forced a courtesy accidental the converter would not print by rule. So the cost of
    one dialect is ~0.4% of changed OLiMPiC lines losing a courtesy accidental.
Barlines are left as they are: the GrandStaff-only forms (==:|!, =:|!|:) can be real differences in the music.

usage: python train/normalise_dialect.py check <source>   -> {"identical": n, "of": 500}
       python train/normalise_dialect.py <source>   -> data/datasets/<source>-norm/ (train.jsonl, same ids and images;
       leak_check.json and work_exclusion.json copied: no rule changes a pitch or a duration)
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAFF_LINE = re.compile(r"\*staff\d+")


def normalise_field(field: str) -> str:
    if field.startswith(("*", "=", "!")) or field == ".":
        return field.replace("*met(C)", "*met(c)").replace("*met(C|)", "*met(c|)")
    notes = []
    for note in field.split(" "):
        parts = [p.replace("<", "").replace(">", "") for p in note.split("·") if p != "X"]   # < > also sit inside L<, [>
        notes.append("·".join("K" * len(p) if re.fullmatch(r"k+", p) else p for p in parts if p))
    return " ".join(notes)


def normalise(ekern: str) -> str:
    out = []
    for line in ekern.split("\n"):
        fields = line.split("\t")
        if any(STAFF_LINE.fullmatch(f) for f in fields) and all(f == "*" or STAFF_LINE.fullmatch(f) for f in fields):
            continue
        out.append("\t".join(normalise_field(f) for f in fields))
    return "\n".join(out)


def build(source: str):
    src, dst = ROOT / "data" / "datasets" / source, ROOT / "data" / "datasets" / f"{source}-norm"
    dst.mkdir(exist_ok=True)
    rows = [json.loads(l) for l in open(src / "train.jsonl")]
    changed = 0
    tmp = dst / ".train.jsonl.tmp"
    with open(tmp, "w") as f:
        for r in rows:
            e = normalise(r["ekern"])
            changed += e != r["ekern"]
            f.write(json.dumps({**r, "ekern": e}) + "\n")
    os.replace(tmp, dst / "train.jsonl")
    for name in ("leak_check.json", "work_exclusion.json"):
        if (src / name).exists():
            shutil.copy(src / name, dst / name)
    print(json.dumps({"source": source, "lines": len(rows), "changed": changed, "out": str(dst)}))


def musicxml(ekern: str) -> str:
    import tempfile
    from train.kern_target import ekern_to_musicxml
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.musicxml"
        how = ekern_to_musicxml(ekern, p)
        return re.sub(r'id="[^"]*"|<encoding-date>.*?</encoding-date>', "", p.read_text()) if p.exists() else "FAIL " + how


def same_xml(ekern: str) -> bool:
    return musicxml(ekern) == musicxml(normalise(ekern))


def check(source: str, n=500):
    import random
    from multiprocessing import Pool
    changed = [e for e in (json.loads(l)["ekern"] for l in open(ROOT / "data" / "datasets" / source / "train.jsonl"))
               if normalise(e) != e]
    sample = random.Random(0).sample(changed, min(n, len(changed)))
    with Pool(16) as p:
        same = p.map(same_xml, sample)
    print(json.dumps({"source": source, "changed_lines": len(changed), "identical": sum(same), "of": len(sample)}))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    check(sys.argv[2]) if sys.argv[1] == "check" else build(sys.argv[1])
