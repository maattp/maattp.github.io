from feat import *
import pickle,time
rng=np.random.default_rng(3)
def mask(x0,z0,w,h,lines,wd):
    m=np.zeros((h,w),'u1')
    for p in lines: cv2.polylines(m,[np.round((p-[x0,z0]-.5)*16).astype('i4')],False,255,wd,cv2.LINE_8,4)
    return m
def bmask(x0,z0,w,h):
    m=np.zeros((h,w),'u1')
    for p in BP:
        if p[:,0].max()<x0 or p[:,1].max()<z0 or p[:,0].min()>x0+w or p[:,1].min()>z0+h: continue
        cv2.fillPoly(m,[np.round((p-[x0,z0]-.5)*16).astype('i4')],255,cv2.LINE_8,4)
    return m
class MLP:
    def __init__(s,n,h=(48,24)): d=[n,*h,1]; s.W=[rng.normal(0,np.sqrt(2/a),(a,b)).astype('f4') for a,b in zip(d,d[1:])]; s.b=[np.zeros(b,'f4') for b in d[1:]]
    def fwd(s,X):
        A=[X]
        for i,(W,b) in enumerate(zip(s.W,s.b)): X=X@W+b; X=np.maximum(X,0) if i<len(s.W)-1 else X; A.append(X)
        return A
    def fit(s,X,y,w,ep=14,bs=1024,lr=2e-3):
        s.mu,s.sd=X.mean(0),X.std(0)+1e-3; X=(X-s.mu)/s.sd; P=s.W+s.b; m=[np.zeros_like(p) for p in P]; v=[np.zeros_like(p) for p in P]; t=0; n=len(X)
        for e in range(ep):
            o=rng.permutation(n); L=0
            for k in range(0,n,bs):
                i=o[k:k+bs]; A=s.fwd(X[i]); p=1/(1+np.exp(-A[-1][:,0])); L+=-(w[i]*(y[i]*np.log(p+1e-7)+(1-y[i])*np.log(1-p+1e-7))).sum(); g=((p-y[i])*w[i])[:,None]/len(i); gW,gb=[],[]
                for j in range(len(s.W)-1,-1,-1): gW.append(A[j].T@g); gb.append(g.sum(0)); g=(g@s.W[j].T)*(A[j]>0) if j else g
                gr=gW[::-1]+gb[::-1]; t+=1; a=lr*(.75**(e//2))
                for q in range(len(P)): m[q]=.9*m[q]+.1*gr[q]; v[q]=.999*v[q]+.001*gr[q]**2; P[q]-=(a*np.sqrt(1-.999**t)/(1-.9**t)*m[q]/(np.sqrt(v[q])+1e-7)).astype('f4')
        print('loss',L/n,flush=True); return s
    def p(s,X): return 1/(1+np.exp(-s.fwd((X-s.mu)/s.sd)[-1][...,0]))
def save(m,n): np.savez(f'{LANES}/{n}.npz',mu=m.mu,sd=m.sd,keep=np.array(getattr(m,'keep',[])),**{f'W{i}':w for i,w in enumerate(m.W)},**{f'b{i}':b for i,b in enumerate(m.b)})
def load(n):
    d=np.load(f'{LANES}/{n}.npz'); m=MLP.__new__(MLP); m.mu,m.sd,m.keep=d['mu'],d['sd'],list(d['keep']); m.W=[d[f'W{i}'] for i in range(3)]; m.b=[d[f'b{i}'] for i in range(3)]; return m
if __name__=='__main__':
    o=json.load(open(f'{RAW}/osm.json'))['elements']; N={e['id']:ll2w(e['lon'],e['lat']) for e in o if e['type']=='node' and 'lat' in e}; P=[]
    for w in o:
        t=w.get('tags',{})
        if w['type']=='way' and (t.get('highway')=='service' and t.get('service')!='parking_aisle' or t.get('highway')=='track' and t.get('surface') in ('gravel','fine_gravel','unpaved','asphalt','compacted')): 
            p=np.array([N[k] for k in w['nodes'] if k in N]); 
            if len(p)>1 and np.abs(p.mean(0)).max()>2300: P.append(p)
    gr=[e[-1][:,[0,2]] for e in RD['edges'] if e[2]<4]; print(len(P))
    XS,YS,WS=[],[],[]
    for p in P:
        lo=np.floor(p.min(0)-60).astype(int); wh=np.ceil(p.max(0)+60).astype(int)-lo
        if wh.max()>1500 or np.abs(lo).max()>HALF-1600 : continue
        x0,z0=map(int,lo); w,h=map(int,wh); F,nm,_=feats(x0,z0,w,h); ph=photo(x0,z0,w,h).max(2); ln=F[...,nm.index('line')]
        near=mask(x0,z0,w,h,P,5)>0; core=np.zeros((h,w),bool)
        # snap: along the line keep the best ridge within 3 m
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
        for s in np.arange(1,d[-1],1.):
            c=np.array([np.interp(s,d,p[:,0]),np.interp(s,d,p[:,1])]); k=min(np.searchsorted(d,s)-1,len(p)-2); u=(p[k+1]-p[k])/max(d[k+1]-d[k],.01); n=np.array([-u[1],u[0]]); T=np.arange(-4,5); q=np.round(c+n*T[:,None]-lo-.5).astype(int); q=np.clip(q,0,[w-1,h-1]); v=ln[q[:,1],q[:,0]]-.04*T**2; j=int(np.argmax(v))
            if v[j]>.25: core[q[j][1],q[j][0]]=True
        rd=mask(x0,z0,w,h,gr,13)>0; bm=cv2.dilate(bmask(x0,z0,w,h),np.ones((5,5)))>0; bfar=cv2.dilate(bmask(x0,z0,w,h),np.ones((61,61)))>0
        core&=~bm&(ph>0); wide=cv2.dilate(near.astype('u1'),np.ones((9,9)))>0; neg=~wide&~rd&~bm&(ph>0)&~(bfar&(ln>.6)); gc=mask(x0,z0,w,h,gr,1)>0
        a=np.argwhere(core); b=np.argwhere(neg); g=np.argwhere(gc&~wide); b=b[rng.permutation(len(b))[:max(900,4*len(a))]]; g=g[rng.permutation(len(g))[:len(a)//5]]
        for I,y,wt in ((a,1,1.),(b,0,.6),(g,1,.6)): XS.append(F[I[:,0],I[:,1]]); YS.append(np.full(len(I),y,'f4')); WS.append(np.full(len(I),wt,'f4'))
    X,Y,W=np.concatenate(XS),np.concatenate(YS),np.concatenate(WS); print(X.shape,Y.mean()); m=MLP(X.shape[1]).fit(X,Y,W); save(m,'line'); p=m.p(X); print('tp',(p[Y>0]>.5).mean(),'fp',(p[Y<1]>.5).mean())
