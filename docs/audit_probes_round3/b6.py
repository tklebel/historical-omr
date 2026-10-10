import os, sys, tempfile, io, json
from pathlib import Path
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
os.environ["OMR_BUDGET_BYTES"] = str(10**14); os.environ["OMR_FS_MIN_FREE"] = "0"
Path(d, "allow.txt").write_text("huggingface.co\n"); os.environ["OMR_ALLOWLIST"] = str(Path(d, "allow.txt"))
sys.path.insert(0, sys.argv[1])
from PIL import Image
import ingest.repo_fetch as rf, ingest.store as st
b = io.BytesIO(); Image.new("L", (50, 50)).save(b, "PNG"); good = b.getvalue()
files = {"img/a.png": good, "img/b.png": good[:len(good)//2], "meta/train.json": b'{"a":1}\n{"a":2}\n',
         "meta/info.json": b'{"page":"p","errors":[]}', "data/x.parquet": b"PAR1....", "README.md": b"hi"}
def info(kind, rid, rev="main"):
    return {"sha": "a"*40, "siblings": [{"rfilename": k, "size": len(v)} for k, v in files.items()]}
def snap(**kw):
    for k, v in files.items():
        if kw.get("allow_patterns") and not any(Path(k).match(p) for p in kw["allow_patterns"]): continue
        p = Path(kw["local_dir"]) / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
    return kw["local_dir"]
rf.hf_info = info; rf._snapshot_download = snap
dest = rf.fetch_hf("hf-dataset", "o/r")
led = st.Ledger("fetch-o__r")
for k, r in sorted(led.latest().items()): print(k, r["status"], r.get("error", ""), r.get("verified", ""))
print("second fetch with allow_patterns=['*.png']:")
try:
    rf.fetch_hf("hf-dataset", "o/r", allow_patterns=["*.png"]); print("ok")
except Exception as e: print("RAISED", type(e).__name__, str(e)[:200])
