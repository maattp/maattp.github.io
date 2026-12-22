from find import *
from scipy.ndimage import median_filter,uniform_filter1d,maximum_filter1d
from shapely import STRtree
def resample(X,st=1.):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]; q=np.arange(0,d[-1],st); return np.c_[np.interp(q,d,X[:,0]),np.interp(q,d,X[:,1])],q,d[-1]
def entr(j,acc,dbg=None):
    i,e,ls=RL[j]
    if e[7] or ls.length<70: return []
    X,q,L=resample(np.asarray(ls.coords)); lo=np.floor(X.min(0)-45).astype(int); wh=np.ceil(X.max(0)+45).astype(int)-lo
    if np.abs(np.r_[X.min(0),X.max(0)]).max()>HALF-60 or wh.max()>3000: return []
    x0,z0=map(int,lo); w,h=map(int,wh); p,s=probs(x0,z0,w,h); nd=ndsm(x0,z0,w,h); dt=dtm(x0,z0,w,h); ph=cv2.GaussianBlur(photo(x0,z0,w,h),(0,0),.8).astype('f4'); wm=(ph[...,2]-ph[...,0])/(ph.mean(2)+8)*100; wat=water(x0,z0,w,h)
    n=dirs(gaussian_filter1d(X,3,axis=0,mode='nearest')); D=np.arange(-30,30.1,1.); g=X[:,None]+n[:,None]*D[None,:,None]-[x0+.5,z0+.5]; sm=lambda a:map_coordinates(a,[g[...,1],g[...,0]],order=1,mode='nearest')
    P,SF,N,H,W=sm(p),sm(s),sm(nd),sm(dt),sm(wat.astype('f4')); V=np.maximum(P,SF); out=[]
    # where the road really lies in the picture
    rs=[k for k in range(24,37)]; pr=np.array([V[:,k-2:k+3].mean() for k in rs]); 
    for sd in (-1,1):
        c=30; half=e[4]/200; row=gaussian_filter1d(np.median(V,0),.7)
        k=c
        off=int(np.argmax([row[c+t-2:c+t+3].mean()-.02*abs(t) for t in range(-4,5)]))-4; k=c+off
        while 0<k<60 and abs(k-c-off)<9 and row[k]>.35: k+=sd
        b=k; I=[b+sd*t for t in range(1,8)]
        if min(I)<0 or max(I)>60: continue
        far=[b+sd*t for t in range(10,18)]; far=[f for f in far if 0<=f<=60]
        m=np.minimum.reduce([gaussian_filter1d(V[:,k],1.)for k in I[:5]])*.5+V[:,I].mean(1)*.5; base=median_filter(m,41,mode='nearest'); C=uniform_filter1d(m,3)-base
        # a culvert fills the ditch
        dd=H[:,I]-median_filter(H[:,I],(31,1),mode='nearest'); bump=uniform_filter1d(np.sort(dd,1)[:,-4:].mean(1),3); ditch=(np.median(H[:,b])-0)*0+ (median_filter(H[:,[b]],(31,1),mode='nearest')[:,0]-median_filter(H[:,I].min(1),31,mode='nearest'))
        score=C+np.clip(bump/.35,0,1)*.35*(ditch>.15); tall=N[:,I+far].max(1)>1.6; score=np.where(tall|(N[:,I].mean(1)>.8)|(W[:,I].max(1)>.3),0,score)
        for _ in range(60):
            k=int(np.argmax(score))
            if score[k]<.42: break
            a=c0=k
            while a>0 and score[a-1]>.6*score[k]: a-=1
            bb=k
            while bb<len(score)-1 and score[bb+1]>.6*score[k]: bb+=1
            sc=float(score[k]); score[max(0,a-14):bb+15]=0; wd=bb-a+1; mid=(a+bb)/2
            if wd>16 or mid<9 or mid>L-9 or C[k]<.13: continue
            mi=int(mid); B=X[mi]+n[mi]*(b-30); F_=X[mi]+n[mi]*(b-30+sd*13)
            if any(l.distance(Point(B+(F_-B)*.4))<9 for l in acc): continue
            A0=X[mi]+n[mi]*sd*half*.9; out.append(dict(P=np.array([A0,(A0+F_)/2,F_]),w=float(np.clip(wd*.8,3.6,7)),f=sc,root=True,b=-3,L=float(np.hypot(*(F_-A0))),C=float(C[k]),bump=float(bump[k])))
    return out
if __name__=='__main__':
    from area import view
    R,T=pickle.load(open(f'{WORK}/area.pkl','rb')); acc=[LS(l['P']) for r in R for l in r['lanes']]+[LS(l['P']) for l in T]; E=[]
    for j,(i,e,l) in enumerate(RL):
        c=np.asarray(l.coords); 
        if c[:,0].max()>4100 and c[:,0].min()<6600 and c[:,1].max()>450 and c[:,1].min()<2500: E+=entr(j,acc)
    print(len(E)); T2=T+E; pickle.dump(E,open(f'{WORK}/ent.pkl','wb'))
    for n,(x,z) in enumerate(((4150,500),(5350,500),(4150,1475),(5350,1475))): view(x,z,1200,975,1.5,R,T2,f'{WORK}/ae{n}.jpg')
    # close-ups
    TI=[]
    for l in E:
        x,z=l['P'][1]; a=cv2.resize(photo(x-30,z-30,60,60),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); cv2.polylines(a,[np.round((l['P']-[int(x-30),int(z-30)])*4).astype('i4')],False,(0,255,0),1,cv2.LINE_AA); cv2.putText(a,f"{l['f']:.2f} C{l['C']:.2f} b{l['bump']:.2f} w{l['w']:.1f}",(3,12),0,.4,(255,255,255),1); TI.append(a)
    while len(TI)%7: TI.append(np.zeros_like(TI[0]))
    cv2.imwrite(f'{WORK}/ents.jpg',np.vstack([np.hstack(TI[i:i+7]) for i in range(0,min(len(TI),42),7)]))
