from train import *
# second model: what surface it is, without the line features (for yards)
import re
src=open(f'{LANES}/train.py').read().split("if __name__=='__main__':")[1]
src='\n'.join(l[4:] for l in src.split('\n')).replace("m=MLP(X.shape[1]).fit(X,Y,W); ; p=m.p(X); print('tp',(p[Y>0]>.5).mean(),'fp',(p[Y<1]>.5).mean())","")
exec(src)
keep=[i for i,n in enumerate(nm) if not n.startswith('line') and n not in('curv','Ld8','egd8','wmd8')]; print([nm[i] for i in keep])
m=MLP(len(keep),(32,16)).fit(X[:,keep],Y,W,ep=12); m.keep=keep; p=m.p(X[:,keep]); print('tp',(p[Y>0]>.5).mean(),'fp',(p[Y<1]>.5).mean()); save(m,'surface')
