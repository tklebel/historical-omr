"""G7 calibration set from OLiMPiC 1.0 Scanned (dev + test splits; one system per sample, piano, IMSLP scans of
OpenScore Lieder songs; CC BY-SA): data/calibration/olimpic-scanned-calib/{images,gt}/ + manifest.jsonl, and one
eval/calibration_works.jsonl row per kept system.

Same role and guarantees as eval/ingest_calibration_musicorpus.py (calibration measures our checkers; never trains,
no model is scored on it), plus one more, because OLiMPiC is built from the same OpenScore Lieder corpus as our
openscore-lieder-camera eval set:
- a whole song is LEFT OUT (printed, counted) when its IMSLP file is an eval page's IMSLP file, or when its work
  (firewall.keys.work_keys) is a work of any eval set, so no checker threshold is tuned on an eval work;
- refused (nothing written) if a kept system shares an image or answer sha256 with an eval page.
Systems whose answer has no notes are left out and printed. Writes into a temp folder, renames it into place, refuses
to overwrite.

usage: python eval/ingest_calibration_olimpic.py <olimpic-1.0-scanned.tar.gz> <OpenScore Lieder checkout>
"""
import hashlib
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.ingest_calibration_musicorpus import eval_hashes, n_notes  # noqa: E402
from firewall.keys import work_keys  # noqa: E402
from ingest import store  # noqa: E402

CAL_SET = "olimpic-scanned-calib"
SPLITS = ("dev", "test")
EVAL_WORKS = ROOT / "eval" / "eval_works.jsonl"


def song_meta(lieder: Path) -> dict[str, dict]:
    """OpenScore Lieder score id -> composer, firewall title, IMSLP file number."""
    out = {}
    for sid, s in yaml.safe_load((lieder / "data" / "scores.yaml").read_text()).items():
        composer, song_set, song = [p.replace("_", " ").strip() for p in s["path"].split("/")]
        out[str(sid)] = {"composer": composer, "title": song if song_set in ("", "_") else f"{song_set}, {song}",
                         "firewall_title": song_set if song_set not in ("", "_") else song,
                         "imslp_file": int(str(s.get("imslp") or "#0").lstrip("#") or 0)}
    return out


def eval_works() -> tuple[set[str], set[int]]:
    keys, imslp = set(), set()
    for line in EVAL_WORKS.read_text().splitlines():
        w = json.loads(line)
        keys |= work_keys({"composer": w.get("composer", ""), "title": w.get("firewall_title", "")})
        if w.get("imslp_id"):
            imslp.add(int(w["imslp_id"].removeprefix("IMSLP")))
    return keys, imslp


def main(tar_path: Path, lieder: Path):
    final = (store.ROOT / "calibration" / CAL_SET).resolve()   # shared-folder path in manifests (2026-11-28)
    if final.exists():
        sys.exit(f"{final} exists; refusing to overwrite a calibration set")
    tmp = final.with_name(final.name + ".partial")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "images").mkdir(parents=True)
    (tmp / "gt").mkdir()
    taken, meta = eval_hashes(), song_meta(lieder)
    eval_keys, eval_imslp = eval_works()
    with tarfile.open(tar_path) as t:
        files = {m.name.split("/", 1)[1]: t.extractfile(m).read() for m in t if m.isfile()}
    manifest, works, n_seen, left_out = [], [], 0, {}
    for split in SPLITS:
        for sample in files[f"samples.{split}.txt"].decode().split():
            sid = sample.split("/")[1]
            m = meta[sid]
            page_id = f"o{n_seen:04d}"
            n_seen += 1
            if m["imslp_file"] in eval_imslp or work_keys({"composer": m["composer"], "title": m["firewall_title"]}) & eval_keys:
                left_out[sid] = f"{m['composer']} / {m['title']}"
                continue
            img, ans = files[sample + ".png"], files[sample + ".musicxml"]
            Image.open(io.BytesIO(img)).load()
            for blob in (img, ans):
                if hashlib.sha256(blob).hexdigest() in taken:
                    raise SystemExit(f"{sample}: image or answer identical to an eval page; nothing written")
            gt = tmp / "gt" / f"{page_id}.musicxml"
            gt.write_bytes(ans)
            if n_notes(gt) == 0:
                print("left out, no notes in answer:", page_id, sample)
                gt.unlink()
                continue
            (tmp / "images" / f"{page_id}.png").write_bytes(img)
            manifest.append({"page_id": page_id, "source_filename": sample, "archive": f"olimpic-scanned-{split}",
                             "tier": "calibration", "gt": str(final / "gt" / gt.name),
                             "image": str(final / "images" / f"{page_id}.png"),
                             "image_sha256": hashlib.sha256(img).hexdigest(), "source": f"{tar_path} {sample}"})
            works.append({"cal_set": CAL_SET, "page_id": page_id, "source_filename": sample, "composer": m["composer"],
                          "title": m["title"], "openscore_id": sid, "imslp_file": m["imslp_file"],
                          "firewall_title": m["firewall_title"]})
    print(f"left out {len(left_out)} songs of eval works:")
    for sid, what in sorted(left_out.items()):
        print(" ", sid, what)
    (tmp / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in manifest))
    works_p = ROOT / "eval" / "calibration_works.jsonl"
    if works_p.exists() and f'"cal_set": "{CAL_SET}"' in works_p.read_text():
        sys.exit("calibration_works.jsonl already has this set")
    tmp.rename(final)
    with open(works_p, "a") as f:
        f.write("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in works))
    print(CAL_SET, len(manifest), "systems of", n_seen)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
