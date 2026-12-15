"""Restaurants, bars et cafés des stations qui n'ont pas encore de domaine (pistes-<id>.js), pour la tuile « Manger » de la fiche station.

Usage : python3 outils/restos.py <extrait.osm.pbf> [<extrait2.osm.pbf> …]
  (extraits OSM des départements, ex. download.openstreetmap.fr/extracts/europe/france/rhone_alpes/savoie-latest.osm.pbf,
   haute_savoie-latest.osm.pbf, isere-latest.osm.pbf)
Option : TOUTES=1 pour traiter aussi les stations des domaines (normalement inutile : leurs restaurants sont dans pistes-<id>.js).

Sortie : restos.js (window.RESTOS = {"<station>": [[catégorie, nom, lon, lat, {horaires, téléphone, site, cuisine, altitude, type}, sur_les_pistes 0/1, remontée la plus proche, distance m], …]}).
Chaque adresse est rattachée à la station la plus proche (rayon 2,5 à 6 km selon les km de pistes).
« Sur les pistes » = à plus de 700 m du centre de la station et à moins de 130 m d'une piste ou d'une remontée (tracés OSM du même extrait).
Données © contributeurs OpenStreetMap (ODbL)."""
import sys, os, re, json, math, osmium

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
TYPES = {'cafe': 'Café', 'fast_food': 'Restauration rapide', 'restaurant': 'Restaurant', 'bar': 'Bar', 'pub': 'Bar'}


def stations():
    t = open(os.path.join(RACINE, 'data.js'), encoding='utf-8').read()
    a = t.index('const S=') + len('const S=')
    prof, i = 0, a
    while True:  # fin du tableau S
        c = t[i]
        prof += c == '['
        prof -= c == ']'
        i += 1
        if prof == 0:
            break
    S = json.loads(t[a:i])
    dom = set()
    d = open(os.path.join(RACINE, 'domaines.js'), encoding='utf-8').read()
    for m in re.finditer(r'stations:(\[[^\]]*\])', d):
        dom.update(json.loads(m.group(1)))
    return S, dom


def km(a, b):  # a, b = (lat, lon)
    r = math.pi / 180
    x = (b[1] - a[1]) * r * math.cos((a[0] + b[0]) * r / 2)
    y = (b[0] - a[0]) * r
    return math.hypot(x, y) * 6371


S, DOM = stations()
CIBLES = [s for s in S if os.environ.get('TOUTES') or s[0] not in DOM]
TOUS = [(s[0], (s[1], s[2])) for s in S]
RAYON = {s[0]: min(6.0, max(2.5, 2 + (s[6] or 0) / 40)) for s in S}
lat0 = min(s[1] for s in CIBLES) - .07
lat1 = max(s[1] for s in CIBLES) + .07
lon0 = min(s[2] for s in CIBLES) - .1
lon1 = max(s[2] for s in CIBLES) + .1
print(f"{len(CIBLES)} stations à traiter (sur {len(S)})")

lieux, traces = [], []  # traces : (nom, est_remontee, [(lat, lon)…])


class H(osmium.SimpleHandler):
    def add(self, t, lo, la):
        if not (lon0 <= lo <= lon1 and lat0 <= la <= lat1):
            return
        a = t.get('amenity')
        if a not in TYPES or not t.get('name'):
            return
        x = {k: t[k] for k in ('opening_hours', 'phone', 'website', 'cuisine', 'ele') if t.get(k)}
        if not x.get('phone') and t.get('contact:phone'):
            x['phone'] = t['contact:phone']
        if not x.get('website') and t.get('contact:website'):
            x['website'] = t['contact:website']
        x['type'] = TYPES[a]
        lieux.append(['bar' if a in ('bar', 'pub') else 'restaurant', t['name'], round(lo, 5), round(la, 5), x])

    def node(self, n):
        if n.tags and n.location.valid():
            self.add(dict(n.tags), n.location.lon, n.location.lat)

    def area(self, a):
        try:
            t = dict(a.tags)
            if t.get('amenity') not in TYPES:
                return
            pts = [(nd.lon, nd.lat) for r in a.outer_rings() for nd in r if nd.location.valid()]
            if pts:
                self.add(t, sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        except Exception:
            pass

    def way(self, w):
        t = w.tags
        rm = t.get('aerialway') not in (None, 'station', 'pylon', 'goods', 'zip_line')
        if not rm and t.get('piste:type') != 'downhill':
            return
        try:
            pts = [(nd.lat, nd.lon) for nd in w.nodes if nd.location.valid()]
        except Exception:
            return
        if pts and any(lon0 <= p[1] <= lon1 and lat0 <= p[0] <= lat1 for p in pts):
            traces.append((t.get('name', ''), rm, pts))


for f in sys.argv[1:]:
    print('lecture', f)
    H().apply_file(f, locations=True)
print(len(lieux), 'adresses,', len(traces), 'tracés de pistes / remontées')

vus, OUT = set(), {}
for q in lieux:
    k = (q[1], round(q[2], 3), round(q[3], 3))
    if k in vus:  # même lieu dans deux extraits
        continue
    vus.add(k)
    p = (q[3], q[2])
    nom, d = min(((n, km(c, p)) for n, c in TOUS), key=lambda v: v[1])
    if not any(s[0] == nom for s in CIBLES) or d > RAYON[nom]:
        continue
    pis, lf, ld = 0, '', 1e9
    if d > .7:
        for tn, rm, pts in traces:
            for pt in pts[::2] if len(pts) > 40 else pts:
                dd = km(pt, p)
                if dd < .13:
                    pis = 1
                if rm and dd < ld:
                    ld, lf = dd, tn
    else:
        for tn, rm, pts in traces:
            if rm:
                for pt in (pts[0], pts[-1]):
                    dd = km(pt, p)
                    if dd < ld:
                        ld, lf = dd, tn
    OUT.setdefault(nom, []).append(q + [pis, lf if ld < 1.5 else '', round(ld * 1000) if ld < 1.5 else 0])

for n in OUT:
    OUT[n].sort(key=lambda q: q[1])
js = ('/* Restaurants, bars et cafés des stations sans domaine (écrit par outils/restos.py).\n'
      '   Format : [catégorie, nom, lon, lat, {détails}, sur_les_pistes, remontée la plus proche, distance m]. © contributeurs OpenStreetMap (ODbL). */\n'
      'window.RESTOS=' + json.dumps(OUT, ensure_ascii=False, separators=(',', ':')) + ';\n')
open(os.path.join(RACINE, 'restos.js'), 'w', encoding='utf-8').write(js)
print(f"restos.js : {sum(len(v) for v in OUT.values())} adresses pour {len(OUT)} stations, {len(js) // 1024} Ko")
for s in CIBLES:
    L = OUT.get(s[0], [])
    print(f"  {s[0]:32s} {len(L):3d} ({sum(q[5] for q in L)} sur les pistes)")
