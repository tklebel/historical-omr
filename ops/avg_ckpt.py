"""Average the model weights of kept checkpoints of one run into a decodable run folder (issue #164).
usage: python ops/avg_ckpt.py <out_run_folder> <manifest.json of the run> <step_N.pt> [<step_N.pt> ...]
Floating-point tensors of ck["model"] are averaged (float64 sum, cast back); integer tensors are taken from the last file named. The folder gets
last.pt = {"model", "w2i"} (optimizer dropped), manifest.json with the inputs and the max abs difference to each input, written atomically."""
import json, os, sys, hashlib
from pathlib import Path
import torch

out, man, files = Path(sys.argv[1]), Path(sys.argv[2]), [Path(f) for f in sys.argv[3:]]
assert len(files) >= 2
out.mkdir(parents=True, exist_ok=True)
acc, base = None, None
for f in files:
    ck = torch.load(f, map_location="cpu", weights_only=False)
    sd = ck["model"]
    if base is None:
        base = ck["w2i"]; acc = {k: v.double().clone() if v.is_floating_point() else v for k, v in sd.items()}
    else:
        assert ck["w2i"] == base and sd.keys() == acc.keys()
        for k, v in sd.items():
            if v.is_floating_point(): acc[k] += v.double()
            else: acc[k] = v
    last = sd
    del ck
avg = {k: (v / len(files)).to(last[k].dtype) if last[k].is_floating_point() else v for k, v in acc.items()}
diffs = {}
for f in files:
    sd = torch.load(f, map_location="cpu", weights_only=False)["model"]
    diffs[f.name] = max(float((avg[k].double() - v.double()).abs().max()) for k, v in sd.items() if v.is_floating_point())
tmp = out / "last.pt.tmp"
torch.save({"model": avg, "w2i": base}, tmp); os.replace(tmp, out / "last.pt")
m = json.loads(man.read_text())
m["averaged_from"] = [str(f) for f in files]; m["averaged_n"] = len(files); m["max_abs_diff_to_inputs"] = diffs
m["last_pt_md5"] = hashlib.md5((out / "last.pt").read_bytes()).hexdigest()
(out / "manifest.json").write_text(json.dumps(m, indent=1))
print(json.dumps({"out": str(out), "n": len(files), "max_abs_diff_to_inputs": diffs}))
