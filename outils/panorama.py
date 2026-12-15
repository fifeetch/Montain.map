"""Panorama des crêtes depuis les tuiles d'altitude (terrarium z11).
Usage : TUILES=<dossier des tuiles z11> python3 outils/panorama.py savoie 7laux (vues dans VIEWS). Écrit panoramas/<vue>.jpg et panoramas/<vue>.json (lignes de crête + sommets visibles)."""
import math, json, os, re, sys, numpy as np
from PIL import Image, ImageFilter

Z = 11; X0, X1, Y0, Y1 = 1055, 1065, 726, 738
TILES = os.environ.get('TUILES', 'tuiles-z11')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load():
    W = (X1 - X0 + 1) * 256; H = (Y1 - Y0 + 1) * 256
    m = np.zeros((H, W), np.float32)
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            a = np.asarray(Image.open(f'{TILES}/{Z}_{x}_{y}.png').convert('RGB'), np.float32)
            m[(y - Y0) * 256:(y - Y0 + 1) * 256, (x - X0) * 256:(x - X0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return m

def px(lon, lat):
    n = 2 ** Z * 256
    x = (lon + 180) / 360 * n - X0 * 256
    r = np.radians(lat)
    y = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * n - Y0 * 256
    return x, y

HM = load()
def blur(a):
    b=np.pad(a,1,mode='edge');return (b[:-2,:-2]+2*b[:-2,1:-1]+b[:-2,2:]+2*b[1:-1,:-2]+4*b[1:-1,1:-1]+2*b[1:-1,2:]+b[2:,:-2]+2*b[2:,1:-1]+b[2:,2:])/16
HMs = blur(HM)
# ---------- couleurs du sol (hiver, soleil du sud-ouest) ----------
cell = 40075016 / (256 * 2 ** Z) * math.cos(math.radians(45.5))
gy, gx = np.gradient(HMs, cell)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
def colors(sun_az, sun_el):
    sa, se = math.radians(sun_az), math.radians(sun_el)
    L = np.array([math.sin(sa) * math.cos(se), math.cos(sa) * math.cos(se), math.sin(se)])
    nx, ny, nz = -gx, gy, np.ones_like(gx)  # y image vers le sud
    nn = np.sqrt(nx * nx + ny * ny + 1)
    lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nn, 0, 1)
    rng = np.random.default_rng(3)
    noise = np.asarray(Image.fromarray((rng.random(HM.shape) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32)
    noise = (noise - noise.mean()) / (noise.std() + 1e-6) * 0.18 + 0.5
    h = HM
    snow_lit = np.array([252, 253, 255.]); snow_sh = np.array([132, 160, 196.])
    rock_lit = np.array([168, 166, 170.]); rock_sh = np.array([74, 84, 104.])
    forest = np.array([46, 62, 64.]); forest_sh = np.array([28, 38, 48.])
    field = np.array([206, 202, 188.]); field_sh = np.array([120, 126, 136.])
    lap = (np.roll(HMs, 1, 0) + np.roll(HMs, -1, 0) + np.roll(HMs, 1, 1) + np.roll(HMs, -1, 1) - 4 * HMs) / cell
    lap = np.asarray(Image.fromarray(lap.astype(np.float32)).resize((lap.shape[1] // 2, lap.shape[0] // 2)).resize((lap.shape[1], lap.shape[0])))
    ao = np.clip(1 - lap * 2.2, 0.55, 1.12)
    t = np.clip(lam * ao, 0, 1)[..., None] ** 1.15
    snow = snow_sh + (snow_lit - snow_sh) * t
    rock = rock_sh + (rock_lit - rock_sh) * t
    fo = forest_sh + (forest - forest_sh) * t
    fi = field_sh + (field - field_sh) * t
    c = snow.copy()
    low = np.clip((900 - h) / 400, 0, 1)[..., None]            # fonds de vallée sans neige
    c = c * (1 - low) + fi * low
    fmask = ((h > 450) & (h < 1950) & (slope < 40) & (slope > 4)).astype(np.float32)
    fmask *= np.clip((1950 - h) / 250, 0, 1) * np.clip((noise - 0.42 - 0.2 * np.clip((h - 1500) / 450, 0, 1)) * 8, 0, 1)
    fmask = fmask[..., None]
    c = c * (1 - fmask * 0.92) + fo * fmask * 0.92
    rmask = np.clip((slope - 36) / 12, 0, 1)[..., None] * np.clip((h - 800) / 400, 0, 1)[..., None]
    c = c * (1 - rmask * 0.85) + rock * rmask * 0.85
    return c

def bil(img, x, y):
    x = np.clip(x, 0, img.shape[1] - 2); y = np.clip(y, 0, img.shape[0] - 2)
    x0 = x.astype(int); y0 = y.astype(int); fx = x - x0; fy = y - y0
    if img.ndim == 3: fx = fx[..., None]; fy = fy[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

def render(v):
    global VEX
    VEX = v.get('vex', 1.0)
    W, H = v['w'], v['h']
    lon_c, lat_c, alt = v['cam']; head = v['heading']; fov = math.radians(v['fov'])
    COL = colors(*v.get('sun', (215, 28)))
    f = W / 2 / math.tan(fov / 2); hz = H * v['horizon']
    img = np.zeros((H, W, 3), np.float32); depth = np.full((H, W), np.inf, np.float32)
    top = np.array(v.get('sky_top', [92, 140, 200.])); bot = np.array(v.get('sky_bot', [222, 234, 246.]))
    yy = np.linspace(0, 1, H)[:, None]
    sky = top + (bot - top) * np.clip(yy / max(v['horizon'], .05), 0, 1) ** 0.7
    img[:] = sky[:, None, :]
    haze = np.array(v.get('haze', [214, 226, 240.]))
    ang = math.radians(head) + (np.arange(W) + .5 - W / 2) / f      # approx petit angle -> rectilinéaire
    ang = math.radians(head) + np.arctan((np.arange(W) + .5 - W / 2) / f)
    cosd = np.cos(ang - math.radians(head))
    ybuf = np.full(W, H, np.int32)
    bands = list(v.get('bands', [5, 10, 18, 30, 50, 80, 160]))
    snaps = []
    kx = 111320 * math.cos(math.radians(lat_c)); ky = 110540
    d = v.get('near', 300.)
    while d < v.get('far', 140000.):
        e = d * np.sin(ang); n = d * np.cos(ang)
        lon = lon_c + e / kx; lat = lat_c + n / ky
        X, Y = px(lon, lat)
        h = bil(HMs, X, Y) * VEX - d * d / (2 * 6371000) * 0.87
        dp = d * cosd
        ys = np.floor(hz - (h - alt) / dp * f).astype(np.int32)
        col = bil(COL, X, Y)
        a = 1 - math.exp(-d / v.get('haze_km', 55) / 1000)
        col = col * (1 - a) + haze * a
        upd = np.nonzero(ys < ybuf)[0]
        for c in upd:
            y0 = max(ys[c], 0)
            if y0 < ybuf[c]:
                img[y0:ybuf[c], c] = col[c]; depth[y0:ybuf[c], c] = d
            ybuf[c] = max(ys[c], 0)
        while bands and d >= bands[0] * 1000:
            snaps.append((bands.pop(0), ybuf.copy()))
        d += 15 + d * 0.0035
    snaps.append((999, ybuf.copy()))
    global SNAPS
    SNAPS = snaps
    # étiquettes
    def proj(lon, lat, h):
        e = (lon - lon_c) * kx; n = (lat - lat_c) * ky
        d = math.hypot(e, n); a = math.atan2(e, n) - math.radians(head)
        a = (a + math.pi) % (2 * math.pi) - math.pi
        if abs(a) > fov / 2 or d < 500: return None
        x = W / 2 + f * math.tan(a); dp = d * math.cos(a)
        y = hz - (h * VEX - d * d / (2 * 6371000) * 0.87 - alt) / dp * f
        xi, yi = int(x), int(y) + 3
        if not (0 <= xi < W and 0 <= yi < H): return None
        vis = depth[yi, xi] > d * 0.93 or abs(depth[yi, xi] - d) < d * 0.07
        return x, y, d, bool(vis)
    labels = []
    peaks = [(n, la, lo, al) for n, la, lo, al in json.loads(re.search(r'SOM=(\[.*?\]\])', open(f'{REPO}/data.js').read()).group(1))]
    ro = open(f'{REPO}/rando-savoie.js').read()
    m = re.search(r'som:(\[\[.*?\]\])', ro)
    if m:
        for n, al, lo, la in json.loads(m.group(1)): peaks.append((n, la, lo, al))
    seen = set()
    for n, la, lo, al in peaks:
        if n in seen or al < v.get('min_peak', 2300): continue
        p = proj(lo, la, al)
        if p and p[3]: seen.add(n); labels.append({'k': 'peak', 'name': n, 'alt': al, 'x': round(p[0] / W * 100, 2), 'y': round(p[1] / H * 100, 2), 'd': round(p[2] / 1000, 1)})
    st = re.search(r'const S=(\[.*?\]\]);', open(f'{REPO}/data.js').read(), re.S)
    if st:
        for s in json.loads(st.group(1)):
            p = proj(s[2], s[1], bil(HMs, *[np.array([q]) for q in px(s[2], s[1])])[0] + 30)
            if p and p[3]: labels.append({'k': 'station', 'name': s[0], 'dom': s[7], 'x': round(p[0] / W * 100, 2), 'y': round(p[1] / H * 100, 2), 'd': round(p[2] / 1000, 1)})
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(2, 60, 2))
    return out, labels

VIEWS = {
 # 3 Vallées vues du nord (au-dessus de Bozel), comme le plan papier
 '3vallees': dict(w=780, h=1000, cam=(6.58, 45.68, 6500), heading=182, fov=44, horizon=0.28, near=3000, far=130000, min_peak=2700, vex=1.6, bands=[6, 12, 20, 32, 50, 80, 160]),
 # Tout l'arc savoyard vu depuis le Revard, vers l'est
 'savoie': dict(w=780, h=1000, cam=(5.93, 45.62, 5200), heading=106, fov=46, horizon=0.30, near=3000, far=170000, min_peak=3300, haze_km=85, vex=1.6, bands=[6, 12, 20, 32, 50, 80, 160]),
 # Belledonne / 7 Laux vus de la Chartreuse
 '7laux': dict(w=780, h=1000, cam=(5.70, 45.31, 4800), heading=112, fov=44, horizon=0.30, near=3000, far=130000, min_peak=2400, vex=1.6, bands=[6, 12, 20, 32, 50, 80, 160]),
 # Grand Massif vu du nord-ouest (au-dessus du Môle), Mont-Blanc derrière
 'grandmassif': dict(w=780, h=1000, cam=(6.45, 46.13, 4600), heading=128, fov=44, horizon=0.30, near=3000, far=130000, min_peak=2500, vex=1.6, bands=[6, 12, 20, 32, 50, 80, 160]),
 # Massif du Mont Blanc vu de Combloux (accueil, déc. 2026) : rendu avec des tuiles z12 (Z=12; X0,X1,Y0,Y1 = 2116,2131,1451,1466),
 # cap calculé vers le sommet (≈ 114°), bandes resserrées ; affiche : outils/panorama_affiche.py ne fait pas le style « or », voir CLAUDE.md
 'montblanc': dict(w=780, h=1000, cam=(6.58, 45.92, 2700), heading=114, fov=34, horizon=0.42, near=4000, far=120000, min_peak=3200, vex=1.2, haze_km=70, bands=[6, 9, 12, 15, 18, 21, 25, 32, 160]),
 # Sybelles vues du nord-ouest
 'sybelles': dict(w=780, h=1000, cam=(6.03, 45.43, 5200), heading=138, fov=44, horizon=0.30, near=3000, far=130000, min_peak=2500, vex=1.6, bands=[6, 12, 20, 32, 50, 80, 160]),
}
if __name__ == '__main__':
    for name in sys.argv[1:]:
        im, lab = render(VIEWS[name])
        im.save(f'panoramas/{name}.jpg', quality=86)
        v = VIEWS[name]
        json.dump({'w': v['w'], 'h': v['h'], 'labels': lab, 'layers': [[b, [int(q) for q in y]] for b, y in SNAPS]}, open(f'panoramas/{name}.json', 'w'), ensure_ascii=False)
        print(name, len(lab), [l['name'] for l in lab][:30])
