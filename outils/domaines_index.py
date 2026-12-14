"""Écrit domaines.js : le petit index des domaines skiables (nom, stations, emplacement), seul fichier de domaine lu au démarrage.
Les pistes, remontées et points utiles (pistes-<id>.js) ne se chargent qu'à l'ouverture d'un domaine ou d'une de ses stations
(needDom dans index.html). À relancer après l'ajout ou la mise à jour d'un fichier pistes-<id>.js.
Ordre : celui de ORDRE, puis les autres domaines du plus grand au plus petit."""
import os,re,json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
ORDRE=['3vallees','7laux','sybelles','paradiski','grandmassif','portesdusoleil','tignes']
D=[]
for f in sorted(os.listdir('.')):
    if not(f.startswith('pistes-') and f.endswith('.js')):continue
    t=open(f,encoding='utf-8').read()
    D.append(dict(id=re.search(r'id:"([^"]+)"',t).group(1),nom=re.search(r'nom:"([^"]+)"',t).group(1),
                  stations=json.loads(re.search(r'stations:(\[[^\]]*\])',t).group(1)),bbox=json.loads(re.search(r'bbox:(\[[^\]]*\])',t).group(1)),
                  np=t.count('\n["',t.find('pistes:['),t.find('remontees:[')) if 'remontees:[' in t else 0,taille=len(t)))
D.sort(key=lambda d:(ORDRE.index(d['id']) if d['id'] in ORDRE else 99,-d['taille']))
with open('domaines.js','w',encoding='utf-8') as o:
    o.write('/* Index des domaines skiables (écrit par outils/domaines_index.py). Les tracés sont dans pistes-<id>.js, chargés à la demande. */\n')
    o.write('window.DOMAINES=[\n'+',\n'.join('{id:%s,nom:%s,stations:%s,bbox:%s,lite:1,pistes:[],remontees:[],poi:[]}'%(json.dumps(d['id']),json.dumps(d['nom'],ensure_ascii=False),json.dumps(d['stations'],ensure_ascii=False),json.dumps(d['bbox'])) for d in D)+'];\n')
print(len(D),'domaines :',', '.join(d['id'] for d in D),'·',os.path.getsize('domaines.js'),'octets')
