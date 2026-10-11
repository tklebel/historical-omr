"""Convert a competitor's raw **kern predictions to MusicXML, the format of our ground truth (PLAN_v2 G5: MusicXML is
the source of truth, other formats are converted before scoring).

Per page: complete the kern into a Humdrum document with Transcoda's end-aware helper (ensure_humdrum_document),
then hum2xml (craigsapp/humextra), the converter the Polish MusicXML ground truth was made with: on the 112 Polish
kern references it lands within pooled NED 0.0118 of the MusicXML references, vs 0.1089 for converter21 (measured
2026-10-11, STATE.md). hum2xml refuses kern whose voice durations do not add up, which model output often has; such a
page falls back to converter21 (lenient) rather than being scored as empty, so a competitor is never scored worse
for a format reason than a fair conversion allows. A page neither converter can read gets no file (scored empty).

usage: python eval/convert_kern.py <raw_predictions.jsonl> <hum2xml> <out_dir>
  -> <out_dir>/p<NNN>.musicxml (page id from sample_index), <out_dir>/conversion.jsonl one row per page.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import converter21
import music21

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "data" / "raw" / "git" / "transcoda"))
from src.benchmark.conversion import ensure_humdrum_document  # noqa: E402

converter21.register()


def convert(kern: str, hum2xml: str, out: Path) -> str:
    """Returns the converter that produced `out`, or the reason none did."""
    if not kern.strip():
        return "empty prediction"
    doc = ensure_humdrum_document(kern)
    with tempfile.NamedTemporaryFile("w", suffix=".krn") as f:
        f.write(doc)
        f.flush()
        r = subprocess.run([hum2xml, f.name], capture_output=True, text=True, timeout=120)
    if r.returncode == 0 and r.stdout.strip():
        out.write_text(r.stdout)
        return "hum2xml"
    try:
        score = music21.converter.parseData(doc, format="humdrum")
    except Exception as e:  # a page no converter reads is a measured outcome (scored empty), not a crash
        return f"unconvertible: {type(e).__name__}: {str(e)[:120]}"
    try:
        score.write("musicxml", fp=out)
        return "converter21"
    except music21.musicxml.xmlObjects.MusicXMLExportException:
        pass
    # converter21 pads voices with HIDDEN rests at negative offsets (not in the prediction); ones of 16+ quarters
    # have no MusicXML duration type and abort the export. Drop only those, and say how many.
    fillers = [r for r in score.recurse().getElementsByClass("Rest") if r.style.hideObjectOnPrint and r.quarterLength >= 16]
    for r in fillers:
        r.activeSite.remove(r)
    try:
        score.write("musicxml", fp=out)
    except Exception as e:
        return f"unconvertible: {type(e).__name__}: {str(e)[:120]}"
    return f"converter21, dropped {len(fillers)} hidden filler rests"


def main():
    preds, hum2xml, out_dir = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    if out_dir.exists():
        sys.exit(f"{out_dir} exists; refusing to overwrite converted predictions")
    tmp = out_dir.with_name(out_dir.name + ".partial")
    tmp.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in preds.read_text().splitlines() if l.strip()]
    log = []
    for row in rows:
        assert row["raw_format"] == "kern", row["raw_format"]
        page = f"p{row['sample_index']:03d}"
        how = convert(row["prediction"], hum2xml, tmp / f"{page}.musicxml")
        log.append({"page_id": page, "converter": how})
        print(page, how, flush=True)
    (tmp / "conversion.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    tmp.rename(out_dir)
    counts = {}
    for r in log:
        k = r["converter"].split(":")[0]
        counts[k] = counts.get(k, 0) + 1
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
