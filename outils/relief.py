"""Construit relief.js à partir des tuiles AWS Terrain Tiles (terrarium) téléchargées par outils/telecharger_relief.py.
Usage : python3 outils/relief.py <dossier_tuiles> relief.js"""
import math,sys,base64,numpy as np
from PIL import Image
T=sys.argv[1];OUT=sys.argv[2]
cache={}
def tile(z,x,y):
    k=(z,x,y)
    if k not in cache:
        a=np.asarray(Image.open(f"{T}/{z}_{x}_{y}.png").convert("RGB")).astype(np.float64)
        cache[k]=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    return cache[k]
def elev(z,lon,lat):
    n=2**z;fx=(lon+180)/360*n*256;r=math.radians(lat);fy=(1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n*256
    fx-=.5;fy-=.5;x0=math.floor(fx);y0=math.floor(fy);dx=fx-x0;dy=fy-y0
    def px(X,Y):return tile(z,X//256,Y//256)[Y%256,X%256]
    return (px(x0,y0)*(1-dx)*(1-dy)+px(x0+1,y0)*dx*(1-dy)+px(x0,y0+1)*(1-dx)*dy+px(x0+1,y0+1)*dx*dy)
def grid(z,lon0,lon1,lat0,lat1,nx,ny):
    g=np.zeros((ny,nx),np.uint16)
    for j in range(ny):
        la=lat0-(lat0-lat1)*j/(ny-1)
        for i in range(nx):
            lo=lon0+(lon1-lon0)*i/(nx-1)
            g[j,i]=max(0,min(65535,round(elev(z,lo,la))))
    return g
def enc(g):return base64.b64encode(g.astype('<u2').tobytes()).decode()
m=grid(10,4.65,7.30,46.52,44.62,512,524)
f=grid(12,6.44,6.74,45.48,45.22,320,394)
print('main',m.min(),m.max(),'fine',f.min(),f.max())
with open(OUT,'w') as o:
    o.write("/* Relief (altitudes en mètres, Uint16 little-endian en base64).\n   Source : AWS Terrain Tiles (Mapzen terrarium), d'après SRTM, GMTED, etc. Voir https://github.com/tilezen/joerd/blob/master/docs/attribution.md */\n")
    o.write(f'window.RELIEF={{lon0:4.65,lon1:7.30,lat0:46.52,lat1:44.62,nx:512,ny:524,data:"{enc(m)}"}};\n')
    o.write(f'window.RELIEF_FINE=[{{nom:"Les 3 Vallées",lon0:6.44,lon1:6.74,lat0:45.48,lat1:45.22,nx:320,ny:394,data:"{enc(f)}"}}];\n')
