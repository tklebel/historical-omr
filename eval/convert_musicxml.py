"""Convert MusicXML files (a competitor's outputs, or ours) to kern for scoring on a kern eval set (polish-scores).

Per file: musicxml2hum (humlib @3f0dfc3b, built at data/raw/git/humlib/bin), the inverse of the hum2xml that made
the Polish MusicXML; if it fails or prints nothing, the project's kern view (ir/score_ir.py: music21 + converter21).
Chosen on the answer files alone (2026-10-11, STATE.md): old Polish MusicXML answers converted back and scored against
the kern answers give pooled NED 0.0738 with musicxml2hum (112/112 converted) vs 0.1084 with converter21 (102/112;
converter21's fixupBadDurations raises IndexError on 10). A file neither converts gets no output (scored empty).

usage: python eval/convert_musicxml.py <musicxml2hum> <out_dir> <file.musicxml> [...]
  -> <out_dir>/<stem>.krn, <out_dir>/conversion.jsonl one row per file
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ir.score_ir import read_view, write_view  # noqa: E402


def convert(src: Path, musicxml2hum: str, out: Path) -> str:
    r = subprocess.run([musicxml2hum, str(src)], capture_output=True, text=True, timeout=120)
    if r.returncode == 0 and r.stdout.strip():
        out.write_text(r.stdout)
        return "musicxml2hum"
    try:
        write_view(read_view(src, "musicxml"), "kern", out.with_suffix(""))
    except Exception as e:  # an unconvertible file is a measured outcome (scored empty), not a crash
        return f"unconvertible: {type(e).__name__}: {str(e)[:120]}"
    return "converter21"


musicxml2hum, out_dir = sys.argv[1], Path(sys.argv[2])
if out_dir.exists():
    sys.exit(f"{out_dir} exists; refusing to overwrite converted files")
tmp = out_dir.with_name(out_dir.name + ".partial")
tmp.mkdir(parents=True, exist_ok=True)
log = []
for src in map(Path, sys.argv[3:]):
    how = convert(src, musicxml2hum, tmp / f"{src.stem}.krn")
    log.append({"page_id": src.stem, "converter": how})
    print(src.stem, how, flush=True)
(tmp / "conversion.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
tmp.rename(out_dir)
print(json.dumps({k: sum(r["converter"].split(":")[0] == k for r in log) for k in ("musicxml2hum", "converter21", "unconvertible")}))
