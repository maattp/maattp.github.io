import sys; from PIL import Image
o,c,*f=sys.argv[1:]; c=int(c); a=[Image.open(x).convert('RGB') for x in f]; w,h=a[0].size; k=min(1,2000/(w*c)); w,h=int(w*k),int(h*k); im=Image.new('RGB',(w*c,h*-(-len(a)//c)))
for i,x in enumerate(a): im.paste(x.resize((w,h),Image.LANCZOS),(i%c*w,i//c*h))
im.save(o,quality=88)
