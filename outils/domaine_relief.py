"""Ajoute (ou remplace) la grille de relief fine d'un domaine skiable dans relief.js (≈ 80 m, pour le maillage 3D)
et dans relief-hd.js (≈ 26 m, pour l'estompage et les couleurs).
Usage : python3 outils/domaine_relief.py "<nom>" lon0 lon1 lat0 lat1   (lat0 = bord nord, lat1 = bord sud)
Exemple : python3 outils/domaine_relief.py "Les 7 Laux" 5.96 6.09 45.30 45.21"""
import sys,os,re,math,base64,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import relief_hd as R
nom=sys.argv[1];lon0,lon1,lat0,lat1=map(float,sys.argv[2:6])
K=math.cos(math.radians((lat0+lat1)/2));W=(lon1-lon0)*111320*K;Hm=(lat0-lat1)*111320
def put(path,var,entry):
    s=open(path,encoding='utf-8').read();m=re.search(r'window\.'+var+r'=\[(.*)\];\n',s,re.S)
    items=re.findall(r'\{nom:.*?\}(?=,\{nom:|$)',m.group(1),re.S) if 'nom:' in m.group(1) else ([m.group(1)] if m.group(1).strip() else [])
    items=[x for x in items if json.dumps(nom,ensure_ascii=False) not in x]+[entry]
    s=s[:m.start()]+f'window.{var}=['+','.join(items)+'];\n'+s[m.end():];open(path,'w',encoding='utf-8').write(s)
# grille 3D (~80 m), zoom 12
nx,ny=round(W/80)+1,round(Hm/80)+1;h=R.sample(12,lon0,lon1,lat0,lat1,nx,ny)
g=base64.b64encode(np.clip(np.round(h),0,65535).astype('<u2').tobytes()).decode()
put('relief.js','RELIEF_FINE',f'{{nom:{json.dumps(nom,ensure_ascii=False)},lon0:{lon0},lon1:{lon1},lat0:{lat0},lat1:{lat1},nx:{nx},ny:{ny},data:"{g}"}}')
# estompage fin (~26 m), zoom 13
fx,fy=round(W/26)//2*2,round(Hm/26)//2*2;e=R.pack(R.sample(13,lon0,lon1,lat0,lat1,fx,fy),lon0,lon1,lat0,lat1,fx,fy,q=82)
put('relief-hd.js','RELIEF_HD_FINE','{nom:'+json.dumps(nom,ensure_ascii=False)+','+e[1:])
print(nom,nx,ny,fx,fy)
