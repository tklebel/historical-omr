import json, sys, statistics as st, collections
sys.path.insert(0,'.')
from multiprocessing import Pool
from firewall.keys import containment
from firewall import eval_grams as EG
from ops.calibrate_sym import PRED_DIRS
S=sys.argv[1]
raw=json.load(open('data/firewall/eval_grams.json'))
EGR={k:{tuple(g) for g in (v['grams'] if isinstance(v,dict) else v)} for k,v in raw.items()}
def best(g,pool,skip=lambda k:False): return max((containment(g,e) for k,e in pool.items() if not skip(k)),default=0)
res={}
# full B
cal=json.load(open('data/firewall/sym_calibration.json')); rows=[r for r in cal['rows'] if r['measurable']]
def g1(r):
    d=PRED_DIRS[r['tool']][r['set']]
    for f in d.glob(r['page']+'.*'):
        if f.suffix in('.musicxml','.krn'):
            try: return sorted(EG.file_grams(f))
            except Exception: return None
with Pool(12) as p: gs=p.map(g1,rows,chunksize=8)
ev4={k:v for k,v in EGR.items() if k.split('/')[0] in ('musicorpus-test','openscore-lieder-camera','openscore-quartets-camera','polish-scores')}
a=b=c=n=0
for r,g in zip(rows,gs):
    if g is None: continue
    g={tuple(x) for x in g}; n+=1; s=r['set']+'/'
    a+=best(g,ev4,lambda x:x.startswith(s))>=.25
    b+=best(g,EGR,lambda x:x.startswith(s))>=.25
    c+=best(g,{k:v for k,v in EGR.items() if k not in ev4 or not k.startswith(('musicorpus-calib'))},lambda x:x.startswith(s)) >=.25
res['B_full_n']=n; res['B_full_4eval_sets_only']=a; res['B_full_all_current_entries']=b
res['B_full_lengths_median']=st.median(len(g) for g in gs if g)
res['B_full_len_lt_50']=sum(1 for g in gs if g and len(g)<50)
# machine lines: gram commonness, size of eval answer
mr=json.load(open(S+'/machine_rows.json'))
W='data/tmp-pl-sample/work/'
import music21
from firewall.keys import melodic_lines
def grams(path):
    c=set()
    for line in melodic_lines(music21.converter.parse(path)):
        iv=[b-a for a,b in zip(line,line[1:])]; c|={tuple(iv[i:i+6]) for i in range(len(iv)-5)}
    return c
df=collections.Counter()
for v in EGR.values():
    for t in v: df[t]+=1
fl=[x for x in mr if x['flag']]
res['flag_trivial']=[]
tot=0;triv=0;dfs=[]
allg=collections.Counter()
for x in fl:
    g=grams(W+f"xml/{x['id']}.musicxml"); e=EGR[x['match']]; it=g&e
    tt=sum(1 for t in it if max(abs(i) for i in t)<=2)
    tot+=len(it); triv+=tt; dfs+= [df[t] for t in it]
    res['flag_trivial'].append((x['id'][:8],len(it),tt,sorted(it,key=lambda t:-df[t])[:2]))
res['inter_grams_total']=tot; res['inter_grams_all_steps_le2']=triv; res['inter_gram_median_df_in_3472']=st.median(dfs)
# median df of all grams of non-flagged machine lines
alld=[]
for x in mr[:80]:
    alld+=[df[t] for t in grams(W+f"xml/{x['id']}.musicxml")]
res['all_gram_median_df_machine_sample']=st.median(alld); res['share_df0']=sum(d==0 for d in alld)/len(alld)
# restrict by eval answer size
for thr in (20,40,100):
    pool={k:v for k,v in EGR.items() if len(v)>=thr}
    nn=0
    for x in mr:
        g=grams(W+f"xml/{x['id']}.musicxml") if False else None
    res[f'pool_ge{thr}']=len(pool)
json.dump(res,open(S+'/ctrl2.json','w'),indent=1,default=str); print(json.dumps(res,indent=1,default=str))
