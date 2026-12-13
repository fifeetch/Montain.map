"""Transforme les routes et cols OpenStreetMap (routes.geojson, cols.geojson) en fichier routes-osm.js.
Exemple : python3 outils/routes.py routes.geojson cols.geojson routes-osm.js
routes.geojson : ways motorway/trunk/primary/secondary regroupés par (highway, ref ou nom), fusionnés et simplifiés.
Seuls les cols proches (< 150 m) d'une de ces routes sont gardés : ce sont les cols routiers."""
import json,sys,math,re
src,cols,out=sys.argv[1:4]
K=math.cos(math.radians(45.4))
def dp(pts,tol):
    if len(pts)<3:return pts
    P=[(p[0]*111320*K,p[1]*111320) for p in pts];mark={0,len(pts)-1};st=[(0,len(pts)-1)]
    while st:
        i,j=st.pop();ax,ay=P[i];bx,by=P[j];L=math.hypot(bx-ax,by-ay) or 1e-9;mx=-1;idx=0
        for k in range(i+1,j):
            px,py=P[k];d=abs((bx-ax)*(ay-py)-(ax-px)*(by-ay))/L
            if d>mx:mx=d;idx=k
        if mx>tol:mark.add(idx);st+=[(i,idx),(idx,j)]
    return [pts[k] for k in sorted(mark)]
def enc(pts):
    r=[];px=py=0
    for p in pts:
        x=round(p[0]*1e4);y=round(p[1]*1e4);r+=[x-px,y-py];px,py=x,y
    return r
CAT={'motorway':'au','trunk':'rn','primary':'rn','secondary':'ro'}
R={'au':[],'rn':[],'ro':[]};segs=[]
for f in json.load(open(src))['features']:
    p=f['properties'];g=f['geometry'];c=CAT.get(p.get('highway'))
    if not c:continue
    lines=g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]
    ref=re.sub(r'\s+','',(p.get('ref') or '').split(';')[0])
    if c=='rn' and ref.startswith('D') and p.get('highway')=='primary':pass
    L=[dp(l,20) for l in lines if len(l)>1]
    for l in L:segs+=[(l[i],l[i+1]) for i in range(len(l)-1)]
    R[c].append([ref,p.get('name') or '',[enc(l) for l in L]])
# cols routiers
G={}
for a,b in segs:
    for q in (a,b,((a[0]+b[0])/2,(a[1]+b[1])/2)):G.setdefault((int(q[0]*50),int(q[1]*50)),[]).append((a,b))
def near(lo,la):
    x,y=lo*111320*K,la*111320;best=1e9
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for a,b in G.get((int(lo*50)+dx,int(la*50)+dy),[]):
                ax,ay,bx,by=a[0]*111320*K,a[1]*111320,b[0]*111320*K,b[1]*111320;vx,vy=bx-ax,by-ay;l2=vx*vx+vy*vy or 1e-9
                t=max(0,min(1,((x-ax)*vx+(y-ay)*vy)/l2));best=min(best,math.hypot(ax+t*vx-x,ay+t*vy-y))
    return best
C=[]
for f in json.load(open(cols))['features']:
    p=f['properties'];n=p.get('name')
    if not n:continue
    lo,la=f['geometry']['coordinates']
    if near(lo,la)>150:continue
    e=re.match(r'\d+',str(p.get('ele') or ''));C.append([n,int(e.group()) if e else 0,lo,la])
js=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
with open(out,'w') as o:
    o.write("/* Routes et cols – Savoie, Haute-Savoie, Isère.\n   Données : © contributeurs OpenStreetMap (licence ODbL), extrait du 13/12/2026, simplifiées (~20 m).\n"
            "   au autoroutes, rn routes nationales et grands axes, ro départementales : [numéro, nom, [tracés]]\n"
            "   cols : cols routiers [nom, altitude m, lon, lat]\n   tracé : [lon×1e4, lat×1e4, puis écarts successifs] */\n")
    o.write("window.ROUTES={au:"+js(R['au'])+",\nrn:"+js(R['rn'])+",\nro:"+js(R['ro'])+",\ncols:"+js(C)+"};\n")
print({k:len(v) for k,v in R.items()},len(C))
