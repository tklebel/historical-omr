"""Convert a competitor's raw ABC predictions to MusicXML exactly as Legato's own evaluation does (issue #21).

Per page, the route of github guang-yng/legato utils/convert.py (blob 0248927e, fetched to data/tools/legato-utils):
their cleanup_abc() (imported, not copied), their copy of abc2xml.py (version 245), then a MuseScore 3.6.2 rewrite
(`mscore in.xml -o out.xml`). Legato 2's model card says this rewrite is part of the measurement and moves scores by
1-2 points if skipped. As in their code, a page MuseScore cannot rewrite keeps the abc2xml output; a page abc2xml
cannot convert gets no file (scored empty). Where their cleanup_abc() crashes (an IndexError, which would stop their
script), the raw ABC goes to abc2xml instead, so no page is scored empty for a clean-up bug; the log says so.

MuseScore 3.6.2's AppImage only ships the X11 Qt plugin, so it runs on a private Xvfb (data/tools/xvfb, unpacked
from Ubuntu's xvfb .deb). Xvfb looks for its keyboard compiler in a directory fixed at build time (/usr/bin); our
copy Xvfb.xkbpath has that one string changed to /tmp/xkb, a symlink to the unpacked xkbcomp (no root on artemis).

usage: python eval/convert_abc.py <raw_predictions.jsonl> <out_dir>
  rows {"sample_index", "raw_format": "abc", "prediction"} -> <out_dir>/p<NNN>.musicxml, <out_dir>/conversion.jsonl
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "data" / "tools"
LEGATO = TOOLS / "legato-utils"
MSCORE = TOOLS / "musescore-3.6.2" / "squashfs-root" / "AppRun"
XVFB_ROOT = TOOLS / "xvfb" / "root"
XKB_LINK = Path("/tmp/xkb")   # same length as "/usr/bin", the string patched in Xvfb.xkbpath

_spec = importlib.util.spec_from_file_location("legato_convert", LEGATO / "convert.py")
legato_convert = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(legato_convert)


def start_display() -> tuple[subprocess.Popen, str]:
    if not XKB_LINK.exists():
        XKB_LINK.symlink_to(XVFB_ROOT / "usr" / "bin")
    if XKB_LINK.resolve() != (XVFB_ROOT / "usr" / "bin").resolve():
        sys.exit(f"{XKB_LINK} points to {XKB_LINK.resolve()}, not our xkbcomp; refusing")
    n = next(d for d in range(90, 200) if not Path(f"/tmp/.X{d}-lock").exists())
    env = {**os.environ, "LD_LIBRARY_PATH": str(XVFB_ROOT / "usr" / "lib" / "x86_64-linux-gnu")}
    xvfb = subprocess.Popen([str(TOOLS / "xvfb" / "Xvfb.xkbpath"), f":{n}", "-screen", "0", "1280x1024x24",
                             "-nolisten", "tcp", "-xkbdir", "/usr/share/X11/xkb"],
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        if Path(f"/tmp/.X11-unix/X{n}").exists():
            return xvfb, f":{n}"
        time.sleep(0.2)
    xvfb.terminate()
    sys.exit("Xvfb did not start")


def convert(abc: str, display: str, out: Path) -> str:
    """Returns how `out` was produced, or why it was not."""
    try:
        clean, note = legato_convert.cleanup_abc(abc), ""
    except IndexError:   # their clean-up indexes regex matches that some ABC lacks; their script would stop here
        clean, note = abc, " (cleanup_abc failed, raw ABC used)"
    r = subprocess.run([sys.executable, str(LEGATO / "abc2xml.py"), "-"], input=clean.encode(), capture_output=True)
    if r.returncode != 0 or not r.stdout.strip():
        return f"abc2xml failed: rc {r.returncode}{note}"
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "example.xml"
        xml.write_bytes(r.stdout)
        m = subprocess.run([str(MSCORE), str(xml), "-o", str(xml)], capture_output=True, timeout=300,
                           env={**os.environ, "DISPLAY": display})
        out.write_bytes(xml.read_bytes())
    return ("abc2xml+mscore" if m.returncode == 0 else f"abc2xml only (mscore rc {m.returncode})") + note


def main():
    preds, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    if out_dir.exists():
        sys.exit(f"{out_dir} exists; refusing to overwrite converted predictions")
    tmp = out_dir.with_name(out_dir.name + ".partial")
    tmp.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in preds.read_text().splitlines() if l.strip()]
    xvfb, display = start_display()
    try:
        log = []
        for row in rows:
            assert row["raw_format"] == "abc", row["raw_format"]
            page = f"p{row['sample_index']:03d}"
            how = convert(row["prediction"], display, tmp / f"{page}.musicxml")
            log.append({"page_id": page, "converter": how})
            print(page, how, flush=True)
    finally:
        xvfb.terminate()
        xvfb.wait(timeout=10)
    (tmp / "conversion.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    tmp.rename(out_dir)


if __name__ == "__main__":
    main()
