"""Cadrage des domaines de fond : ajoute à chaque domaine de fond-sites.js une boîte « cb » [lon0,lat0,lon1,lat1]
qui entoure le cœur des pistes (8 % à 92 % de la longueur des tracés sur chaque axe, plus une marge),
pour que la carte 2D et la 3D visent les pistes et pas un long itinéraire isolé.
Usage : python3 outils/fond_cadrage.py   (à relancer après outils/fond.py)"""
import os,re,json,math
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
K=math.cos(math.radians(45.5))
def dec(a):
    x,y=a[0],a[1];o=[(x/1e5,y/1e5)]
    for i in range(2,len(a),2):x+=a[i];y+=a[i+1];o.append((x/1e5,y/1e5))
    return o
def wq(v,q):
    v=sorted(v);T=sum(w for _,w in v);s=0
    for x,w in v:
        s+=w
        if s>=q*T:return x
    return v[-1][0]
src=open('fond.js',encoding='utf-8').read();j=src.index('window.FOND_RUNS=')+len('window.FOND_RUNS=');R=json.loads(src[j:src.rstrip().rstrip(';').rindex(']')+1])
seg={}
for r in R:
    p=dec(r[5])
    for a,b in zip(p,p[1:]):
        L=math.hypot((b[0]-a[0])*K,b[1]-a[1])
        if L>0:seg.setdefault(r[0],[]).append(((a[0]+b[0])/2,(a[1]+b[1])/2,L))
t=open('fond-sites.js',encoding='utf-8').read();i=t.index('window.FOND_SITES=')+len('window.FOND_SITES=')
S=json.loads(t[i:t.rstrip().rstrip(';').rindex(']')+1])
for s in S:
    g=seg.get(s['id'])
    if not g:continue
    x0,x1=wq([(x,w) for x,_,w in g],.08),wq([(x,w) for x,_,w in g],.92)
    y0,y1=wq([(y,w) for _,y,w in g],.08),wq([(y,w) for _,y,w in g],.92)
    mx=max((x1-x0)*.15,.004);my=max((y1-y0)*.15,.003)
    s['cb']=[round(max(x0-mx,s['bb'][0]),4),round(max(y0-my,s['bb'][1]),4),round(min(x1+mx,s['bb'][2]),4),round(min(y1+my,s['bb'][3]),4)]
head=t[:i].replace(' bb [lon0,lat0,lon1,lat1] des tracés,',' bb [lon0,lat0,lon1,lat1] des tracés, cb cœur des pistes (outils/fond_cadrage.py),') if ' cb ' not in t[:i] else t[:i]
open('fond-sites.js','w',encoding='utf-8').write(head+json.dumps(S,ensure_ascii=False,separators=(',',':'))+";\n")
b=[s for s in S if s['id']=='bessans'][0];print('bessans bb',b['bb'],'cb',b['cb'],sum('cb' in s for s in S),'/',len(S))
