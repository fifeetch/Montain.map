"""Transforme les exports OpenStreetMap de Savoie (randonnée, sommets, refuges) en fichiers rando-savoie.js (sentiers, refuges)
et sommets-savoie.js (sommets, à côté du premier : petit fichier chargé dès le démarrage de la carte).
Exemple : python3 outils/rando.py savoie-rando.geojson sommets.geojson refuges.geojson rando-savoie.js
Les GeoJSON viennent d'un extrait OSM (Geofabrik) : relations route=hiking/foot/mtb (kind=route),
chemins path/footway/track avec sac_scale (kind=path), natural=peak, tourism=alpine_hut/wilderness_hut."""
import json,sys,math,re,os
rando,som,ref,out=sys.argv[1:5]
K=math.cos(math.radians(45.4))
def dp(pts,tol):
    if len(pts)<3:return pts
    keep=[0,len(pts)-1];st=[(0,len(pts)-1)];P=[(p[0]*111320*K,p[1]*111320) for p in pts];mark={0,len(pts)-1}
    while st:
        i,j=st.pop();ax,ay=P[i];bx,by=P[j];L=math.hypot(bx-ax,by-ay) or 1e-9;mx=-1;idx=0
        for k in range(i+1,j):
            px,py=P[k];d=abs((bx-ax)*(ay-py)-(ax-px)*(by-ay))/L
            if d>mx:mx=d;idx=k
        if mx>tol:mark.add(idx);st+= [(i,idx),(idx,j)]
    return [pts[k] for k in sorted(mark)]
def enc(pts):
    r=[];px=py=0
    for p in pts:
        x=round(p[0]*1e5);y=round(p[1]*1e5);r+=[x-px,y-py];px,py=x,y
    return r
def length(c):return sum(math.hypot((c[i+1][0]-c[i][0])*111320*K,(c[i+1][1]-c[i][1])*111320) for i in range(len(c)-1))
SAC={'strolling':1,'hiking':1,'mountain_hiking':2,'moutain_hiking':2,'demanding_mountain_hiking':3,'alpine_hiking':4,'demanding_alpine_hiking':5,'difficult_alpine_hiking':6}
F=json.load(open(rando))['features']
it=[];ch=[]
for f in F:
    p=f['properties'];g=f['geometry']
    lines=g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]
    L=sum(length(l) for l in lines)
    if p['kind']=='route':
        segs=[enc(dp(l,15)) for l in lines if len(l)>1]
        if not segs:continue
        t={'mtb':'v'}.get(p.get('route'),'r')
        net={'iwn':'GR','nwn':'GR','rwn':'GRP','lwn':'PR'}.get(p.get('network'),'')
        it.append([p.get('name') or '',p.get('ref') or '',t,net,round(L/100)/10,segs])
    else:
        if L<40:continue
        d=SAC.get(p.get('sac_scale'),0)
        ch.append([p.get('name') or '',d,enc(dp(lines[0],8))])
pk=[]
for f in json.load(open(som))['features']:
    p=f['properties'];e=re.match(r'\d+',str(p.get('ele') or '').replace(' ',''))
    if not e or not p.get('name'):continue
    lo,la=f['geometry']['coordinates'];pk.append([p['name'],int(e.group()),lo,la])
pk.sort(key=lambda x:-x[1])
rf=[]
for f in json.load(open(ref))['features']:
    p=f['properties'];e=re.match(r'\d+',str(p.get('ele') or ''))
    lo,la=f['geometry']['coordinates'];rf.append([p.get('name') or 'Refuge',int(e.group()) if e else 0,'g' if p.get('tourism')=='alpine_hut' else 'c',lo,la])
js=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
with open(out,'w') as o:
    o.write("/* Randonnée, sommets et refuges – Savoie (73).\n   Données : © contributeurs OpenStreetMap (licence ODbL), extrait du 13/12/2026, simplifiées.\n"
            "   it  : itinéraires balisés [nom, numéro, type (r rando, v VTT), réseau (GR, GRP, PR), km, [tracés]]\n"
            "   ch  : sentiers [nom, difficulté (0 inconnue, 1 rando, 2 montagne, 3 montagne exigeante, 4-6 alpin), tracé]\n"
            "   (sommets : voir sommets-savoie.js) ; ref : refuges [nom, altitude m, g gardé / c cabane, lon, lat]\n"
            "   tracé : [lon×1e5, lat×1e5, puis écarts successifs] */\n")
    o.write("window.RANDO={source:\"© contributeurs OpenStreetMap\",\nit:[\n"+",\n".join(js(x) for x in it)+"],\nch:[\n"+",\n".join(js(x) for x in ch)+"],\nref:"+js(rf)+"};\n")
with open(os.path.join(os.path.dirname(os.path.abspath(out)),'sommets-savoie.js'),'w') as o:
    o.write("/* Sommets de Savoie (73) [nom, altitude m, lon, lat].\n   Données : © contributeurs OpenStreetMap (licence ODbL), extrait du 13/12/2026.\n"
            "   Fichier léger, chargé juste après la carte (les sentiers de rando-savoie.js ne le sont qu'en été). */\n")
    o.write("window.SOMMETS_OSM="+js(pk)+";\n")
import collections
print(len(it),len(ch),len(pk),len(rf),collections.Counter(x[1] for x in ch),collections.Counter(x[3] for x in it))
