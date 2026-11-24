import json, random, sys, statistics as st, collections
sys.path.insert(0,'.')
from multiprocessing import Pool
from firewall.keys import containment
from firewall import eval_grams as EG
S=sys.argv[1]
raw=json.load(open('data/firewall/eval_grams.json'))
EGR={k:{tuple(g) for g in (v['grams'] if isinstance(v,dict) else v)} for k,v in raw.items()}
NOL={k:v for k,v in EGR.items() if not k.startswith('olimpic-scanned-calib/')}
OLK=[k for k in EGR if k.startswith('olimpic-scanned-calib/')]
def best(g,pool,skip=lambda k:False):
    return max((containment(g,e) for k,e in pool.items() if not skip(k)),default=0)
res={}
# A: clean OLiMPiC tuning-dev
man=[json.loads(l) for l in open('data/eval/olimpic-scanned/manifest.jsonl')]
tun=[m for m in man if m['tier']=='tuning']
res['olimpic_manifest_tiers']=dict(collections.Counter(m['tier'] for m in man))
ids=[]
for m in tun:
    pid=m['gt'].split('/')[-1][:-9]; k='olimpic-scanned-calib/'+pid
    if k in EGR: ids.append((k,m['song']))
res['tuning_lines']=len(tun); res['tuning_in_eval_grams']=len(ids)
songof=dict(ids)
elig=[(k,s) for k,s in ids if len(EGR[k])>=20]
res['tuning_with_20grams']=len(elig)
def rate(sample,skip_fn):
    fl=0
    for k,s in sample:
        if best(EGR[k],EGR,lambda x:skip_fn(k,s,x))>=0.25: fl+=1
    return fl
own=lambda k,s,x:x==k
songmates={}
# song of every olimpic entry
allman={('olimpic-scanned-calib/'+m['gt'].split('/')[-1][:-9]):m['song'] for m in man}
sam=lambda k,s,x: x==k or allman.get(x)==s
rng=random.Random(0)
samp=rng.sample(elig,298)
res['A_clean_298_excl_own']=rate(samp,own)
res['A_clean_298_excl_song']=rate(samp,sam)
res['A_clean_all_excl_own']=[rate(elig,own),len(elig)]
res['A_clean_all_excl_song']=[rate(elig,sam),len(elig)]
# vs non-olimpic only (10-13 setting content)
res['A_clean_298_vs_nonolimpic_only']=sum(best(EGR[k],NOL)>=0.25 for k,s in samp)
res['A_clean_all_vs_nonolimpic_only']=sum(best(EGR[k],NOL)>=0.25 for k,s in elig)
res['A_clean_median_grams']=st.median(len(EGR[k]) for k,s in elig)
res['A_clean_298_median_grams']=st.median(len(EGR[k]) for k,s in samp)
# B: real OMR output (10-13 calibration set): copista-28m etc
import music21
cal=json.load(open('data/firewall/sym_calibration.json'))
rows=[r for r in cal['rows'] if r['measurable']]
def pfile(r):
    from ops.calibrate_sym import PRED_DIRS
    d=PRED_DIRS[r['tool']][r['set']]
    for f in d.glob(r['page']+'.*'):
        if f.suffix in('.musicxml','.krn'): return f
def g1(r):
    try: return sorted(EG.file_grams(pfile(r)))
    except Exception: return None
rng=random.Random(0)
rs=rng.sample(rows,298)
with Pool(8) as p: gs=p.map(g1,rs)
n=0; f_oth=f_oth_nool=f_all_own=f_other_ol_only=0; lens=[]
for r,g in zip(rs,gs):
    if g is None: continue
    g={tuple(x) for x in g}; n+=1; lens.append(len(g))
    setname=r['set']
    # 10-13 setting: against answers of a different eval set, now including OLiMPiC
    f_oth+= best(g,EGR,lambda x:x.startswith(setname+'/'))>=0.25
    f_oth_nool+= best(g,NOL,lambda x:x.startswith(setname+'/'))>=0.25
    f_other_ol_only+= best(g,{k:EGR[k] for k in OLK})>=0.25
res['B_n']=n; res['B_vs_other_sets_incl_olimpic']=f_oth; res['B_vs_other_sets_no_olimpic']=f_oth_nool; res['B_vs_olimpic_only']=f_other_ol_only
res['B_median_grams']=st.median(lens)
# the full 10-13 number as stored
m=rows; res['B_stored_neg_ge_0.25']=[sum(r['neg_max']>=0.25 for r in m),len(m)]
json.dump(res,open(S+'/ctrl.json','w'),indent=1); print(json.dumps(res,indent=1))
