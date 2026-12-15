"""Affiche « Alpenglow » du panorama de l'accueil (accueil/montblanc-or.svg) : couches de crêtes avec brume, étoiles,
halo du soleil en haut à droite (le soleil lui-même est le bouton Réglages de l'appli, dessiné en HTML) et liseré clair sur les crêtes.
Usage : python3 outils/panorama_or.py panoramas/montblanc.json accueil/montblanc-or.svg
(le JSON vient de outils/panorama.py, vue 'montblanc')."""
import json, random, sys

def hx(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def mix(a, b, t):
    A, B = hx(a), hx(b); return '#%02x%02x%02x' % tuple(round(A[i] + (B[i] - A[i]) * t) for i in range(3))
def ramp(stops, n):
    out = []
    for i in range(n):
        t = i / max(n - 1, 1) * (len(stops) - 1); a = min(int(t), len(stops) - 2); out.append(mix(stops[a], stops[a + 1], t - a))
    return out

SKY = [(0, '#0d1326'), (.2, '#1f2a52'), (.34, '#5a4a7a'), (.43, '#d98b6a'), (.5, '#ffc46b'), (1, '#ffc46b')]
LAYERS = ['#ffe2b0', '#e8a77f', '#a9707a', '#6c5277', '#463e66', '#2b2d4f', '#1d2240', '#171d33']
HAZE, SUN, RIM = '#d58c7a', (346, 46, 230, '#ffc46b'), '#ffe3a3'

def main(src, dst, W=390, step=3, stars=55, mist=.55):
    j = json.load(open(src)); w, h = j['w'], j['h']; sx = W / w; H = round(h * sx)
    L, seen = [], set()
    for _, ys in j['layers']:
        if tuple(ys) not in seen: seen.add(tuple(ys)); L.append(ys)
    L = L[::-1]  # du plus loin au plus proche
    pts = lambda ys: [(x * sx, y * sx) for x, y in enumerate(ys)][::step] + [(w * sx, ys[-1] * sx)]
    cols = ramp(LAYERS, len(L))
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>',
         '<linearGradient id="sk" x1="0" y1="0" x2="0" y2="1">' + ''.join(f'<stop offset="{a}" stop-color="{c}"/>' for a, c in SKY) + '</linearGradient>',
         f'<radialGradient id="sun" cx="{SUN[0]}" cy="{SUN[1]}" r="{SUN[2]}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{SUN[3]}" stop-opacity=".95"/><stop offset=".25" stop-color="{SUN[3]}" stop-opacity=".45"/><stop offset="1" stop-color="{SUN[3]}" stop-opacity="0"/></radialGradient>']
    for i, ys in enumerate(L):
        top, bot = min(ys) * sx, max(ys) * sx + 70
        o.append(f'<linearGradient id="g{i}" gradientUnits="userSpaceOnUse" x1="0" y1="{top:.0f}" x2="0" y2="{bot:.0f}"><stop offset="0" stop-color="{cols[i]}"/><stop offset="1" stop-color="{mix(cols[i], HAZE, mist * (1 - i / len(L)) ** .7)}"/></linearGradient>')
    o.append(f'</defs><rect width="{W}" height="{H}" fill="url(#sk)"/>')
    r = random.Random(7)
    for _ in range(stars):
        x, y = r.uniform(0, W), r.uniform(0, H * .2)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r.choice([.5, .6, .8, 1.1]):.1f}" fill="#fff" opacity="{r.uniform(.25, .8) * (1 - y / (H * .22)):.2f}"/>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#sun)"/>')
    for i, ys in enumerate(L):
        p = pts(ys)
        o.append(f'<path d="M0 {H} ' + ' '.join('L%.1f %.1f' % q for q in p) + f' L{W} {H} Z" fill="url(#g{i})"/>')
        if i < 2: o.append(f'<path d="M' + ' L'.join('%.1f %.1f' % q for q in p) + f'" fill="none" stroke="{RIM}" stroke-width="{1.1 if i == 0 else .7}" stroke-opacity="{.9 if i == 0 else .45}" stroke-linejoin="round"/>')
    o.append('</svg>'); open(dst, 'w').write(''.join(o)); print(dst, len(''.join(o)) // 1024, 'Ko')

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
