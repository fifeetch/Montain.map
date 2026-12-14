"""Petits fichiers de relief par zone pour la 3D d'une station ou d'un domaine : zones/<id>.js
Chaque fichier ajoute à window.ZONES une grille d'altitudes (~80 m, maillage 3D) et un relief détaillé
(~30 m : estompage, altitude, pente) pour la texture. La 3D d'une station ne charge que ce fichier (≈ 100–300 Ko)
au lieu du relief de toutes les Alpes (≈ 3,7 Mo).
- Domaines avec plan des pistes (pistes-<id>.js) : on reprend leurs grilles fines de relief.js et relief-hd.js.
- Autres stations : carré autour de la station (rayon 4 à 9 km selon la taille du domaine), tuiles AWS zoom 12 et 13.
Usage : TUILES=<dossier cache tuiles> python3 outils/zones.py [nom de station …]   (sans argument : toutes)
        TUILES=… python3 outils/zones.py --fond [id …]   (domaines de ski de fond de fond-sites.js)"""
import sys,os,re,math,json,base64,unicodedata,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import relief_hd as R

def slug(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()   # comme slug() dans index.html
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')

def stations():
    t=open('data.js',encoding='utf-8').read();m=re.search(r'const S=(\[\[.*?\]\]);',t,re.S)
    return json.loads(m.group(1))

def domaines():
    out=[]
    for f in sorted(os.listdir('.')):
        if f.startswith('pistes-') and f.endswith('.js'):
            t=open(f,encoding='utf-8').read()
            out.append(dict(id=re.search(r'id:"([^"]+)"',t).group(1),nom=re.search(r'nom:"([^"]+)"',t).group(1),
                            stations=json.loads(re.search(r'stations:(\[[^\]]*\])',t).group(1))))
    return out

def entree(var_file,var,nom):
    """Renvoie le texte {…} de la grille fine `nom` dans relief.js / relief-hd.js."""
    t=open(var_file,encoding='utf-8').read();i=t.find('window.'+var+'=[');j=t.find('{nom:'+json.dumps(nom,ensure_ascii=False),i)
    if i<0 or j<0:return None
    k=t.find('"}',j);return t[j:k+2]

def ecrire(zid,nom,grid,hd):
    os.makedirs('zones',exist_ok=True)
    with open(f'zones/{zid}.js','w',encoding='utf-8') as o:
        o.write(f'/* Relief de la zone « {nom} » pour la 3D (grille ~80 m + relief détaillé ~30 m). Source : AWS Terrain Tiles (Mapzen terrarium). Généré par outils/zones.py */\n')
        o.write(f'(window.ZONES=window.ZONES||{{}})[{json.dumps(zid)}]={{nom:{json.dumps(nom,ensure_ascii=False)},grid:{grid},hd:{hd}}};\n')
    print(zid,os.path.getsize(f'zones/{zid}.js')//1000,'Ko')

def zone_station(s):
    nom,la,lo,km=s[0],s[1],s[2],s[6] or 0
    r=4000+min(5000,km*18)            # rayon en mètres
    K=math.cos(math.radians(la));dlo=r/(111320*K);dla=r/111320
    lon0,lon1,lat0,lat1=round(lo-dlo,4),round(lo+dlo,4),round(la+dla,4),round(la-dla,4)
    W=2*r;nx=round(W/80)+1;ny=nx
    h=R.sample(12,lon0,lon1,lat0,lat1,nx,ny)
    g=base64.b64encode(np.clip(np.round(h),0,65535).astype('<u2').tobytes()).decode()
    grid=f'{{nom:{json.dumps(nom,ensure_ascii=False)},lon0:{lon0},lon1:{lon1},lat0:{lat0},lat1:{lat1},nx:{nx},ny:{ny},data:"{g}"}}'
    f=round(W/30)//2*2
    hd=R.pack(R.sample(13,lon0,lon1,lat0,lat1,f,f),lon0,lon1,lat0,lat1,f,f,q=80)
    return grid,hd

def zone_fond(f):
    """Domaine nordique (fond-sites.js) : carré qui couvre ses tracés + 1,5 km, rayon 3 à 9 km."""
    lo0,la0,lo1,la1=f['bb'];la=(la0+la1)/2;lo=(lo0+lo1)/2;K=math.cos(math.radians(la))
    r=min(9000,max(3000,max((lo1-lo0)*111320*K,(la1-la0)*111320)/2+1500))
    dlo=r/(111320*K);dla=r/111320
    lon0,lon1,lat0,lat1=round(lo-dlo,4),round(lo+dlo,4),round(la+dla,4),round(la-dla,4)
    W=2*r;nx=round(W/80)+1;ny=nx
    h=R.sample(12,lon0,lon1,lat0,lat1,nx,ny)
    g=base64.b64encode(np.clip(np.round(h),0,65535).astype('<u2').tobytes()).decode()
    grid=f'{{nom:{json.dumps(f["nom"],ensure_ascii=False)},lon0:{lon0},lon1:{lon1},lat0:{lat0},lat1:{lat1},nx:{nx},ny:{ny},data:"{g}"}}'
    n=round(W/30)//2*2
    return grid,R.pack(R.sample(13,lon0,lon1,lat0,lat1,n,n),lon0,lon1,lat0,lat1,n,n,q=80)

if __name__=='__main__':
    if sys.argv[1:2]==['--fond']:          # zones des domaines de fond : zones/fond-<id>.js
        t=open('fond-sites.js',encoding='utf-8').read();F=json.loads(t[t.index('=[')+1:t.rindex(';')])
        for f in F:
            if sys.argv[2:] and f['id'] not in sys.argv[2:]:continue
            ecrire('fond-'+f['id'],f['nom'],*zone_fond(f))
        sys.exit()
    S=stations();D=domaines();veut=set(sys.argv[1:])
    dans={n:d for d in D for n in d['stations']}
    for d in D:
        if veut and d['nom'] not in veut and not (veut&set(d['stations'])):continue
        g=entree('relief.js','RELIEF_FINE',d['nom']);h=entree('relief-hd.js','RELIEF_HD_FINE',d['nom'])
        if g and h:ecrire(d['id'],d['nom'],g,'{'+h[h.find('lon0:'):])
        else:print('pas de grille fine pour',d['nom'])
    for s in S:
        if s[0] in dans or (veut and s[0] not in veut):continue
        ecrire(slug(s[0]),s[0],*zone_station(s))
