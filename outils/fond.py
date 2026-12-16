"""Ski de fond : domaines nordiques, pistes et réseau des tracés de fond en Savoie, Haute-Savoie et Isère.
Usage : python3 outils/fond.py <ski_areas.geojson OpenSkiMap> <extrait1.osm.pbf> [extrait2.osm.pbf …]
Écrit fond-sites.js (window.FOND_SITES, chargé au démarrage, quelques Ko) et fond.js (window.FOND_RUNS + window.FOND_PISTES, chargé à la demande).

Pourquoi un réseau (déc. 2026, retour de Fi sur le Revard) : en ski de fond, un même chemin est souvent emprunté
par 3 ou 4 pistes à la fois (ex. Creux Froid, La Cavale, Plan Goÿ et Les Trois Croix au départ de La Féclaz).
Dans OpenStreetMap, une piste = une relation route=piste, et un chemin peut appartenir à plusieurs relations.
L'ancienne version ne gardait que la première relation de chaque chemin : couleurs et noms faux sur les tronçons communs.

Maintenant :
- tronçons (FOND_RUNS) : les chemins piste:type=nordic coupés à chaque croisement, avec la liste de TOUTES les pistes
  qui passent dessus et les numéros des deux nœuds (graphe pour le calcul d'itinéraire dans l'appli) ;
- pistes (FOND_PISTES) : une par relation (nom, couleur officielle « colour », niveau, distance, boucle),
  plus les chemins nommés sans relation regroupés par nom ;
- les bouts de chemins qui s'arrêtent à moins de 12 m d'un autre tracé (croisement mal relié dans OSM) y sont raccordés.
Les identifiants des domaines déjà connus (fond-sites.js) sont gardés : ils servent aux zones de relief (zones/fond-<id>.js).
Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap."""
import sys,os,re,json,math,unicodedata,osmium
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
K=math.cos(math.radians(45.5))
M=111320
def km(a,b):return math.hypot((b[0]-a[0])*111.32*K,(b[1]-a[1])*111.32)
def mxy(p):return(p[0]*M*K,p[1]*M)
def slug(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def dp(pts,tol):
    if len(pts)<3:return pts
    a,b=pts[0],pts[-1];ax,ay=mxy(a);bx,by=mxy(b);L=math.hypot(bx-ax,by-ay);mx=-1;ix=0
    for i in range(1,len(pts)-1):
        px,py=mxy(pts[i])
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
DIF={'novice':'v','easy':'b','intermediate':'r','advanced':'n','expert':'n','extreme':'n'}   # comme outils/pistes.py (convention française)
GR={'classic':'c','skating':'s','classic+skating':'cs','classic;skating':'cs','skating;classic':'cs','scooter':'','backcountry':'h'}

# couleur officielle d'une piste (tag colour de la relation) → teinte de l'appli + niveau déduit
def hexrgb(c):
    c=(c or '').strip().lower()
    N={'green':'#00ff00','blue':'#0000ff','red':'#ff0000','black':'#000000','yellow':'#ffff00','orange':'#ffa500','purple':'#800080','violet':'#8000ff',
       'pink':'#ff69b4','magenta':'#ff00ff','brown':'#8b4513','white':'#ffffff','grey':'#808080','gray':'#808080','vert':'#00ff00','bleu':'#0000ff','rouge':'#ff0000','noir':'#000000','jaune':'#ffff00'}
    c=N.get(c,c)
    if re.fullmatch(r'#[0-9a-f]{3}',c):c='#'+''.join(x*2 for x in c[1:])
    if not re.fullmatch(r'#[0-9a-f]{6}',c):return None
    return tuple(int(c[i:i+2],16) for i in (1,3,5))
PAL=[('v',(0,170,60),'#1f9d55'),('b',(0,80,230),'#2563c9'),('r',(225,30,30),'#d7263d'),('n',(0,0,0),'#1d1d1f'),
     (None,(255,225,0),'#e0a800'),(None,(255,150,0),'#f08a00'),(None,(170,0,170),'#b02ab0'),(None,(255,100,180),'#e0529c'),(None,(140,70,20),'#8b5a2b')]
def colour(c):
    rgb=hexrgb(c)
    if not rgb:return None,None
    if rgb==(255,255,255) or (abs(rgb[0]-rgb[1])<20 and abs(rgb[1]-rgb[2])<20 and 60<rgb[0]<220):return None,None   # blanc / gris : pas une couleur de piste
    best=min(PAL,key=lambda p:sum((a-b)**2 for a,b in zip(rgb,p[1])))
    return best[2],best[0]

# 1) domaines nordiques
sites=[]
for f in json.load(open(sys.argv[1]))['features']:
    p=f['properties']
    if 'nordic' not in (p.get('activities') or []) or p.get('status') not in('operating',None):continue
    deps=[DEPS[x['iso3166_2']] for x in p.get('places') or [] if x.get('iso3166_2') in DEPS]
    if not deps:continue
    st=p['statistics']['runs']['byActivity'].get('nordic',{})
    g=f['geometry'];polys=[]
    if g['type']=='Polygon':polys=[g['coordinates'][0]]
    elif g['type']=='MultiPolygon':polys=[q[0] for q in g['coordinates']]
    c=(p.get('viewportHint') or {}).get('center') or (g['coordinates'] if g['type']=='Point' else polys[0][0])
    loc=next((x['localized'].get('fr',x['localized'].get('en',{})).get('locality') for x in p.get('places') or [] if x.get('iso3166_2') in DEPS),None)
    nom=p.get('name') or (de(loc) if loc else None)
    if not nom:continue
    sites.append(dict(nom=nom,c=c[:2],polys=polys,dep=max(set(deps),key=deps.count),fondSeul=p['activities']==['nordic'],
        web=(p.get('websites') or [None])[0],alt=[st.get('minElevation'),st.get('maxElevation')],ways=[]))
print(len(sites),'domaines nordiques')

# 2) chemins et relations OSM
ways={};rels={}
class H(osmium.SimpleHandler):
    def way(self,w):
        t=w.tags
        if t.get('piste:type')!='nordic' or w.id in ways:return
        try:nd=[(n.ref,n.lon,n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:return
        if len(nd)<2:return
        ways[w.id]=dict(nd=nd,nom=t.get('piste:name') or t.get('name'),dif=t.get('piste:difficulty'),gr=t.get('piste:grooming'))
    def relation(self,r):
        t=r.tags
        if t.get('route')=='piste' and t.get('piste:type')=='nordic' and r.id not in rels:
            rels[r.id]=dict(nom=t.get('piste:name') or t.get('name'),ref=t.get('piste:ref') or t.get('ref'),dif=t.get('piste:difficulty'),gr=t.get('piste:grooming'),
                col=t.get('colour') or t.get('color'),dist=t.get('distance'),rt=t.get('roundtrip'),ws=[m.ref for m in r.members if m.type=='w'])
for src in sys.argv[2:]:H().apply_file(src,locations=True);print(src,len(ways),'chemins',len(rels),'relations')
wrel={}
for rid,r in rels.items():
    for w in r['ws']:wrel.setdefault(w,[]).append(rid)

# 3) rattachement de chaque chemin à un domaine (domaine qui le contient, sinon le plus proche à moins de 7 km)
for wid,w in ways.items():
    pts=[(x,y) for _,x,y in w['nd']];mid=pts[len(pts)//2]
    best=None
    for i,s in enumerate(sites):
        if any(inpoly(mid,q) for q in s['polys']):best=i;break
    if best is None:
        d=sorted((km(mid,s['c']),i) for i,s in enumerate(sites))
        if d and d[0][0]<7:best=d[0][1]
    if best is not None:sites[best]['ways'].append(wid)

# identifiants des domaines déjà publiés (zones de relief zones/fond-<id>.js) : gardés tels quels
OLD={}
try:
    t=open('fond-sites.js',encoding='utf-8').read();i=t.index('window.FOND_SITES=')+len('window.FOND_SITES=')
    OLD={s['id']:s for s in json.loads(t[i:t.rstrip().rstrip(';').rindex(']')+1])}
except Exception as e:print('fond-sites.js illisible, nouveaux identifiants :',e)

# 4) réseau d'un domaine : coupe aux croisements, raccorde les bouts proches (< 12 m), simplifie
SNAP=12
def build(site):
    W=[ways[w] for w in site['ways']]
    use={}
    for w in W:
        for k,(n,_,_) in enumerate(w['nd']):use[n]=use.get(n,0)+(2 if k in(0,len(w['nd'])-1) else 1)
    # raccords : bout libre à moins de SNAP m d'un autre tracé → relié au point le plus proche de ce tracé (qui devient un croisement)
    G={};C=SNAP
    for wi,w in enumerate(W):
        for n,x,y in w['nd']:
            px,py=mxy((x,y));G.setdefault((int(px//C),int(py//C)),[]).append((n,px,py,wi))
    alias={}
    for wi,w in enumerate(W):
        for n,x,y in(w['nd'][0],w['nd'][-1]):
            if use[n]!=2 or n in alias:continue
            px,py=mxy((x,y));cx,cy=int(px//C),int(py//C);best=None
            for i in(-1,0,1):
                for j in(-1,0,1):
                    for m,qx,qy,wj in G.get((cx+i,cy+j),()):
                        if m==n or (wj==wi and m in(w['nd'][0][0],w['nd'][-1][0])):continue
                        if wj==wi:continue
                        d=math.hypot(qx-px,qy-py)
                        if d<SNAP and(best is None or d<best[0]):best=(d,m)
            if best:alias[n]=best[1];use[best[1]]=use.get(best[1],0)+2
    # morceaux : listes de (nœud, lon, lat), coupés aux nœuds partagés
    segs=[]
    for wid,w in zip(site['ways'],W):
        cur=[w['nd'][0]]
        for k in range(1,len(w['nd'])):
            cur.append(w['nd'][k])
            if k<len(w['nd'])-1 and use[w['nd'][k][0]]>1:segs.append([wid,cur]);cur=[w['nd'][k]]
        segs.append([wid,cur])
    def root(n):
        vu=set()
        while n in alias and n not in vu:vu.add(n);n=alias[n]
        return n
    out=[]
    for wid,c in segs:
        pts=[(x,y) for _,x,y in c]
        L=sum(km(pts[i],pts[i+1]) for i in range(len(pts)-1))
        if L<0.005:continue
        a,b=root(c[0][0]),root(c[-1][0])
        p=dp(pts,4)
        # sens canonique (ouest → est, sinon sud → nord) : les lignes parallèles des pistes communes restent du même côté d'un tronçon à l'autre
        dx,dy=(p[-1][0]-p[0][0])*K,p[-1][1]-p[0][1]
        if (dx<0 if abs(dx)>=abs(dy) else dy<0):p=p[::-1];a,b=b,a
        out.append(dict(wid=wid,p=p,km=L,a=a,b=b))
    return out

# 5) sorties
S=json.loads(re.search(r'const S=(\[\[.*?\]\]);',open('data.js',encoding='utf-8').read(),re.S).group(1))
DORD={'v':0,'b':1,'r':2,'n':3,'?':4}
nid={}
def NID(n):
    if n not in nid:nid[n]=len(nid)
    return nid[n]
def wlen(w):return sum(km((ways[w]['nd'][i][1],ways[w]['nd'][i][2]),(ways[w]['nd'][i+1][1],ways[w]['nd'][i+1][2])) for i in range(len(ways[w]['nd'])-1))
# a) tronçons de chaque domaine gardé
kept=[];seen=set()
for s in sorted(sites,key=lambda s:-sum(wlen(w) for w in s['ways'])):
    segs=build(s);K_=sum(g['km'] for g in segs)
    if K_<3:continue
    sid=slug(s['nom'])
    while sid in seen:sid+='-2'
    if OLD and sid not in OLD:print('  domaine nouveau ignoré (pas de zone de relief) :',sid,round(K_,1),'km');continue
    seen.add(sid)
    for g in segs:g['sid']=sid
    kept.append((sid,s,segs,K_))
allsegs=[g for _,_,L,_ in kept for g in L]
# b) pistes : une par relation, même à cheval sur deux domaines (rangée dans le domaine où elle a le plus de km) ;
#    puis les chemins nommés sans relation, regroupés par nom dans leur domaine
rset={};nset={}
for g in allsegs:
    w=ways[g['wid']]
    for rid in wrel.get(g['wid'],[]):rset.setdefault(rid,[]).append(g)
    if not wrel.get(g['wid']) and w['nom']:nset.setdefault((g['sid'],w['nom']),[]).append(g)
def mostly(L):
    c={}
    for g in L:c[g['sid']]=c.get(g['sid'],0)+g['km']
    return max(c,key=c.get)
P=[]
for rid,L in rset.items():
    r=rels[rid];col,cd=colour(r['col'])
    wd=[DIF.get(ways[g['wid']]['dif']) for g in L if DIF.get(ways[g['wid']]['dif'])]
    d=DIF.get(r['dif']) or cd or (max(set(wd),key=wd.count) if wd else '?')
    gr=GR.get(r['gr'] or '',None)
    if gr is None:
        gs=[GR.get(ways[g['wid']]['gr'] or '','') for g in L];gs=[x for x in gs if x];gr=max(set(gs),key=gs.count) if gs else ''
    k=sum(g['km'] for g in {id(g):g for g in L}.values())
    try:dist=float(str(r['dist']).replace(',','.').split()[0]) if r['dist'] else None
    except ValueError:dist=None
    P.append(dict(sid=mostly(L),nom=r['nom'] or '',col=col or '',d=d,km=k,dist=dist,gr=gr,ref=r['ref'] or '',rt=1 if r['rt']=='yes' else 0,segs=L))
for (sid,nom),L in nset.items():
    wd=[DIF.get(ways[g['wid']]['dif']) for g in L if DIF.get(ways[g['wid']]['dif'])]
    gs=[GR.get(ways[g['wid']]['gr'] or '','') for g in L];gs=[x for x in gs if x]
    P.append(dict(sid=sid,nom=nom,col='',d=max(set(wd),key=wd.count) if wd else '?',km=sum(g['km'] for g in L),dist=None,gr=max(set(gs),key=gs.count) if gs else '',ref='',rt=0,segs=L))
P=[p for p in P if p['km']>=0.2 or p['nom']]
SORD={sid:i for i,(sid,_,_,_) in enumerate(kept)}
# ordre fixe (domaine, niveau, numéro, nom) : sert aussi à ranger les lignes parallèles sur les tronçons communs
def rk(p):
    m=re.match(r'\d+',p['ref']);return(SORD[p['sid']],DORD.get(p['d'],4),int(m.group()) if m else 999,p['nom'])
P.sort(key=rk)
out_p=[];pid={}
for j,p in enumerate(P):
    for g in p['segs']:pid.setdefault(id(g),set()).add(j)
    o=[p['sid'],p['nom'],p['col'],p['d'],round(p['km'],2),p['gr'],p['ref'],p['rt']]
    if p['dist']:o.append(p['dist'])
    out_p.append(o)
# c) domaines et tronçons
out_s=[];out_r=[]
for sid,s,segs,K_ in kept:
    byd={};touch=set()
    for g in segs:
        w=ways[g['wid']];d=DIF.get(w['dif'])
        ps=sorted(pid.get(id(g),()));touch.update(ps)
        if not d and ps:d=out_p[ps[0]][3]
        d=d or '?';byd[d]=byd.get(d,0)+g['km']
        nm=w['nom'] or (out_p[ps[0]][1] if ps else '')
        out_r.append([sid,nm,d,GR.get(w['gr'] or '',''),round(g['km'],3),enc(g['p']),ps,NID(g['a']),NID(g['b'])])
    st=min(((km((x[2],x[1]),s['c']),x[0]) for x in S),default=(99,None))
    named=[out_p[j] for j in touch if out_p[j][1]]
    L_=lambda p:p[8] if len(p)>8 else p[4]
    o=dict(id=sid,nom=s['nom'],lat=round(s['c'][1],4),lon=round(s['c'][0],4),dep=s['dep'],km=round(K_,1),
           dif={k:round(v,1) for k,v in byd.items()},boucles=[[p[1],round(L_(p),1)] for p in sorted(named,key=lambda p:-L_(p))[:5]],
           n=len(named),seul=s['fondSeul'])
    xs=[q[0] for g in segs for q in g['p']];ys=[q[1] for g in segs for q in g['p']]
    o['bb']=[round(min(xs),4),round(min(ys),4),round(max(xs),4),round(max(ys),4)]
    if s['alt'][0]:o['alt']=[round(s['alt'][0]),round(s['alt'][1])]
    if s['web']:o['web']=s['web']
    if st[0]<6:o['st']=st[1]
    if sid in OLD and OLD[sid].get('cb'):o['cb']=OLD[sid]['cb']
    out_s.append(o)
miss=[k for k in OLD if k not in seen]
if miss:print('ATTENTION domaines disparus :',miss)
H_="/* Ski de fond – généré par outils/fond.py. Données © contributeurs OpenStreetMap (ODbL), OpenSkiMap. */\n"
open('fond-sites.js','w',encoding='utf-8').write(H_+"/* domaines : id, nom, lat, lon, dep, km (tracés), dif (km par difficulté v/b/r/n/?), boucles [nom, km] (plus longues pistes), n pistes nommées, seul (fond seulement), alt [min,max], bb [lon0,lat0,lon1,lat1] des tracés, cb cœur des pistes (outils/fond_cadrage.py), web, st (station alpine à moins de 6 km) */\nwindow.FOND_SITES="+json.dumps(out_s,ensure_ascii=False,separators=(',',':'))+";\n")
open('fond.js','w',encoding='utf-8').write(H_+"/* tronçons (coupés aux croisements) : [domaine, nom du chemin, difficulté v/b/r/n/?, damage c classique / s skating / cs les deux / h hors trace, km, [lon,lat ×1e5 en différences], [pistes qui passent ici (indices de FOND_PISTES)], nœud de départ, nœud d'arrivée] */\n"
  "window.FOND_RUNS="+json.dumps(out_r,ensure_ascii=False,separators=(',',':'))+";\n"
  "/* pistes : [domaine, nom, couleur officielle (#rrggbb ou vide), niveau v/b/r/n/?, km du tracé, damage, numéro, boucle 1/0, distance annoncée (km, facultatif)] */\n"
  "window.FOND_PISTES="+json.dumps(out_p,ensure_ascii=False,separators=(',',':'))+";\n")
print(len(out_s),'domaines ;',len(out_r),'tronçons ;',len(out_p),'pistes ;',len(nid),'nœuds ;',os.path.getsize('fond-sites.js'),'+',os.path.getsize('fond.js'),'octets')
