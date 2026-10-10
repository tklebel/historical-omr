"""`repo` adapter: download a whole dataset/model repository (Hugging Face, Zenodo, LINDAT, git release).

Order, every time: allowlist check -> size from the host's API -> budget reservation (G2) -> download into
data/raw/<source>/<id>@<rev>/ -> verify every file (G1 sniff/decode rules) -> ledger row per file ->
release the reservation. Gated repositories are refused: accepting terms is Ruggero's decision.

usage: python ingest/repo_fetch.py hf-dataset PRAIG/polish-scores [revision]
       python ingest/repo_fetch.py hf-model btrkeks/transcoda-59M-zeroshot-v1 [revision]
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import budget, store  # noqa: E402
from ingest.polite import Polite, Refused, allowed_hosts  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
os.environ.setdefault("HF_HOME", str(store.ROOT / "hf-cache"))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hf_info(kind: str, repo_id: str, revision: str = "main") -> dict:
    api = "datasets" if kind == "hf-dataset" else "models"
    r = Polite().get(f"https://huggingface.co/api/{api}/{repo_id}/revision/{revision}?blobs=true")
    r.raise_for_status()
    return r.json()


def fetch_hf(kind: str, repo_id: str, revision: str = "main", allow_patterns: list[str] | None = None) -> Path:
    if "huggingface.co" not in allowed_hosts():
        raise Refused("huggingface.co not on the allowlist")
    info = hf_info(kind, repo_id, revision)
    if info.get("gated"):
        raise Refused(f"{repo_id} is gated ({info['gated']}): accepting terms is Ruggero's call")
    sha = info["sha"]
    files = [s for s in info["siblings"] if not allow_patterns or any(Path(s["rfilename"]).match(p) for p in allow_patterns)]
    nbytes = sum(s.get("size") or 0 for s in files)
    dest = store.ROOT / "raw" / "hf" / f"{repo_id.replace('/', '__')}@{sha[:12]}"
    led = store.Ledger(f"fetch-{repo_id.replace('/', '__')}", tool_version=sha[:12])
    rid = budget.reserve(f"repo_fetch {repo_id}", int(nbytes * 1.05) + 1)
    try:
        from huggingface_hub import snapshot_download
        snapshot_download(repo_id, repo_type="dataset" if kind == "hf-dataset" else "model", revision=sha,
                          local_dir=dest, allow_patterns=allow_patterns)
        expected = {s["rfilename"]: s.get("size") for s in files}
        for name, size in expected.items():
            p = dest / name
            if not p.exists():
                led.record(name, "failed", "missing after download", source=repo_id)
            elif size is not None and p.stat().st_size != size:
                led.record(name, "failed", f"size {p.stat().st_size} != {size}", source=repo_id)
            else:
                led.record(name, "done", source=repo_id, sha256=_sha256(p), bytes=p.stat().st_size)
        counts = led.reconcile(set(expected))
    finally:
        budget.release(rid)
    (dest / ".fetch.json").write_text(json.dumps({"repo": repo_id, "kind": kind, "revision": sha,
                                                  "files": len(files), "bytes": nbytes, "ledger": counts}))
    return dest


if __name__ == "__main__":
    kind, repo = sys.argv[1], sys.argv[2]
    rev = sys.argv[3] if len(sys.argv) > 3 else "main"
    print(fetch_hf(kind, repo, rev))
