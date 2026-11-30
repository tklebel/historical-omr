"""Remap the smb-dev2 manifest paths (which point into the owner's private checkout) to the shared copies; check image sha256 and truth presence."""
import json, hashlib
from pathlib import Path
E = "/data/nfs/datasets/historical-omr/eval/smb-dev2"
IM = "/data/nfs/datasets/historical-omr/datasets/smb-dev2-lmx/images/"
out, bad = [], 0
for l in open(E + "/manifest.jsonl"):
    r = json.loads(l)
    r["gt"] = E + "/gt/" + r["page_id"] + ".musicxml"
    r["image"] = IM + r["image"].split("smb-dev2-lmx/images/")[1]
    if hashlib.sha256(open(r["image"], "rb").read()).hexdigest() != r["image_sha256"] or not Path(r["gt"]).exists():
        bad += 1
    out.append(r)
Path("out/manifest_smb_remapped.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
print("rows", len(out), "bad (sha or missing gt)", bad, "songs", len({r["song"] for r in out}))
