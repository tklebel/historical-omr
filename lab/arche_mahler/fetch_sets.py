"""List the files of chosen ARCHE collections and download a few pages of each. usage: python3 -I fetch_sets.py <dest_dir>"""
import json, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
dest = Path(sys.argv[1]); API = "https://arche.acdh.oeaw.ac.at/api/"
SETS = {"969551": (8, 5), "973263": (5, 5), "957137": (7, 5), "981721": (9, 5), "973380": (0, 5)}   # set id: (first file index, how many)
log = []
for sid, (start, n) in SETS.items():
    q = urllib.parse.urlencode({"property[0]": "https://vocabs.acdh.oeaw.ac.at/schema#isPartOf", "value[0]": API + sid, "readMode": "resource", "format": "application/n-triples"})
    txt = urllib.request.urlopen(urllib.request.Request(API + "search?" + q, headers={"Accept": "application/n-triples"}), timeout=120).read().decode()
    d = {}
    for l in txt.splitlines():
        m = re.match(r"<https://arche.acdh.oeaw.ac.at/api/(\d+)> <[^#>]*#(hasFilename|hasBinarySize|hasFormat)> \"([^\"]*)\"", l)
        if m: d.setdefault(m.group(1), {})[m.group(2)] = m.group(3)
    files = sorted((v["hasFilename"], i, int(v.get("hasBinarySize", 0))) for i, v in d.items() if v.get("hasFormat") == "image/tiff" and re.fullmatch(r"[A-Za-z0-9_.\-]+\.tif", v.get("hasFilename", "")))
    pick = files[start:start + n]
    out = dest / sid; out.mkdir(parents=True, exist_ok=True)
    for name, i, size in pick:
        p = out / name
        if not (p.exists() and p.stat().st_size == size):
            subprocess.run(["curl", "-sL", "--retry", "3", "-o", str(p), API + i], check=True); time.sleep(0.5)
        ok = p.stat().st_size == size
        log.append({"set": sid, "file": name, "id": i, "bytes": size, "ok": ok}); print(sid, name, size, "ok" if ok else "SIZE MISMATCH", flush=True)
    print(sid, "tiff files in set", len(files), "taken", len(pick), flush=True)
(dest / "download_log.json").write_text(json.dumps(log, indent=1))
