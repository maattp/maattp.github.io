import sys,os; LANES=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(LANES)); from datadir import DATA as _D; _F=os.environ.get('FRAME'); _F and os.makedirs(os.path.join(_D,_F,'farms'),exist_ok=True); WORK=os.path.join(_D,_F,'farms') if _F else os.path.join(os.path.dirname(LANES),'shots-farms')   # pictures and working files, not committed
from geo import *
import json,gzip,numpy as np,os,cv2,rasterio
from functools import lru_cache
from rasterio.windows import Window
@lru_cache(40)
def tile(r,c):
    f=f'{RAW}/ortho1_tiles/{r}_{c}.jpg'; a=cv2.imread(f) if os.path.exists(f) else None
    if a is None and os.path.exists(f'{RAW}/ortho1.tif'):
        with rasterio.open(f'{RAW}/ortho1.tif') as d: a=d.read(window=Window(c*1024,r*1024,1024,1024)).transpose(1,2,0)[...,::-1].copy()
    return a
def photo(x0,z0,w,h):
    o=np.zeros((h,w,3),'u1'); x0=int(x0)+HALF; z0=int(z0)+HALF
    for r in range(max(z0//1024,0),min((z0+h-1)//1024,SIZE//1024-1)+1):
        for c in range(max(x0//1024,0),min((x0+w-1)//1024,SIZE//1024-1)+1):
            t=tile(r,c)
            if t is None: continue
            a,b=max(x0,c*1024),min(x0+w,c*1024+1024); p,q=max(z0,r*1024),min(z0+h,r*1024+1024)
            o[p-z0:q-z0,a-x0:b-x0]=t[p-r*1024:q-r*1024,a-c*1024:b-c*1024]
    return o
ND=rasterio.open(f'{RAW}/ndsm.tif'); DT=rasterio.open(f'{RAW}/dtm.tif')
def ndsm(x0,z0,w,h): return ND.read(1,window=Window(int(x0)+HALF,int(z0)+HALF,w,h),boundless=True,fill_value=0).astype('f4')/100
def dtm(x0,z0,w,h):
    s=int(x0)+HALF,int(z0)+HALF; return DT.read(1,window=Window(s[0]/2,s[1]/2,w/2,h/2),out_shape=(h,w),boundless=True,fill_value=0,resampling=rasterio.enums.Resampling.bilinear).astype('f4')/100
BL=json.loads(gzip.open(f'{OUT}/buildings.json.gz').read()); RD=json.loads(gzip.open(f'{OUT}/roads.json.gz').read())
for e in RD['edges']: e.append(np.array(e[12]).reshape(-1,3).cumsum(0)/100)
BP=[np.array(b[7]).reshape(-1,2)/100 for b in BL]; BC=np.array([p.mean(0) for p in BP])
def draw(im,x0,z0,k,bl=True,rd=True):
    P=lambda p:np.round((np.asarray(p)[:, :2]-[x0,z0])*k*16).astype('i4')
    if rd:
        for e in RD['edges']:
            p=e[-1][:,[0,2]]
            if p[:,0].max()<x0 or p[:,1].max()<z0 or p[:,0].min()>x0+im.shape[1]/k or p[:,1].min()>z0+im.shape[0]/k: continue
            cv2.polylines(im,[P(p)],False,(255,160,0) if e[2]<4 else (255,0,255) if e[2]==4 else (0,160,255),1,cv2.LINE_AA,4)
    if bl:
        for b,p in zip(BL,BP):
            if p[0,0]<x0-50 or p[0,1]<z0-50 or p[0,0]>x0+im.shape[1]/k+50 or p[0,1]>z0+im.shape[0]/k+50: continue
            cv2.polylines(im,[P(p)],True,{'house':(60,60,255),'barn':(0,230,255)}.get(b[0],(0,255,0)),1,cv2.LINE_AA,4)
    return im
