import os,json,re,collections
R='/data/nfs/ruggsea/historical-omr/'
pool=set();rows=[]
for l in open(R+'data/pools/scans.jsonl'):
    r=json.loads(l)
    if r['library']=='internet_archive': rows.append(('pool',r['item_id'],r['sha'],r['rights']))
    pool.add(r['sha'])
shapool={r[2] for r in rows}
for a in os.scandir(R+'data/store'):
    for d in os.scandir(a.path):
        for f in os.scandir(d.path):
            if f.name.endswith('.json') and f.name[:-5] not in pool:
                j=json.load(open(f.path))
                if j['library']=='internet_archive': rows.append(('store',j['item_id'],j['sha256'],j['rights']))
def norm(s):
    s=s.replace('licenseurl=','')
    s=re.sub(r'^https?://','',s).rstrip('/')
    return s
def idclass(i):
    if re.search(r'\d{4}[a-z0-9]{4}_[a-z0-9]{4}$',i) or re.search(r'[a-z]{4,}\d{2}[a-z]{3,6}$',i) and not re.search(r'[A-Z_-]',i): return 'idpattern:IA-digitized book'
    return 'idpattern:other (uploader style or unknown)'
out={}
for src in ('pool','store'):
    pg=collections.Counter();it=collections.defaultdict(set);cls=collections.Counter()
    seen=set()
    for s,i,sha,r in rows:
        if s!=src: continue
        pg[r]+=1;it[r].add(i);cls[idclass(i)]+=1
    out[src]=(pg,it,cls)
    print(src,sum(pg.values()),len({i for s in it.values() for i in s}))
    for r,n in pg.most_common(): print('  ',n,len(it[r]),repr(r))
    print(cls)
pi=collections.Counter(i for s,i,_,_ in rows)
for i,n in pi.most_common(15): print(n,i)
print('total rows',len(rows),'items',len(pi))
json.dump({s:{'pages':dict(v[0]),'items':{k:len(x) for k,x in v[1].items()},'cls':dict(v[2])} for s,v in out.items()},open(R+'tmp/terms/ia_marks.json','w'),indent=1)

def setter(r):
    t=r.lower()
    if any(k in t for k in ('the library considers','bhl considers','contributing institution','organization that has made the item','digicc@library.illinois.edu','newark public library','middlebury college')): return 'library'
    if 'i have decided' in t or t.startswith('licenseurl=http://creativecommons.org/licenses/by/4.0/ | rights=composer'): return 'uploader'
    return 'unknown'
tab=collections.defaultdict(lambda:[0,set(),0,set()])
for s,i,sha,r in rows:
    k=(setter(r),r[:110].replace('|','/').replace('\n',' '))
    tab[k][0 if s=='pool' else 2]+=1
    tab[k][1 if s=='pool' else 3].add(i)
print('=====TABLE')
tot=collections.Counter();itm=collections.defaultdict(set)
for (c,r),(pp,pi_,sp,si) in sorted(tab.items(),key=lambda x:(x[0][0],-(x[1][0]+x[1][2]))):
    print(f'| {c} | {r} | {len(pi_|si)} | {pp} | {sp} | {pp+sp} |'); tot[c]+=pp+sp; itm[c]|=pi_|si
print(dict(tot),{c:len(v) for c,v in itm.items()})
