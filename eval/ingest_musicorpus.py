"""Turn the MusiCorpus v1.0 test split (LINDAT hdl 20.500.12800/1-6147, musicorpus_v1.0.zip; arXiv 2605.18436) into a
harness eval set: data/eval/musicorpus-test/{images,gt}/ + manifest.jsonl, and one eval_works.jsonl row per page.

Test pages are the ones each site's splits.json names "test": CVC.Dolores 299 + UFAL.OmniOMR 20 = 319, the paper's split.
Each page gives its page-level image.jpg and transcription.musicxml (page level is primary in MusiCorpus; staff and system
crops are derived from it). All pages go to tier "test" (sealed).

OmniOMR pages are scans from the Moravian Library (MZK), which we also download as unlabelled scans. Their eval_works rows
carry source_item "mzk:uuid:<book uuid>" so whole books holding a test page are kept out of every training pool.

Pages the frozen scorer cannot score are left out and printed; page ids stay positional so ids never shift:
- ground truth with no notes (rests only; the harness refuses those). 2026-10-12: p047 (17 rests).
- ground truth the pinned musicdiff crashes on even against the placeholder prediction (it cannot read a
  non-traditional key signature, <key-step>: keysig.sharps is None). 2026-10-12: 9 pages, p045 p057 p091 p101
  p116 p126 p217 p223 p251. So the set is 309 pages.

Fails loudly on an undecodable image or a ground truth music21 cannot parse. Writes into a temp folder and renames it into
place; refuses to overwrite an existing set.

usage: python eval/ingest_musicorpus.py <musicorpus_v1.0.zip>
"""
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness  # noqa: E402

EVAL_SET = "musicorpus-test"
SITES = {"CVC.Dolores": 299, "UFAL.OmniOMR": 20}   # test pages per site, README tables



def scorer_crashes(gt: Path) -> bool:
    """True if the pinned musicdiff exits non-zero scoring this ground truth against the harness placeholder."""
    with tempfile.TemporaryDirectory(dir=harness.DATA / "eval") as w:
        w = Path(w)
        for sub in ("gt", "pred", "out"):
            (w / sub).mkdir()
        shutil.copy(gt, w / "gt" / f"0{gt.suffix}")
        (w / "pred" / f"0{gt.suffix}").write_text(harness.PLACEHOLDER)
        return subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                               "--predicted_folder", "pred", "--output_folder", "out"], cwd=w,
                              capture_output=True).returncode != 0


zpath = Path(sys.argv[1])
final = (harness.DATA / "eval" / EVAL_SET).resolve()   # shared-folder path in manifests (2026-11-28)
if final.exists():
    sys.exit(f"{final} exists; refusing to overwrite an eval set")
tmp = final.with_name(final.name + ".partial")
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "images").mkdir(parents=True)
(tmp / "gt").mkdir()

z = zipfile.ZipFile(zpath)
manifest, works, n_seen = [], [], 0
for site, n_test in SITES.items():
    names = json.loads(z.read(f"musicorpus_v1.0/{site}/splits.json"))["test"]
    assert len(names) == n_test, (site, len(names))
    for name in sorted(names):
        d = f"musicorpus_v1.0/{site}/{name}/"
        img = z.read(d + "image.jpg")
        Image.open(io.BytesIO(img)).load()
        page_id = f"p{n_seen:03d}"
        n_seen += 1
        (tmp / "images" / f"{page_id}.jpg").write_bytes(img)
        gt = tmp / "gt" / f"{page_id}.musicxml"
        gt.write_bytes(z.read(d + "transcription.musicxml"))
        harness._parsed_gt(gt)
        reason = ("no notes in ground truth" if harness._gt_facts(gt)["notes"] == 0 else
                  "pinned musicdiff crashes on this ground truth" if scorer_crashes(gt) else None)
        if reason:
            print(f"left out, {reason}:", page_id, f"{site}/{name}")
            gt.unlink()
            (tmp / "images" / f"{page_id}.jpg").unlink()
            continue
        meta = json.loads(z.read(d + "metadata.json"))
        manifest.append({"page_id": page_id, "source_filename": f"{site}/{name}", "archive": site, "tier": "test",
                         "gt": str(final / "gt" / gt.name), "image": str(final / "images" / f"{page_id}.jpg"),
                         "image_sha256": hashlib.sha256(img).hexdigest(), "source": f"{zpath} {d}"})
        title = (meta.get("title_description") or "").strip()
        works.append({"eval_set": EVAL_SET, "page_id": page_id, "source_filename": f"{site}/{name}",
                      "composer": (meta.get("author") or "").strip(), "title": title,
                      "institution": meta.get("institution_name"), "shelfmark": meta.get("shelfmark"),
                      "source_item": f"mzk:uuid:{name.split('_')[0]}" if site == "UFAL.OmniOMR" else None,
                      "firewall_title": title})
(tmp / "manifest.jsonl").write_text("".join(json.dumps(m) + "\n" for m in manifest))
works_p = Path(__file__).resolve().parent / "eval_works.jsonl"
assert f'"eval_set": "{EVAL_SET}"' not in works_p.read_text(), "eval_works already has this set"
tmp.rename(final)
with open(works_p, "a") as f:
    f.write("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in works))
print(EVAL_SET, len(manifest), "pages of", n_seen)
