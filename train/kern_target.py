"""Target format for the SMT data-recipe experiment (issue #28): one piano grand-staff system image -> ekern text.

The reference format is the PRAIG GrandStaff dataset: two **ekern_1.0 spines (bass left, treble right), tokens inside a
note joined by "·" in the order  duration · dots · pitch · accidental · X · : · beam · tie.  OLiMPiC synthetic lines are
MusicXML, converted with humlib musicxml2hum and normalised to that layout. Model output goes back to MusicXML with
eval/convert_kern.py (hum2xml, the SMT++ baseline converter).

  python train/kern_target.py roundtrip <n>      musicxml -> ekern -> musicxml on the first n OLiMPiC scanned dev lines
  python train/kern_target.py build-olimpic      data/datasets/olimpic-synthetic/train.jsonl
  python train/kern_target.py build-grandstaff   data/datasets/grandstaff/train.jsonl (+ images/)
"""
import collections
import glob
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
MUSICXML2HUM = ROOT / "data/raw/git/humlib/bin/musicxml2hum"
HUM2XML = ROOT / "data/raw/git/humextra/bin/hum2xml"
OLIMPIC = ROOT / "data/datasets/olimpic-synthetic"
GRANDSTAFF = ROOT / "data/datasets/grandstaff"
KEEP_BEAMS = True  # OLiMPiC MusicXML has <beam> on beamed notes; humlib emits L/J like GrandStaff
KEEP_NATURALS = False  # GrandStaff has no "n" token at all
MERGE_PARTS = True  # one part, two staves, like the OLiMPiC ground truth
INTERPRETATION = re.compile(r"\*(clef\S+|k\[[a-g#-]*\]|M\d+/\d+|met\(.*\)|\^|v|-)?$")


class Unconvertible(Exception):
    """str(e) is the reason a line is dropped."""


def rational_duration(m, parts: list) -> list:
    """Duration part a%b means b/a wholes. A value that is a note of 2**k wholes with 0-3 dots is spelled the usual way: k >= 1 as 0, 00, 000 (breve,
    longa, maxima), k <= 0 as 1, 2, 4, 8 ... plus dots (16%3 = 3/16 = dotted eighth = 8.); any other a%b is kept as written (outside
    train/vocab_bekern.json), so the duration is never wrong. Before 2026-11-01 only the first digits were kept: 1%4 read as a whole note, 16%3 as a sixteenth."""
    from fractions import Fraction
    base = lambda k: "0" * k if k > 0 else str(2 ** -k)
    spelled = {Fraction(2) ** k * (2 - Fraction(1, 2 ** d)): (base(k), d) for k in range(-7, 4) for d in range(4)}.get(Fraction(int(m.group(2)), int(m.group(1))))
    if not spelled:
        return [m.group(0)] + parts[1:]
    return [spelled[0]] + ["." * spelled[1]] * bool(spelled[1]) + parts[1:]


def note_to_ekern(tok: str) -> str:
    """One humdrum kern note or rest (no chord spaces) -> ekern with the GrandStaff token order."""
    pitch = re.search(r"[a-gA-G]+|r", tok)
    if not pitch:
        raise Unconvertible(f"no pitch in {tok!r}")
    rational = re.search(r"(\d+)%(\d+)", tok)   # musicxml2hum writes a longa as 1%4, a dotted longa as 1%6 (reciprocal a/b = b/a wholes)
    duration = re.search(r"\d+", tok)
    dots = re.search(r"\d(\.+)", tok)
    grace = "q" in tok
    accidental = re.search(r"#+|-+|n", tok[pitch.end():]) if pitch.group() != "r" else None
    parts = [] if grace or not duration else [duration.group()]
    parts += [dots.group(1)] if dots else []
    if rational and parts:
        parts = rational_duration(rational, parts)
    parts += [pitch.group()]
    if accidental and (accidental.group() != "n" or KEEP_NATURALS):
        parts.append(accidental.group())
    parts += ["q"] if grace else []
    parts += ["X"] if "X" in tok else []
    parts += [":"] if ":" in tok else []
    if KEEP_BEAMS:
        parts += ["".join(sorted(b, key="LJKk".index)) for b in re.findall(r"[LJKk]+", tok)]  # GrandStaff writes LK, humlib KL
    ties = re.findall(r"[\[\]_]", tok)
    return "·".join(parts + ties)


def cell_to_ekern(cell: str) -> str:
    return cell if cell == "." else " ".join(note_to_ekern(n) for n in cell.split(" "))


def humdrum_to_ekern(hum: str) -> str:
    """musicxml2hum output -> ekern of the first two **kern spines (bass left). Raises Unconvertible."""
    lines = [l for l in hum.split("\n") if l and not l.startswith("!")]
    roots = list(range(len(lines[0].split("\t"))))  # root spine id of each column
    kinds = lines[0].split("\t")
    kern = [r for r in roots if kinds[r] == "**kern"]
    if len(kern) != 2:
        raise Unconvertible(f"{len(kern)} kern spines")
    out, seen_data = ["**ekern_1.0\t**ekern_1.0"], False
    for line in lines[1:]:
        cells = line.split("\t")
        if len(cells) != len(roots):
            raise Unconvertible("spine count mismatch")
        keep = [i for i, r in enumerate(roots) if r in kern]
        if line.startswith("*"):
            if not seen_data and "*staff1" in cells and cells[keep[0]] != "*staff2":
                raise Unconvertible("treble spine left of bass spine")
            new_roots, i = [], 0
            while i < len(roots):
                if cells[i] == "*^":
                    new_roots += [roots[i]] * 2
                elif cells[i] == "*v":
                    new_roots.append(roots[i])
                    while i + 1 < len(roots) and cells[i + 1] == "*v" and roots[i + 1] == roots[i]:
                        i += 1
                else:
                    new_roots.append(roots[i])
                i += 1
            toks = [c if INTERPRETATION.match(c) else "*" for c in (cells[i] for i in keep)]
            roots = new_roots
            if any(t != "*" for t in toks):
                out.append("\t".join(toks))
        elif line.startswith("="):
            toks = [re.sub(r"\d+", "", cells[i]) or "=" for i in keep]
            toks = ["=-" if not seen_data and t == "=" else t for t in toks]
            out.append("\t".join(toks))
        else:
            toks = [cell_to_ekern(cells[i]) for i in keep]
            if any(t != "." for t in toks):
                seen_data = True
                out.append("\t".join(toks))
    return "\n".join(out) + "\n"


def musicxml_to_ekern(path) -> str | None:
    """MusicXML piano system -> GrandStaff-format ekern, or None. Use musicxml_to_ekern_or_reason for the reason."""
    return musicxml_to_ekern_or_reason(path)[0]


def strip_transpose_tremolo(data: bytes) -> bytes:
    """musicxml2hum applies <transpose> (concert pitch plus an *ITr line the ekern drops) and writes a single-note <tremolo> as 32 tied 32nds.
    Both are removed from the copy it reads, so the ekern keeps the written pitch and the written note (pepi-frommelt 2026-11-01)."""
    if data[:2] == b"PK" or (b"<transpose" not in data and b"<tremolo" not in data):
        return data
    root = ET.fromstring(data)
    for parent in root.iter():
        for child in list(parent):
            if child.tag in ("transpose", "tremolo"):
                parent.remove(child)
    return ET.tostring(root, xml_declaration=True, encoding="utf-8")


def musicxml_to_ekern_or_reason(path) -> tuple[str | None, str]:
    data = Path(path).read_bytes()
    fixed = strip_transpose_tremolo(data)
    with tempfile.TemporaryDirectory() as tmp:
        src = path
        if fixed is not data:
            src = Path(tmp) / "score.musicxml"
            src.write_bytes(fixed)
        r = subprocess.run([str(MUSICXML2HUM), str(src)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not r.stdout.strip():
        return None, "musicxml2hum failed"
    try:
        return humdrum_to_ekern(r.stdout), "ok"
    except Unconvertible as e:
        return None, str(e)


def merge_parts(xml: str) -> str:
    """hum2xml ignores *part/*staff and writes two parts (treble, bass). Merge them into one part with two staves,
    as in OLiMPiC (and MuseScore): treble notes staff 1, then <backup>, then bass notes staff 2 with voices 5+."""
    root = ET.fromstring(xml)
    top, bottom = root.findall("part")
    staff_after = ("voice", "type", "dot", "accidental", "time-modification", "stem")

    def tag_staff(el, number, voice_shift):
        for note in el.findall("note"):
            if voice_shift and note.find("voice") is not None:
                note.find("voice").text = str(int(note.find("voice").text) + voice_shift)
            at = max((i for i, c in enumerate(note) if c.tag in staff_after), default=0)
            staff = ET.Element("staff")
            staff.text = str(number)
            note.insert(at + 1, staff)
        for clef in el.iter("clef"):
            clef.set("number", str(number))

    def span(measure):
        t = 0
        for c in measure:
            if c.tag == "note" and c.find("chord") is None:
                t += int(c.findtext("duration", "0"))
            elif c.tag == "forward":
                t += int(c.findtext("duration", "0"))
            elif c.tag == "backup":
                t -= int(c.findtext("duration", "0"))
        return t

    for m_top, m_bot in zip(top.findall("measure"), bottom.findall("measure")):
        length = span(m_top)
        tag_staff(m_top, 1, 0)
        tag_staff(m_bot, 2, 4)
        attrs = m_top.find("attributes")
        for a in m_bot.findall("attributes"):
            for c in list(a):
                if c.tag != "clef":
                    a.remove(c)
        first = m_bot.find("attributes")
        if attrs is not None and first is not None and m_bot.find("note") is not None and list(m_bot).index(first) < list(m_bot).index(m_bot.find("note")):
            for clef in first.findall("clef"):
                attrs.append(clef)
            m_bot.remove(first)
            if attrs.find("staves") is None:
                staves = ET.Element("staves")
                staves.text = "2"
                clefs = attrs.findall("clef")
                attrs.insert(list(attrs).index(clefs[0]) if clefs else len(attrs), staves)
        if length > 0:
            backup = ET.SubElement(m_top, "backup")
            ET.SubElement(backup, "duration").text = str(length)
        for c in list(m_bot):
            m_top.append(c)
    root.remove(bottom)
    plist = root.find("part-list")
    for sp in plist.findall("score-part")[1:]:
        plist.remove(sp)
    plist.find("score-part/part-name").text = "Piano"
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def ekern_to_musicxml(text: str, out_path) -> str:
    """ekern -> one piano part with two staves -> MusicXML at out_path. Returns the converter used or the failure reason."""
    from eval.convert_kern import convert
    lines = text.replace("·", "").replace("**ekern_1.0", "**kern").split("\n")
    if lines[0].count("\t") != 1:
        return "not two spines"
    lines[1:1] = ["*part1\t*part1", "*staff2\t*staff1"]
    import music21
    out = Path(out_path)
    try:
        how = convert("\n".join(lines), str(HUM2XML), out)
    except music21.exceptions21.Music21Exception as e:   # model output music21 builds but cannot export (seen: a measure
        out.unlink(missing_ok=True)                       # added twice): scored as no output, like any unconvertible line
        return f"unconvertible: {type(e).__name__}: {str(e)[:120]}"
    if how == "hum2xml" and MERGE_PARTS:
        out.write_text(merge_parts(out.read_text()))
    return how


# ---- roundtrip -----------------------------------------------------------------------------------------------------

def roundtrip_one(args):
    i, gt = args
    ek, why = musicxml_to_ekern_or_reason(gt)
    if ek is None:
        return i, None, why
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "p.musicxml"
        how = ekern_to_musicxml(ek, out)
        if not out.exists():
            return i, None, f"reconvert: {how[:60]}"
        return i, out.read_text(), "ok"


def roundtrip(n: int):
    from eval.harness import _parse_csv
    rows = [r for r in map(json.loads, (ROOT / "data/calibration/olimpic-scanned-calib/manifest.jsonl").read_text().splitlines())
            if r["archive"] == "olimpic-scanned-dev"][:n]
    with multiprocessing.Pool(16) as pool:
        results = pool.map(roundtrip_one, [(i, r["gt"]) for i, r in enumerate(rows)])
    reasons = collections.Counter(why for _, xml, why in results if xml is None)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        done = [(i, xml) for i, xml, _ in results if xml]
        for i, xml in done:
            shutil.copy(rows[i]["gt"], work / "gt" / f"{i}.musicxml")
            (work / "pred" / f"{i}.musicxml").write_text(xml)
        subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                        "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, check=True, capture_output=True)
        per_line = _parse_csv(work / "out" / "output.csv")
    ed, syms = sum(p["ed"] for p in per_line.values()), sum(p["numsyms"] for p in per_line.values())
    cats = collections.Counter()
    for p in per_line.values():
        cats.update(p.get("errors", {}))
    report = {"lines_tried": len(rows), "converted": len(done), "failed_by_reason": dict(reasons),
              "scored": len(per_line), "pooled_ned": ed / syms, "sum_ed": ed, "sum_numsyms": syms,
              "error_categories": dict(cats.most_common()),
              "worst_lines": [(rows[i]["page_id"], p["ed"], p["numsyms"]) for i, p in sorted(per_line.items(), key=lambda kv: -kv[1]["ed"])[:8]]}
    (ROOT / "data/reports").mkdir(exist_ok=True)
    (ROOT / "data/reports/kern_roundtrip_olimpic-dev.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


# ---- dataset builds ------------------------------------------------------------------------------------------------

def write_atomic(path: Path, text: str):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def olimpic_row(sample_id):
    base = OLIMPIC / "raw/olimpic-1.0-synthetic" / sample_id
    ek, why = musicxml_to_ekern_or_reason(f"{base}.musicxml")
    if ek is None:
        return sample_id, None, why
    return sample_id, {"id": sample_id, "score": sample_id.split("/")[1], "image": f"{base}.png", "ekern": ek}, "ok"


def build_olimpic():
    out = OLIMPIC / "train.jsonl"
    ids = (OLIMPIC / "raw/olimpic-1.0-synthetic/samples.train.txt").read_text().split()
    with multiprocessing.Pool(16) as pool:
        results = pool.map(olimpic_row, ids, chunksize=50)
    rows = [r for _, r, _ in results if r]
    drops = collections.Counter(why for _, r, why in results if r is None)
    write_atomic(out, "".join(json.dumps(r) + "\n" for r in rows))
    print(json.dumps({"train_lines": len(ids), "written": len(rows), "dropped_by_reason": dict(drops)}, indent=1))


def normalise_ekern(text: str) -> str:
    """The OLiMPiC note normaliser applied to an ekern text (used to measure how much it changes GrandStaff)."""
    out = []
    for line in text.split("\n"):
        if line and not line.startswith(("*", "=")):
            line = "\t".join(cell_to_ekern(c.replace("·", "")) if c != "." else c for c in line.split("\t"))
        out.append(line)
    return "\n".join(out)


def build_grandstaff():
    import io
    import pyarrow.parquet as pq
    from PIL import Image
    (GRANDSTAFF / "images").mkdir(parents=True, exist_ok=True)
    rows, changed = [], 0
    for split_file in sorted(glob.glob(str(ROOT / "data/raw/hf/PRAIG__grandstaff@*/data/train-*.parquet"))):
        for batch in pq.ParquetFile(split_file).iter_batches(batch_size=500):
            for img, text in zip(batch.column("image").to_pylist(), batch.column("transcription").to_pylist()):
                i = len(rows)
                png = GRANDSTAFF / "images" / f"{i:06d}.png"
                if not png.exists():
                    Image.open(io.BytesIO(img["bytes"])).save(png)
                changed += normalise_ekern(text) != text
                rows.append({"id": f"grandstaff/train/{i:06d}", "image": str(png), "ekern": text})
    write_atomic(GRANDSTAFF / "train.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    print(json.dumps({"written": len(rows), "changed_by_normaliser": changed}, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"roundtrip": lambda: roundtrip(int(sys.argv[2])), "build-olimpic": build_olimpic,
     "build-grandstaff": build_grandstaff}[cmd]()
