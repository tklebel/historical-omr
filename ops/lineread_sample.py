# T196 LINEREAD: draw lines with random.Random(7) per set; write data/lineread/sample.json
import json,random,os
D='data/datasets/'
def rows(p): return [json.loads(l) for l in open(D+p)]
out={}
def draw(name,rs,n):
    rng=random.Random(7); s=rng.sample(range(len(rs)),n); out.setdefault(name,[]).extend({'idx':i,**rs[i]} for i in s)
draw('olimpic8000',rows('scratch-v1c-train8000/train.jsonl'),20)
r=rows('rendered-128k-lmx/train.jsonl')
for rend in ['musescore','verovio']:
    draw('128k-'+rend,[x for x in r if x['id'].startswith(rend)],10)
draw('32k',rows('rendered-32k-lmx/train.jsonl'),20)
draw('srcmix32k',rows('src-mix-32k/train.jsonl'),20)
json.dump(out,open('data/lineread/sample.json','w'))
for k,v in out.items():
    for j,x in enumerate(v):
        img=x['image']; img=img if img.startswith('/') else os.path.abspath(img)
        lm=x.get('lmx','')
        nm=lm.count('measure ') if lm else x['ekern'].count('\n=')
        head=' '.join(lm.split(' measure ')[0:2]) if lm else ''
        print(f"## {k}#{j} id={x['id']} img={img} exists={os.path.exists(img)} nmeas={nm}")
        if lm: print('LMX:',' measure '.join(lm.split(' measure ')[:3])[:700])
        else: print('KERN:',x['ekern'][:600].replace('\n',' | '))
