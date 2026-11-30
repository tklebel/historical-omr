"""Build data/eval/smb-dev2/ (manifest.jsonl, gt/*.musicxml): the PRAIG SMB dev2 systems kept by ops/smb_lines.py as a line-level eval set.
gt = region kern -> hum2xml -> one part, two staves (smb_lines.kern_to_musicxml, same call); a row is kept only when the rebuilt ekern equals
the ekern stored in data/datasets/smb-dev2-lmx/train.jsonl. Image = the existing crop (referenced, not copied). Tier "tuning".
usage: python ops/build_smb_dev2_eval.py   (idempotent: rewrites gt files and the manifest atomically)"""
import collections, hashlib, json, os, re, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import smb_lines as sl  # noqa: E402
cm = sl.cm
OUT = ROOT / "data/eval/smb-dev2"
split = sl.check_split()
groups = set(split["dev2_groups"])
rows = [json.loads(l) for l in open(ROOT / "data/datasets/smb-dev2-lmx/train.jsonl")]
import pyarrow.parquet as pq
meta = [json.loads(l)["file_name"] for l in open(sl.SRC / "metadata.jsonl")]
index = {fn: i for i, fn in enumerate(meta)}
table = pq.read_table(sl.SRC / "data/test-00000-of-00001.parquet", columns=["regions"])
(OUT / "gt").mkdir(parents=True, exist_ok=True)
for old in (OUT / "gt").glob("*.musicxml"):
    old.unlink()  # rebuilt below; keeps gt/ equal to the manifest
drops, out, seen = collections.Counter(), [], set()
for r in rows:
    assert r["page"] in set(split["dev2_pages"]), r["page"]
    k = int(r["id"].rsplit("-s", 1)[1])
    kern = table.slice(index[r["page"]], 1).to_pylist()[0]["regions"][k]["kern"]
    pid = r["id"].replace("/", "__")
    gt = OUT / "gt" / f"{pid}.musicxml"
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "system.musicxml"
        why = sl.kern_to_musicxml(kern, xml)
        if why != "ok":
            drops["kern->xml: " + why] += 1; continue
        ok, ekern, *_ = cm.to_kern_mp(xml, None)
        if not ok or ekern != r["ekern"]:
            drops["rebuilt ekern differs from stored"] += 1; continue
        gtsha = hashlib.sha256(xml.read_bytes()).hexdigest()
        imgsha = hashlib.sha256(Path(r["image"]).read_bytes()).hexdigest()
        if gtsha in seen or imgsha in seen:  # the harness refuses a repeated ground truth or crop; the first row (id order) stays
            drops["same truth bytes as an earlier row" if gtsha in seen else "same crop bytes as an earlier row"] += 1; continue
        seen |= {gtsha, imgsha}
        gt.write_bytes(xml.read_bytes())
    comp, work = r["page"].split("/")[1:3]
    song = re.sub(r"_\d+$", "", f"{comp}/{work}")
    assert song in groups, song
    img = Path(r["image"])
    out.append({"page_id": pid, "gt": str(gt), "image": str(img), "image_sha256": hashlib.sha256(img.read_bytes()).hexdigest(),
                "archive": "smb-dev2", "tier": "tuning", "song": song, "source_filename": r["page"]})
# same notes under different kern text (a refrain printed twice): the harness accepts it only when declared with same_music_as (the first row)
from eval import harness  # noqa: E402
first = {}
n_repeat = 0
for o in out:
    key = harness._gt_facts(Path(o["gt"]))["key"]
    if key in first:
        o["same_music_as"] = first[key]; n_repeat += 1
    else:
        first[key] = o["page_id"]
print(n_repeat, "rows declared same_music_as an earlier row")
tmp = OUT / ".manifest.tmp"
tmp.write_text("".join(json.dumps(o) + "\n" for o in out)); os.replace(tmp, OUT / "manifest.jsonl")
print(len(rows), "stored rows;", len(out), "kept; drops", dict(drops), "; songs", len({o["song"] for o in out}))
