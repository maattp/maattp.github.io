from train import *
import sys as _s   # probability maps of the whole map: red = lane line, green = driven surface
from concurrent.futures import ProcessPoolExecutor
def job(a):
    r,c,D=a; f=f'{D}/{r}_{c}.png'
    if tile(r,c) is None: return 0
    if os.path.exists(f) and '-f' not in _s.argv: return 1
    cv2.setNumThreads(1); m=load('line'); s=load('surface'); x0,z0=c*1024-HALF,r*1024-HALF; F,_,_=feats(x0,z0,1024,1024); p=m.p(F); q=s.p(F[...,s.keep]); cv2.imwrite(f,np.dstack([np.zeros_like(p),q*255,p*255]).round().astype('u1')); return 1
if __name__=='__main__':
    D=f'{WORK}/P'; os.makedirs(D,exist_ok=True); t=time.time()
    with ProcessPoolExecutor(2) as ex: n=sum(ex.map(job,[(r,c,D) for r in (range(18, 22) if FRAME == 'south' else range(SIZE//1024)) for c in range(16 if FRAME == 'east' else 0, 8 if FRAME == 'west' else SIZE//1024)]))
    print(n,time.time()-t)
