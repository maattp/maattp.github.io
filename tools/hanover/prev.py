import requests,io,sys
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor as P
def g(n):
    try: return n,Image.open(io.BytesIO(requests.get(f'https://cdn.polyhaven.com/asset_img/thumbs/{n}.png?width=256&height=256',timeout=20).content)).convert('RGB').resize((230,230))
    except Exception as e: return n,Image.new('RGB',(230,230),'red')
N=sys.argv[2:]
with P(12) as p: r=list(p.map(g,N))
C=8; im=Image.new('RGB',(C*232,-(-len(r)//C)*246)); d=ImageDraw.Draw(im)
for i,(n,t) in enumerate(r): im.paste(t,(i%C*232,i//C*246)); d.text((i%C*232+3,i//C*246+232),n,fill='white')
im.save(sys.argv[1])
