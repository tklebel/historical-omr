"""Swap only the path prefix of `gt` and `image` in every data/eval/<set>/manifest.jsonl that still carries the owner's checkout prefix
(/data/nfs/ruggsea/historical-omr/data/ -> /data/nfs/datasets/historical-omr/), so an account that cannot enter /data/nfs/ruggsea can read the files.
The data/ link of the owner's checkout points at the shared folder, so both paths are the same file; the harness builds gt_hash from page_id and the BYTES of the
answer file (eval.harness._ground_truth_hash), never from the path. D-2026-11-28-b (Manager), proof first.
  python ops/swap_manifest_prefix.py prepare   writes manifest.shared.tmp beside each manifest and proves it (no manifest is changed)
  python ops/swap_manifest_prefix.py apply     keeps manifest.owner-paths.jsonl, then renames the tmp file over manifest.jsonl (atomic), set by set
Confirm and sealed rows are only path-rewritten and hashed (bytes of their answer files), never scored."""
import hashlib, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness

OLD, NEW = "/data/nfs/ruggsea/historical-omr/data/", "/data/nfs/datasets/historical-omr/"
EVAL = Path(NEW) / "eval"
sets = sorted(d for d in EVAL.iterdir() if (d / "manifest.jsonl").exists() and OLD in (d / "manifest.jsonl").read_text())
mode = sys.argv[1]
print("harness_hash", harness.harness_hash())
for d in sets:
    old_rows = [json.loads(l) for l in (d / "manifest.jsonl").read_text().splitlines() if l]
    tmp = d / "manifest.shared.tmp"
    if mode == "prepare":
        new_rows = []
        for r in old_rows:
            r = dict(r)
            for k in ("gt", "image"):
                assert r[k].startswith(OLD), (d.name, r[k])
                r[k] = NEW + r[k][len(OLD):]
            new_rows.append(r)
        tmp.write_text("".join(json.dumps(r) + "\n" for r in new_rows))
    new_rows = [json.loads(l) for l in tmp.read_text().splitlines() if l]
    assert [r["page_id"] for r in new_rows] == [r["page_id"] for r in old_rows], "row order or ids changed"
    for o, n in zip(old_rows, new_rows):   # nothing but the two path fields differs
        assert {k: v for k, v in o.items() if k not in ("gt", "image")} == {k: v for k, v in n.items() if k not in ("gt", "image")}
    line = f"{d.name}: rows {len(new_rows)}"
    for tier in sorted({r["tier"] for r in old_rows}):
        a = harness._ground_truth_hash([r for r in old_rows if r["tier"] == tier])
        b = harness._ground_truth_hash([r for r in new_rows if r["tier"] == tier])
        assert a == b, (d.name, tier, a, b)
        line += f" | {tier} gt_hash {a} = {b}"
    bad = [p for r in new_rows for p in (r["gt"], r["image"]) if not Path(p).exists() or not (os.stat(p).st_mode & 0o040) or str(Path(p).resolve()) != str(Path(p.replace(NEW, OLD)).resolve())]
    assert not bad, bad[:3]
    print(line, "| all gt and image paths exist, are group-readable, and resolve to the same file as the owner path")
    if mode == "apply":
        keep = d / "manifest.owner-paths.jsonl"
        if not keep.exists():
            keep.write_bytes((d / "manifest.jsonl").read_bytes())
        os.replace(tmp, d / "manifest.jsonl")
        print("  swapped", d.name)
