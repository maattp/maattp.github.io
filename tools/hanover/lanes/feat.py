from lib import *
cv2.setNumThreads(4)
G=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
def kern(th,off,half,L):
    n=int(np.ceil(np.hypot(L/2,off+half)))+1; y,x=np.mgrid[-n:n+1,-n:n+1].astype('f4'); u=x*np.cos(th)+y*np.sin(th); v=-x*np.sin(th)+y*np.cos(th)
    k=np.clip(half+.5-np.abs(v-off),0,1)*np.clip(L/2+.5-np.abs(u),0,1); return (k/k.sum()).astype('f4')
NO=12; KS=[[kern(t*np.pi/NO,o,h,L) for o,h in ((0,1.5),(-5,1.2),(5,1.2))] for t in range(NO) for L in (13,)]
def feats(x0,z0,w,h,m=40):
    a=photo(x0-m,z0-m,w+2*m,h+2*m).astype('f4'); nd=np.minimum(ndsm(x0-m,z0-m,w+2*m,h+2*m),12); dt=dtm(x0-m,z0-m,w+2*m,h+2*m)
    B,Gr,R=a[...,0],a[...,1],a[...,2]; L=(R+Gr+B)/3; eg=(2*Gr-R-B)/(L+8)*100; wm=(R-B)/(L+8)*100
    F=[]; names=[]
    def add(n,v): F.append(v); names.append(n)
    for n,v in (('L',L),('eg',eg),('wm',wm)):
        s1,s2,s8,s20=G(v,.8),G(v,2.5),G(v,8),G(v,20); add(n+'1',s1); add(n+'2',s2); add(n+'d8',s1-s8); add(n+'d20',s2-s20)
    mu=G(L,2); add('std2',np.sqrt(np.maximum(G(L*L,2)-mu*mu,0))); mu=G(L,5); add('std5',np.sqrt(np.maximum(G(L*L,5)-mu*mu,0)))
    # oriented lines: lane paler than both sides / different colour
    best=np.full(L.shape,-1e9,'f4'); bs=np.zeros_like(best); be=np.zeros_like(best); bw=np.zeros_like(best); bo=np.zeros_like(best); bd=np.zeros_like(best)
    d2=cv2.GaussianBlur(dt,(0,0),1.2)
    for i,(c,l,r) in enumerate(KS):
        q=[[cv2.filter2D(v,-1,k) for k in (c,l,r)] for v in (L,eg,wm)]
        lo=np.minimum(q[0][0]-q[0][1],q[0][0]-q[0][2]); eo=np.minimum(q[1][1]-q[1][0],q[1][2]-q[1][0]); wo=np.minimum(q[2][1]-q[2][0],q[2][2]-q[2][0]); s=lo/12+eo/6+wo/7
        k=s>best; best=np.where(k,s,best); bs=np.where(k,lo,bs); be=np.where(k,eo,be); bw=np.where(k,wo,bw); bo=np.where(k,i,bo)
    add('line',best); add('lineL',bs); add('linee',be); add('linew',bw)
    add('nd1',np.minimum(G(nd,.8),6)); add('nd4',np.minimum(G(nd,4),8)); add('rough',np.minimum(np.sqrt(np.maximum(G(nd*nd,2)-G(nd,2)**2,0)),4))
    add('curv',np.clip(d2-G(dt,6),-1.5,1.5)); 
    return np.stack([f[m:-m,m:-m] for f in F],-1),names,bo[m:-m,m:-m]
