"""Ski de fond : domaines nordiques et tracés des pistes de fond en Savoie, Haute-Savoie et Isère.
Usage : python3 outils/fond.py <ski_areas.geojson OpenSkiMap> <extrait1.osm.pbf> [extrait2.osm.pbf …]
Écrit fond-sites.js (window.FOND_SITES, chargé au démarrage, quelques Ko) et fond.js (window.FOND_RUNS, tracés, chargé à la demande).
Domaines : OpenSkiMap (activités « nordic », lieux FR-73/74/38). Tracés : OpenStreetMap, chemins piste:type=nordic
(noms repris des relations route=piste), rattachés au domaine qui les contient ou au plus proche (< 7 km).
Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap."""
import sys,os,re,json,math,unicodedata,osmium
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
K=math.cos(math.radians(45.5))
def km(a,b):return math.hypot((b[0]-a[0])*111.32*K,(b[1]-a[1])*111.32)
def slug(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def dp(pts,tol):
    if len(pts)<3:return pts
    a,b=pts[0],pts[-1];ax,ay=a[0]*111320*K,a[1]*111320;bx,by=b[0]*111320*K,b[1]*111320;L=math.hypot(bx-ax,by-ay);mx=-1;ix=0
    for i in range(1,len(pts)-1):
        px,py=pts[i][0]*111320*K,pts[i][1]*111320
        d=abs((bx-ax)*(ay-py)-(ax-px)*(by-ay))/L if L>1e-6 else math.hypot(px-ax,py-ay)
        if d>mx:mx,ix=d,i
    return dp(pts[:ix+1],tol)[:-1]+dp(pts[ix:],tol) if mx>tol else [a,b]
def enc(pts):
    r=[];px=py=0
    for p in pts:x=round(p[0]*1e5);y=round(p[1]*1e5);r+=[x-px,y-py];px,py=x,y
    return r
def inpoly(pt,ring):
    x,y=pt;c=False;n=len(ring)
    for i in range(n):
        x1,y1=ring[i][:2];x2,y2=ring[i-1][:2]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1:c=not c
    return c
def de(l):
    for a,b in(('Le ','du '),('Les ','des '),('La ','de La '),("L'","de l'")):
        if l.startswith(a):return 'Ski de fond '+b+l[len(a):]
    return 'Ski de fond '+("d'" if l[0].lower() in 'aeiouyâéèêîôû' else 'de ')+l
DEPS={'FR-73':'73','FR-74':'74','FR-38':'38'}
# 1) domaines nordiques
sites=[]
for f in json.load(open(sys.argv[1]))['features']:
    p=f['properties']
    if 'nordic' not in (p.get('activities') or []) or p.get('status') not in('operating',None):continue
    deps=[DEPS[x['iso3166_2']] for x in p.get('places') or [] if x.get('iso3166_2') in DEPS]
    if not deps:continue
    st=p['statistics']['runs']['byActivity'].get('nordic',{});bd=st.get('byDifficulty',{})
    g=f['geometry'];polys=[]
    if g['type']=='Polygon':polys=[g['coordinates'][0]]
    elif g['type']=='MultiPolygon':polys=[q[0] for q in g['coordinates']]
    c=(p.get('viewportHint') or {}).get('center') or (g['coordinates'] if g['type']=='Point' else polys[0][0])
    loc=next((x['localized'].get('fr',x['localized'].get('en',{})).get('locality') for x in p.get('places') or [] if x.get('iso3166_2') in DEPS),None)
    nom=p.get('name') or (de(loc) if loc else None)
    if not nom:continue
    sites.append(dict(nom=nom,c=c[:2],polys=polys,dep=max(set(deps),key=deps.count),fondSeul=p['activities']==['nordic'],
        web=(p.get('websites') or [None])[0],alt=[st.get('minElevation'),st.get('maxElevation')],osm={k:v.get('lengthInKm',0) for k,v in bd.items()},runs=[]))
print(len(sites),'domaines nordiques')
# 2) tracés OSM
ways={};rel={}
class H(osmium.SimpleHandler):
    def way(self,w):
        t=w.tags
        if t.get('piste:type')!='nordic' or w.id in ways:return
        try:pts=[(n.lon,n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:return
        if len(pts)<2:return
        ways[w.id]=dict(pts=pts,nom=t.get('piste:name') or t.get('name'),dif=t.get('piste:difficulty'),gr=t.get('piste:grooming'))
    def relation(self,r):
        t=r.tags
        if t.get('route')=='piste' and t.get('piste:type')=='nordic':
            for m in r.members:
                if m.type=='w':rel.setdefault(m.ref,dict(nom=t.get('piste:name') or t.get('name'),dif=t.get('piste:difficulty'),gr=t.get('piste:grooming')))
for src in sys.argv[2:]:H().apply_file(src,locations=True);print(src,len(ways))
DIF={'novice':'v','easy':'b','intermediate':'r','advanced':'n','expert':'n','extreme':'n'}   # comme outils/pistes.py (convention française)
GR={'classic':'c','skating':'s','classic+skating':'cs','classic;skating':'cs','skating;classic':'cs','scooter':'','backcountry':'h'}
tot=0
for wid,w in ways.items():
    r=rel.get(wid,{});nom=w['nom'] or r.get('nom');dif=w['dif'] or r.get('dif');gr=w['gr'] or r.get('gr')
    pts=w['pts'];mid=pts[len(pts)//2]
    best=None
    for i,s in enumerate(sites):
        if any(inpoly(mid,q) for q in s['polys']):best=i;break
    if best is None:
        d=[(km(mid,s['c']),i) for i,s in enumerate(sites)];d.sort()
        if d and d[0][0]<7:best=d[0][1]
    if best is None:continue
    L=sum(km(pts[i],pts[i+1]) for i in range(len(pts)-1))
    if L<0.05:continue
    sites[best]['runs'].append(dict(nom=nom,d=DIF.get(dif,'?'),g=GR.get(gr,''),km=L,p=dp(pts,6)));tot+=L
print(round(tot),'km de tracés rattachés')
# 3) sorties
S=json.loads(re.search(r'const S=(\[\[.*?\]\]);',open('data.js',encoding='utf-8').read(),re.S).group(1))
out_s=[];out_r=[];seen=set()
for s in sorted(sites,key=lambda s:-sum(r['km'] for r in s['runs'])):
    K_=sum(r['km'] for r in s['runs'])
    if K_<3:continue
    sid=slug(s['nom']);
    while sid in seen:sid+='-2'
    seen.add(sid)
    byd={};bys={}
    for r in s['runs']:
        byd[r['d']]=byd.get(r['d'],0)+r['km']
        if r['nom']:bys[r['nom']]=bys.get(r['nom'],0)+r['km']
    st=min(((km((x[2],x[1]),s['c']),x[0]) for x in S),default=(99,None))
    o=dict(id=sid,nom=s['nom'],lat=round(s['c'][1],4),lon=round(s['c'][0],4),dep=s['dep'],km=round(K_,1),
           dif={k:round(v,1) for k,v in byd.items()},boucles=[[n,round(v,1)] for n,v in sorted(bys.items(),key=lambda x:-x[1])[:5]],
           n=len(bys),seul=s['fondSeul'])
    xs=[q[0] for r in s['runs'] for q in r['p']];ys=[q[1] for r in s['runs'] for q in r['p']]
    o['bb']=[round(min(xs),4),round(min(ys),4),round(max(xs),4),round(max(ys),4)]
    if s['alt'][0]:o['alt']=[round(s['alt'][0]),round(s['alt'][1])]
    if s['web']:o['web']=s['web']
    if st[0]<6:o['st']=st[1]
    out_s.append(o)
    for r in s['runs']:out_r.append([sid,r['nom'] or '',r['d'],r['g'],round(r['km'],2),enc(r['p'])])
H_="/* Ski de fond – généré par outils/fond.py. Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap. */\n"
open('fond-sites.js','w',encoding='utf-8').write(H_+"/* domaines : id, nom, lat, lon, dep, km (tracés), dif (km par difficulté v/b/r/n/?), boucles [nom, km], n itinéraires nommés, seul (fond seulement), alt [min,max], bb [lon0,lat0,lon1,lat1] des tracés, web, st (station alpine à moins de 6 km) */\nwindow.FOND_SITES="+json.dumps(out_s,ensure_ascii=False,separators=(',',':'))+";\n")
open('fond.js','w',encoding='utf-8').write(H_+"/* tracés : [domaine, nom, difficulté v/b/r/n/?, damage c classique / s skating / cs les deux / h hors trace, km, [lon,lat ×1e5 en différences]] */\nwindow.FOND_RUNS="+json.dumps(out_r,ensure_ascii=False,separators=(',',':'))+";\n")
print(len(out_s),'domaines gardés ;',len(out_r),'tracés ;',os.path.getsize('fond-sites.js'),'+',os.path.getsize('fond.js'),'octets')
