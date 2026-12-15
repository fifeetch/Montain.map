"""Accès aux stations pour la tuile « Venir » de la fiche station : car depuis une gare, arrêt le plus proche, parkings, navettes.

Usage : python3 outils/venir.py <extrait.osm.pbf> [<extrait2.osm.pbf> …]
  (extraits OSM des départements : savoie, haute_savoie, isere sur download.openstreetmap.fr ; ~3 min)

Sortie : venir.js (window.VENIR = {"<station>": {g, a, p, n}}) :
  g = [[gare, [lignes], réseau], …]  gares d'où part un car qui dessert la station (2 au plus, la plus proche d'abord)
  a = [nom de l'arrêt, distance m]    arrêt de ces cars le plus proche du centre
  p = [[nom, places, payant 1/0/null, distance m], …]  parkings publics les plus grands à moins de 1,5 km (3 au plus)
  n = ["Réseau ligne", …]             navettes locales (lignes qui ne vont à aucune gare)
Ligne qui « dessert la station » = relation OSM route=bus/coach avec un arrêt à moins de 1,2 km du centre de la station.
Ligne « depuis une gare » = un de ses arrêts est à moins de 450 m d'une gare (railway=station/halt, hors funiculaires et métros).
Données © contributeurs OpenStreetMap (ODbL)."""
import sys, os, re, json, math, osmium

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)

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



S, _ = stations()
R_ARRET, R_GARE, R_PARK = 1.2, .45, 1.5
PAS_GARE = {"Les Carroz"}  # gare de la vallée proche à vol d'oiseau mais 1 000 m plus bas
EXTRA = {"Les Arcs": "Funiculaire Arc-en-Ciel depuis la gare de Bourg-Saint-Maurice (7 min jusqu'à Arc 1600)."}

rels = {}  # id -> {ref, name, network, operator, stops:[node ids]}


class Rel(osmium.SimpleHandler):
    def relation(self, r):
        t = r.tags
        if t.get('route') not in ('bus', 'coach') or r.id in rels:
            return
        st = [m.ref for m in r.members if m.type == 'n' and (m.role.startswith('platform') or m.role.startswith('stop') or m.role == '')]
        if st:
            rels[r.id] = dict(ref=t.get('ref', ''), name=t.get('name', ''), net=t.get('network', ''), op=t.get('operator', ''), stops=st)


for f in sys.argv[1:]:
    print('relations', f)
    Rel().apply_file(f)
besoin = {n for r in rels.values() for n in r['stops']}
print(len(rels), 'lignes de bus/car,', len(besoin), 'arrêts')

pos, gares, parks = {}, [], []


class Nd(osmium.SimpleHandler):
    def node(self, n):
        if not n.location.valid():
            return
        la, lo = n.location.lat, n.location.lon
        if n.id in besoin:
            pos[n.id] = (la, lo, n.tags.get('name', ''))
        t = n.tags
        if t.get('railway') in ('station', 'halt') and t.get('usage') != 'tourism' and t.get('station') not in ('funicular', 'subway', 'light_rail', 'monorail') and t.get('name') and 'Compagnie du Mont-Blanc' not in t.get('operator', ''):
            gares.append((la, lo, t['name']))
        if t.get('amenity') == 'parking':
            self.park(t, la, lo)

    def area(self, a):
        if a.tags.get('amenity') != 'parking':
            return
        try:
            p = [(x.lat, x.lon) for r in a.outer_rings() for x in r if x.location.valid()]
        except Exception:
            return
        if p:
            self.park(a.tags, sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))

    def park(self, t, la, lo):
        if t.get('access') in ('private', 'customers', 'no', 'permit', 'delivery') or t.get('parking') in ('garage_boxes', 'carports'):
            return
        try:
            cap = int(t.get('capacity', '0'))
        except ValueError:
            cap = 0
        nom = t.get('name', '')
        if re.search(r'(?i)\b(bus|autocars?|cars|camping-cars?|poids lourds)\b', nom):
            return
        if not cap and not nom:
            return
        fee = {'yes': 1, 'no': 0}.get(t.get('fee'))
        parks.append((la, lo, nom, cap, fee))


for f in sys.argv[1:]:
    print('points', f)
    Nd().apply_file(f, locations=True, idx='flex_mem')
print(len(pos), 'arrêts situés,', len(gares), 'gares,', len(parks), 'parkings')

# gares desservies par chaque ligne
for r in rels.values():
    pts = [pos[n] for n in r['stops'] if n in pos]
    r['pts'] = pts
    g = {}
    for la, lo, _n in pts:
        for ga in gares:
            if abs(ga[0] - la) < .01 and abs(ga[1] - lo) < .014 and km((la, lo), ga[:2]) < R_GARE:
                g[ga[2]] = ga
    r['gares'] = list(g.values())


def nom_ligne(r):
    return (r['ref'] or r['name'] or '').strip()


OUT = {}
for s in S:
    c = (s[1], s[2])
    serv = []  # (ligne, arrêt le plus proche, distance)
    for r in rels.values():
        best = None
        for la, lo, nm in r['pts']:
            if abs(la - c[0]) > .02 or abs(lo - c[1]) > .03:
                continue
            d = km(c, (la, lo))
            if d < R_ARRET and (best is None or d < best[1]):
                best = (nm, d)
        if best:
            serv.append((r, best[0], best[1]))
    o = {}
    gp = min(((ga[2], km(c, ga[:2])) for ga in gares if abs(ga[0] - c[0]) < .04 and abs(ga[1] - c[1]) < .06), key=lambda v: v[1], default=None)
    car = [x for x in serv if x[0]['gares']]
    if gp and gp[1] < 2.1 and s[0] not in PAS_GARE:  # gare dans la station (Chamonix, Les Houches…)
        o['t'] = [gp[0], round(gp[1] * 1000 / 10) * 10]
    elif s[0] in EXTRA:
        o['x'] = EXTRA[s[0]]
    elif car:
        G = {}
        for r, _a, _d in car:
            for ga in r['gares']:
                e = G.setdefault(ga[2], dict(d=km(c, ga[:2]), l=set(), net=set()))
                if nom_ligne(r):
                    e['l'].add(nom_ligne(r) if len(nom_ligne(r)) <= 8 else '')
                e['net'].add(r['net'] or r['op'])
        gs = sorted(G.items(), key=lambda kv: kv[1]['d'])[:2]
        o['g'] = [[n, sorted(x for x in e['l'] if x), ' / '.join(sorted(x for x in e['net'] if x))] for n, e in gs]
        a = min(((x[1], x[2]) for x in car if x[1]), key=lambda v: v[1], default=None)
        if a:
            o['a'] = [a[0], round(a[1] * 1000 / 10) * 10]
    def local(r):
        txt = ' '.join((r['name'], r['net'], r['op'], r['ref']))
        if re.search(r'(?i)\b(été|ete|summer)\b|_', txt) or re.search(r'(?i)région|réso|de l.ain|sibra|transaltitude|altibus', r['net'] + ' ' + r['op']):
            return False
        return all(km(c, p[:2]) < 12 for p in r['pts']) and (r['ref'] or r['name'])
    nav = sorted({re.sub(r'\s+', ' ', (r['net'] + ' ' if r['net'] and r['ref'] else '') + (r['ref'] or r['name'])).strip() for r, _a, _d in serv if (not r['gares'] or o.get('t')) and local(r)})
    if nav:
        o['n'] = [x for x in nav if 2 < len(x) <= 40 and not x.isdigit()][:6]
    P = []
    for la, lo, nom, cap, fee in parks:
        if abs(la - c[0]) > .02 or abs(lo - c[1]) > .03:
            continue
        d = km(c, (la, lo))
        if d < R_PARK:
            P.append([nom, cap, fee, round(d * 1000 / 10) * 10])
    P.sort(key=lambda p: (-p[1], p[3]))
    P = [p for p in P if p[1] >= 20 or (p[0] and not p[1])]
    if P:
        o['p'] = P[:3]
    if o:
        OUT[s[0]] = o

js = ('/* Accès aux stations : car depuis une gare, arrêt, parkings, navettes (écrit par outils/venir.py). © contributeurs OpenStreetMap (ODbL). */\n'
      'window.VENIR=' + json.dumps(OUT, ensure_ascii=False, separators=(',', ':')) + ';\n')
open(os.path.join(RACINE, 'venir.js'), 'w', encoding='utf-8').write(js)
print(f"venir.js : {len(OUT)} stations sur {len(S)}, {len(js) // 1024} Ko")
for s in S:
    o = OUT.get(s[0], {})
    print(f"  {s[0]:30s} {('gare ' + o['t'][0]) if 't' in o else ''} car:{';'.join(g[0] + ' ' + ','.join(g[1]) for g in o.get('g', [])) or '-':55s} park:{len(o.get('p', []))} nav:{','.join(o.get('n', []))}")
