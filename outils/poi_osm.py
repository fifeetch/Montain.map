"""Points utiles (restaurants, bars, secours, parkings…) d'un domaine depuis un extrait OSM (.pbf).
Usage : python3 outils/poi_osm.py <extrait.osm.pbf> lon0,lat0,lon1,lat1 <sortie.json>
Sortie : liste [catégorie, nom, lon, lat, {horaires, téléphone, site, cuisine, altitude, type}], le format de poi dans pistes-<id>.js.
Données © contributeurs OpenStreetMap (ODbL)."""
import sys, json, osmium, collections
src, bb = sys.argv[1], [float(v) for v in sys.argv[2].split(',')]
SUB={'pharmacy':'Pharmacie','doctors':'Médecin','phone':"Téléphone d'urgence",'mountain_rescue':'Poste de secours','defibrillator':'Défibrillateur','first_aid':'Premiers secours','alpine_hut':'Refuge','cafe':'Café','fast_food':'Restauration rapide','restaurant':'Restaurant','bar':'Bar','pub':'Bar'}
def cat(t):
    a=t.get('amenity');e=t.get('emergency');to=t.get('tourism');sh=t.get('shop')
    if a in('restaurant','fast_food','cafe'):return 'restaurant'
    if a in('bar','pub'):return 'bar'
    if a=='toilets':return 'toilettes'
    if e in('mountain_rescue','defibrillator','phone','first_aid') or a in('pharmacy','doctors'):return 'secours'
    if a=='parking' and t.get('access') not in('private','no'):return 'parking'
    if a=='ski_school' or (t.get('sport')=='skiing' and t.get('office')): return 'ecole_ski'
    if a=='ski_rental' or sh=='ski':return 'location_ski'
    if sh=='ticket' or t.get('vending')=='ski_pass':return 'forfaits'
    if to=='information' and t.get('information') in('office','visitor_centre'):return 'information'
    if to=='viewpoint':return 'point_de_vue'
    if a=='shelter' or to=='alpine_hut':return 'abri'
    return None
out=[];seen=set()
class H(osmium.SimpleHandler):
    def add(self,t,lo,la):
        if not(bb[0]<=lo<=bb[2] and bb[1]<=la<=bb[3]):return
        t=dict(t);c=cat(t)
        if not c:return
        if c=='parking' and not t.get('name'):return
        k=(c,t.get('name',''),round(lo,3),round(la,3))
        if k in seen:return
        seen.add(k);x={k2:t[k2] for k2 in('opening_hours','phone','website','cuisine','ele') if t.get(k2)}
        if not x.get('phone') and t.get('contact:phone'):x['phone']=t['contact:phone']
        if not x.get('website') and t.get('contact:website'):x['website']=t['contact:website']
        ty=SUB.get(t.get('emergency') or t.get('amenity') or t.get('tourism') or '')
        if ty:x['type']=ty
        out.append([c,t.get('name',''),round(lo,5),round(la,5),x])
    def node(self,n):
        if n.tags and n.location.valid():self.add(n.tags,n.location.lon,n.location.lat)
    def area(self,a):
        try:
            pts=[(p.lon,p.lat) for r in a.outer_rings() for p in r]
        except Exception:return
        if pts:self.add(a.tags,sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts))
H().apply_file(src,locations=True)
print(len(out),collections.Counter(p[0] for p in out),file=sys.stderr)
json.dump(out,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False)
