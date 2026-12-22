from ent import *
from mat import col
# hand edits after looking at the picture: ('del',x,z) the lane passing nearest; ('cut',x,z,r) the points within r; ('add',points,width,material,guessed)
EDITS=json.load(open(f'{LANES}/edits.json')) if os.path.exists(f'{LANES}/edits.json') else []
def finish(R,T,E):
    L=[l for r in R for l in r['lanes']]+T+E
    for l in L: l['g']=bool(l['f']<.55 and l['b']>-3)
    for q in EDITS:
        if q[0]=='del':
            k=min(range(len(L)),key=lambda k:LS(L[k]['P']).distance(Point(q[1],q[2])))
            if LS(L[k]['P']).distance(Point(q[1],q[2]))<10: L.pop(k)
            else: print('no lane at',q)
        elif q[0]=='cut':
            N=[]
            for l in L:
                P=l['P']; k=np.hypot(*(P-[q[1],q[2]]).T)>q[3]
                if k.all(): N.append(l); continue
                a=np.flatnonzero(np.diff(np.r_[0,k.astype(int),0]))
                for i,j in zip(a[::2],a[1::2]):
                    if j-i>2: m=dict(l); m['P']=P[i:j]; N.append(m)
            L=N
        elif q[0]=='add': P=resample(np.array(q[1],float),2.)[0]; L.append(dict(P=np.c_[gaussian_filter1d(P[:,0],1.5,mode='nearest'),gaussian_filter1d(P[:,1],1.5,mode='nearest')],w=q[2],m=q[3],g=bool(q[4]),f=0 if q[4] else 1,b=-4,root=True))
    O=[]
    for l in L:
        if 'm' not in l:
            c=[float(np.median(v)) for v in col(l['P'])]; l['c']=c; e='g' in l and l['g']
            l['m']=1 if c[0]<150 and c[1]<14.5 and c[2]<9.5 and l['b']!=-2 else 2 if c[0]>198 and c[1]<12 else 3 if l['b']==-2 and (c[0]<140 or l['w']<3) or l['b']>=-1 and not e and c[0]<125 and c[1]>18 and l.get('L',0)>60 or l['b']==-3 and c[0]<150 else 0
        S=np.asarray(LS(l['P']).simplify(.15).coords); l['S']=S; l['t']=0 if l['b']>=-1 or l['b']==-4 else 1 if l['b']==-2 else 2; O.append(l)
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
