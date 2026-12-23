from lib import *
import pickle,time,math
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import map_coordinates,gaussian_filter1d
from shapely.geometry import Polygon,LineString,Point,MultiPolygon
from shapely.ops import unary_union
from shapely import STRtree
PD=f'{WORK}/P'
@lru_cache(60)
def ptile(r,c):
    a=cv2.imread(f'{PD}/{r}_{c}.png'); return a
def probs(x0,z0,w,h):
    o=np.zeros((h,w,3),'u1'); x0=int(x0)+HALF; z0=int(z0)+HALF
    for r in range(max(z0//1024,0),min((z0+h-1)//1024,SIZE//1024-1)+1):
        for c in range(max(x0//1024,0),min((x0+w-1)//1024,SIZE//1024-1)+1):
            t=ptile(r,c)
            if t is None: continue
            a,b=max(x0,c*1024),min(x0+w,c*1024+1024); p,q=max(z0,r*1024),min(z0+h,r*1024+1024); o[p-z0:q-z0,a-x0:b-x0]=t[p-r*1024:q-r*1024,a-c*1024:b-c*1024]
    return o[...,2].astype('f4')/255,o[...,1].astype('f4')/255
RL=[(i,e,LineString(e[-1][:,[0,2]])) for i,e in enumerate(RD['edges']) if e[2]<4 and not e[10]]; RT=STRtree([q[2] for q in RL])
L4=[(i,e,LineString(e[-1][:,[0,2]])) for i,e in enumerate(RD['edges']) if e[2] in(4,5) and not e[10]]
def raster(x0,z0,w,h,polys):
    m=np.zeros((h,w),'u1')
    for p in polys: cv2.fillPoly(m,[np.round((np.asarray(p)-[x0,z0]-.5)*16).astype('i4')],1,cv2.LINE_8,4)
    return m>0
def phantoms(): return set(json.load(open(f'{LANES}/gone.json')))   # standing corn, scrub and trees that the lidar step took for buildings
# ---- clusters of buildings outside the towns
def clusters(gap=42):
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    GO=phantoms(); I=[i for i,b in enumerate(BL) if i not in GO and not (b[5]>>1&1) and Polygon(BP[i]).area>18 and np.abs(BC[i]).max()<HALF-30]; pg=[Polygon(BP[i]).buffer(0) for i in I]; t=STRtree(pg); a,b=t.query(pg,predicate='dwithin',distance=gap); n,l=connected_components(csr_matrix((np.ones(len(a)),(a,b)),(len(I),)*2)); g=[[] for _ in range(n)]
    for i,k in zip(I,l): g[k].append(i)
    return g
def graph(C):
    h,w=C.shape; id=np.arange(h*w).reshape(h,w); R,Q,V=[],[],[]
    for dy,dx,l in ((0,1,1),(1,0,1),(1,1,1.414),(1,-1,1.414)):
        a=id[:h-dy,max(0,-dx):w-max(0,dx)]; b=id[dy:,max(0,dx):w+min(0,dx)]; v=(C.ravel()[a]+C.ravel()[b])*.5*l; k=v<1e5; R.append(a[k]); Q.append(b[k]); V.append(v[k])
    R,Q,V=map(np.concatenate,(R,Q,V)); return csr_matrix((np.r_[V,V],(np.r_[R,Q],np.r_[Q,R])),(h*w,h*w))
def smooth(P,p,s=3):                           # pull a pixel path onto the middle of the pale band, then smooth
    P=np.asarray(P,'f8')
    if len(P)<4: return P
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=np.linspace(0,d[-1],max(2,int(d[-1]/2)+1)); P=np.c_[np.interp(q,d,P[:,0]),np.interp(q,d,P[:,1])]; ps=cv2.GaussianBlur(p,(0,0),1.3); T=np.linspace(-2.5,2.5,11)
    for it in range(2):
        t=np.gradient(np.c_[gaussian_filter1d(P[:,0],2,mode='nearest'),gaussian_filter1d(P[:,1],2,mode='nearest')],axis=0); t/=np.maximum(np.hypot(*t.T),1e-6)[:,None]; n=np.c_[-t[:,1],t[:,0]]; g=P[:,None]+n[:,None]*T[None,:,None]; v=map_coordinates(ps,[g[...,1],g[...,0]],order=1,mode='nearest')**2*np.exp(-T**2/6)+1e-3; o=(v*T).sum(1)/v.sum(1); o*=np.minimum(1,v.max(1)*3); o=gaussian_filter1d(o,1.5,mode='nearest'); o[0]*=.5; P=P+n*o[:,None]
    f=lambda c:np.r_[c[0],gaussian_filter1d(c,s/2,mode='nearest')[1:-1],c[-1]]; return np.c_[f(P[:,0]),f(P[:,1])]
def along(P,a): return map_coordinates(a,[P[:,1],P[:,0]],order=1,mode='nearest')
def dirs(P):
    t=np.gradient(P,axis=0); t/=np.maximum(np.hypot(*t.T),1e-6)[:,None]; return np.c_[-t[:,1],t[:,0]]
def solve(g,dbg=False):
    P=np.concatenate([BP[i] for i in g]); lo,hi=P.min(0),P.max(0); cen=Point((lo+hi)/2); poly=unary_union([Polygon(BP[i]).buffer(0) for i in g]); k=RT.query_nearest(poly); rd=poly.distance(RL[k[0]][2]) if len(k) else 1e9
    if rd>900: return None
    m=int(min(max(60,rd*1.0+50),700)); near=RL[k[0]][2]; q=near.interpolate(near.project(cen)); lo=np.minimum(lo,[q.x,q.y])-60; hi=np.maximum(hi,[q.x,q.y])+60; lo=np.minimum(lo,np.array([cen.x,cen.y])-min(m,220)); hi=np.maximum(hi,np.array([cen.x,cen.y])+min(m,220)); lo=np.maximum(np.floor(lo),-HALF).astype(int); hi=np.minimum(np.ceil(hi),HALF).astype(int); x0,z0=map(int,lo); w,h=map(int,hi-lo)
    p,s=probs(x0,z0,w,h); ph=photo(x0,z0,w,h); nd=ndsm(x0,z0,w,h); dt=cv2.GaussianBlur(dtm(x0,z0,w,h),(0,0),1.5); sl=np.hypot(cv2.Sobel(dt,-1,1,0)/8,cv2.Sobel(dt,-1,0,1)/8); box_=Polygon([(x0,z0),(x0+w,z0),(x0+w,z0+h),(x0,z0+h)])
    road=np.zeros((h,w),bool); rs=[RL[j] for j in RT.query(box_.buffer(20))]
    if rs: road=raster(x0,z0,w,h,[c for i,e,l in rs for gg in [l.buffer(e[4]/200+.3)] for c in [np.array(gg.exterior.coords)]])
    near_b=[i for i in range(len(BP)) if x0-60<BC[i,0]<x0+w+60 and z0-60<BC[i,1]<z0+h+60]; bm=raster(x0,z0,w,h,[BP[i] for i in near_b]); bm1=cv2.dilate(bm.astype('u1'),np.ones((3,3)))>0
    dk=cv2.GaussianBlur(((ph.max(2)<75)&(np.abs(sl)<.05)).astype('f4'),(0,0),5)>.6; lakeish=cv2.dilate(dk.astype('u1'),np.ones((15,15)))>0; blind=ph.max(2)==0; ps=np.maximum(p,cv2.GaussianBlur(p,(0,0),1)); ps=np.maximum(ps,.75*s*(cv2.GaussianBlur(s,(0,0),1.5)>.5))
    if blind.any(): ps[blind]=.12
    C=1/(.07+ps)+np.clip(sl-.22,0,.6)*40+np.where((nd>2.5)&~road,3,0)+(p<.15)*np.where(nd>.9,2,0); C[bm1]=1e6; C[road]=.02
    src=np.argwhere(road); res=dict(g=g,x0=x0,z0=z0,w=w,h=h,lanes=[],mouth=[])
    if not len(src): return res
    A=graph(C); ids=src[:,0]*w+src[:,1]; have=[]; laneM=np.zeros((h,w),bool)
    order=sorted(g,key=lambda i:(0 if BL[i][0]=='house' else 1, poly.distance(near)))
    dist,pre,_=dijkstra(A,indices=ids,min_only=True,return_predecessors=True)
    rings={}
    for i in g:
        b=raster(x0,z0,w,h,[BP[i]]).astype('u1'); r=(cv2.dilate(b,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))>0)&~(cv2.dilate(b,np.ones((3,3)))>0)&~bm1; r=np.argwhere(r)
        if len(r): rings[i]=r[:,0]*w+r[:,1]
    todo=set(rings); first=True
    while todo:
        c=[(dist[rings[i]].min()+(0 if BL[i][0]=='house' or not first else 25),i) for i in todo]; d,i=min(c); todo.discard(i)
        if d>9e4 or np.isinf(d): continue
        r=rings[i]; e=r[np.argmin(dist[r])]; path=[e]
        while pre[path[-1]]>=0: path.append(pre[path[-1]])
        yx=np.array([(q//w,q%w) for q in path[::-1]]); onr=road[yx[:,0],yx[:,1]]; a=np.nonzero(onr)[0]; st=a[-1] if len(a) else 0; yx=yx[st:]; 
        if len(yx)<5: first=False; continue
        v=p[yx[:,0],yx[:,1]]; v2=ps[yx[:,0],yx[:,1]]; f=float((v2>.3).mean()); area=Polygon(BP[i]).area
        if not first and (f<.62 or BL[i][0]=='shed' and f<.8) and not (BL[i][0]=='house' and f>.45): continue
        P=yx[:,::-1].astype('f8'); res['lanes'].append(dict(P=P,f=f,root=bool(len(a)),b=i)); first=False
        id=yx[:,0]*w+yx[:,1]; ids=np.r_[ids,id]
        for q in id: C.ravel()[q]=min(C.ravel()[q],.3)
        A=graph(C); dist,pre,_=dijkstra(A,indices=ids,min_only=True,return_predecessors=True)
    # ---- more ways in and loops: strong pale lines not yet used
    for it in range(8):
        lm=np.zeros((h,w),'u1')
        for l in res['lanes']: cv2.polylines(lm,[np.round(l['P']).astype('i4')],False,1,1)
        dl=cv2.distanceTransform(1-lm,cv2.DIST_L2,5); dr=cv2.distanceTransform(1-road.astype('u1'),cv2.DIST_L2,5)
        # a loose end: strong p, far from known lanes, reachable cheaply from both the road and the yard
        db=cv2.distanceTransform(1-raster(x0,z0,w,h,[BP[i] for i in g]).astype('u1'),cv2.DIST_L2,5); st=(cv2.GaussianBlur(p,(0,0),1.5)>.5)&(dl>9)&~road&~bm1&(nd<2.5)&(dr>3)
        n,lb,sta,_=cv2.connectedComponentsWithStats(st.astype('u1'),connectivity=8); cand=[(max(sta[j,2],sta[j,3]),j) for j in range(1,n) if max(sta[j,2],sta[j,3])>=16 and sta[j,4]<max(sta[j,2],sta[j,3])*7]; done=True
        for sz,j in sorted(cand,reverse=True)[:6]:
            yy,xx=np.nonzero(lb==j); mid=np.argmax(dl[yy,xx]); t=yy[mid]*w+xx[mid]
            lane_ids=np.flatnonzero(lm.ravel()); C2=C.copy(); 
            if not len(lane_ids): break
            d1,p1=dijkstra(A,indices=[t],return_predecessors=True); d1=d1[0]; p1=p1[0]
            A_=[lane_ids[np.argmin(d1[lane_ids])]] ; rid=np.flatnonzero(road.ravel()); r_=rid[np.argmin(d1[rid])]
            ends=[]; 
            for q in (A_[0],r_):
                path=[q]
                while p1[path[-1]]>=0: path.append(p1[path[-1]])
                yx=np.array([(k//w,k%w) for k in path]); ends.append(yx)
            # second way: must leave in another direction than the first
            def ok(yx): 
                v=ps[yx[:,0],yx[:,1]]; return len(yx)>3 and (v>.3).mean()>.72
            a,b=ends; a=a[road[a[:,0],a[:,1]].cumsum()==0] if ok(a) else a
            best=None
            if ok(b) and ok(a): 
                j2=np.r_[b,a[::-1]]; k=set(map(tuple,b[:-1])); ov=np.mean([tuple(q) in k for q in a]); 
                if ov<.25: best=(j2,True)
            if best is None:
                # both ends on lanes: remove the neighbourhood of the first contact and look again
                if ok(a):
                    c0=a[0]; far=lane_ids[np.hypot(lane_ids//w-c0[0],lane_ids%w-c0[1])>22]
                    if len(far):
                        q=far[np.argmin(d1[far])]; path=[q]
                        while p1[path[-1]]>=0: path.append(p1[path[-1]])
                        y2=np.array([(k//w,k%w) for k in path]); k=set(map(tuple,a)); ov=np.mean([tuple(q) in k for q in y2])
                        if ok(y2) and ov<.3: best=(np.r_[y2,a[::-1]],False)
                    if best is None and len(a)>28 and ok(a): best=(a,False)
                elif ok(b) and len(b)>28: best=(b,True)
            if best is None: continue
            yx,root=best; k=dl[yx[:,0],yx[:,1]]
            if (k>5).sum()<14 or db[yx[:,0],yx[:,1]].min()>28 or lakeish[yx[:,0],yx[:,1]].mean()>.3: continue
            v=ps[yx[:,0],yx[:,1]]; onr=road[yx[:,0],yx[:,1]]; yx=yx[~onr]; res['lanes'].append(dict(P=yx[:,::-1].astype('f8'),f=float((v>.3).mean()),root=root,b=-1)); done=False; break
        if done: break
    # ---- yard: gravel area round the buildings
    b1=raster(x0,z0,w,h,[BP[i] for i in g]).astype('u1'); db=cv2.distanceTransform(1-b1,cv2.DIST_L2,5); lm=np.zeros((h,w),'u1')
    for l in res['lanes']: cv2.polylines(lm,[np.round(l['P']).astype('i4')],False,1,3)
    y=((cv2.GaussianBlur(np.maximum(s,p),(0,0),1.6)>.42)&(db<42)&(nd<1.8)&~road|(bm&(db<1))).astype('u1'); E=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)); y=cv2.morphologyEx(y,cv2.MORPH_CLOSE,E(5)); y[bm1]=0; y=cv2.morphologyEx(y,cv2.MORPH_OPEN,E(7)); n,lb,sta,_=cv2.connectedComponentsWithStats(y,connectivity=4); keep=np.zeros_like(y); t=cv2.dilate(lm,E(7))
    for j in range(1,n):
        if sta[j,4]>70 and (t[lb==j]>0).any(): keep[lb==j]=1
    res['yard']=keep; res['p']=p if dbg else None
    out=[]
    for l in res['lanes']:
        P=smooth(l['P'],p); 
        if len(P)<3: continue
        n=dirs(P); T=np.arange(-6,6.1,.5); q=P[:,None]+n[:,None]*T[None,:,None]; v=map_coordinates(p,[q[...,1],q[...,0]],order=1,mode='nearest'); ed=[]
        for row in v:
            c=12; 
            if row[10:15].max()<.4: continue
            a=c
            while a>0 and row[a-1]>.4: a-=1
            b=c
            while b<24 and row[b+1]>.4: b+=1
            ed.append((b-a)*.5+.6)
        l['w']=float(np.clip(np.median(ed) if len(ed)>2 else 3.2,2.4,6)); l['P']=P+[x0+.5,z0+.5]; l['L']=float(np.hypot(*np.diff(P,axis=0).T).sum()); v=along(P,p); vs=along(P,ps); l['f']=float((np.maximum(v,vs)>.3).mean()); l['n']=float(along(P,nd).mean()); out.append(l)
    res['lanes']=out; return res
def sheet(R,k=2.,size=360,cols=5,out='x.jpg',plain=False):
    T=[]
    for j,r in enumerate(R):
        c=np.array([r['x0']+r['w']/2,r['z0']+r['h']/2]); 
        Q=[l['P'] for l in r['lanes']]+[BP[i] for i in r['g']]; Q=np.concatenate(Q); lo,hi=Q.min(0)-15,Q.max(0)+15; c=(lo+hi)/2; sp=max(*(hi-lo),110); k=size/sp; xx,zz=np.floor(c-sp/2).astype(int); n=int(np.ceil(sp))+1; im=cv2.resize(photo(xx,zz,n,n),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)[:size,:size]
        im=cv2.convertScaleAbs(im,alpha=1.15,beta=12)
        if not plain:
            if r.get('yard') is not None:
                cs,_=cv2.findContours(r['yard'],cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
                for q in cs: cv2.polylines(im,[np.round((q[:,0]+[r['x0']-xx+.5,r['z0']-zz+.5])*k).astype('i4')],True,(255,255,0),1,cv2.LINE_AA)
            for l in r['lanes']: cv2.polylines(im,[np.round((l['P']-[xx,zz])*k*16).astype('i4')],False,(40,40,255) if l['f']>.6 else (255,60,255),1,cv2.LINE_AA,4)
            for i in r['g']: cv2.polylines(im,[np.round((BP[i]-[xx,zz])*k*16).astype('i4')],True,(0,230,255) if BL[i][0]!='house' else (0,140,255),1,cv2.LINE_AA,4)
        cv2.putText(im,str(r.get('id',j)),(4,16),0,.5,(0,0,0),3); cv2.putText(im,str(r.get('id',j)),(4,16),0,.5,(255,255,255),1); im=cv2.copyMakeBorder(im,0,2,0,2,cv2.BORDER_CONSTANT); T.append(im)
    while len(T)%cols: T.append(np.zeros_like(T[0]))
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]),[1,88])

import shapely
KL=np.frombuffer(gzip.open(f'{OUT}/klass.bin').read(),'u1').reshape(-1,SIZE//4)
def water(x0,z0,w,h):                         # river, stream and pond cells with a margin
    i=((np.arange(w)+x0+HALF)//4).clip(0,SIZE//4-1).astype(int); j=((np.arange(h)+z0+HALF)//4).clip(0,SIZE//4-1).astype(int); return cv2.dilate(np.isin(KL[j][:,i],(2,12)).astype('u1'),np.ones((9,9)))>0
LS=lambda P:LineString(P)
def merge(R):                                 # neighbours share lanes: keep each stretch once
    R=sorted(R,key=lambda r:-sum(Polygon(BP[i]).area for i in r['g'])); acc=[]
    for r in R:
        keep=[]
        for l in r['lanes']:
            P=l['P']; near=[a for a in acc+keep if a['ls'].distance(LS(P))<4]
            if not near: l['ls']=LS(P); keep.append(l); continue
            U=unary_union([a['ls'] for a in near]); d=shapely.distance(U,shapely.points(P)); far=d>4.2; far=np.convolve(far,np.ones(3),'same')>=2 if len(P)>4 else far; k=np.flatnonzero(np.diff(np.r_[0,far.astype(int),0]))
            for a,b in zip(k[::2],k[1::2]):
                Q=P[max(0,a-1):b+1]
                if len(Q)<3 or np.hypot(*np.diff(Q,axis=0).T).sum()<(9 if l['b']>-2 or l['root'] and a==0 else 30): continue
                if a>0: Q=np.r_[[shapely.shortest_line(U,Point(Q[0])).coords[0]],Q]
                if b<len(P): Q=np.r_[Q,[shapely.shortest_line(U,Point(Q[-1])).coords[0]]]
                m=dict(l); m['P']=Q; m['ls']=LS(Q); m['L']=m['ls'].length; m['root']=l['root'] and a==0; keep.append(m)
        r['lanes']=keep; acc+=keep
    return R
def tracks(x0,z0,w,h,acc,thr=.45,minv=9):      # pale lines that start on a road or a lane: entrances, field and bush tracks
    p,s=probs(x0,z0,w,h); nd=ndsm(x0,z0,w,h); box_=Polygon([(x0,z0),(x0+w,z0),(x0+w,z0+h),(x0,z0+h)]); dt=cv2.GaussianBlur(dtm(x0,z0,w,h),(0,0),1.2); sl=np.hypot(cv2.Sobel(dt,-1,1,0)/8,cv2.Sobel(dt,-1,0,1)/8)
    road=raster(x0,z0,w,h,[np.array(g.exterior.coords) for j in RT.query(box_.buffer(20)) for g in [RL[j][2].buffer(RL[j][1][4]/200+.6)]]); near_b=[i for i in range(len(BP)) if x0-60<BC[i,0]<x0+w+60 and z0-60<BC[i,1]<z0+h+60 and i not in PH]; bm=cv2.dilate(raster(x0,z0,w,h,[BP[i] for i in near_b]).astype('u1'),np.ones((3,3)))>0
    lm=np.zeros((h,w),'u1'); F=lambda P:np.round((P-[x0,z0]-.5)*16).astype('i4')
    for l in acc: cv2.polylines(lm,[F(l['P'])],False,1,1,cv2.LINE_8,4)
    ps=np.maximum(p,cv2.GaussianBlur(p,(0,0),1)*1.05); C=1/(.07+ps)+np.clip(sl-.2,0,.6)*40; C[bm]=1e6; C[(nd>1.2)&(p<.6)&~road]+=6; out=[]; val=np.where(nd>4,np.minimum(ps,.5),ps)-thr
    wat=water(x0,z0,w,h)
    for it in range(6):
        dl0=cv2.distanceTransform(1-(lm>0).astype('u1'),cv2.DIST_L2,5) if lm.any() else np.full((h,w),99.); src=road|(lm>0); C2=C.copy(); C2[src]=.02; dl=cv2.distanceTransform(1-src.astype('u1'),cv2.DIST_L2,5); v=np.where(dl<4,0,val); A=graph(C2); ids=np.flatnonzero(src.ravel())
        if not len(ids): return out
        d,pre,_=dijkstra(A,indices=ids,min_only=True,return_predecessors=True); o=np.argsort(d,kind='stable'); o=o[np.isfinite(d[o])]; V=[0.]*(h*w); vr=v.ravel().tolist(); pl=pre.tolist()
        for q in o.tolist():
            a=pl[q]
            if a>=0: V[q]=V[a]+vr[q]
        V=np.array(V); got=0; sr=src.ravel()
        for _ in range(14):
            q=int(np.argmax(V))
            if V[q]<minv: break
            path=[q]
            while pl[path[-1]]>=0 and not sr[path[-1]]: path.append(pl[path[-1]])
            yx=np.array([(k//w,k%w) for k in path[::-1]]); vv=ps[yx[:,0],yx[:,1]]; m=np.zeros((h,w),'u1'); cv2.polylines(m,[yx[:,::-1].astype('i4')],False,1,25); V[(m>0).ravel()]=0
            k=np.flatnonzero(dl0[yx[:,0],yx[:,1]]<5)
            if len(k): yx=yx[k[-1]:]; vv=ps[yx[:,0],yx[:,1]]
            if len(yx)<9: continue
            ro=bool(road[yx[0,0],yx[0,1]]); L=len(yx); wt=wat[yx[:,0],yx[:,1]].mean(); away=(dl0[yx[:,0],yx[:,1]]>7).mean()
            if L<(9 if ro else 34) or (vv>.4).mean()<.72 or wt>.25 or not ro and away<.6: continue
            out.append(dict(P=yx[:,::-1].astype('f8'),f=float((vv>.4).mean()),root=ro,b=-2,V=float(vv.mean()))); cv2.polylines(lm,[yx[:,::-1].astype('i4')],False,1,1); got+=1; dl0=cv2.distanceTransform(1-(lm>0).astype('u1'),cv2.DIST_L2,5)
        if not got: break
    for l in out:
        P=smooth(l['P'],p) if len(l['P'])>4 else l['P']; n=dirs(P); T=np.arange(-6,6.1,.5); q=P[:,None]+n[:,None]*T[None,:,None]; v=map_coordinates(p,[q[...,1],q[...,0]],order=1,mode='nearest'); wd=(v>.4)[:,4:21].sum(1)*.5+.6; l['w']=float(np.clip(np.median(wd),2.2,5)); l['P']=P+[x0+.5,z0+.5]; l['L']=float(np.hypot(*np.diff(P,axis=0).T).sum())
    return [l for l in out if len(l['P'])>2]
PH=phantoms()
