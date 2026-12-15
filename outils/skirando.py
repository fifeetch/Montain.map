"""Ski de randonnée : itinéraires en Savoie, Haute-Savoie et Isère, classés par massif montagneux.
Usage : python3 outils/skirando.py <runs.geojson OpenSkiMap>
  (export complet tiles.openskimap.org/geojson/runs.geojson, une entité par ligne, ~900 Mo)
Écrit skirando-sites.js (window.SKR_MASSIFS, massifs et itinéraires, chargé quand on choisit « Ski de rando ») et
skirando.js (window.SKR_RUNS, tracés, chargé seulement pour la carte).
Tracés : pistes OpenSkiMap avec l'usage « skitour » (piste:type=skitour d'OpenStreetMap).
Massif : celui du point repère le plus proche (liste MASSIFS ci-dessous, à corriger à la main si un itinéraire tombe mal).
Itinéraire : tronçons de même nom dans un massif ; tronçons sans nom regroupés par commune.
« st » = montée balisée dans un domaine skiable (parcours en station), sinon course en montagne.
Zone de relief : la plus petite zone existante (zones/*.js) qui couvre l'itinéraire, sinon
`TUILES=… python3 outils/zones.py --skirando` fabrique zones/rdo-<id>.js puis relancer cet outil.
Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap."""
import sys,os,re,json,math,glob,unicodedata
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
DEPS={'FR-73':'73','FR-74':'74','FR-38':'38'}
DIF={'novice':'v','easy':'b','intermediate':'r','advanced':'n','expert':'n','extreme':'n','freeride':'n'}
# massifs : nom, départements, points repères (lon, lat) ; un tracé va au massif du repère le plus proche
MASSIFS=[
 ('Chablais','74',[(6.50,46.25),(6.72,46.37),(6.68,46.16),(6.78,46.20),(6.84,46.27),(6.55,46.15),(6.62,46.30)]),
 ('Haut-Giffre','74',[(6.72,46.07),(6.80,46.05),(6.66,46.02),(6.76,46.10)]),
 ('Bornes – Aravis','74',[(6.30,46.00),(6.45,46.00),(6.43,45.86),(6.30,45.84),(6.39,45.80),(6.52,45.93),(6.57,45.88),(6.20,45.95)]),
 ('Mont-Blanc','74',[(6.87,45.92),(6.95,45.98),(6.76,45.88),(6.70,45.80),(6.64,45.86),(7.00,46.00),(6.60,45.875)]),
 ('Bauges','73',[(6.06,45.64),(6.16,45.70),(6.20,45.68),(6.27,45.70),(6.10,45.60),(6.18,45.75)]),
 ('Beaufortain','73',[(6.55,45.63),(6.62,45.70),(6.48,45.68),(6.58,45.73)]),
 ('Lauzière – Grand Arc','73',[(6.37,45.55),(6.40,45.49),(6.44,45.51)]),
 ('Vanoise','73',[(6.62,45.42),(6.75,45.40),(6.57,45.30),(6.80,45.53),(6.78,45.57),(6.72,45.28),(6.85,45.35)]),
 ('Haute-Tarentaise','73',[(6.90,45.47),(6.96,45.46),(6.87,45.60),(6.95,45.55)]),
 ('Haute-Maurienne','73',[(7.05,45.30),(7.11,45.38),(6.92,45.22),(7.00,45.25)]),
 ('Cerces – Thabor','73',[(6.47,45.13),(6.55,45.13),(6.50,45.17),(6.60,45.10)]),
 ('Arves – Grandes Rousses','73',[(6.25,45.22),(6.40,45.22),(6.12,45.12),(6.33,45.18),(6.21,45.24)]),
 ('Belledonne','38',[(5.93,45.13),(5.96,45.17),(6.03,45.22),(6.12,45.28),(6.12,45.24),(6.05,45.30),(6.13,45.32)]),
 ('Chartreuse','38',[(5.83,45.36),(5.78,45.25),(5.80,45.40),(5.86,45.30)]),
 ('Vercors','38',[(5.58,45.10),(5.52,45.00),(5.48,45.17),(5.62,45.05)]),
 ('Oisans – Écrins','38',[(6.24,45.00),(6.12,45.03),(6.30,44.95),(6.18,45.08)]),
 ('Taillefer – Matheysine','38',[(5.90,45.02),(5.80,44.90),(5.95,44.95)]),
]
_t=open('data.js',encoding='utf-8').read();_P=json.loads(re.search(r'const PROJ=(\{.*?\});',_t).group(1).replace('lon0','"lon0"').replace('lon1','"lon1"').replace('lat0','"lat0"').replace('lat1','"lat1"'))
_D=json.loads(re.search(r'const DEPS=(\{.*?\});\n',_t,re.S).group(1));_SX=1000/((_P['lon1']-_P['lon0'])*K)
_POLY={k:[[tuple(map(float,q.split(','))) for q in re.findall(r'-?[\d.]+,-?[\d.]+',sp)] for sp in re.split(r'(?=M)',v['d']) if sp.strip()] for k,v in _D.items()}
def dep_de(lo,la):
    """département (73, 74, 38) qui contient le point, sinon None (Suisse, Italie…)"""
    x=(lo-_P['lon0'])*K*_SX;y=(_P['lat0']-la)*_SX
    for k,polys in _POLY.items():
        n=0
        for poly in polys:
            for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
                if (y1>y)!=(y2>y) and x<x1+(y-y1)*(x2-x1)/(y2-y1):n+=1
        if n%2:return k
    return None
def massif(p):return min(((km(p,a),i) for i,(_,_,A) in enumerate(MASSIFS) for a in A))[1]
NOMS_GENERIQUES={'skitour','ski rando','ski de rando','rando','randonnee','ski de randonnee','itineraire ski de randonnee'}
runs=[]
for line in open(sys.argv[1],encoding='utf-8'):
    if '"skitour"' not in line:continue
    line=line.strip().rstrip(',')
    if not line.startswith('{"geometry"') or not any(f'"{d}"' in line for d in DEPS):continue
    f=json.loads(line);p=f['properties']
    if 'skitour' not in (p.get('uses') or []) or f['geometry']['type']!='LineString':continue
    pl=[x for x in p.get('places') or [] if x.get('iso3166_2') in DEPS]
    if not pl or (p.get('places') or [{}])[0].get('iso3166_2') not in DEPS:continue   # tracés surtout en Suisse ou en Italie : non
    loc=pl[0].get('localized') or {};loc=(loc.get('fr') or loc.get('en') or {}).get('locality') or ''
    c=f['geometry']['coordinates'];h=((p.get('elevationProfile') or {}).get('heights')) or [q[2] for q in c if len(q)>2]
    nom=re.sub(r'^(skitour|ski ?rando)\s*:\s*','',(p.get('name') or '').split(',')[0].strip(),flags=re.I)
    if slug(nom).replace('-',' ') in NOMS_GENERIQUES:nom=''
    L=sum(km(c[i],c[i+1]) for i in range(len(c)-1))
    if L<0.1:continue
    up=sum(max(0,b-a) for a,b in zip(h,h[1:]));dn=sum(max(0,a-b) for a,b in zip(h,h[1:]))
    mid=c[len(c)//2];dd=dep_de(*mid[:2])
    if not dd:continue
    runs.append(dict(dep=dd,m=massif(mid[:2]),loc=loc,nom=nom,d=DIF.get(p.get('difficulty'),'?'),st=bool(p.get('skiAreas')),
        km=L,pts=[q[:2] for q in c],h=h,up=up,dn=dn,web=(p.get('websites') or [None])[0]))
print(len(runs),'tracés ski de rando',round(sum(r['km'] for r in runs)),'km')
Z=[]
for fz in glob.glob('zones/*.js'):
    t=open(fz,encoding='utf-8').read(600);m=re.search(r'grid:\{nom:"[^"]*",lon0:([\d.]+),lon1:([\d.]+),lat0:([\d.]+),lat1:([\d.]+)',t)
    if m:lo0,lo1,la0,la1=map(float,m.groups());Z.append((os.path.basename(fz)[:-3],lo0,lo1,la1,la0,(lo1-lo0)*(la0-la1)))
S=json.loads(re.search(r'const S=(\[\[.*?\]\]);',open('data.js',encoding='utf-8').read(),re.S).group(1))
by={}
for r in runs:by.setdefault(r['nom'] or '§'+r['loc'],[]).append(r)
out_m={};out_r=[];sans_zone=[]
def mmaj(R):
    w={}
    for r in R:w[r['m']]=w.get(r['m'],0)+r['km']
    return max(w,key=w.get)
for cle,R in sorted(by.items(),key=lambda x:-sum(r['km'] for r in x[1])):
    k=sum(r['km'] for r in R)
    if k<0.4:continue
    mi=mmaj(R)
    nom=cle if not cle.startswith('§') else ('Traces sans nom · '+cle[1:] if cle[1:] else 'Traces sans nom')
    hs=[x for r in R for x in r['h']]
    xs=[q[0] for r in R for q in r['pts']];ys=[q[1] for r in R for q in r['pts']]
    bb=[round(min(xs),4),round(min(ys),4),round(max(xs),4),round(max(ys),4)]
    dplus=max(sum(r['up'] for r in R),sum(r['dn'] for r in R))
    ds=[r['d'] for r in R if r['d']!='?']
    stk=sum(r['km'] for r in R if r['st'])
    m=0.004
    z=min((z for z in Z if z[1]<=bb[0]-m and z[2]>=bb[2]+m and z[3]<=bb[1]-m and z[4]>=bb[3]+m),key=lambda z:z[5],default=None)
    c=((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)
    st=min(((km((x[2],x[1]),c),x[0]) for x in S),default=(99,None))
    deps=[r['dep'] for r in R]
    it=dict(nom=nom,km=round(k,1),dp=round(dplus/10)*10 if k>=0.8 else None,alt=[round(min(hs)),round(max(hs))] if hs else None,
            d=max(set(ds),key=ds.count) if ds else '?',st=1 if stk>k/2 else 0,bb=bb,dep=max(set(deps),key=deps.count))
    if z:it['z']=z[0]
    else:sans_zone.append((MASSIFS[mi][0],nom))
    if st[0]<8:it['sta']=st[1]
    web=next((r['web'] for r in R if r['web']),None)
    if web:it['web']=web
    M=out_m.setdefault(mi,dict(id=slug(MASSIFS[mi][0]),nom=MASSIFS[mi][0],its=[]))
    it['id']=M['id']+'-'+str(len(M['its']))
    M['its'].append(it)
    for r in R:out_r.append([it['id'],round(r['km'],2),enc(dp(r['pts'],5))])
out=[]
for mi,M in out_m.items():
    its=M['its'];xs=[v for i in its for v in (i['bb'][0],i['bb'][2])];ys=[v for i in its for v in (i['bb'][1],i['bb'][3])]
    A=MASSIFS[mi][2];M['lon']=round(sum(a[0] for a in A)/len(A),4);M['lat']=round(sum(a[1] for a in A)/len(A),4)
    M['dep']=MASSIFS[mi][1];M['km']=round(sum(i['km'] for i in its),1);M['n']=len(its)
    M['bb']=[min(xs),min(ys),max(xs),max(ys)]
    al=[i['alt'] for i in its if i['alt']]
    if al:M['alt']=[min(a[0] for a in al),max(a[1] for a in al)]
    out.append(M)
out.sort(key=lambda M:-M['km'])
H_="/* Ski de randonnée – généré par outils/skirando.py. Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap. */\n"
open('skirando-sites.js','w',encoding='utf-8').write(H_+"/* massifs : id, nom, lat, lon (centre des repères), dep principal, km, n, bb, alt, its = itinéraires {id, nom, km, dp (dénivelé, ≥ 0,8 km), alt [min,max], d difficulté v/b/r/n/?, st 1 = montée en station, bb, dep, z zone de relief, sta station la plus proche (< 8 km), web} */\nwindow.SKR_MASSIFS="+json.dumps(out,ensure_ascii=False,separators=(',',':'))+";\n")
open('skirando.js','w',encoding='utf-8').write(H_+"/* tracés : [id de l'itinéraire, km, [lon,lat ×1e5 en différences]] */\nwindow.SKR_RUNS="+json.dumps(out_r,ensure_ascii=False,separators=(',',':'))+";\n")
print(len(out),'massifs ;',sum(M['n'] for M in out),'itinéraires ;',len(out_r),'tracés ;',os.path.getsize('skirando-sites.js'),'+',os.path.getsize('skirando.js'),'octets')
for M in out:print(' ',M['nom'],M['km'],'km',M['n'],'itinéraires')
print('sans zone de relief :',len(sans_zone))
