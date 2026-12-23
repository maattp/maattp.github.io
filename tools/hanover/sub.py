from datadir import DATA
import sys,io,json,requests,numpy as np,cv2,rasterio
from PIL import Image
from geo import *
cx,cz,h,n,out=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
r=requests.get('https://ws.geoservices.lrc.gov.on.ca/arcgis5/rest/services/AerialImagery/GEO_Imagery_Data_Service_2023to2027/ImageServer/exportImage',params=dict(bbox=f'{E0+cx-h},{N0-cz-h},{E0+cx+h},{N0-cz+h}',bboxSR=2958,imageSR=2958,size=f'{n},{n}',format='jpg',bandIds='0,1,2',f='image'),timeout=55)
im=cv2.cvtColor(np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')),cv2.COLOR_RGB2BGR); cv2.imwrite(out+'_raw.png',im); s=n/(2*h)
for b in json.load(open(DATA + '/raw/overture.json')):
    for g in ([b['g']['coordinates']] if b['g']['type']=='Polygon' else b['g']['coordinates']):
        x,z=ll2w(*np.array(g[0])[:,:2].T); 
        if abs(x.mean()-cx)<h and abs(z.mean()-cz)<h: cv2.polylines(im,[np.int32(np.c_[(x-cx+h)*s,(z-cz+h)*s])],1,(0,0,255),2)
q=rasterio.open(DATA + '/raw/ndsm.tif').read(1,window=((int(HALF+cz-h),int(HALF+cz+h)),(int(HALF+cx-h),int(HALF+cx+h))))
m=cv2.resize(((q>250)&(q<1100)).astype('u1'),(n,n),interpolation=0); c,_=cv2.findContours(m,0,2); cv2.drawContours(im,[k for k in c if cv2.contourArea(k)>60*s*s],-1,(0,255,255),1)
for k in range(-int(h),int(h)+1,100):
    p=int((k+h)*s); cv2.putText(im,str(int(cx+k)),(p,12),0,.45,(255,255,0),1); cv2.putText(im,str(int(cz+k)),(2,p+4),0,.45,(255,255,0),1)
cv2.imwrite(out+'.jpg',im)
