# Counts with the rule BEFORE the unification (Tim, #53; barsum_measure_1124.md). The one shared rule is train/barsum.py; ops/barsum_compare.py counts both.
import json,sys,os
from collections import Counter
from fractions import Fraction as F
sys.path.insert(0,'train')
import lmx_rewards as L
N='hero1.mix50.s0.step96000'
man=[json.loads(l) for l in open('data/eval/olimpic-scanned/manifest.jsonl')]; man=[m for m in man if m['tier']=='tuning']
RAW='data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic/'
def bars(text):
    ms=L.parse(L.strip_directions(text.split()))
    c=Counter()
    for m in ms[1:]:
        for l in L.staff_lengths(m).values():
            if l>0: c[l]+=1
    mode=c.most_common(1)[0][0] if c else None
    staffs={e["staff"] for m in ms for e in m["events"] if e["kind"] in ("note","rest")}
    bad=0
    for k,m in enumerate(ms):
        E=m["time"] if m["time"] is not None else mode
        if E is None: continue
        sl=L.staff_lengths(m,E); v=[sl.get(s,F(0)) for s in staffs]
        if all(x==E for x in v): continue
        if k==0 and len(set(v))==1 and 0<v[0]<E: continue
        bad+=1
    return bad,len(ms)
rd=lambda p:{json.loads(l)['page_id']:json.loads(l)['lmx'] for l in open(p)}
greedy=rd('/data/nfs/datasets/historical-omr/runs/%s/pred/olimpic-scanned.tuning.jsonl'%N)
top1=rd('train/runs/%s.beam8/pred/olimpic-scanned.tuning.jsonl'%N); rr=rd('train/runs/%s.beam8rerank/pred/olimpic-scanned.tuning.jsonl'%N)
truth={m['page_id']:open(RAW+m['source_filename']+'.lmx').read() for m in man if os.path.exists(RAW+m['source_filename']+'.lmx')}
print('lines',len(greedy),len(top1),len(rr),'truth available',len(truth))
def tot(d,keys):
    b=t=lb=0
    for k in keys:
        x,y=bars(d[k]); b+=x;t+=y;lb+=x>0
    return b,t,lb
for n,d in [('greedy',greedy),('beam8',top1),('rerank',rr)]: print(n,'all lines',tot(d,list(d)),'truth subset',tot(d,list(truth)))
print('truth',tot(truth,list(truth)))
R='data/eval/results/'
ed=lambda m:{p['page_id']:p['ed'] for p in json.load(open(R+m+'/olimpic-scanned.tuning.json'))['pages']}
eg,e1,er=ed(N),ed(N+'.beam8'),ed(N+'.beam8rerank')
print('rerank vs greedy: worse',sum(er[k]>eg[k] for k in eg),'better',sum(er[k]<eg[k] for k in eg),'equal',sum(er[k]==eg[k] for k in eg))
print('rerank vs top1: worse',sum(er[k]>e1[k] for k in eg),'better',sum(er[k]<e1[k] for k in eg))
print('exact lines: greedy',sum(eg[k]==0 for k in eg),'top1',sum(e1[k]==0 for k in eg),'rerank',sum(er[k]==0 for k in eg))
print('exact in top1 -> not exact in rerank',sum(e1[k]==0 and er[k]>0 for k in eg),'; exact in greedy -> not exact in rerank',sum(eg[k]==0 and er[k]>0 for k in eg))
print('lines with more bad bars after rerank than top1',sum(1 for k in rr if bars(rr[k])[0]>bars(top1[k])[0]))
