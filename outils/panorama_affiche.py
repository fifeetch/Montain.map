"""Transforme les lignes de crête calculées par panorama.py (panoramas/<vue>.json) en affiche SVG en couches.
Usage : python3 outils/panorama_affiche.py savoie:aube 7laux:aube  (lancé depuis le dossier panoramas/)"""
import json,sys
PAL={
 'aube':dict(sky=['#34557f','#c98f97','#f4cdb8'],layers=['#f0c9c0','#d9a9ad','#b68a9b','#8d6d8a','#61557a','#3d3f63','#262c4a','#171d33']),
 'jour':dict(sky=['#4f86c6','#a9cbea','#eaf3fb'],layers=['#e4edf6','#cddcec','#aec5de','#8aa9cb','#6588b3','#456996','#2d4c75','#1b3354']),
}
def svg(name,pal,W=390):
    j=json.load(open(name+'.json'));w,h=j['w'],j['h'];sx=W/w;H=round(h*sx)
    P=PAL[pal];L=j['layers'][::-1]
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["sky"][0]}"/><stop offset=".6" stop-color="{P["sky"][1]}"/><stop offset="1" stop-color="{P["sky"][2]}"/></linearGradient></defs><rect width="{W}" height="{H}" fill="url(#s)"/>']
    n=len(L);cols=P['layers'][-n:] if n<=len(P['layers']) else P['layers']
    for i,(b,ys) in enumerate(L):
        pts=[(x*sx,y*sx) for x,y in enumerate(ys)][::2]+[(w*sx,ys[-1]*sx)]
        d='M0 %d '%H+' '.join('L%.1f %.1f'%p for p in pts)+' L%d %d Z'%(W,H)
        out.append(f'<path d="{d}" fill="{cols[i]}"/>')
    out.append('</svg>');open(f'{name}-{pal}.svg','w').write(''.join(out));return H
for a in sys.argv[1:]:
    n,p=a.split(':');print(a,svg(n,p))
