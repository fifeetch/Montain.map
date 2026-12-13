"""Relief haute définition pour un plus beau rendu (2D et 3D) : relief-hd.js.
Télécharge les tuiles AWS Terrain Tiles (terrarium) zoom 11 (toute la zone, ~100 m) et zoom 13 (domaines, ~30 m),
calcule un estompage multidirectionnel (JPEG gris), l'altitude (PNG gris, pas de 20 m) et la pente (JPEG gris, en degrés).
Usage : python3 outils/relief_hd.py <dossier_tuiles> relief-hd.js"""
import math,os,sys,io,base64,urllib.request,concurrent.futures as cf,numpy as np
from PIL import Image,ImageFilter
T=os.environ.get("TUILES","/tmp/tuiles")
def tx(lon,z):return (lon+180)/360*2**z
def ty(lat,z):r=math.radians(lat);return (1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z
def mosaic(z,lon0,lon1,lat0,lat1):
    os.makedirs(T,exist_ok=True)
    X=range(int(tx(lon0,z)),int(tx(lon1,z))+1);Y=range(int(ty(lat0,z)),int(ty(lat1,z))+1)
    def f(j):
        x,y=j;p=f"{T}/{z}_{x}_{y}.png"
        for k in range(4):
            if os.path.exists(p):break
            try:urllib.request.urlretrieve(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",p)
            except Exception as e:print('retry',p,e)
    with cf.ThreadPoolExecutor(16) as ex:list(ex.map(f,[(x,y) for x in X for y in Y]))
    M=np.zeros((len(Y)*256,len(X)*256),np.float32)
    for a,x in enumerate(X):
        for b,y in enumerate(Y):
            t=np.asarray(Image.open(f"{T}/{z}_{x}_{y}.png").convert("RGB")).astype(np.float32)
            M[b*256:(b+1)*256,a*256:(a+1)*256]=t[:,:,0]*256+t[:,:,1]+t[:,:,2]/256-32768
    return M,X[0]*256,Y[0]*256
def sample(z,lon0,lon1,lat0,lat1,nx,ny):
    M,ox,oy=mosaic(z,lon0,lon1,lat0,lat1);n=2**z*256
    lo=np.linspace(lon0,lon1,nx);la=np.linspace(lat0,lat1,ny)
    fx=(lo+180)/360*n-ox-.5;r=np.radians(la);fy=(1-np.log(np.tan(r)+1/np.cos(r))/math.pi)/2*n-oy-.5
    FX,FY=np.meshgrid(fx,fy);x0=np.floor(FX).astype(int);y0=np.floor(FY).astype(int);dx=FX-x0;dy=FY-y0
    g=lambda X,Y:M[np.clip(Y,0,M.shape[0]-1),np.clip(X,0,M.shape[1]-1)]
    h=g(x0,y0)*(1-dx)*(1-dy)+g(x0+1,y0)*dx*(1-dy)+g(x0,y0+1)*(1-dx)*dy+g(x0+1,y0+1)*dx*dy
    return np.maximum(h,0)
def shade(h,lon0,lon1,lat0,lat1):
    ny,nx=h.shape;K=math.cos(math.radians((lat0+lat1)/2))
    mx=(lon1-lon0)/(nx-1)*111320*K;my=(lat0-lat1)/(ny-1)*111320
    gy,gx=np.gradient(h,my,mx)        # gy : vers le sud (lignes), gx : vers l'est
    slope=np.arctan(np.hypot(gx,gy));aspect=np.arctan2(-gx,gy)
    def light(az,alt):
        az=math.radians(az);alt=math.radians(alt)
        lx=math.sin(az)*math.cos(alt);ly=-math.cos(az)*math.cos(alt);lz=math.sin(alt)   # x est, y sud
        n=np.sqrt(gx*gx+gy*gy+1);return np.clip((-gx*lx-gy*ly+lz)/n,0,1)
    s=.55*light(315,40)+.2*light(270,45)+.15*light(0,45)+.1*light(225,55)
    flat=.55*math.sin(math.radians(40))+.2*math.sin(math.radians(45))+.15*math.sin(math.radians(45))+.1*math.sin(math.radians(55))
    v=np.clip(.70+(s-flat)*1.1,0,1)
    im=Image.fromarray((v*255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1.2,percent=60,threshold=2))
    return im,np.degrees(slope)
def pack(h,lon0,lon1,lat0,lat1,nx,ny,q=84,info_div=2):
    im,sl=shade(h,lon0,lon1,lat0,lat1)
    b=io.BytesIO();im.save(b,"JPEG",quality=q,optimize=True,progressive=True);om=base64.b64encode(b.getvalue()).decode()
    a=np.clip(np.round(h/20),0,255).astype(np.uint8);s=np.clip(np.round(sl/2)*2,0,90).astype(np.uint8)
    W,Hh=nx//info_div,ny//info_div
    b=io.BytesIO();Image.fromarray(a).resize((W,Hh),Image.BILINEAR).save(b,"PNG",optimize=True);alt=base64.b64encode(b.getvalue()).decode()
    b=io.BytesIO();Image.fromarray(s).resize((W,Hh),Image.BILINEAR).save(b,"JPEG",quality=80,optimize=True);pen=base64.b64encode(b.getvalue()).decode()
    inf=alt+pen
    print(nx,ny,len(om)//1000,'Ko ombre',len(inf)//1000,'Ko info')
    return f'{{lon0:{lon0},lon1:{lon1},lat0:{lat0},lat1:{lat1},w:{nx},h:{ny},ombre:"data:image/jpeg;base64,{om}",alt:"data:image/png;base64,{alt}",pente:"data:image/jpeg;base64,{pen}"}}'
if __name__=="__main__":
    T=sys.argv[1];OUT=sys.argv[2]
    Z=(4.65,7.30,46.52,44.62);NX,NY=2048,2096
    main=pack(sample(11,*Z,NX,NY),*Z,NX,NY,q=78)
    F=(6.42,6.76,45.49,45.18);fx,fy=1024,1314   # 3 Vallées (avec Orelle), ~26 m
    fine=pack(sample(13,*F,fx,fy),*F,fx,fy,q=82,info_div=2)
    with open(OUT,'w') as o:
        o.write("/* Relief haute définition : estompage (JPEG), altitude (PNG, valeur × 20 m) et pente (JPEG, degrés).\n   Source : AWS Terrain Tiles (Mapzen terrarium), d'après SRTM, GMTED, etc. Généré par outils/relief_hd.py */\n")
        o.write(f"window.RELIEF_HD={main};\nwindow.RELIEF_HD_FINE=[{fine}];\n")
