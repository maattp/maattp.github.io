from ent import *
from mat import col
# hand edits after looking at the picture: ('del',x,z) the lane passing nearest; ('cut',x,z,r) the points within r; ('wipe',points,r) the same along a line; ('add',points,width,material,guessed)
EDITS=json.load(open(f'{LANES}/edits.json')) if os.path.exists(f'{LANES}/edits.json') and not os.environ.get('FRAME') else []
# rows of wrapped silage look like the brightest lanes of all, but stand a metre high; rows of straw in a field look like tracks
def white(P):
    lo=np.floor(P.min(0)).astype(int)-4; w,h=map(int,np.ceil(P.max(0)).astype(int)+5-lo); a=ndsm(int(lo[0]),int(lo[1]),w,h); im=photo(int(lo[0]),int(lo[1]),w,h).astype('f4'); mn=cv2.dilate(im.min(2),np.ones((3,3))); q=np.floor(P-lo).astype(int); hh=cv2.blur(a,(3,3))[q[:,1],q[:,0]]; return (hh>.5)&(hh<3)&(mn[q[:,1],q[:,0]]>195)
def runs(k): a=np.flatnonzero(np.diff(np.r_[0,k.astype(int),0])); return list(zip(a[::2],a[1::2]))
GAPS=[]
def clean(R,T):
    f=np.frombuffer(gzip.decompress(open(f'{OUT}/field.bin','rb').read()),'u1').reshape(4,-1,SIZE//8); D=np.cumsum(f[1],axis=1,dtype='u1'); KL=np.frombuffer(gzip.open(f'{OUT}/klass.bin').read(),'u1').reshape(-1,SIZE//4); n=dict(white=0,rows=0,guess=0)
    def inside(P): i=((P+HALF)//8).astype(int).clip(0,SIZE//8-1); j=((P+HALF)//4).astype(int).clip(0,SIZE//4-1); return float(((D[i[:,1],i[:,0]]>13)&np.isin(KL[j[:,1],j[:,0]],(4,5,6,7))).mean())
    def cutw(l):
        P=resample(np.asarray(l['P'],float),2.)[0]
        if len(P)<3: return [l]
        k=white(P); k=cv2.dilate(cv2.erode(k.astype('u1')[:,None],np.ones((3,1),'u1')),np.ones((9,1),'u1'))[:,0]>0
        if not k.any(): return [l]
        n['white']+=1; o=[]
        if l['b']>=-1:                         # a lane that runs beside the bales: slide it off them
            nn=dirs(gaussian_filter1d(P,3,axis=0,mode='nearest')); lo=np.floor(P.min(0)).astype(int)-14; w,h=map(int,np.ceil(P.max(0)).astype(int)+15-lo); a=ndsm(int(lo[0]),int(lo[1]),w,h); pr=np.maximum(*probs(int(lo[0]),int(lo[1]),w,h)); best=(0,0)
            for d in (-9,-8,-7,-6,-5,-4,-3,3,4,5,6,7,8,9):
                q=np.floor(P[k]+nn[k]*d-lo).astype(int); v=float((pr*(a<.5))[q[:,1],q[:,0]].mean()); best=max(best,(v-.01*abs(d),d))
            if best[0]>.3: m=dict(l); m['P']=P+nn*(gaussian_filter1d(k.astype(float),4,mode='nearest')*best[1])[:,None]; n['slid']=n.get('slid',0)+1; return [m]
        if k.mean()>.6: return o
        for a,b in runs(~k):
            if (b-a)*2>=16: m=dict(l); m['P']=P[a:b]; m['L']=(b-a)*2.; o.append(m)
        return o
    # which traced lanes hang together with a public road
    PR=STRtree([ls for i,e,ls in RL if not e[10]]); PW=[e[4]/200 for i,e,ls in RL if not e[10]]; meets=lambda p:(lambda k:PR.geometries[k].distance(p)<PW[k]+9)(PR.nearest(p)); SL=[LS(l['P']) for r in R for l in r['lanes'] if l['f']>=.55]; ST=STRtree(SL); joined=[False]*len(SL); todo=[i for i,g in enumerate(SL) if meets(Point(g.coords[0])) or meets(Point(g.coords[-1]))]
    for i in todo: joined[i]=True
    while todo:
        i=todo.pop()
        for j in ST.query(SL[i],predicate='dwithin',distance=9):
            if not joined[j]: joined[j]=True; todo.append(j)
    reach=lambda p,d:any(joined[j] for j in ST.query(p,predicate='dwithin',distance=d)); n['only']=0
    def only(l):                                # a guess that is the one way in: starts at a road, and nothing joined to a road is near its far end
        a,b=Point(l['P'][0]),Point(l['P'][-1]); A,B=meets(a),meets(b)
        return A!=B and l['f']>=.36 and l['L']<520 and not reach(b if A else a,30)
    for r in R:
        r['lanes']=[m for l in r['lanes'] for m in cutw(l)]; sure=any(l['root'] and l['f']>=.55 for l in r['lanes']); H=any(BL[i][0]=='house' for i in r['g']); big=max(Polygon(BP[i]).area for i in r['g'])>120; keep=[]
        for l in r['lanes']:
            if l['f']<.55 and only(l): l['only']=True; n['only']+=1; keep.append(l); continue
            if l['f']<.55 and l['L']>(18 if sure else 45) and (sure or not(H or big) or l['L']>(260 if l['f']>.42 else 130)): n['guess']+=1; continue
            keep.append(l)
        r['lanes']=keep
    # a guess is only for a farm nothing traced reaches, and starts at a road
    RT=STRtree([ls for i,e,ls in RL if not e[10]]); RW=[e[4]/200 for i,e,ls in RL if not e[10]]; A=[LS(l['P']) for r in R for l in r['lanes'] if l['f']>=.55]; at=STRtree(A); HB=[BL[i][0]=='house' or Polygon(BP[i]).area>90 for i in range(len(BL))]; n['spare']=0
    for r in R:
        ok=[]
        for l in r['lanes']:
            if l['f']<.55 and l['b']>=-1:
                q=LS(l['P']); road=min(RT.geometries[RT.nearest(p)].distance(p) for p in (Point(l['P'][0]),Point(l['P'][-1])))<12; C=[Point(BC[i]) for i in r['g'] if HB[i]]; served=bool(C) and all(len(at.query(c,predicate='dwithin',distance=38)) for c in C)
                if not l.get('only') and (served or not road and q.length>28): n['spare']+=1; continue
            ok.append(l)
        r['lanes']=ok
    # no lane goes through a building
    BT=STRtree([Polygon(p).buffer(0).buffer(-1.2) for b,p in zip(BL,BP) if not(len(b)>8 and b[8] and b[8].get('gone'))]); n['wall']=0
    def out(l):
        q=LS(l['P']); k=[BT.geometries[j] for j in BT.query(q,predicate='intersects') if not BT.geometries[j].is_empty]
        if not k: return [l]
        n['wall']+=1; g=q.difference(unary_union(k).buffer(1.6)); o=[]
        for p in getattr(g,'geoms',[g]):
            if p.geom_type=='LineString' and p.length>=12: m=dict(l); m['P']=np.asarray(p.coords); m['L']=p.length; o.append(m)
        return o
    for r in R: r['lanes']=[m for l in r['lanes'] for m in out(l)]
    T=[m for l in T for m in out(l)]
    T=[m for l in T for m in cutw(l)]; deep=[inside(resample(np.asarray(l['P'],float),4.)[0]) for l in T]; Q=[LS(l['P']) for l in T]; tq=STRtree(Q); o=[]
    for l,d,q in zip(T,deep,Q):
        if d>.45:
            c=q.interpolate(.5,normalized=True); par=sum(1 for j in tq.query(c,predicate='dwithin',distance=45) if deep[j]>.45)-1
            if par or l['f']<.9 or l['L']<100: n['rows']+=1; continue
        o.append(l)
    # water with no bridge is the end of a lane; a car's width is kept from every wall
    live=[Polygon(p).buffer(0) for b,p in zip(BL,BP) if not(len(b)>8 and b[8] and b[8].get('gone'))]; WT=STRtree([g.buffer(2.1,join_style=2) for g in live]); n.update(water=0,moved=0,spur=0)
    def dry(l):
        P=resample(np.asarray(l['P'],float),2.)[0]; j=((P+HALF)//4).astype(int).clip(0,SIZE//4-1); k=np.isin(KL[j[:,1],j[:,0]],(2,12)); wet=np.zeros(len(k),bool)
        for a,b in runs(k):
            if (b-a)*2>=8: wet[a:b]=True
        if not wet.any(): return [l]
        n['water']+=1; o=[]
        for a,b in runs(~wet):
            if (b-a)*2>=20: m=dict(l); m['P']=P[a:b]; m['L']=(b-a)*2.; o.append(m)
        return o
    def clear(l):
        g=LS(l['P']); J=WT.query(g,predicate='intersects')
        if not len(J): return l
        P=resample(np.asarray(l['P'],float),1.5)[0]; P0=P.copy()
        for it in range(3):
            for i,p in enumerate(P):
                q=Point(p)
                for j in J:
                    z=WT.geometries[j]
                    if z.contains(q): t=z.exterior.interpolate(z.exterior.project(q)); P[i]=(t.x,t.y); q=t
            if len(P)>6: D=P-P0; D=np.c_[gaussian_filter1d(D[:,0],1.2,mode='nearest'),gaussian_filter1d(D[:,1],1.2,mode='nearest')]; P=P0+D
        if np.hypot(*(P-P0).T).max()<4.5: l['P']=P; n['moved']+=1
        return l
    for r in R: r['lanes']=[clear(m) for l in r['lanes'] for m in dry(l)]
    o=[clear(m) for l in o for m in dry(l)]
    # a weak line that leaves a lane and ends nowhere is not a lane
    def wig(P):
        P=resample(np.asarray(P,float),5.)[0]; P=np.c_[gaussian_filter1d(P[:,0],.7,mode='nearest'),gaussian_filter1d(P[:,1],.7,mode='nearest')]; d=np.diff(P,axis=0); c=np.diff(np.unwrap(np.arctan2(d[:,1],d[:,0]))); return float(np.degrees(np.abs(np.diff(c)).mean())) if len(c)>1 else 99
    L=[l for r in R for l in r['lanes']]+o; Q=[LS(l['P']) for l in L]; q=STRtree(Q); LT=STRtree(live); bad=set()
    for i,l in enumerate(L):
        if l['f']>=.8 or l['f']<.55: continue
        for e in (0,-1):
            p=Point(l['P'][e]); k=RT.nearest(p)
            if RT.geometries[k].distance(p)<RW[k]+14 or any(j!=i for j in q.query(p,predicate='dwithin',distance=7)) or len(LT.query(p,predicate='dwithin',distance=16)): continue
            if l['L']>60 and (meets(Point(l['P'][0])) or meets(Point(l['P'][-1]))) and wig(l['P'])<7: continue
            bad.add(id(l)); n['spur']+=1; break
    for r in R: r['lanes']=[l for l in r['lanes'] if id(l) not in bad]
    o=[l for l in o if id(l) not in bad]
    join([l for r in R for l in r['lanes']]+o,BT,n)
    json.dump([g.tolist() for g in GAPS],open(f'{WORK}/gaps.json','w')); print('taken out',n); return R,o
RT=STRtree([ls for i,e,ls in RL]); RW=[e[4]/200 for i,e,ls in RL]
def join(L,BT,n,only=False):
    # an end that stops just short of a road or of another lane, and points at it, goes on to it
    Q=[LS(l['P']) for l in L]; q=STRtree(Q); n['joined']=0
    for i,l in enumerate(L):
        if only and l['b']!=-4: continue
        P=np.asarray(l['P'],float)
        for e in (0,1):
            X=P[::-1] if e else P; p=Point(X[0]); k=min(len(X)-1,4); d=X[0]-X[k]; d=d/(np.hypot(*d)+1e-9); k=RT.nearest(p); deck=RL[k][1][10]; g=RT.geometries[k]; hw=RW[k]; c=[(g.distance(p)-hw,g,hw)]+[(Q[j].distance(p),Q[j],0) for j in q.query(p,predicate='dwithin',distance=16) if j!=i]; D,g,hw=min(c,key=lambda v:v[0])
            if deck and hw: continue      # not up onto a bridge
            if D>=16:                       # a wider gap (a loop whose last bit was missed) only where the photo shows it: paler than both sides nearly all the way
                far=[(g.distance(p)-hw,g,hw)]+[(Q[j].distance(p),Q[j],0) for j in q.query(p,predicate='dwithin',distance=42) if j!=i]; got=None
                kd=min(len(X)-1,9); dd=X[0]-X[kd]; ray=LS([X[0],X[0]+dd/(np.hypot(*dd)+1e-9)*95]); aim=[(D2,g2,h2,g2.interpolate(g2.project(p))) for D2,g2,h2 in sorted(far,key=lambda v:v[0])[:4]]
                for j in RT.query(ray,predicate='intersects'): c=RT.geometries[j].intersection(ray).representative_point(); aim.append((max(c.distance(p)-RW[j],1),RT.geometries[j],RW[j],c))
                for D2,g2,h2,t2 in aim:
                    if D2>90 or l['f']<.6 or l['b']==-2: continue
                    s2=X[0]+d*D2*.45; tt=np.linspace(0,1,24)[:,None]; B=(1-tt)**2*X[0]+2*tt*(1-tt)*s2+tt**2*np.array([t2.x,t2.y]); v=np.array([t2.x,t2.y])-X[0]
                    if v@d<.5*np.hypot(*v) or len(BT.query(LS(B),predicate='intersects')): continue
                    x0,z0=np.floor(B.min(0)-9).astype(int); w0,h0=(np.ceil(B.max(0)+9)-[x0,z0]).astype(int); ph=gaussian_filter1d(gaussian_filter1d(photo(int(x0),int(z0),int(w0),int(h0)).astype('f4').mean(2),1,axis=0),1,axis=1); f=np.gradient(B,axis=0); f=np.c_[-f[:,1],f[:,0]]/(np.hypot(*f.T)[:,None]+1e-9)
                    at=lambda S:ph[tuple(np.clip((S-[x0,z0]).astype(int),0,[w0-1,h0-1])[:,::-1].T)]
                    mid=np.max([at(B+f*o) for o in (-1.5,0,1.5)],0); side=np.maximum(at(B+f*6),at(B-f*6))
                    if (mid-side>7).mean()>(.75 if D2<46 else .85): got=B; break
                if got is not None: X=np.r_[got[::-1][:-1],X]; P=X[::-1] if e else X; n['gap']=n.get('gap',0)+1; GAPS.append(got[0])
                continue
            if D<=(1 if only else 3.2): continue
            t=g.interpolate(g.project(p)); v=np.array([t.x,t.y])-X[0]; v=v*(D/(D+hw))
            if v@d<.6*D or len(BT.query(LS([X[0],X[0]+v]),predicate='intersects')): continue
            m=int(D//2)+1; X=np.r_[X[0]+v*np.linspace(1,0,m,endpoint=False)[:,None],X]; P=X[::-1] if e else X; n['joined']+=1
        l['P']=P
def calm(L):
    # the finder's line trembles by a metre or two where the photo shows an even curve: keep the shape, lose the tremble, never more than 1.7 m from the traced line and never into a wall
    WT=STRtree([Polygon(p).buffer(0).buffer(1.6,join_style=2) for b,p in zip(BL,BP) if not(len(b)>8 and b[8] and b[8].get('gone'))]); k=0; deep=lambda X:sum(LS(X).intersection(WT.geometries[j]).length for j in WT.query(LS(X),predicate='intersects'))
    for l in L:
        P=resample(np.asarray(l['P'],float),2.)[0]
        if len(P)<10: continue
        for tol in (1.5,.9,.5):
            S=resample(np.asarray(LS(P).simplify(tol).coords),2.)[0]; m=len(S); pad=8
            if m<8: break
            E=np.r_[2*S[0]-S[pad-1:0:-1] if m>pad else S[:0],S,2*S[-1]-S[-2:-pad-1:-1] if m>pad else S[:0]]; G=np.c_[gaussian_filter1d(E[:,0],2.6,mode='nearest'),gaussian_filter1d(E[:,1],2.6,mode='nearest')]; G=G[pad-1:pad-1+m] if m>pad else G; G[0],G[-1]=P[0],P[-1]
            if max(LS(P).distance(Point(q)) for q in G)<1.7 and max(LS(G).distance(Point(q)) for q in P)<1.9 and deep(G)<=deep(P)+.05: l['P0']=P; l['P']=G; k+=1; break
    print('calmed',k)
def finish(R,T,E):
    R,T=clean(R,T); L=[l for r in R for l in r['lanes']]+T+E; calm(L)
    for l in L: l['g']=bool(l['f']<.55 and l['b']>-3)
    for q in EDITS:
        if q[0]=='del':
            k=min(range(len(L)),key=lambda k:LS(L[k]['P']).distance(Point(q[1],q[2])))
            if LS(L[k]['P']).distance(Point(q[1],q[2]))<10: L.pop(k)
            else: print('no lane at',q)
        elif q[0] in ('cut','wipe'):
            N=[]
            for l in L:
                P=l['P']; k=np.hypot(*(P-[q[1],q[2]]).T)>q[3] if q[0]=='cut' else np.array([LS(q[1]).distance(Point(p))>q[2] for p in P])
                if k.all(): N.append(l); continue
                a=np.flatnonzero(np.diff(np.r_[0,k.astype(int),0]))
                for i,j in zip(a[::2],a[1::2]):
                    if j-i>2: m=dict(l); m['P']=P[i:j]; N.append(m)
            L=N
        elif q[0]=='add': P=resample(np.array(q[1],float),2.)[0]; L.append(dict(P=np.c_[gaussian_filter1d(P[:,0],1.5,mode='nearest'),gaussian_filter1d(P[:,1],1.5,mode='nearest')],w=q[2],m=q[3],g=bool(q[4]),f=0 if q[4] else 1,b=-4,root=True))
    live=[Polygon(p).buffer(0) for b,p in zip(BL,BP) if not(len(b)>8 and b[8] and b[8].get('gone'))]; join(L,STRtree(live),{},True)
    O=[]
    for l in L:
        if 'm' not in l:
            c=[float(np.median(v)) for v in col(l.get('P0',l['P']))]; l['c']=c; e='g' in l and l['g']
            l['m']=1 if c[0]<150 and c[1]<14.5 and c[2]<9.5 and l['b']!=-2 else 2 if c[0]>198 and c[1]<12 else 3 if l['b']==-2 and (c[0]<140 or l['w']<3) or l['b']>=-1 and not e and c[0]<125 and c[1]>18 and l.get('L',0)>60 or l['b']==-3 and c[0]<150 else 0
        S=np.asarray(LS(l['P']).simplify(.2).coords); l['S']=S; l['t']=0 if l['b']>=-1 or l['b']==-4 else 1 if l['b']==-2 else 2; O.append(l)
    Y=[]
    for r in R:
        if r.get('yard') is None or not r['yard'].any(): continue
        m=cv2.resize(r['yard'],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST); m=(cv2.GaussianBlur(m.astype('f4'),(0,0),4)>.5).astype('u1'); a=np.zeros_like(r['yard'])
        for q in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
            g=Polygon((q[:,0]+.5)/4+[r['x0'],r['z0']]).buffer(0).simplify(.35)
            for g in getattr(g,'geoms',[g]):
                if g.area<60: continue
                mk=raster(r['x0'],r['z0'],r['w'],r['h'],[np.array(g.exterior.coords)]); ph=photo(r['x0'],r['z0'],r['w'],r['h']).astype('f4')[mk]; Lm=ph.mean(1); wm=np.median((ph[:,2]-ph[:,0])/(Lm+8))*100; lm=np.median(Lm); Y.append((1 if lm<150 and wm<14.5 else 2 if lm>205 and wm<11 else 0,np.array(g.exterior.coords)[:-1]))
    return O,Y
def pack(O,Y,out):
    RT=STRtree([ls for i,e,ls in RL if not e[10]]); at=lambda p:bool(len(RT.query(Point(p),predicate='dwithin',distance=9)) and any(RT.geometries[k].distance(Point(p))<RL2[k]+2.6 for k in RT.query(Point(p),predicate='dwithin',distance=9))); RL2=[e[4]/200 for i,e,ls in RL if not e[10]]      # does this end meet a public road
    dl=lambda S:(lambda q:[*map(int,q[0]),*map(int,np.diff(q,axis=0).ravel())])(np.round(S*10).astype(int))
    j=dict(v=1,lanes=[[l['t'],l['m'],round(l['w']*10),int(l['g'])|at(l['S'][0])<<1|at(l['S'][-1])<<2,*dl(l['S'])] for l in O],yards=[[m,*dl(p)] for m,p in Y]); b=gzip.compress(json.dumps(j,separators=(',',':')).encode(),9,mtime=0); open(out,'wb').write(b); print(len(O),'lanes',round(sum(LS(l['S']).length for l in O)/1000,1),'km',len(Y),'yards',len(b)//1024,'KB','materials',np.bincount([l['m'] for l in O]),'guessed',sum(l['g'] for l in O))
def view2(x0,z0,w,h,k,O,Y,out):
    im=cv2.convertScaleAbs(photo(x0,z0,w,h),alpha=1.1,beta=8); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); F=lambda P:np.round((np.asarray(P)-[x0,z0])*k*16).astype('i4')
    for m,p in Y: cv2.polylines(im,[F(p)],True,(255,255,0),1,cv2.LINE_AA,4)
    for l in O: cv2.polylines(im,[F(l['S'])],False,(255,60,255) if l['g'] else [(40,40,255),(255,120,0),(255,255,255),(0,255,0)][l['m']],1,cv2.LINE_AA,4)
    cv2.imwrite(out,im,[1,88])
if __name__=='__main__':
    R,T=pickle.load(open(f'{WORK}/area.pkl','rb')); acc=[LS(l['P']) for r in R for l in r['lanes']]+[LS(l['P']) for l in T]; E=[]
    for j,(i,e,l) in enumerate(RL):
        c=np.asarray(l.coords)
        if c[:,0].max()>4100 and c[:,0].min()<6600 and c[:,1].max()>450 and c[:,1].min()<2500: E+=[q for q in entr(j,acc) if 4130<q['P'][1][0]<6570 and 480<q['P'][1][1]<2470]
    E=[q for q in E if q['f']>.6 or q['bump']>.3]; O,Y=finish(R,T,E); pack(O,Y,f'{OUT}/lanes.json.gz')
    for n,(x,z) in enumerate(((4150,500),(5350,500),(4150,1475),(5350,1475))): view2(x,z,1200,975,1.5,O,Y,f'{WORK}/af{n}.jpg')
