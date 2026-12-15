"""Raquettes : secteurs et itinéraires raquettes en Savoie, Haute-Savoie et Isère.
Usage : python3 outils/raquettes.py <runs.geojson OpenSkiMap>
  (export complet tiles.openskimap.org/geojson/runs.geojson, une entité par ligne, ~900 Mo)
Écrit raquettes-sites.js (window.RQ_SITES, quelques Ko, chargé quand on choisit « Raquettes ») et
raquettes.js (window.RQ_RUNS, tracés, chargé seulement pour la carte).
Tracés : pistes OpenSkiMap avec l'usage « hike » (piste:type=hike d'OpenStreetMap = raquettes / randonnée hivernale).
Secteur = domaine skiable OpenSkiMap qui contient le tracé, sinon sa commune. Petits secteurs (< 2 km) rattachés au
secteur voisin à moins de 6 km, sinon laissés de côté.
Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap."""
import sys,os,re,json,math,glob,unicodedata
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
K=math.cos(math.radians(45.5))
def km(a,b):return math.hypot((b[0]-a[0])*111.32*K,(b[1]-a[1])*111.32)
def slug(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def dp(pts,tol):
    """Douglas-Peucker (tolérance en mètres), garde les altitudes"""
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
DEPS={'FR-73':'73','FR-74':'74','FR-38':'38'}
DIF={'novice':'v','easy':'b','intermediate':'r','advanced':'n','expert':'n','extreme':'n','freeride':'n'}
GR={'backcountry':'h','classic':'d','skating':'d','classic+skating':'d','scooter':'d','mogul':'d'}
NOMS_GENERIQUES={'raquette','raquettes','sentier raquette','sentier raquettes','itineraire raquette','itineraire raquettes','piste raquette','circuit raquette'}
# 1) tracés
runs=[]
for line in open(sys.argv[1],encoding='utf-8'):
    line=line.strip().rstrip(',')
    if not line.startswith('{"geometry"') or '"hike"' not in line:continue
    if not any(f'"{d}"' in line for d in DEPS):continue
    f=json.loads(line);p=f['properties']
    if 'hike' not in (p.get('uses') or []) or f['geometry']['type']!='LineString':continue
    pl=[x for x in p.get('places') or [] if x.get('iso3166_2') in DEPS]
    if not pl:continue
    loc=pl[0].get('localized') or {};loc=(loc.get('fr') or loc.get('en') or {}).get('locality')
    sa=next((s['properties']['name'] for s in p.get('skiAreas') or [] if s['properties'].get('name')),None)
    c=f['geometry']['coordinates'];h=((p.get('elevationProfile') or {}).get('heights')) or [q[2] for q in c if len(q)>2]
    nom=(p.get('name') or '').split(',')[0].strip()
    if slug(nom).replace('-',' ') in NOMS_GENERIQUES:nom=''
    L=sum(km(c[i],c[i+1]) for i in range(len(c)-1))
    if L<0.05:continue
    up=sum(max(0,b-a) for a,b in zip(h,h[1:]));dn=sum(max(0,a-b) for a,b in zip(h,h[1:]))
    runs.append(dict(dep=DEPS[pl[0]['iso3166_2']],cle=sa or loc or '?',sa=sa,loc=loc,nom=nom,d=DIF.get(p.get('difficulty'),'?'),
        g=GR.get(p.get('grooming'),''),km=L,pts=[q[:2] for q in c],h=h,up=up,dn=dn,web=(p.get('websites') or [None])[0]))
print(len(runs),'tracés raquettes',round(sum(r['km'] for r in runs)),'km')
# 2) secteurs
sec={}
for r in runs:sec.setdefault(r['cle'],[]).append(r)
def centre(L):
    """centre des tracés, chaque tracé pesant sa longueur"""
    w=sum(r['km'] for r in L)
    return (sum(r['km']*sum(q[0] for q in r['pts'])/len(r['pts']) for r in L)/w,
            sum(r['km']*sum(q[1] for q in r['pts'])/len(r['pts']) for r in L)/w)
gros={k:L for k,L in sec.items() if sum(r['km'] for r in L)>=2 and k!='?'}
for k,L in sec.items():
    if k in gros:continue
    for r in L:
        mid=r['pts'][len(r['pts'])//2];d=min(((km(mid,centre(G)),g) for g,G in gros.items()),default=(99,None))
        if d[0]<6:gros[d[1]].append(r)
# 3) itinéraires d'un secteur (tronçons de même nom mis bout à bout)
def iti(L):
    by={}
    for r in L:
        if r['nom']:by.setdefault(r['nom'],[]).append(r)
    out=[]
    for n,R in by.items():
        k=sum(r['km'] for r in R)
        if k<0.3:continue
        hs=[x for r in R for x in r['h']]
        ends=[r['pts'][0] for r in R]+[r['pts'][-1] for r in R]
        def libre(i,e):   # bout de tronçon qui ne touche (à 80 m près) aucun autre tronçon du même itinéraire
            i%=len(R)
            if km(R[i]['pts'][0],R[i]['pts'][-1])<0.08:return False
            return not any(j!=i and km(e,q)<0.08 for j,r in enumerate(R) for q in r['pts'])
        boucle=not any(libre(i,e) for i,e in enumerate(ends))
        dplus=max(sum(r['up'] for r in R),sum(r['dn'] for r in R))
        ds=[r['d'] for r in R if r['d']!='?'];gs=[r['g'] for r in R if r['g']]
        out.append([n,round(k,1),round(dplus/10)*10 if k>=1 else None,round(min(hs)) if hs else None,round(max(hs)) if hs else None,
                    max(set(ds),key=ds.count) if ds else '?',max(set(gs),key=gs.count) if gs else '',1 if boucle else 0])
    return sorted(out,key=lambda x:-x[1])
# 4) zones de relief déjà fabriquées (zones/<id>.js) : on réutilise la plus petite qui couvre le cœur du secteur
Z=[]
for fz in glob.glob('zones/*.js'):
    t=open(fz,encoding='utf-8').read(600);m=re.search(r'grid:\{nom:"[^"]*",lon0:([\d.]+),lon1:([\d.]+),lat0:([\d.]+),lat1:([\d.]+)',t)
    if m:lo0,lo1,la0,la1=map(float,m.groups());Z.append((os.path.basename(fz)[:-3],lo0,lo1,la1,la0,(lo1-lo0)*(la0-la1)))
def wq(v,q):
    v=sorted(v);T=sum(w for _,w in v);s=0
    for x,w in v:
        s+=w
        if s>=q*T:return x
    return v[-1][0]
S=json.loads(re.search(r'const S=(\[\[.*?\]\]);',open('data.js',encoding='utf-8').read(),re.S).group(1))
out_s=[];out_r=[];seen=set();sans_zone=[]
for k,L in sorted(gros.items(),key=lambda x:-sum(r['km'] for r in x[1])):
    K_=sum(r['km'] for r in L);deps=[r['dep'] for r in L];c=centre(L)
    nom=k;sid=slug(nom)
    while sid in seen:sid+='-2'
    seen.add(sid)
    its=iti(L);hs=[x for r in L for x in r['h']]
    xs=[q[0] for r in L for q in r['pts']];ys=[q[1] for r in L for q in r['pts']]
    o=dict(id=sid,nom=nom,lat=round(c[1],4),lon=round(c[0],4),dep=max(set(deps),key=deps.count),km=round(K_,1),n=len(its),its=its[:8])
    if hs:o['alt']=[round(min(hs)),round(max(hs))]
    o['bb']=[round(min(xs),4),round(min(ys),4),round(max(xs),4),round(max(ys),4)]
    seg=[((a[0]+b[0])/2,(a[1]+b[1])/2,km(a,b)) for r in L for a,b in zip(r['pts'],r['pts'][1:]) if km(a,b)>0]
    x0,x1=wq([(x,w) for x,_,w in seg],.08),wq([(x,w) for x,_,w in seg],.92);y0,y1=wq([(y,w) for _,y,w in seg],.08),wq([(y,w) for _,y,w in seg],.92)
    mx=max((x1-x0)*.15,.004);my=max((y1-y0)*.15,.003)
    o['cb']=[round(max(x0-mx,o['bb'][0]),4),round(max(y0-my,o['bb'][1]),4),round(min(x1+mx,o['bb'][2]),4),round(min(y1+my,o['bb'][3]),4)]
    z=min((z for z in Z if z[1]<=o['cb'][0] and z[2]>=o['cb'][2] and z[3]<=o['cb'][1] and z[4]>=o['cb'][3]),key=lambda z:z[5],default=None)
    if z:o['z']=z[0]
    else:sans_zone.append(nom)
    st=min(((km((x[2],x[1]),c),x[0]) for x in S),default=(99,None))
    if st[0]<7:o['st']=st[1]
    if L[0]['sa']:o['dom']=1   # secteur = domaine skiable
    web=next((r['web'] for r in L if r['web']),None)
    if web:o['web']=web
    out_s.append(o)
    for r in L:out_r.append([sid,r['nom'],r['d'],r['g'],round(r['km'],2),enc(dp(r['pts'],5))])
H_="/* Raquettes – généré par outils/raquettes.py. Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap. */\n"
open('raquettes-sites.js','w',encoding='utf-8').write(H_+"/* secteurs : id, nom, lat, lon, dep, km (tracés), n itinéraires nommés, its [nom, km, dénivelé m (≥ 1 km), alt min, alt max, difficulté v/b/r/n/?, damage d damé / h non damé, boucle 1 sûre / 0 inconnue] (8 plus longs), alt [min,max], bb [lon0,lat0,lon1,lat1] des tracés, cb cœur des tracés, z zone de relief (zones/<z>.js), st station alpine à moins de 7 km, dom 1 = domaine skiable, web */\nwindow.RQ_SITES="+json.dumps(out_s,ensure_ascii=False,separators=(',',':'))+";\n")
open('raquettes.js','w',encoding='utf-8').write(H_+"/* tracés : [secteur, nom, difficulté v/b/r/n/?, damage d/h, km, [lon,lat ×1e5 en différences]] */\nwindow.RQ_RUNS="+json.dumps(out_r,ensure_ascii=False,separators=(',',':'))+";\n")
print(len(out_s),'secteurs ;',len(out_r),'tracés ;',round(sum(s['km'] for s in out_s)),'km ;',os.path.getsize('raquettes-sites.js'),'+',os.path.getsize('raquettes.js'),'octets')
print('sans zone de relief :',len(sans_zone),sans_zone)
