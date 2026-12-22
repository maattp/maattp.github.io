"""Real buildings in the lidar and the photo which buildings.json.gz lacks: smooth, box-like shapes 2 to 25 m high with no known outline near. Writes WORK/miss.pkl and sheets to look at; the ones that hold go into missing.json by number."""
from lib import *
T=2048; PAD=8; kx=np.tile(np.arange(-2,3,dtype='f4'),(5,1)); polys=STRtree([Polygon(p).buffer(0) for i,p in enumerate(BP) if i not in PH]) if 'PH' in globals() else None
if __name__=='__main__':
    import find; from find import *
    G=find.phantoms(); I=[i for i in range(len(BP)) if i not in G and not (BL[i][5]>>1&1)]; pg=[Polygon(BP[i]).buffer(0) for i in I]; t=STRtree(pg); out=[]
    for z0 in range(-HALF,HALF,T):
        for x0 in range(-HALF,HALF,T):
            w=T+2*PAD; h=ndsm(x0-PAD,z0-PAD,w,w); B=lambda a:cv2.blur(a,(5,5)); m=B(h); sx=cv2.filter2D(h,-1,kx/25); sz=cv2.filter2D(h,-1,kx.T/25); rv=np.sqrt(np.maximum(B(h*h)-m*m-(sx**2+sz**2)/2,0))
            ok=((h>2.1)&(h<25)&(rv<.16)&(np.hypot(sx,sz)/2<1.1)).astype('u1')
            for i in t.query(Polygon([(x0-PAD,z0-PAD),(x0+w,z0-PAD),(x0+w,z0+w),(x0-PAD,z0+w)])): cv2.fillPoly(ok,[np.round((np.array(pg[i].buffer(3).exterior.coords)-[x0-PAD,z0-PAD])*16-8).astype('i4')],0,shift=4)
            ok=cv2.morphologyEx(ok,cv2.MORPH_OPEN,np.ones((3,3),'u1')); n,l,st,c=cv2.connectedComponentsWithStats(ok,connectivity=4)
            for i in range(1,n):
                if st[i,4]<18: continue
                X,Z=c[i]+[x0-PAD,z0-PAD]
                if not(x0<=X<x0+T and z0<=Z<z0+T) or max(abs(X),abs(Z))>HALF-40: continue
                a,b,ww,hh=st[i,:4]; s=(l[b:b+hh,a:a+ww]==i); q=np.argwhere(s)[:,::-1].astype('f4'); (cx,cy),(rw,rd),an=cv2.minAreaRect(q); A=len(q); R=A/((rw+1)*(rd+1)); H=h[b:b+hh,a:a+ww][s]
                # the whole shape, edges and all, against the ground round it
                e=2; box=h[max(0,b-e):b+hh+e,max(0,a-e):a+ww+e]; full=(box>.55*np.median(H)); out.append(dict(p=(float(cx+a+x0-PAD+.5),float(cy+b+z0-PAD+.5)),w=rw+1,d=rd+1,a=an,A=A,R=R,H=float(np.median(H)),fill=float(A/max(1,full.sum())),rv=float(rv[b:b+hh,a:a+ww][s].mean())))
        print(z0,len(out),flush=True)
    for q in out:
        x,z=q['p']; r=int(max(3,min(q['w'],q['d'])*.35)); ph=photo(int(x)-r,int(z)-r,2*r,2*r).astype('f4').mean((0,1)); q['L']=float(ph.mean()); q['gr']=float((ph[1]-(ph[0]+ph[2])/2)/(ph.mean()+8)*100); q['wm']=float((ph[2]-ph[0])/(ph.mean()+8)*100)
    pickle.dump(out,open(f'{WORK}/miss.pkl','wb')); print(len(out))
