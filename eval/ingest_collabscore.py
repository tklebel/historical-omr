"""Turn the CollabScore dataset (github.com/collabscore/dataset, 24 Saint-Saens scores, Gallica first editions) into a
harness eval set: data/eval/collabscore/{images,gt}/ + manifest.jsonl, and one eval_works.jsonl row per page.

Ground truth comes one file per score (ground_truth/<ref>.mei). The dataset's IIIF annotations (iiif/<ref>_annot.json)
say which MEI measures (xml:id) sit on which Gallica page. Per page we keep the measures from the first to the last one
annotated there, in MEI order, cut them out with music21 (clef, key and time carried in) and write MusicXML.
Page images are the full IIIF renderings fetched by ingest/list_fetch (data/raw/openapi.bnf.fr/collabscore-pages@*).
All pages go to tier "test" (sealed). Eval only, never training: the Gallica arks are in firewall/collabscore_gallica_arks.txt.

Pages left out, printed with the reason; page ids stay positional so ids never shift:
- a page whose measure range is not certain: an annotated measure missing from the MEI, or the last page of a score whose
  MEI has measures after the last annotated one (we cannot tell whether they are printed on that page);
- a page image shared by two scores (one ground truth per page only);
- no notes in the cut-out ground truth, or the pinned musicdiff crashing on it (as in ingest_musicorpus.py).

Fails loudly on an undecodable image, an unparseable MEI, or a cut whose measure count differs from the annotation.
Writes into a temp folder and renames it into place; refuses to overwrite an existing set.

usage: python eval/ingest_collabscore.py <collabscore dataset dir> <collabscore-pages dir> [--dry-run]
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness  # noqa: E402

EVAL_SET = "collabscore"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"


def scorer_crashes(gt: Path) -> bool:
    """True if the pinned musicdiff exits non-zero scoring this ground truth against the harness placeholder
    (same check as eval/ingest_musicorpus.py)."""
    with tempfile.TemporaryDirectory(dir=harness.DATA / "eval") as w:
        w = Path(w)
        for sub in ("gt", "pred", "out"):
            (w / sub).mkdir()
        shutil.copy(gt, w / "gt" / f"0{gt.suffix}")
        (w / "pred" / f"0{gt.suffix}").write_text(harness.PLACEHOLDER)
        return subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                               "--predicted_folder", "pred", "--output_folder", "out"], cwd=w,
                              capture_output=True).returncode != 0


def page_measures(annot_file: Path) -> dict[int, list[str]]:
    """{gallica page number: [MEI measure ids annotated on it]} from the measure annotations."""
    pages = defaultdict(list)
    for a in json.loads(annot_file.read_text()):
        if a["annotation_concept"] == "measure":
            page = int(re.search(r"/f(\d+)/", a["body"]["resource"]["source"]).group(1))
            pages[page] += a["target"]["resource"]["selector"]["value"]
    return dict(pages)


def mei_measure_ids(mei: Path) -> list[str]:
    import xml.etree.ElementTree as ET
    return [m.get(XML_ID) for m in ET.parse(str(mei)).iter("{http://www.music-encoding.org/ns/mei}measure")]


def cut(score, first: int, last: int):
    """Measures first..last (0-based MEI order, inclusive) of every part, with clef/key/time carried in.
    music21's index range is end-exclusive, hence last + 1."""
    out = score.measures(first, last + 1, indicesNotNumbers=True)
    got = {len(p.getElementsByClass("Measure")) for p in out.parts}
    assert got == {last - first + 1}, (first, last, got)
    want = score.parts[0].getElementsByClass("Measure")[first].number
    assert {p.getElementsByClass("Measure")[0].number for p in out.parts} == {want}, (first, want)
    return out


def plan(ds_dir: Path, pages_dir: Path) -> tuple[list[dict], list[tuple]]:
    """Pages to build, in dataset order, and the pages left out with their reason."""
    opus = json.loads((ds_dir / "dataset.json").read_text())["list_opus"]
    keep, left_out, owners = [], [], defaultdict(list)
    for o in opus:
        ark = o["iiif_link"].rstrip("/").split("/")[-1]
        for page in page_measures(ds_dir / "iiif" / f"{o['ref']}_annot.json"):
            owners[(ark, page)].append(o["ref"])
    for o in opus:
        ref, ark = o["ref"], o["iiif_link"].rstrip("/").split("/")[-1]
        mei = ds_dir / "ground_truth" / f"{ref}.mei"
        ids = mei_measure_ids(mei)
        pages = page_measures(ds_dir / "iiif" / f"{ref}_annot.json")
        last_annotated = max(ids.index(m) for ms in pages.values() for m in ms if m in ids)
        for page, ms in sorted(pages.items()):
            src = f"{ref} f{page}"
            if len(owners[(ark, page)]) > 1:
                left_out.append((src, f"page image shared by scores {owners[(ark, page)]}"))
                continue
            if any(m not in ids for m in ms):
                left_out.append((src, f"annotated measures missing from the MEI: {[m for m in ms if m not in ids]}"))
                continue
            first, last = min(ids.index(m) for m in ms), max(ids.index(m) for m in ms)
            if last == last_annotated and last < len(ids) - 1:
                left_out.append((src, f"MEI has {len(ids) - 1 - last} measures after the last annotated one {ids[-3:]}"))
                continue
            image = pages_dir / f"{ark}_f{page:03d}.jpg"
            assert image.exists(), image
            keep.append({"ref": ref, "ark": ark, "page": page, "mei": mei, "first": first, "last": last,
                         "n_annotated": len(ms), "image": image, "title": o["title"].strip(), "genre": o.get("genre")})
    return keep, left_out


def main():
    ds_dir, pages_dir = Path(sys.argv[1]), Path(sys.argv[2])
    dry_run = "--dry-run" in sys.argv
    keep, left_out = plan(ds_dir, pages_dir)
    for src, reason in left_out:
        print("left out:", src, "-", reason)
    print(f"{len(keep)} pages planned, {len(left_out)} left out")
    if dry_run:
        return
    final = (harness.DATA / "eval" / EVAL_SET).resolve()   # shared-folder path in manifests (2026-11-28)
    if final.exists():
        sys.exit(f"{final} exists; refusing to overwrite an eval set")
    works_p = Path(__file__).resolve().parent / "eval_works.jsonl"
    assert f'"eval_set": "{EVAL_SET}"' not in works_p.read_text(), "eval_works already has this set"
    tmp = final.with_name(final.name + ".partial")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "images").mkdir(parents=True)
    (tmp / "gt").mkdir()

    import converter21
    import music21
    converter21.register()
    scores, manifest, works = {}, [], []
    for i, p in enumerate(keep):
        page_id = f"p{i:03d}"
        if p["ref"] not in scores:
            scores[p["ref"]] = music21.converter.parse(str(p["mei"]), forceSource=True)
        img = p["image"].read_bytes()
        Image.open(p["image"]).load()
        gt = tmp / "gt" / f"{page_id}.musicxml"
        cut(scores[p["ref"]], p["first"], p["last"]).write("musicxml", fp=str(gt))
        harness._parsed_gt(gt)
        reason = ("no notes in ground truth" if harness._gt_facts(gt)["notes"] == 0 else
                  "pinned musicdiff crashes on this ground truth" if scorer_crashes(gt) else None)
        if reason:
            print(f"left out, {reason}:", page_id, p["ref"], f"f{p['page']}")
            gt.unlink()
            continue
        (tmp / "images" / f"{page_id}.jpg").write_bytes(img)
        source_filename = f"{p['ref']}/f{p['page']:03d}"
        manifest.append({"page_id": page_id, "source_filename": source_filename, "archive": "gallica", "tier": "test",
                         "gt": str(final / "gt" / gt.name), "image": str(final / "images" / f"{page_id}.jpg"),
                         "image_sha256": hashlib.sha256(img).hexdigest(),
                         "measures": f"{p['first'] + 1}-{p['last'] + 1} of the MEI ({p['n_annotated']} annotated)",
                         "source": f"{p['mei']} + {p['image']}"})
        works.append({"eval_set": EVAL_SET, "page_id": page_id, "source_filename": source_filename,
                      "composer": "Camille Saint-Saëns", "title": p["title"], "genre": p["genre"],
                      "source_item": f"gallica:{p['ark']}", "firewall_title": p["title"]})
    (tmp / "manifest.jsonl").write_text("".join(json.dumps(m) + "\n" for m in manifest))
    tmp.rename(final)
    with open(works_p, "a") as f:
        f.write("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in works))
    print(EVAL_SET, len(manifest), "pages of", len(keep), "planned")


if __name__ == "__main__":
    main()
