import json, sys
sys.path.insert(0, "tests")
from test_repo_fetch import rf, png, GOOD  # noqa
from huggingface_hub.utils import filter_repo_objects
def test_probe_patterns(rf, monkeypatch, tmp_path):
    files = {"images/a/ok.png": GOOD, "images/a/cut.png": GOOD[:len(GOOD)//2], "data/train/x.parquet": b"PAR1" + b"x"*40, "README.md": b"#"}
    monkeypatch.setattr(rf, "hf_info", lambda kind, rid, rev="main": {"sha": "b"*40, "gated": False, "siblings": [{"rfilename": n, "size": len(b)} for n, b in files.items()]})
    def snapshot(repo_id, repo_type, revision, local_dir, allow_patterns):
        for n in filter_repo_objects(list(files), allow_patterns=allow_patterns):   # what huggingface_hub really downloads
            (local_dir / n).parent.mkdir(parents=True, exist_ok=True); (local_dir / n).write_bytes(files[n])
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)
    reserved = []
    real = rf.budget.reserve
    monkeypatch.setattr(rf.budget, "reserve", lambda who, n: (reserved.append(n), real(who, n))[1])
    for pats in (["images/"], ["data/*.parquet"]):
        dest = rf.fetch_hf("hf-dataset", "org/x", allow_patterns=pats)
        on_disk = sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and p.name != ".fetch.json")
        print(f"\n{pats}: reserved {reserved[-1]} bytes; on disk {on_disk}; .fetch.json {json.loads((dest/'.fetch.json').read_text())}")
