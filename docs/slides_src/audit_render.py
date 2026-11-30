import sys,json,io,statistics
from playwright.sync_api import sync_playwright
from PIL import Image
sys.path.insert(0,'tools')
d=sys.argv[1]
def lin(c):
    c/=255; return c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4
def Lm(r,g,b): return .2126*lin(r)+.7152*lin(g)+.0722*lin(b)
def ratio(a,b):
    x,y=Lm(*a),Lm(*b); x,y=max(x,y),min(x,y); return (x+.05)/(y+.05)
JS='''()=>{const out=[];document.querySelectorAll('section').forEach((s,si)=>{
 const sr=s.getBoundingClientRect();
 const w=document.createTreeWalker(s,NodeFilter.SHOW_TEXT);let n;const seen=new Set();
 while(n=w.nextNode()){ if(!n.textContent.trim())continue; const e=n.parentElement; if(e.closest('aside,style'))continue; if(seen.has(e))continue; seen.add(e);
  const cs=getComputedStyle(e); const r=document.createRange(); r.selectNodeContents(n); const b=r.getBoundingClientRect();
  out.push({s:s.id,t:n.textContent.trim().slice(0,40),fs:parseFloat(cs.fontSize),ff:cs.fontFamily.split(',')[0].replace(/['"]/g,''),col:cs.color,op:cs.opacity,x:b.x-sr.x,y:b.y-sr.y,w:b.width,h:b.height,fw:cs.fontWeight})}
 });return out}'''
with sync_playwright() as p:
    br=p.chromium.launch(); pg=br.new_page(viewport={'width':1920,'height':1080})
    pg.goto(f'file://{d}/index.html'); pg.add_style_tag(content='*{animation:none!important}'); pg.wait_for_timeout(800)
    items=pg.evaluate(JS)
    # per-slide: screenshot with text transparent
    pg.add_style_tag(content='section *{color:transparent!important;text-shadow:none!important}')
    secs=pg.query_selector_all('section'); shots={}
    for s in secs: shots[s.get_attribute('id')]=Image.open(io.BytesIO(s.screenshot())).convert('RGB')
    br.close()
res=[]
import re
for it in items:
    m=re.findall(r'[\d.]+',it['col']); r,g,b=map(float,m[:3]); a=float(m[3]) if len(m)>3 else 1
    im=shots[it['s']]; x0,y0=max(0,int(it['x'])),max(0,int(it['y'])); x1,y1=min(1920,int(it['x']+it['w'])),min(1080,int(it['y']+it['h']))
    if x1<=x0 or y1<=y0: continue
    px=list(im.crop((x0,y0,x1,y1)).getdata())
    # worst case: pixel of background with lowest contrast to text colour
    def cr(px_):
        fg=(r*a+px_[0]*(1-a),g*a+px_[1]*(1-a),b*a+px_[2]*(1-a)); return ratio(fg,px_)
    rs=sorted(cr(q) for q in px[::max(1,len(px)//400)])
    it['worst']=rs[0]; it['p5']=rs[len(rs)//20]; it['need']=3.0 if it['fs']>=44 else 4.5
    it['staff']= it['y']+it['h']>984 and it['s'] not in ()
    res.append(it)
json.dump(res,open(sys.argv[2],'w'))
print('items',len(res))
