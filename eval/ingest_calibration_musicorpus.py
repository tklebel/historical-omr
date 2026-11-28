"""G7 calibration set from the MusiCorpus v1.0 VALIDATION split (paper's split; CVC.Dolores 186 + UFAL.OmniOMR 20 pages):
data/calibration/musicorpus-calib/{images,gt}/ + manifest.jsonl, and one eval/calibration_works.jsonl row per page.

Calibration pages measure our automatic checkers (eval/calibrate.py); they never train and no model is scored on them.
They live outside data/eval on purpose: the harness file is hash-frozen (a new tier there would orphan every scored
result), so this set keeps its own guarantees, checked here before anything is written:
- no page shares an image or answer (sha256) with any eval set (data/eval/*/manifest.jsonl);
- every OmniOMR validation book is in firewall/excluded_source_items.txt, so no MZK download of it reaches a pool.
The leak tools (firewall/eval_grams.py, firewall/image_check.py) read these manifests too.

Pages whose answer music21 cannot parse, or that have no notes, are left out and printed; ids stay positional.
Writes into a temp folder and renames it into place; refuses to overwrite.

usage: python eval/ingest_calibration_musicorpus.py <musicorpus_v1.0.zip>
"""
import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

import music21
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ingest import store  # noqa: E402

CAL_SET = "musicorpus-calib"
SITES = {"CVC.Dolores": 186, "UFAL.OmniOMR": 20}   # validation pages per site, splits.json 2026-10-16
EXCLUDED = ROOT / "firewall" / "excluded_source_items.txt"


def eval_hashes() -> set[str]:
    out = set()
    for m in (store.ROOT / "eval").glob("*/manifest.jsonl"):
        for line in m.read_text().splitlines():
            e = json.loads(line)
            out.add(e["image_sha256"])
            out.add(hashlib.sha256(Path(e["gt"]).read_bytes()).hexdigest())
    return out


def n_notes(path: Path) -> int:
    return len(music21.converter.parse(str(path)).recurse().notes)


def main(zpath: Path):
    final = (store.ROOT / "calibration" / CAL_SET).resolve()   # shared-folder path in manifests (2026-11-28)
    if final.exists():
        sys.exit(f"{final} exists; refusing to overwrite a calibration set")
    tmp = final.with_name(final.name + ".partial")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "images").mkdir(parents=True)
    (tmp / "gt").mkdir()
    taken = eval_hashes()
    excluded = set(EXCLUDED.read_text().split())
    z = zipfile.ZipFile(zpath)
    manifest, works, n_seen = [], [], 0
    for site, n_val in SITES.items():
        names = json.loads(z.read(f"musicorpus_v1.0/{site}/splits.json"))["validation"]
        assert len(names) == n_val, (site, len(names))
        for name in sorted(names):
            d = f"musicorpus_v1.0/{site}/{name}/"
            img, ans = z.read(d + "image.jpg"), z.read(d + "transcription.musicxml")
            Image.open(io.BytesIO(img)).load()
            page_id = f"c{n_seen:03d}"
            n_seen += 1
            for blob in (img, ans):
                if hashlib.sha256(blob).hexdigest() in taken:
                    raise SystemExit(f"{site}/{name}: image or answer identical to an eval page; nothing written")
            if site == "UFAL.OmniOMR" and f"mzk:uuid:{name.split('_')[0]}" not in excluded:
                raise SystemExit(f"{site}/{name}: its MZK book is not in {EXCLUDED.name}; nothing written")
            gt = tmp / "gt" / f"{page_id}.musicxml"
            gt.write_bytes(ans)
            if n_notes(gt) == 0:
                print("left out, no notes in answer:", page_id, f"{site}/{name}")
                gt.unlink()
                continue
            (tmp / "images" / f"{page_id}.jpg").write_bytes(img)
            meta = json.loads(z.read(d + "metadata.json"))
            manifest.append({"page_id": page_id, "source_filename": f"{site}/{name}", "archive": site,
                             "tier": "calibration", "gt": str(final / "gt" / gt.name),
                             "image": str(final / "images" / f"{page_id}.jpg"),
                             "image_sha256": hashlib.sha256(img).hexdigest(), "source": f"{zpath} {d}"})
            title = (meta.get("title_description") or "").strip()
            works.append({"cal_set": CAL_SET, "page_id": page_id, "source_filename": f"{site}/{name}",
                          "composer": (meta.get("author") or "").strip(), "title": title,
                          "institution": meta.get("institution_name"), "shelfmark": meta.get("shelfmark"),
                          "source_item": f"mzk:uuid:{name.split('_')[0]}" if site == "UFAL.OmniOMR" else None,
                          "firewall_title": title})
    (tmp / "manifest.jsonl").write_text("".join(json.dumps(m) + "\n" for m in manifest))
    works_p = ROOT / "eval" / "calibration_works.jsonl"
    if works_p.exists() and f'"cal_set": "{CAL_SET}"' in works_p.read_text():
        sys.exit("calibration_works.jsonl already has this set")
    tmp.rename(final)
    with open(works_p, "a") as f:
        f.write("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in works))
    print(CAL_SET, len(manifest), "pages of", n_seen)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
