import json, random, sys, statistics as st, collections
sys.path.insert(0,'.')
from firewall.keys import containment, MIN_GRAMS
from firewall import eval_grams as EG
W='data/tmp-pl-sample/work/'
raw=json.load(open('data/firewall/eval_grams.json'))
EGR={k:{tuple(g) for g in (v['grams'] if isinstance(v,dict) else v)} for k,v in raw.items()}
OL=[k for k in EGR if k.startswith('olimpic-scanned-calib/')]
nonol={k:v for k,v in EGR.items() if not k.startswith('olimpic-scanned-calib/')}
nonol_nocalib={k:v for k,v in nonol.items() if not k.startswith('musicorpus-calib/')}
def best(g,pool,skip=lambda k:False):
    return max(((containment(g,e),k) for k,e in pool.items() if not skip(k)),default=(0,None))
def rep(lines_grams): pass
out={}
import music21
from firewall.keys import melodic_lines, SYM_N
def gram_multiset(path):
    c=collections.Counter()
    for line in melodic_lines(music21.converter.parse(str(path))):
        iv=[b-a for a,b in zip(line,line[1:])]
        c.update(tuple(iv[i:i+6]) for i in range(len(iv)-5))
    return c
# machine
L=[json.loads(l) for l in open(W+'lines.jsonl')]
chk=[l for l in L if l['stage'] in('leak','accepted')]
out['n_checked']=len(chk)
mach=[]
for l in chk:
    ms=gram_multiset(W+f"xml/{l['id']}.musicxml"); g=set(ms)
    c,k=best(g,EGR)
    mach.append((l,g,c,k,ms))
flag=[m for m in mach if m[2]>=0.25]
out['machine_flags']=len(flag)
out['machine_flags_stage_leak']=sum(l['stage']=='leak' for l in chk)
def share_top3(lmx_toks):
    pass
# repetition of line: use token-level interval sequence? use grams from lines: need multiset of 6-grams -> recompute from musicxml
def top3share(c):
    t=sum(c.values()); return sum(v for _,v in c.most_common(3))/t if t else 0
rows=[]
for l,g,c,k,ms in mach:
    eg=EGR[k]
    rows.append(dict(id=l['id'],lib=l['library'],flag=c>=0.25,cont=c,match=k,ngram_distinct=len(g),total_grams=sum(ms.values()),top3=top3share(ms),
        ev_n=len(eg),inter=len(g&eg),ev_is_ol=k.startswith('olimpic'),
        c_nonol=best(g,nonol)[0], c_nonol_nocalib=best(g,nonol_nocalib)[0], c_ol=best(g,{x:EGR[x] for x in OL})[0]))
json.dump(rows,open(sys.argv[1]+'/machine_rows.json','w'))
