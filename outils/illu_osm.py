"""Extrait OpenStreetMap pour le plan illustré (outils/plan_illustre.py) : forêts, eau, routes, bâtiments, sommets, lieux.
Usage : python3 outils/illu_osm.py <extrait.osm.pbf> lon0,lat0,lon1,lat1 <sortie.json>
  la zone est celle de « proche » dans VUES (forêts, eau, routes, bâtiments) ; sommets et lieux pris sur une zone 1,5 fois plus grande.
Format de sortie (celui que lit plan_illustre.py) :
  forest / water : [nom, contour [[lon,lat]…], trous [[[lon,lat]…]…]]
  road  : [classe (highway), nom, tracé [[lon,lat]…]]
  bld   : [[lon,lat]…] (centre de chaque bâtiment)
  peak  : [nom, 'peak', altitude (texte), lon, lat]
  place : [nom, place (village, hamlet, town…), lon, lat]
Données © contributeurs OpenStreetMap (ODbL)."""
import sys, json, osmium

src = sys.argv[1]; x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
mx, my = (x1 - x0) * .25, (y1 - y0) * .25
dans = lambda lo, la: x0 <= lo <= x1 and y0 <= la <= y1
large = lambda lo, la: x0 - mx <= lo <= x1 + mx and y0 - my <= la <= y1 + my
R = 5  # décimales gardées (~1 m)
O = dict(forest=[], water=[], road=[], bld=[], peak=[], place=[])
ROUTES = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'track'}

def ring(r): return [[round(n.lon, R), round(n.lat, R)] for n in r]

class H(osmium.SimpleHandler):
    def node(self, n):
        t = n.tags
        if not n.location.valid(): return
        lo, la = n.location.lon, n.location.lat
        if not large(lo, la): return
        if t.get('natural') == 'peak' and t.get('name'):
            O['peak'].append([t.get('name'), 'peak', t.get('ele') or '', round(lo, R), round(la, R)])
        elif t.get('place') in ('village', 'hamlet', 'town', 'city', 'locality') and t.get('name'):
            O['place'].append([t.get('name'), t.get('place'), round(lo, R), round(la, R)])

    def way(self, w):
        t = w.tags; hw = t.get('highway')
        if hw not in ROUTES: return
        try: pts = [[round(n.lon, R), round(n.lat, R)] for n in w.nodes]
        except osmium.InvalidLocationError: return
        if len(pts) > 1 and any(dans(*p) for p in pts):
            O['road'].append([hw, t.get('name') or '', pts])

    def area(self, a):
        t = a.tags
        foret = t.get('natural') == 'wood' or t.get('landuse') == 'forest'
        eau = t.get('natural') == 'water' or t.get('water') in ('lake', 'reservoir', 'pond')
        bat = 'building' in t
        if not (foret or eau or bat): return
        try:
            for o in a.outer_rings():
                r = ring(o)
                if len(r) < 3 or not any(dans(*p) for p in r[::max(1, len(r) // 20)] + [r[0]]): continue
                if bat:
                    O['bld'].append([round(sum(p[0] for p in r) / len(r), R), round(sum(p[1] for p in r) / len(r), R)])
                else:
                    trous = [ring(i) for i in a.inner_rings(o)]
                    O['forest' if foret else 'water'].append([t.get('name') or '', r, trous])
        except osmium.InvalidLocationError:
            pass

H().apply_file(src, locations=True)
json.dump(O, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print({k: len(v) for k, v in O.items()})
