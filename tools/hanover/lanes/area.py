from find import *
from concurrent.futures import ProcessPoolExecutor
def tr(a): cv2.setNumThreads(1); return tracks(*a)
def sv(g): cv2.setNumThreads(1); return solve(g)
def view(x0,z0,w,h,k,R,T,out,plain=False):
    im=cv2.convertScaleAbs(photo(x0,z0,w,h),alpha=1.12,beta=10); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); F=lambda P:np.round((np.asarray(P)-[x0,z0])*k*16).astype('i4')
    if not plain:
        for r in R:
            if r.get('yard') is not None:
                for q in cv2.findContours(r['yard'],cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]: cv2.polylines(im,[F(q[:,0]+[r['x0']+.5,r['z0']+.5])],True,(255,255,0),1,cv2.LINE_AA,4)
            for i in r['g']: cv2.polylines(im,[F(BP[i])],True,(0,230,255) if BL[i][0]!='house' else (0,140,255),1,cv2.LINE_AA,4)
            for l in r['lanes']: cv2.polylines(im,[F(l['P'])],False,(40,40,255) if l['f']>.6 else (255,60,255),1,cv2.LINE_AA,4)
        for l in T: cv2.polylines(im,[F(l['P'])],False,(0,255,0),1,cv2.LINE_AA,4)
    cv2.imwrite(out,im,[1,88])
if __name__=='__main__':
    X0,Z0,X1,Z1=4100,450,6600,2500; t=time.time(); G=[g for g in clusters() if X0<=BC[g].mean(0)[0]<X1 and Z0<=BC[g].mean(0)[1]<Z1]
    with ProcessPoolExecutor(2) as ex:
        R=[r for r in ex.map(sv,G) if r and r['lanes']]; print(len(G),len(R),time.time()-t,flush=True); R=merge(R); acc=[l for r in R for l in r['lanes']]
        J=[(x,z,700,700,acc) for x in range(X0-50,X1,600) for z in range(Z0-50,Z1,600)]; T=[l for q in ex.map(tr,J) for l in q]; print(len(T),time.time()-t)
    T=merge([dict(g=[],lanes=[l]) for l in sorted(T,key=lambda l:-l['L'])]); T=[l for r in T for l in r['lanes']]
    pickle.dump((R,T),open(f'{WORK}/area.pkl','wb'))
    for n,(x,z) in enumerate(((4150,500),(5350,500),(4150,1475),(5350,1475))): view(x,z,1200,975,1.5,R,T,f'{WORK}/ar{n}.jpg')
