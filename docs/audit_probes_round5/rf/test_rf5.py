import json, sys
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr/tests")
from test_repo_fetch import rf, png, GOOD  # noqa
from huggingface_hub.utils import filter_repo_objects
import huggingface_hub
FILES = {"images/a/ok.png": GOOD, "images/a/cut.png": GOOD[:len(GOOD)//2], "data/train/x.parquet": b"PAR1"+b"x"*40+b"PAR1",
         "data/y.parquet": b"PAR1"+b"y"*40, "README.md": b"#", "train-00000.json": b'{"a":1}'}
def fake(rf, monkeypatch, files=FILES, sha="b"*40):
    monkeypatch.setattr(rf, "hf_info", lambda kind, rid, rev="main": {"sha": sha, "gated": False, "siblings": [{"rfilename": n, "size": len(b)} for n, b in files.items()]})
    def snapshot(repo_id, repo_type, revision, local_dir, allow_patterns):
        local_dir.mkdir(parents=True, exist_ok=True)
        for n in filter_repo_objects(list(files), allow_patterns=allow_patterns):
            (local_dir / n).parent.mkdir(parents=True, exist_ok=True); (local_dir / n).write_bytes(files[n])
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)
def test_patterns(rf, monkeypatch):
    print("\nhub", huggingface_hub.__version__)
    fake(rf, monkeypatch)
    for pats in (["images/"], ["data/*.parquet"], ["train*"], ["*.png"], ["images/**"], ["data/**/*.parquet"], ["IMAGES/"], ["nomatch/*"]):
        try:
            dest = rf.fetch_hf("hf-dataset", "org/x", allow_patterns=pats)
            fj = json.loads((dest/".fetch.json").read_text())
            on_disk = sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and p.name != ".fetch.json")
            print(f"{str(pats):22s} folder {dest.name}: files {fj['files']} ledger {fj['ledger']} on disk {on_disk}")
        except Exception as e: print(f"{str(pats):22s} {type(e).__name__}: {str(e)[:120]}")
def test_refetch_after_sidecar(rf, monkeypatch):
    fake(rf, monkeypatch)
    dest = rf.fetch_hf("hf-dataset", "org/x", allow_patterns=None)
    (dest/".gt_facts.json").write_text("{}")   # what eval/harness writes next to a ground truth it loads
    try:
        rf.fetch_hf("hf-dataset", "org/x", allow_patterns=None); print("\nREFETCH after harness sidecar: ok")
    except Exception as e: print(f"\nREFETCH after harness sidecar: {type(e).__name__}: {str(e)[:150]}")
def test_extracted_zip_member(rf, monkeypatch):
    fake(rf, monkeypatch)
    dest = rf.fetch_hf("hf-dataset", "org/x", allow_patterns=["images/"])
    (dest/"images/a/extra.png").write_bytes(GOOD[:20])   # a stale/partial file left in the folder by an earlier interrupted run
    try:
        rf.fetch_hf("hf-dataset", "org/x", allow_patterns=["images/"]); print("\nREFETCH with leftover truncated file: ok (unverified file kept)")
    except Exception as e: print(f"\nREFETCH with leftover truncated file: {type(e).__name__}: {str(e)[:150]}")
