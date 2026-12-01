import json,sys
sys.path.insert(0,'/data/nfs/ruggsea/wt-grpo/train')
from lmx_rewards import check, RULES
def load(p):
    return {r['page_id']:r['lmx'] for r in map(json.loads,open(p))}
def rates(ans):
    cs=[check(t) for t in ans.values()]
    n=len(cs)
    return {**{k:sum(bool(c[k]) for c in cs)/n for k in ('bar_sum','tie_pitch','key_natural')}, 'notes':sum(c['n_notes'] for c in cs),'rests':sum(c['n_rests'] for c in cs),'tuplets':sum(c['n_tuplets'] for c in cs),'n':n}
for base in ('beat2.agerender.s0','musvit40k.ft.s1'):
    g=json.load(open(f'{base}/pred/olimpic-scanned.tuning.gate8.jsonl'.replace('.json','.json'))) if False else None
    start=load(f'ref.{base}/pred/olimpic-scanned.tuning.jsonl')
    s=rates(start); print(base,'start (its own decode)',{k:round(v,3) for k,v in s.items()})
    for arm in 'SBCA':
        p=f'grpo.{arm}.{base}.s0/pred/olimpic-scanned.tuning.jsonl'
        try: a=rates(load(p))
        except FileNotFoundError: continue
        print(f'  {arm}', {k:round(v,3) for k,v in a.items() if k in('bar_sum','tie_pitch','key_natural')}, 'notes/start %.3f rests/start %.3f tuplets/start %.3f'%(a['notes']/s['notes'],a['rests']/s['rests'],a['tuplets']/s['tuplets']))
