"""Transforme un export GeoJSON OpenSkiMap (runs + lifts, propriété _layer) en fichier pistes-<id>.js.
Exemple : python3 outils/pistes.py export.geojson pistes-3vallees.js --skiarea 68b126bc3175516c9263aed7635d14e37ff360dc \
          --id 3vallees --nom "Les 3 Vallées" --stations "Courchevel,Méribel,Les Menuires,Val Thorens,Saint-Martin-de-Belleville,Orelle,La Tania,Brides-les-Bains"
--skiarea : identifiant OpenSkiMap du domaine (voir ski_areas.geojson)."""
import json,sys,math,argparse
ap=argparse.ArgumentParser();ap.add_argument('src');ap.add_argument('out');ap.add_argument('--skiarea',required=True);ap.add_argument('--id',required=True);ap.add_argument('--nom',required=True);ap.add_argument('--stations',required=True);ap.add_argument('--poi',help='GeoJSON de points utiles (properties.categorie)')
A=ap.parse_args();src,out=A.src,A.out
d=json.load(open(src));F=d['features']
TV=A.skiarea
in3v=lambda f:any(s["properties"]["id"] in TV.split(",") for s in f["properties"].get("skiAreas") or [])
K=math.cos(math.radians(45.35))
def dist(a,b):return math.hypot((b[0]-a[0])*111320*K,(b[1]-a[1])*111320)
def dp(pts,tol):
    if len(pts)<3:return pts
    a,b=pts[0],pts[-1];mx=-1;idx=0
    ax,ay=a[0]*111320*K,a[1]*111320;bx,by=b[0]*111320*K,b[1]*111320;L=math.hypot(bx-ax,by-ay) or 1e-9
    for i in range(1,len(pts)-1):
        px,py=pts[i][0]*111320*K,pts[i][1]*111320
        dd=abs((bx-ax)*(ay-py)-(ax-px)*(by-ay))/L if L>1e-6 else math.hypot(px-ax,py-ay)
        if dd>mx:mx=dd;idx=i
    if mx>tol:return dp(pts[:idx+1],tol)[:-1]+dp(pts[idx:],tol)
    return [a,b]
def enc(pts):
    r=[];px=py=0
    for p in pts:
        x=round(p[0]*1e5);y=round(p[1]*1e5);r+= [x-px,y-py];px,py=x,y
    return r
DIFF={'novice':'v','easy':'b','intermediate':'r','advanced':'n','expert':'n','extreme':'n','freeride':'h'}
pistes=[]
for f in F:
    p=f['properties']
    if p['_layer']!='runs' or not in3v(f) or f['geometry']['type']!='LineString':continue
    uses=p.get('uses') or []
    if not ('downhill' in uses or 'connection' in uses or 'skitour' in uses):continue
    c=f['geometry']['coordinates']
    diff=DIFF.get(p.get('difficulty'),'h')
    if p.get('grooming')=='backcountry' or 'skitour' in uses:diff='h'
    if 'connection' in uses and 'downhill' not in uses:diff='c'
    L=sum(dist(c[i],c[i+1]) for i in range(len(c)-1))
    zs=[q[2] for q in c if len(q)>2 and q[2] is not None]
    dz=round(max(zs)-min(zs)) if zs else 0
    pts=dp([q[:2] for q in c],4)
    nm=p.get('name') or ''
    ref=p.get('ref') or ''
    pistes.append([nm,ref,diff,round(L),dz,enc(pts)])
TYP={'chair_lift':'ts','gondola':'tc','mixed_lift':'tc','cable_car':'tp','platter':'tk','t-bar':'tk','j-bar':'tk','drag_lift':'tk','rope_tow':'tk','magic_carpet':'tapis','funicular':'fn'}
rem=[]
for f in F:
    p=f['properties']
    if p['_layer']!='lifts' or not in3v(f) or p.get('status')!='operating' or f['geometry']['type']!='LineString':continue
    c=f['geometry']['coordinates'];L=sum(dist(c[i],c[i+1]) for i in range(len(c)-1))
    alts={s['properties'].get('position'):s['geometry']['coordinates'][2] if len(s['geometry']['coordinates'])>2 else None for s in p.get('stations') or []}
    a0=alts.get('bottom');a1=alts.get('top')
    zs=[q[2] for q in c if len(q)>2 and q[2] is not None]
    if a0 is None and zs:a0=zs[0]
    if a1 is None and zs:a1=zs[-1]
    rem.append([p.get('name') or '',TYP.get(p.get('liftType'),'tk'),round(a0) if a0 else 0,round(a1) if a1 else 0,round(L),enc(dp([q[:2] for q in c],3))])
lo=[];la=[]
for x in pistes+rem:
    e=x[5];X=Y=0
    for i in range(0,len(e),2):X+=e[i];Y+=e[i+1];lo.append(X/1e5);la.append(Y/1e5)
bb=[round(min(lo),3),round(min(la),3),round(max(lo),3),round(max(la),3)]
import collections;print(len(pistes),len(rem),bb,collections.Counter(p[2] for p in pistes),collections.Counter(r[1] for r in rem))
js=json.dumps
SUB={'pharmacy':'Pharmacie','doctors':'Médecin','phone':"Téléphone d'urgence",'mountain_rescue':'Poste de secours','defibrillator':'Défibrillateur','first_aid_kit':'Trousse de secours','first_aid':'Premiers secours','alpine_hut':'Refuge','cafe':'Café','fast_food':'Restauration rapide','restaurant':'Restaurant','bar':'Bar','pub':'Bar'}
poi=[]
P_=json.load(open(A.poi)) if A.poi else None
if isinstance(P_,list):   # liste de outils/poi_osm.py : on garde les points à moins de 400 m d'une piste ou d'une remontée
    G_=set()
    for f in F:
        if not in3v(f):continue
        g=f['geometry'];c=g['coordinates'];pts=c if g['type']=='LineString' else [q for l in c for q in l] if g['type'] in ('MultiLineString','Polygon') else [q for pl in c for l in pl for q in l] if g['type']=='MultiPolygon' else [c] if g['type']=='Point' else []
        for q in pts:G_.add((int(q[0]*111320*K//400),int(q[1]*111320//400)))
    for c,n,lo,la,x in P_:
        gx,gy=int(lo*111320*K//400),int(la*111320//400)
        if c!='gare_remontee' and any((gx+i,gy+j) in G_ for i in (-1,0,1) for j in (-1,0,1)):poi.append([c,n,lo,la,x])
    print(len(poi),'points utiles près des pistes sur',len(P_))
elif P_:
    for f in P_['features']:
        p=f['properties'];c=p.get('categorie')
        if not c or c=='gare_remontee':continue
        lo,la=f['geometry']['coordinates'][:2]
        x={k:p[k] for k in ('opening_hours','phone','website','cuisine','ele') if p.get(k)}
        t=SUB.get(p.get('emergency') or p.get('amenity') or p.get('tourism') or '')
        if t:x['type']=t
        poi.append([c,p.get('name') or '',round(lo,5),round(la,5),x])
with open(out,'w') as o:
    o.write(f"/* Plan des pistes – {A.nom}.\n   Données : © contributeurs OpenStreetMap (licence ODbL), via OpenSkiMap (openskimap.org), simplifiées.\n   Format :\n   pistes     : [nom, numéro, couleur (v vert, b bleu, r rouge, n noir, h hors-piste/itinéraire, c liaison), longueur m, dénivelé m, tracé]\n   remontees  : [nom, type (ts télésiège, tc télécabine, tp téléphérique, tk téléski, tapis, fn funiculaire), altitude départ m, altitude arrivée m, longueur m, tracé]\n   poi        : points utiles [catégorie, nom, lon, lat, {{horaires, téléphone, site, cuisine, altitude, type}}]\n   tracé      : [lon×1e5, lat×1e5, puis écarts successifs] */\n")
    o.write(f"(window.DOMAINES=window.DOMAINES||[]).push({{id:{js(A.id)},nom:{js(A.nom,ensure_ascii=False)},\n")
    o.write(f" stations:{js(A.stations.split(','),ensure_ascii=False)},\n")
    o.write(f' bbox:{js(bb)},\n source:"© contributeurs OpenStreetMap, OpenSkiMap",\n')
    o.write(' pistes:[\n'+',\n'.join(js(p,ensure_ascii=False,separators=(',',':')) for p in pistes)+'],\n')
    o.write(' remontees:[\n'+',\n'.join(js(p,ensure_ascii=False,separators=(',',':')) for p in rem)+'],\n')
    o.write(' poi:[\n'+',\n'.join(js(p,ensure_ascii=False,separators=(',',':')) for p in poi)+']});\n')
