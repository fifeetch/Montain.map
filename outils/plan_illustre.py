"""Plan des pistes « illustré » d'un domaine : vue de face depuis la vallée, peinte à partir du relief réel.
Ne copie aucun plan officiel : tout est calculé depuis les altitudes (AWS Terrain Tiles) et OpenStreetMap.

Usage : TUILES=<cache tuiles> python3 outils/plan_illustre.py <id domaine> <osm.json> [largeur]
  <osm.json> : lieux, sommets, lacs, forêts, routes, bâtiments autour du domaine (extrait d'un fichier .osm.pbf).
Écrit plans/<id>-illustre.jpg (l'image peinte) et plans/<id>-illustre.json (pistes, remontées et noms projetés
sur l'image, avec les parties cachées derrière le relief retirées), utilisés par l'appli pour dessiner par-dessus.

Rendu « voxel » colonne par colonne (comme outils/panorama.py) : pour chaque colonne d'image, on avance dans le
paysage du plus proche au plus lointain ; chaque ligne d'écran prend la couleur du premier point du sol qui la couvre."""
import sys, os, re, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import relief_hd as R

# ---------- réglages par domaine ----------
VUES = {
 '7laux': dict(cible=(6.03, 45.262), cap=170, dist=8800, cible_y=0.55, plongee=33, fov=44, vex=1.35,
               coeur=(5.96, 6.10, 45.30, 45.215), proche=(5.86, 6.20, 45.36, 45.13), loin=(5.70, 6.60, 45.50, 44.95), soleil=(80, 30)),
 'tignes': dict(cible=(6.955, 45.455), cap=220, dist=20000, cible_y=0.55, plongee=45, fov=50, vex=1.3, brume=15000, flou_foret=1.0, pas=0.4,
               coeur=(6.85, 7.08, 45.52, 45.40), proche=(6.70, 7.20, 45.60, 45.32), loin=(6.40, 7.50, 45.85, 45.05), soleil=(80, 30),
               lieux=['Tignes le Lac', 'le Lavachet', 'Val Claret', 'Tignes 1800', 'les Boisses', 'Tignes les Brevières', 'La Daille', "Val-d'Isère", 'Le Fornet'],
               lieux_plus=[('Tignes le Lac', 'village', 6.90759, 45.46973), ('le Lavachet', 'hamlet', 6.91342, 45.47084), ('Val Claret', 'hamlet', 6.9015, 45.4555)]),
 'paradiski': dict(cible=(6.75, 45.548), cap=155, dist=24000, cible_y=0.55, plongee=38, fov=52, vex=1.3, brume=21000, flou_foret=1.0, pas=0.3,
               lieux=['Arc 1600', 'Arc 1800', 'Arc 1950', 'Arc 2000', 'Bourg-Saint-Maurice', 'Villaroger', 'Peisey-Nancroix', 'Plan Peisey', 'Vallandry',
                      'Montchavin', 'Les Coches', 'Plagne Montalbert', 'Plagne 1800', 'Plagne Centre', 'Aime 2000', 'Plagne Villages', 'Plagne Soleil',
                      'Belle Plagne', 'Champagny-en-Vanoise', 'Aime'],
               coeur=(6.62, 6.89, 45.625, 45.445), proche=(6.50, 7.00, 45.70, 45.38), loin=(6.20, 7.30, 45.95, 45.10), soleil=(80, 30)),
}

def lire_domaine(did):
    t = open(f'pistes-{did}.js', encoding='utf-8').read()
    def arr(k):
        i = t.find(k + ':['); j = i + len(k) + 1; dep = 0
        for n in range(j, len(t)):
            c = t[n]
            if c == '[': dep += 1
            elif c == ']':
                dep -= 1
                if dep == 0: return json.loads(t[j:n + 1])
    def dec(a):
        lo, la = a[0], a[1]; out = [(lo / 1e5, la / 1e5)]
        for i in range(2, len(a), 2): lo += a[i]; la += a[i + 1]; out.append((lo / 1e5, la / 1e5))
        return out
    P = [dict(n=p[0], num=p[1], c=p[2], len=p[3], den=p[4], tr=dec(p[5])) for p in arr('pistes')]
    L = [dict(n=r[0], t=r[1], a0=r[2], a1=r[3], len=r[4], tr=dec(r[5])) for r in arr('remontees')]
    nom = re.search(r'nom:"([^"]+)"', t).group(1)
    return nom, P, L

class Mosaique:
    """Altitudes d'une zone (tuiles terrarium), en coordonnées pixel Mercator du zoom z."""
    def __init__(s, z, box, lisse=0):
        lon0, lon1, lat0, lat1 = box
        s.z = z; s.M, s.ox, s.oy = R.mosaic(z, lon0, lon1, lat0, lat1); s.n = 2 ** z * 256
        s.M = np.maximum(s.M, 0)
        if lisse: s.M = flou(s.M, lisse)      # les tuiles fines sont en « marches » (source ~30 m) : on lisse
    def px(s, lon, lat):
        x = (np.asarray(lon) + 180) / 360 * s.n - s.ox
        r = np.radians(lat); y = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * s.n - s.oy
        return x, y
    def dedans(s, x, y, marge=4):
        return (x >= marge) & (y >= marge) & (x < s.M.shape[1] - marge) & (y < s.M.shape[0] - marge)
    def lonlat(s, x, y):
        lon = (x + s.ox) / s.n * 360 - 180
        lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (y + s.oy) / s.n))))
        return lon, lat

def bil(img, x, y):
    x = np.clip(x, 0, img.shape[1] - 2); y = np.clip(y, 0, img.shape[0] - 2)
    x0 = x.astype(np.int32); y0 = y.astype(np.int32); fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    if img.ndim == 3: fx = fx[..., None]; fy = fy[..., None]
    return img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy

def flou(a, r):
    """Flou gaussien séparable (numpy seul)."""
    a = np.asarray(a, np.float32); n = max(1, int(math.ceil(r * 3)))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2); k = (k / k.sum()).astype(np.float32)
    for ax in (0, 1):
        p = np.pad(a, [(n, n) if i == ax else (0, 0) for i in range(2)], mode='edge'); o = np.zeros_like(a)
        for i, w in enumerate(k):
            o += w * (p[i:i + a.shape[0]] if ax == 0 else p[:, i:i + a.shape[1]])
        a = o
    return a

def raster(m, polys, val, largeur=None):
    """Dessine des polygones (ou des lignes si largeur) en pixels de la mosaïque m dans un masque."""
    im = Image.new('L', (m.M.shape[1], m.M.shape[0]), 0); d = ImageDraw.Draw(im)
    for p in polys:
        if largeur is None:
            outer, inner = p
            xs, ys = m.px([q[0] for q in outer], [q[1] for q in outer]); d.polygon(list(zip(xs, ys)), fill=val)
            for h in inner:
                if len(h) > 2:
                    xs, ys = m.px([q[0] for q in h], [q[1] for q in h]); d.polygon(list(zip(xs, ys)), fill=0)
        else:
            xs, ys = m.px([q[0] for q in p], [q[1] for q in p]); d.line(list(zip(xs, ys)), fill=val, width=largeur, joint='curve')
    return np.asarray(im, np.float32) / 255

FLOU_FORET = 0.6   # adoucissement des bords de forêt (pixels de mosaïque) ; réglage « flou_foret » d'une vue

def couleurs(m, sun, foret=None, eau=None, route=None, seed=1):
    """Couleur « peinte » du sol : neige à ombres bleues, roche, forêt (fond sous les arbres), lacs gelés."""
    cell = 40075016 / m.n * math.cos(math.radians(45.3))
    H = flou(m.M, 0.8); gy, gx = np.gradient(H, cell)
    pente = np.degrees(np.arctan(np.hypot(gx, gy)))
    sa, se = math.radians(sun[0]), math.radians(sun[1])
    L = (math.sin(sa) * math.cos(se), math.cos(sa) * math.cos(se), math.sin(se))
    nn = np.sqrt(gx * gx + gy * gy + 1)
    lam = np.clip((-gx * L[0] + gy * L[1] + L[2]) / nn, 0, 1)          # image : y vers le sud
    lap = (np.roll(H, 1, 0) + np.roll(H, -1, 0) + np.roll(H, 1, 1) + np.roll(H, -1, 1) - 4 * H) / cell
    ao = np.clip(1 - flou(lap, 2.5) * 4.2, 0.5, 1.2)
    t = np.clip(lam * ao * 1.08, 0, 1)[..., None]
    rng = np.random.default_rng(seed)
    bruit = flou(rng.random(m.M.shape) * 2 - 1, 1.2)[..., None] * 0.9
    neige = np.array([112, 140, 192.]) + (np.array([255, 255, 255.]) - np.array([112, 140, 192.])) * t ** 1.05
    roche = np.array([82, 88, 110.]) + (np.array([184, 176, 170.]) - np.array([82, 88, 110.])) * t
    roche = roche + bruit * 22
    sol = np.array([116, 128, 112.]) + (np.array([204, 206, 186.]) - np.array([116, 128, 112.])) * t
    fond_foret = np.array([30, 52, 52.]) + (np.array([62, 92, 80.]) - np.array([30, 52, 52.])) * t
    h = m.M[..., None]
    c = neige.copy()
    bas = np.clip((850 - h) / 300, 0, 1)                    # fonds de vallée sans neige
    c = c * (1 - bas) + sol * bas
    if foret is None:
        foret = ((m.M > 500) & (m.M < 1850) & (pente < 40)).astype(np.float32) * np.clip((1850 - m.M) / 200, 0, 1)
    fo = flou(foret, FLOU_FORET)[..., None] * 0.9
    c = c * (1 - fo) + fond_foret * fo
    rk = (np.clip((pente - 34) / 12, 0, 1) * np.clip((m.M - 900) / 300, 0, 1))[..., None]
    rk = rk * np.clip(0.75 + bruit * 0.6, 0, 1)
    c = c * (1 - rk) + roche * rk
    if eau is not None:
        e = eau[..., None]; glace = np.array([196, 214, 236.]) * (0.86 + 0.14 * t)
        c = c * (1 - e) + glace * e
    if route is not None:
        r = route[..., None] * 0.5; c = c * (1 - r) + np.array([150, 158, 176.]) * r
    return np.clip(c, 0, 255).astype(np.float32), foret, pente

def rdp(pts, eps):
    if len(pts) < 3: return pts
    a = np.array(pts[0]); b = np.array(pts[-1]); ab = b - a; l = np.hypot(*ab) or 1e-9
    d = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / l for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i - 1] > eps: return rdp(pts[:i + 1], eps)[:-1] + rdp(pts[i:], eps)
    return [pts[0], pts[-1]]

def main():
    did = sys.argv[1]; osm = json.load(open(sys.argv[2], encoding='utf-8')); W0 = int(sys.argv[3]) if len(sys.argv) > 3 else 2400
    SS = float(os.environ.get('SS', '1.5')); W = int(W0 * SS)   # calcul en plus grand puis réduction (lissage des crêtes)
    v = dict(VUES[did], **json.loads(os.environ.get('VUE', '{}'))); Hh = int(W * 2 / 3)   # VUE='{"cap":170}' pour essayer
    nom, PIST, LIFT = lire_domaine(did)
    osm['place'] = osm['place'] + [list(p) for p in v.get('lieux_plus', [])]   # lieux absents d'OSM en tant que « place » (ex. Val Claret)
    global FLOU_FORET; FLOU_FORET = v.get('flou_foret', 0.6)
    global DOM_BBOX; DOM_BBOX = json.loads(re.search(r'bbox:(\[[^\]]*\])', open(f'pistes-{did}.js', encoding='utf-8').read()).group(1))
    core = Mosaique(14, v['coeur'], 2.2); near = Mosaique(13, v['proche'], 2.0); far = Mosaique(11, v['loin'], 0.9)
    # masques OSM sur la mosaïque fine
    foret = raster(near, [(f[1], f[2]) for f in osm['forest']], 255)
    couloirs = raster(near, [p['tr'] for p in PIST], 255, largeur=3) + raster(near, [l['tr'] for l in LIFT], 255, largeur=2)
    foret = foret * (1 - np.clip(couloirs, 0, 1))
    eau = raster(near, [(w[1], w[2]) for w in osm['water']], 255)
    route = raster(near, [r[2] for r in osm['road'] if r[0] in ('primary', 'secondary', 'tertiary', 'unclassified')], 255, largeur=1)
    Cn, Fn, _ = couleurs(near, v['soleil'], foret, eau, route)
    fo14 = raster(core, [(f[1], f[2]) for f in osm['forest']], 255) * (1 - np.clip(raster(core, [p['tr'] for p in PIST], 255, largeur=5) + raster(core, [l['tr'] for l in LIFT], 255, largeur=3), 0, 1))
    Cc, Fc, _ = couleurs(core, v['soleil'], fo14, raster(core, [(w[1], w[2]) for w in osm['water']], 255),
                         raster(core, [r[2] for r in osm['road'] if r[0] in ('primary', 'secondary', 'tertiary', 'unclassified')], 255, largeur=2))
    Cf, Ff, _ = couleurs(far, v['soleil'], seed=2)
    # caméra
    lonc, latc = v['cible']; kx = 111320 * math.cos(math.radians(latc)); ky = 111320
    cap = math.radians(v['cap']); D = v['dist']
    cx_, cy_ = near.px(lonc, latc); ht = float(bil(near.M, np.array([cx_]), np.array([cy_]))[0])
    cam_e, cam_n = -D * math.sin(cap), -D * math.cos(cap)
    cam_lon = lonc + cam_e / kx; cam_lat = latc + cam_n / ky
    VEX = v['vex']; f = W / 2 / math.tan(math.radians(v['fov']) / 2)
    # plongée : angle sous l'horizon vers la cible ; la cible tombe à cible_y de la hauteur d'image
    pl = math.tan(math.radians(v['plongee'])); alt = ht * VEX + D * pl; hz = Hh * v['cible_y'] - pl * f
    print(f'{nom} : caméra {cam_lon:.4f} {cam_lat:.4f} alt {alt:.0f} m (cible {ht:.0f} m)')
    col = np.arange(W) + 0.5 - W / 2
    ang = cap + np.arctan(col / f); cosd = np.cos(ang - cap)
    # pas de marche : fins de près, plus larges au loin
    ds = []; d = 400.
    pas = v.get('pas', 1)   # < 1 : pas plus fin (grand domaine vu de loin : sinon bords en escalier)
    while d < 70000: ds.append(d); d += (4 + d * 0.0022) * (pas if d > 8000 else 1)
    ds = np.array(ds, np.float32); K = len(ds)
    YS = np.empty((K, W), np.float32); CO = np.empty((K, W, 3), np.float32); FO = np.zeros((K, W), np.float32)
    LO = np.empty((K, W), np.float32); LA = np.empty((K, W), np.float32)
    haze = np.array([206, 220, 238.], np.float32)
    for k, d in enumerate(ds):
        e = cam_e + d * np.sin(ang); n = cam_n + d * np.cos(ang)
        lon = lonc + e / kx; lat = latc + n / ky
        h = np.empty(W, np.float32); c = np.empty((W, 3), np.float32); fo = np.zeros(W, np.float32)
        X4, Y4 = core.px(lon, lat); o4 = core.dedans(X4, Y4, 8)
        if o4.any():
            h[o4] = bil(core.M, X4[o4], Y4[o4]); c[o4] = bil(Cc, X4[o4], Y4[o4]); fo[o4] = bil(Fc, X4[o4], Y4[o4])
        x, y = near.px(lon, lat); ok = near.dedans(x, y) & ~o4
        if ok.any():
            h[ok] = bil(near.M, x[ok], y[ok]); c[ok] = bil(Cn, x[ok], y[ok]); fo[ok] = bil(Fn, x[ok], y[ok])
        ok = ok | o4
        if (~ok).any():
            X, Y = far.px(lon[~ok], lat[~ok]); h[~ok] = bil(far.M, X, Y); c[~ok] = bil(Cf, X, Y)
        dp = d * cosd
        hh = h * VEX - (d * d) / (2 * 6371000) * 0.87
        YS[k] = hz - (hh - alt) / dp * f
        a = 1 - math.exp(-max(0, d - v.get('brume', 6000)) / 42000)   # brume : distance où commence le voile (grand domaine vu de loin : plus loin)
        CO[k] = c * (1 - a) + haze * a; FO[k] = fo; LO[k] = lon; LA[k] = lat
    ymin = np.minimum.accumulate(YS, axis=0)
    rows = np.arange(Hh, dtype=np.float32) + 0.5
    img = np.empty((Hh, W, 3), np.float32); Z = np.full((Hh, W), np.inf, np.float32); KI = np.full((Hh, W), -1, np.int32)
    sky_top = np.array([118, 160, 214.]); sky_bot = np.array([226, 236, 248.])
    tt = np.clip(rows / max(Hh * 0.45, 1), 0, 1)[:, None] ** 0.8
    sky = sky_top + (sky_bot - sky_top) * tt
    for c in range(W):
        k = np.searchsorted(-ymin[:, c], -rows, side='left')
        hit = k < K; kk = np.minimum(k, K - 1)
        # entre deux pas de marche, on mélange les couleurs (sinon des bandes horizontales apparaissent)
        kp = np.maximum(kk - 1, 0); y0 = ymin[kp, c]; y1 = ymin[kk, c]
        cont = hit & (kk > 0) & (YS[kp, c] <= y0 + 0.01) & (y0 - y1 > 1e-3)
        tt2 = np.where(cont, np.clip((y0 - rows) / np.maximum(y0 - y1, 1e-3), 0, 1), 1.0)[:, None]
        colr = CO[kp, c] * (1 - tt2) + CO[kk, c] * tt2
        img[:, c] = np.where(hit[:, None], colr, sky); Z[hit, c] = ds[kk[hit]] * cosd[c]; KI[hit, c] = kk[hit]
    # arêtes : sauts de profondeur -> trait sombre (contours de crêtes, comme à la main)
    Zf = np.where(np.isfinite(Z), Z, 1e9)
    saut = (Zf[:-1] > Zf[1:] * 1.12 + 60)
    edge = np.zeros((Hh, W), np.float32); edge[1:] = saut
    edge = np.clip(flou(edge, 0.7) * 2.2, 0, 1)[..., None]
    img = img * (1 - edge * 0.55) + np.array([40, 52, 84.]) * edge * 0.55
    # ---------- arbres et chalets ----------
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im, 'RGBA')
    def proj(lon, lat, h):
        e = (np.asarray(lon) - lonc) * kx - cam_e; n = (np.asarray(lat) - latc) * ky - cam_n
        a = np.arctan2(e, n) - cap; a = (a + np.pi) % (2 * np.pi) - np.pi
        dist = np.hypot(e, n); dp = dist * np.cos(a)
        sx = W / 2 + np.tan(a) * f; sy = hz - (np.asarray(h) * VEX - dist * dist / (2 * 6371000) * 0.87 - alt) / np.maximum(dp, 1) * f
        return sx, sy, dp
    def alt_sol(lon, lat):
        x, y = core.px(lon, lat); x = np.asarray(x, np.float64); y = np.asarray(y, np.float64)
        X, Y = near.px(lon, lat); out = bil(near.M, np.asarray(X, np.float64), np.asarray(Y, np.float64))
        ok = core.dedans(x, y); out = np.where(ok, bil(core.M, x, y), out); return out
    def visible(sx, sy, dp, tol=1.012, marge=40):
        sx = np.asarray(sx); sy = np.asarray(sy); ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < Hh) & (dp > 0)
        out = np.zeros(sx.shape, bool); i = np.nonzero(ok)[0]
        X = sx[i].astype(int); Y = np.minimum(sy[i].astype(int) + 1, Hh - 1)
        out[i] = dp[i] <= Z[Y, X] * tol + marge
        return out
    rng = np.random.default_rng(7)
    # arbres : points au hasard dans la forêt (fine), projetés, du plus loin au plus proche
    fy, fx = np.nonzero(Fc[::4, ::4] > 0.5); fy = fy * 4 + rng.random(fy.size) * 4; fx = fx * 4 + rng.random(fx.size) * 4
    tlon, tlat = core.lonlat(fx, fy); th = bil(core.M, fx, fy)
    gy, gx = np.nonzero(Fn[::3, ::3] > 0.5); gy = gy * 3 + rng.random(gy.size) * 3; gx = gx * 3 + rng.random(gx.size) * 3
    ulon, ulat = near.lonlat(gx, gy); X4, Y4 = core.px(ulon, ulat); hors = ~core.dedans(X4, Y4, 8)
    tlon = np.concatenate([tlon, ulon[hors]]); tlat = np.concatenate([tlat, ulat[hors]]); th = np.concatenate([th, bil(near.M, gx[hors], gy[hors])])
    sx, sy, dp = proj(tlon, tlat, th)
    ok = visible(sx, sy, dp) & (dp < 16000); o = np.argsort(-dp[ok])
    sx, sy, dp = sx[ok][o], sy[ok][o], dp[ok][o]
    for x, y, d in zip(sx, sy, dp):
        hpx = max(2.2, 17 * f / d * (0.8 + 0.4 * rng.random())); w = hpx * 0.42
        g = int(26 + 14 * rng.random())
        dr.polygon([(x, y - hpx), (x - w, y), (x + w, y)], fill=(g, 52 + g // 2, 50 + g // 3, 255))
        if hpx > 5: dr.polygon([(x, y - hpx), (x + w * 0.15, y - hpx * 0.25), (x + w, y)], fill=(255, 255, 255, 70))
    # chalets
    B = np.array([[b[0], b[1]] for b in osm['bld']], np.float64) if osm['bld'] else np.zeros((0, 2))
    if len(B):
        bh = alt_sol(B[:, 0], B[:, 1]); sx, sy, dp = proj(B[:, 0], B[:, 1], bh)
        ok = visible(sx, sy, dp) & (dp < 14000); o = np.argsort(-dp[ok])
        for x, y, d in zip(sx[ok][o], sy[ok][o], dp[ok][o]):
            s = max(1.6, 11 * f / d); dr.rectangle([x - s * .55, y - s * .55, x + s * .55, y], fill=(128, 84, 58, 255))
            dr.polygon([(x - s * .75, y - s * .5), (x, y - s * 1.05), (x + s * .75, y - s * .5)], fill=(250, 251, 255, 255))
    im = im.resize((W0, int(round(Hh / SS))), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2))
    os.makedirs('plans', exist_ok=True)
    out = os.environ.get('SORTIE', f'plans/{did}-illustre')
    im.save(out + '.jpg', 'JPEG', quality=86, optimize=True, progressive=True)
    # ---------- pistes, remontées et noms projetés ----------
    STAT = [0, 0]
    def ligne(tr, pas=12, offset=0):
        out = []
        for (a, b) in zip(tr[:-1], tr[1:]):
            dist = math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky); n = max(1, int(dist / pas))
            for i in range(n): t = i / n; out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        out.append(tr[-1]); A = np.array(out)
        h = alt_sol(A[:, 0], A[:, 1]) + offset; sx, sy, dp = proj(A[:, 0], A[:, 1], h)
        vis = visible(sx, sy, dp, marge=30); STAT[0] += len(vis); STAT[1] += int(vis.sum())
        segs = []; cur = []
        for x, y, ok in zip(sx, sy, vis):
            if ok: cur.append((round(float(x), 1), round(float(y), 1)))
            elif len(cur) > 1: segs.append(rdp(cur, 0.6)); cur = []
            else: cur = []
        if len(cur) > 1: segs.append(rdp(cur, 0.6))
        return segs
    J = dict(nom=nom, w=W0, h=int(round(Hh / SS)), image=f'{did}-illustre.jpg', pistes=[], remontees=[], sommets=[], lieux=[], lacs=[],
             source='Relief : AWS Terrain Tiles (Mapzen). Pistes, remontées, noms : © contributeurs OpenStreetMap (ODbL), OpenSkiMap.')
    for i, p in enumerate(PIST):
        s = ligne(p['tr'])
        if s: J['pistes'].append(dict(i=i, n=p['n'], num=p['num'], c=p['c'], len=p['len'], den=p['den'], s=s))
    print(f'pistes visibles : {100 * STAT[1] / max(1, STAT[0]):.0f} % de la longueur')
    for i, l in enumerate(LIFT):
        a, b = l['tr'][0], l['tr'][-1]; A = np.array([a, b])
        h = alt_sol(A[:, 0], A[:, 1]) + 8; sx, sy, dp = proj(A[:, 0], A[:, 1], h); vis = visible(sx, sy, dp, marge=80)
        if vis.any() and (0 <= sx).all() and (sx < W).all():
            J['remontees'].append(dict(i=i, n=l['n'], t=l['t'], a0=l['a0'], a1=l['a1'], len=l['len'],
                                       p=[[round(float(sx[0]), 1), round(float(sy[0]), 1)], [round(float(sx[1]), 1), round(float(sy[1]), 1)]], v=[bool(vis[0]), bool(vis[1])]))
    for nm, kind, ele, lo, la in osm['peak']:
        if kind != 'peak' or not ele: continue
        try: e = float(ele.replace(',', '.'))
        except ValueError: continue
        hs = float(alt_sol(np.array([lo]), np.array([la]))[0]); sx, sy, dp = proj(np.array([lo]), np.array([la]), np.array([hs]))
        if visible(sx, sy, dp, tol=1.02, marge=120)[0] and 30 < sy[0] < Hh * 0.8:
            J['sommets'].append(dict(n=nm, alt=int(round(e)), x=round(float(sx[0]), 1), y=round(float(sy[0]), 1), d=round(float(dp[0]))))
    bb = DOM_BBOX
    for nm, kind, lo, la in osm['place']:
        if kind not in ('village', 'hamlet', 'town'): continue
        if v.get('lieux') and nm not in v['lieux']: continue   # grand domaine : seulement les stations et grands villages choisis
        hs = float(alt_sol(np.array([lo]), np.array([la]))[0]); sx, sy, dp = proj(np.array([lo]), np.array([la]), np.array([hs]))
        vu = bool(visible(sx, sy, dp, marge=150)[0]); station = bool(v.get('lieux')) or bb[0] - .012 <= lo <= bb[2] + .012 and bb[1] - .012 <= la <= bb[3] + .012
        if (vu or station) and 0 <= sx[0] < W and 0 <= sy[0] < Hh:
            J['lieux'].append(dict(n=nm, x=round(float(sx[0]), 1), y=round(float(sy[0]), 1), d=round(float(dp[0])), alt=int(hs), station=station, cache=not vu))
    for w in osm['water']:
        if not w[0] or not w[0].lower().startswith(('lac', 'étang', 'les trois')): continue
        A = np.array(w[1]); lo, la = A[:, 0].mean(), A[:, 1].mean()
        hs = float(alt_sol(np.array([lo]), np.array([la]))[0]); sx, sy, dp = proj(np.array([lo]), np.array([la]), np.array([hs]))
        if visible(sx, sy, dp, marge=60)[0]:
            J['lacs'].append(dict(n=w[0], x=round(float(sx[0]), 1), y=round(float(sy[0]), 1), d=round(float(dp[0]))))
    k = 1 / SS; r1 = lambda v: round(v * k, 1)
    for p in J['pistes']: p['s'] = [[[r1(x), r1(y)] for x, y in s] for s in p['s']]
    for l in J['remontees']: l['p'] = [[r1(x), r1(y)] for x, y in l['p']]
    for g in ('sommets', 'lieux', 'lacs'):
        for o in J[g]: o['x'] = r1(o['x']); o['y'] = r1(o['y'])
    json.dump(J, open(out + '.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # même contenu en .js pour l'appli (lisible aussi en ouvrant index.html par double-clic, sans serveur)
    with open(out + '.js', 'w', encoding='utf-8') as fj:
        fj.write(f'(window.ILLU_DATA=window.ILLU_DATA||{{}})[{json.dumps(did)}]=' + json.dumps(J, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('image', W, 'x', Hh, os.path.getsize(out + '.jpg') // 1000, 'Ko ;', len(J['pistes']), 'pistes,', len(J['remontees']),
          'remontées,', len(J['sommets']), 'sommets,', len(J['lieux']), 'lieux,', len(J['lacs']), 'lacs visibles')

if __name__ == '__main__':
    main()
