"""Read-only, CPU. Scan-quality proxies for the 1,396 OLiMPiC scanned TUNING line images (tier == 'tuning' only).
Writes tuning_proxies.tsv next to this script."""
import json, sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from multiprocessing import Pool
R="/data/nfs/ruggsea/historical-omr/"; OUT=os.path.dirname(os.path.abspath(__file__))+"/"
rows=[r for r in map(json.loads,open(R+"data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"]=="tuning"]
assert len(rows)==1396
def runs_mode(col_bin):
    """modes of black and white vertical run lengths over sampled columns"""
    b=[];w=[]
    for c in col_bin.T:
        d=np.diff(np.concatenate(([~c[0]],c,[~c[-1]])).astype(np.int8)); idx=np.flatnonzero(d)
        ln=np.diff(idx); val=c[idx[:-1]]
        b.extend(ln[val]); w.extend(ln[~val][1:-1])
    b=np.array(b); w=np.array(w)
    mb=np.bincount(b[b<60]).argmax() if len(b) else 0
    w=w[(w>=3)&(w<120)]
    mw=np.bincount(w).argmax() if len(w) else 0
    return int(mb),int(mw)
def one(r):
    im=Image.open(r["image"]); mode=im.mode; g=np.asarray(im.convert("L")).astype(np.float32)
    H,W=g.shape
    nlev=len(np.unique(g[::4,::4]))
    p1,p5,p50,p95=np.percentile(g,[1,5,50,95])
    thr=(p1+p95)/2.0
    ink=g<thr
    inkfrac=float(ink.mean())
    rng=max(1.0,p95-p1)
    mid=float(((g>p1+0.25*rng)&(g<p95-0.25*rng)).mean())   # share of pixels that are neither ink nor paper
    paper=g[~ink]; paper_sd=float(paper.std()) if paper.size else 0.0
    lt,gap=runs_mode(ink[:, ::max(1,W//200)])
    # speckle: connected ink components of area < 6 px per megapixel
    lab,n=ndi.label(ink)
    if n: 
        sizes=np.bincount(lab.ravel())[1:]; speck=float((sizes<6).sum())/(H*W/1e6)
    else: speck=0.0
    # skew: angle maximising the variance of the row projection of the ink mask (downsampled to width ~1200)
    f=max(1,W//1200); s=ink[::f,::f].astype(np.float32)
    best=(-1,0.0)
    for a in np.arange(-2.0,2.01,0.1):
        v=ndi.rotate(s,a,reshape=False,order=1).sum(1).var()
        if v>best[0]: best=(v,a)
    return dict(page_id=r["page_id"],song=r["song"],W=W,H=H,mode=mode,graylevels=nlev,p1=p1,p50=p50,p95=p95,contrast=p95-p1,
                ink_frac=inkfrac,mid_frac=mid,paper_sd=paper_sd,line_thick=lt,staff_gap=gap,speck_per_mp=speck,skew_deg=round(float(best[1]),2))
if __name__=="__main__":
    with Pool(10) as p: res=p.map(one,rows,chunksize=8)
    k=list(res[0])
    open(OUT+"tuning_proxies.tsv","w").write("\t".join(k)+"\n"+"\n".join("\t".join(str(x[c]) for c in k) for x in res)+"\n")
    print("done",len(res))
