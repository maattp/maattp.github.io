"""Silos and grain bins: round, flat or domed tops 5 to 30 m high beside farm buildings, from the 1 m lidar. Writes WORK/silo.pkl and a sheet to look at."""
from find import *
def seg(h):
    """round things in a height patch: threshold downwards from each high spot and keep the shape when it is a disc with a steep side"""
    out=[]; H=h.copy(); s=cv2.blur(h,(3,3)); pk=np.argwhere((s==cv2.dilate(s,np.ones((5,5))))&(s>4.6)); used=np.zeros(h.shape,bool)
    for z,x in sorted(pk.tolist(),key=lambda p:-s[p[0],p[1]]):
        if used[z,x]: continue
        t=s[z,x]; best=None
        for dr in (1.5,2.5,3.5):
            m=(h>max(3.,t-dr)).astype('u1'); n,l,st,c=cv2.connectedComponentsWithStats(m,connectivity=4); k=l[z,x]
            if not k: continue
            A=st[k,4]; w,d=st[k,2:4]
            if not 7<=A<=110 or max(w,d)/min(w,d)>1.35: continue
            comp=(l==k).astype('u1'); ring=cv2.dilate(comp,np.ones((3,3),'u1'),iterations=2)-cv2.dilate(comp,np.ones((3,3),'u1')); drop=t-np.median(h[ring>0]); fill=A/(np.pi/4*w*d)
            if fill<.8 or drop<3.2: continue
            sm=float(h[cv2.erode(comp,np.ones((3,3),'u1'))>0].std()) if A>12 else .3
            if best is None or A>best['A']: best=dict(x=c[k][0]+.5,z=c[k][1]+.5,A=float(A),D=float(2*np.sqrt(A/np.pi)),H=float(np.percentile(h[comp>0],80)),top=float(t),drop=float(drop),sm=sm,fill=float(fill))
        if best: used|=(np.hypot(*(np.indices(h.shape)[::-1]-np.array([best['x'],best['z']])[:,None,None]))<best['D']); out.append(best)
    return out
if __name__=='__main__':
    G=clusters(); out=[]
    for g in G:
        if not any(BL[i][0] in('barn','shed','industrial') and Polygon(BP[i]).area>90 for i in g): continue
        P=np.concatenate([BP[i] for i in g]); a=np.floor(P.min(0)-22).astype(int); b=np.ceil(P.max(0)+22).astype(int)
        if (b-a).max()>900: continue
        for q in seg(ndsm(int(a[0]),int(a[1]),int(b[0]-a[0]),int(b[1]-a[1]))):
            q['x']+=int(a[0]); q['z']+=int(a[1]); p=Point(q['x'],q['z']); q['in']=next((i for i in g if Polygon(BP[i]).buffer(.5).contains(p)),-1); ph=photo(int(q['x'])-2,int(q['z'])-2,4,4).astype('f4').mean((0,1)); q['L']=float(ph.mean()); q['gr']=float((ph[1]-(ph[0]+ph[2])/2)/(ph.mean()+8)*100); q['wm']=float((ph[2]-ph[0])/(ph.mean()+8)*100); out.append(q)
    pickle.dump(out,open(f'{WORK}/silo.pkl','wb')); print(len(out),'in a known building',sum(q['in']>=0 for q in out))
    out.sort(key=lambda q:q['sm']); T=[]
    for n,q in enumerate(out[:: max(1,len(out)//108)][:108]):
        x,z=int(q['x']),int(q['z']); im=cv2.resize(photo(x-16,z-16,32,32),(150,150),interpolation=cv2.INTER_CUBIC); hh=cv2.resize(np.clip(ndsm(x-16,z-16,32,32)*12,0,255).astype('u1'),(150,150)); cv2.circle(im,(75,75),int(q['D']/2*4.7),(0,0,255),1); cv2.putText(im,f"{q['sm']:.2f} H{q['H']:.0f} D{q['D']:.0f} L{q['L']:.0f}",(2,11),0,.36,(255,255,255),1); cv2.putText(im,f"g{q['gr']:.0f} w{q['wm']:.0f} f{q['fill']:.2f} d{q['drop']:.0f}",(2,146),0,.36,(0,255,255),1); T.append(np.hstack([im,cv2.cvtColor(hh,cv2.COLOR_GRAY2BGR)]))
    while len(T)%9: T.append(np.zeros_like(T[0]))
    cv2.imwrite(f'{WORK}/silo.jpg',np.vstack([np.hstack(T[i:i+9][:6]) for i in range(0,len(T),9)][:12]))
