"""Audit 6: the same ground-truth page as TEST in one eval set and TUNING in another: both manifests load."""
import os, sys, json, tempfile
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
from pathlib import Path
import eval.harness as h
X = '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes>{}</measure></part></score-partwise>'
N = lambda s: f'<note><pitch><step>{s}</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>'
g = Path(d) / "gt"; g.mkdir()
for n, s in (("same", "CDEF"), ("a2", "GABC"), ("b2", "DEFG")):
    (g / f"{n}.musicxml").write_text(X.format("".join(N(c) for c in s)))
def man(name, rows):
    p = Path(d) / "eval" / name / "manifest.jsonl"; p.parent.mkdir(parents=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
man("setA", [{"page_id": "a1", "gt": str(g / "same.musicxml"), "archive": "X", "tier": "test", "image_sha256": "img1"},
             {"page_id": "a2", "gt": str(g / "a2.musicxml"), "archive": "X", "tier": "tuning"}])
man("setB", [{"page_id": "b1", "gt": str(g / "same.musicxml"), "archive": "X", "tier": "tuning", "image_sha256": "img1"},
             {"page_id": "b2", "gt": str(g / "b2.musicxml"), "archive": "X", "tier": "test"}])
print("setA test rows:", [r["page_id"] for r in h.load_manifest("setA", "test")])
print("setB tuning rows:", [r["page_id"] for r in h.load_manifest("setB", "tuning")], "<- same GT file and same image sha as setA's sealed test page")
