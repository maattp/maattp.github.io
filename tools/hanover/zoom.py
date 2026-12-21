import sys,cv2,numpy as np,json
# zoom.py src cx cz half srcHalf  x0 z0 x1 z1 out [rects.json]
src,cx,cz,h,x0,z0,x1,z1,out=sys.argv[1],*map(float,sys.argv[2:9]),sys.argv[9]
im=cv2.imread(src); s=im.shape[0]/(2*h); f=lambda x,z:(int((x-cx+h)*s),int((z-cz+h)*s)); a,b=f(x0,z0),f(x1,z1); k=1500/(x1-x0)
c=cv2.resize(im[a[1]:b[1],a[0]:b[0]],None,fx=k/s,fy=k/s,interpolation=cv2.INTER_CUBIC)
if len(sys.argv)>10:
    for r in json.load(open(sys.argv[10])):
        p=cv2.boxPoints(((float((r[0]-x0)*k),float((r[1]-z0)*k)),(r[2]*k,r[3]*k),r[4])); cv2.polylines(c,[np.int32(p)],1,(0,0,255),2)
for g in range(int(x0)//20*20,int(x1)+1,20):
    if g>=x0: p=int((g-x0)*k); cv2.line(c,(p,0),(p,c.shape[0]),(255,255,0),1); cv2.putText(c,str(g),(p+2,14),0,.5,(0,255,255),1)
for g in range(int(z0)//20*20,int(z1)+1,20):
    if g>=z0: p=int((g-z0)*k); cv2.line(c,(0,p),(c.shape[1],p),(255,255,0),1); cv2.putText(c,str(g),(2,p-3),0,.5,(0,255,255),1)
cv2.imwrite(out,c)
