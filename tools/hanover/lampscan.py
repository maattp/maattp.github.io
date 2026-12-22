import sys,gzip,json,struct,glob,os,numpy as np
C='../../apps/hanover/cars'
for p in sorted(glob.glob(C+'/*.bin')):
    n=os.path.basename(p)[:-4]; b=gzip.decompress(open(p,'rb').read()); k,=struct.unpack('<I',b[:4]); h=json.loads(b[4:4+k]); nv=h['nv']; R=np.frombuffer(b,'u1',nv*20,4+k).reshape(nv,20); I=np.frombuffer(b,'<u4',offset=4+k+nv*20); P=R[:,:6].copy().view('<i2')*h['s']; K=R[:,7]%16
    print(f"{n} lo {h['lo']} hi {h['hi']} tex {h['tex']} lamp {h['lamp']} ground {h['ground']}")
    for l,seg in enumerate(h['lods'][:1]):
        for s in seg:
            T=I[s[0]:s[0]+s[1]].reshape(-1,3)
            for c,nm in ((4,'HEAD'),(5,'TAIL'),(6,'BLINK'),(8,'OPT'),(15,'REV')):
                q=T[K[T[:,0]]==c]
                if not len(q): continue
                for sd in (-1,1):
                    for e in ('F','R'):
                        cc=P[q].mean(1); mid=(h['lo'][2]+h['hi'][2])/2; m=(np.sign(cc[:,0]+1e-9)==sd)&((cc[:,2]<mid)==(e=='F'))
                        if m.any(): t=P[q[m]]; a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2; print('   ',nm,e,'L' if sd<0 else 'R',len(t),'area %.3f'%a,'x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f'%(t[:,:,0].min(),t[:,:,0].max(),t[:,:,1].min(),t[:,:,1].max(),t[:,:,2].min(),t[:,:,2].max()))
