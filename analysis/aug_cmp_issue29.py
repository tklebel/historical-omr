# Old (b34fce0) vs new (StepBatches) batch building for seed 0, steps 0..S-1: same lines? same augmentation statistics?
import sys, json, numpy as np, torch
sys.path.insert(0, "train"); sys.argv = ["x"]
import train_smt as T
S = int(sys.argv[1]) if len(sys.argv) > 1 else 150
w2i = json.loads(T.VOCAB.read_text())["w2i"]
rows = [r for r in T.select("olimpic-synthetic:1", 8000) if len(T.tokens(r["ekern"])) + 2 <= T.MAX_LEN]
seed, bs, per_epoch = 0, 16, len(rows) // 16
def stats(x): return [x.shape[3], float(x.mean()), float((x < 0.5).float().mean())]
torch.manual_seed(seed)
T.model_for(w2i)                                    # old code consumed the CPU RNG for model init, then augmentation
old, new, same_y = [], [], 0
for step in range(S):
    epoch, pos = divmod(step, per_epoch)
    order = np.random.default_rng([seed, epoch]).permutation(len(rows))
    np.random.seed(seed * 1_000_003 + step)
    x, di, y = T.batch([rows[i] for i in order[pos * bs:(pos + 1) * bs]], w2i, train=True)
    old.append(stats(x)); yo = y
    xn, _, yn = T.StepBatches(rows, w2i, seed, bs)[step]
    new.append(stats(xn)); same_y += int(torch.equal(yo, yn))
o, n = np.array(old), np.array(new)
print(f"steps {S}, batches with identical targets {same_y}/{S}")
for k, name in enumerate(["width", "mean pixel", "ink fraction"]):
    print(f"{name}: old {o[:,k].mean():.4f} (sd {o[:,k].std():.4f})  new {n[:,k].mean():.4f} (sd {n[:,k].std():.4f})")
