from find import *
def col(P,off=0):
    lo=np.floor(P.min(0)).astype(int)-4; w,h=map(int,np.ceil(P.max(0)).astype(int)+5-lo); a=photo(int(lo[0]),int(lo[1]),w,h).astype('f4'); a=cv2.GaussianBlur(a,(0,0),.6); n=dirs(P); q=P+n*off-lo-.5; v=np.stack([map_coordinates(a[...,k],[q[:,1],q[:,0]],order=1,mode='nearest') for k in range(3)],1); L=v.mean(1); return L,(v[:,2]-v[:,0])/(L+8)*100,(2*v[:,1]-v[:,2]-v[:,0])/(L+8)*100
if __name__=='__main__':
    from ent import resample
    r=np.random.default_rng(0)
    for g in (0,1):
        q=[]
        for i,e,l in RL:
            if e[7] or e[6]!=g or l.length<100 or r.random()>.4: continue
            X,_,_=resample(np.asarray(l.coords),4.); 
            if np.abs(X).max()>HALF-20: continue
            c=[np.median(v) for v in col(X,1.5)]; q.append(c)
        q=np.array(q); print('gravel' if g else 'paved',len(q)); print(np.percentile(q,[5,25,50,75,95],axis=0).round(1))
    R,T=pickle.load(open(f'{WORK}/area.pkl','rb')); q=np.array([[np.median(v) for v in col(l['P'])]+[l['f'],l['L'],l['w']] for r_ in R for l in r_['lanes']]); print(np.percentile(q,[5,25,50,75,95],axis=0).round(1))
    for r_ in R:
        for l in r_['lanes']:
            if l['L']>25: c=[np.median(v) for v in col(l['P'])]; print(l['P'][len(l['P'])//2].round(),np.round(c,1),round(l['w'],1),round(l['f'],2))
