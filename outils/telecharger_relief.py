"""Télécharge les tuiles d'altitude AWS Terrain Tiles (terrarium) : zoom 10 pour toute la zone, zoom 12 pour les 3 Vallées.
Usage : python3 outils/telecharger_relief.py <dossier_tuiles>"""
import math,os,sys,urllib.request,concurrent.futures as cf
def tx(lon,z):return (lon+180)/360*2**z
def ty(lat,z):r=math.radians(lat);return (1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z
def get(z,lon0,lon1,lat0,lat1,out):
    xs=range(int(tx(lon0,z)),int(tx(lon1,z))+1);ys=range(int(ty(lat0,z)),int(ty(lat1,z))+1)
    jobs=[(z,x,y) for x in xs for y in ys]
    def f(j):
        z,x,y=j;p=f"{out}/{z}_{x}_{y}.png"
        if not os.path.exists(p):urllib.request.urlretrieve(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",p)
    with cf.ThreadPoolExecutor(8) as ex:list(ex.map(f,jobs))
    print(z,len(jobs),xs,ys)
get(10,4.65,7.30,46.52,44.62,sys.argv[1])
get(12,6.44,6.74,45.48,45.22,sys.argv[1])
