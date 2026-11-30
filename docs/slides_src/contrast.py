def lin(c):
    c/=255; return c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4
def L(h):
    h=h.lstrip('#'); r,g,b=[int(h[i:i+2],16) for i in (0,2,4)]; return .2126*lin(r)+.7152*lin(g)+.0722*lin(b)
def cr(a,b):
    x,y=L(a),L(b); x,y=max(x,y),min(x,y); return (x+.05)/(y+.05)
def mix(fg,bg,a):
    f=[int(fg.lstrip('#')[i:i+2],16) for i in (0,2,4)]; b=[int(bg.lstrip('#')[i:i+2],16) for i in (0,2,4)]
    return '#%02X%02X%02X'%tuple(round(a*x+(1-a)*y) for x,y in zip(f,b))
light=dict(paper='#EFE4C9',paper2='#E2D3AB',ink='#2B2118',muted='#5E4D3B',line='#B9A67C',accent='#A93426',teal='#2F6F62',gold='#B07D1E',onaccent='#F8EFD9')
dark=dict(paper='#241A13',paper2='#33261C',ink='#F6EDD6',muted='#CDBE9C',line='#6E5C45',accent='#E3A93B',teal='#86C4B1',onaccent='#241A13')
import sys
rows=[]
for name,t,card in (('light',light,mix('#FAF3E2',light['paper'],.78)),('dark',dark,mix('#FFF0CD',dark['paper'],.07))):
    pairs=[('title/body ink on paper','ink','paper'),('muted caption on paper','muted','paper'),('muted th on paper','muted','paper'),('accent idx/big numbers on paper','accent','paper'),
    ('ink on card','ink',card),('muted on card','muted',card),('accent on card','accent',card),('onaccent on accent (pill, hot box)','onaccent','accent'),
    ('eyebrow ink on paper','ink','paper'),('teal bar vs paper (graphic, 3:1)','teal','paper'),('line (staff, rules) vs paper (decor)','line','paper'),('muted on paper2','muted','paper2')]
    for lab,a,b in pairs:
        A=t.get(a,a);B=t.get(b,b) if b in t else b
        rows.append((name,lab,A,B,cr(A,B)))
for r in rows: print('%-6s %-40s %s on %s  %.2f'%r)
