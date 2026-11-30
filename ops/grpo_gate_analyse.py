import json,sys,collections
run=sys.argv[1]
c=json.load(open(f"{run}/pred/olimpic-scanned.tuning.gate8.cands.json"))
by=collections.defaultdict(list)
for cid,v in c.items(): by[cid.split("__")[0]].append((int(cid.split("__")[1]),v))
lines=sorted(by); n=len(lines)
ned=lambda v:v["ed"]/max(1,v["numsyms"])
def pooled(vs): return sum(v["ed"] for v in vs)/sum(v["numsyms"] for v in vs)
greedy=[dict(by[p])[0] for p in lines]
print(f"{run}: n lines {n}; samples per line {len(by[lines[0]])-1}")
# firing rate on greedy answers, and on all samples
samples=[v for p in lines for k,v in by[p] if k>0]
for r in ("bar_sum","tie_pitch","key_natural","key_redundant","slur_same"):
    gr=sum(v[r] for v in greedy); sr=sum(v[r] for v in samples)
    fl=[v for v in greedy if v[r]]; nf=[v for v in greedy if not v[r]]
    tot_ed=sum(v["ed"] for v in greedy); 
    print(f"{r:14s} fires greedy {gr:4d}/{n} ({gr/n:.3f}) samples {sr}/{len(samples)} ({sr/len(samples):.3f}) | pooled NED flagged {pooled(fl) if fl else float('nan'):.3f} (n={len(fl)}) vs unflagged {pooled(nf):.3f} (n={len(nf)}) | share of edits on flagged {sum(v['ed'] for v in fl)/tot_ed:.2f}")
# sample answers: does a violating sample have worse NED than non-violating sample of the SAME line?
import statistics
for r in ("bar_sum","tie_pitch"):
    d=[]
    for p in lines:
        ss=[v for k,v in by[p] if k>0]
        a=[ned(v) for v in ss if v[r]]; b=[ned(v) for v in ss if not v[r]]
        if a and b: d.append(statistics.mean(a)-statistics.mean(b))
    print(f"within-line, {r}: lines with both kinds {len(d)}; mean NED(violating)-NED(clean) = {statistics.mean(d):+.4f}; violating worse in {sum(x>0 for x in d)/len(d):.2f}")
# best of 8 by truth vs greedy per line
print("per-line: oracle better than greedy on", sum(min(ned(v) for k,v in by[p])<ned(dict(by[p])[0]) for p in lines),"of",n)
print("greedy answers well flagged by any penalised rule:", sum(v['bar_sum'] or v['tie_pitch'] for v in greedy))
