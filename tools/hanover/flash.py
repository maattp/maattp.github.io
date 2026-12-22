"""Rank one-frame blinks in a frame sequence: flash.py dir -> prints worst frames, saves dir/worst.jpg (before, blink, after of the worst spot)"""
import sys,glob,numpy as np
from PIL import Image
d=sys.argv[1]; fs=sorted(glob.glob(d+'/0*.jpg')); A=[np.asarray(Image.open(f).convert('L').resize((600,350),Image.BOX),'f4') for f in fs]; R=[]
for i in range(4,len(A)-4):
    # away and back again within w frames: motion does not do that
    sp=np.max([np.clip(np.minimum(abs(A[i]-A[i-w]),abs(A[i]-A[i+w]))-1.5*abs(A[i-w]-A[i+w]),0,None) for w in(1,2,3,4)],0); b=sp[:350,:600].reshape(35,10,60,10).mean((1,3)); j=np.unravel_index(b.argmax(),b.shape); R.append((b.max(),(b>4).mean()*100,i,j))
R.sort(reverse=True)
for r in R[:8]: print('frame %d  block blink %.1f/255  area %.2f%%  at x %d y %d'%(r[2],r[0],r[1],r[3][1]*20+10,r[3][0]*20+10))
best={}
for r in R:
    if r[3] not in best: best[r[3]]=r
for k,r in sorted(best.items(),key=lambda a:-a[1][0])[:10]: print('  spot x %d y %d: %.1f at frame %d'%(k[1]*20+10,k[0]*20+10,r[0],r[2]))
print('median area %.3f%%'%np.median([r[1] for r in R])); i,(y,x)=R[0][2],R[0][3]; cx,cy=x*20+10,y*20+10; bx=(max(0,cx-200),max(0,cy-150),max(0,cx-200)+400,max(0,cy-150)+300)
o=Image.new('RGB',(1200,300)); [o.paste(Image.open(fs[i+k]).crop(bx),(400*(k+1),0)) for k in(-1,0,1)]; o.save(d+'/worst.jpg')
