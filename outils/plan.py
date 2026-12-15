"""Fabrique plan-<id>.html : le plan des pistes d'un domaine en UN SEUL fichier autonome
(page, données, relief et three.js embarqués), à ouvrir sans Internet ou à garder sur le téléphone.
Exemple : python3 outils/plan.py 3vallees
À relancer après chaque modification d'index.html, des données ou du fichier pistes-<id>.js."""
import sys,re,os,json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
dom=sys.argv[1];html=open('index.html',encoding='utf-8').read()
keep={'data.js','domaines.js'}   # domaines.js = index ; les tracés du domaine (pistes-<id>.js) sont embarqués juste après
# fichiers chargés à la demande dans index.html (LAZY) : ici embarqués tout de suite, juste après data.js
lazy=['relief.js','sommets-savoie.js','routes-osm.js','relief-hd.js']
emb=lambda src:'<script>\n'+open(src,encoding='utf-8').read().replace('</script','<\\/script')+'\n</script>'
def inline(m):
    src=m.group(1)
    if src not in keep:return ''
    if src=='domaines.js':return emb(src)+'\n'+emb(f'pistes-{dom}.js')
    return emb(src)+('\n'+'\n'.join(emb(f) for f in lazy) if src=='data.js' else '')
html=re.sub(r'<script src="([^"]+)"></script>',inline,html)
html=html.replace('<link rel="preload" as="image" href="accueil/savoie-aube.svg">\n','')  # pas d'accueil dans un plan seul
for l in('<link rel="manifest" href="manifest.webmanifest">\n','<link rel="apple-touch-icon" href="icones/epingle-apple-touch.png">\n','<meta name="theme-color" content="#171d33">\n','<meta name="apple-mobile-web-app-title" content="Montain.map">\n'):
    html=html.replace(l,'')   # le plan seul a son propre manifeste et sa propre icône
three=open('lib/three.min.js',encoding='utf-8').read()+'\n'+open('lib/OrbitControls.js',encoding='utf-8').read()
head=f'<script>window.PLAN_MODE={json.dumps(dom)};window.PLAN_FILE=1;</script>\n<link rel="manifest" href="plan-{dom}.webmanifest">\n<meta name="theme-color" content="#102a43">\n<link rel="apple-touch-icon" href="icone-plan.png">\n'
html=html.replace('<head>','<head>\n'+head,1)
# three.js embarqué, chargé seulement au passage en 3D (pas de ralentissement au démarrage)
html=html.replace('</body>','<script type="text/plain" id="three-src">\n'+three.replace('</script','<\\/script')+'\n</script>\n</body>',1)
open(f'plan-{dom}.html','w',encoding='utf-8').write(html)
nom=re.search(r'nom:"([^"]+)"',open(f'pistes-{dom}.js',encoding='utf-8').read()).group(1)
json.dump({"name":f"Plan des pistes – {nom}","short_name":nom,"start_url":f"plan-{dom}.html","display":"standalone","background_color":"#102a43","theme_color":"#102a43",
 "icons":[{"src":"icone-plan.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},open(f'plan-{dom}.webmanifest','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(f'plan-{dom}.html',round(os.path.getsize(f'plan-{dom}.html')/1e6,1),'Mo')
