"""Contact sheet from park.mjs sheets: contact.py out cells(0,1,..) cols sheet...   (sheets have 3 cells per row, 2 rows unless COLS says otherwise)"""
import sys, os; from PIL import Image, ImageDraw
out, cells, cols, *f = sys.argv[1:]; cells = [int(c) for c in cells.split(',')]; cols = int(cols); sc = int(os.environ.get('COLS', 3)); ims = []
for x in f:
    im = Image.open(x); w = im.width // sc; h = int(w * .625)
    for c in cells: a = im.crop((c % sc * w, c // sc * h, c % sc * w + w, c // sc * h + h)); ImageDraw.Draw(a).text((8, 6), os.path.basename(x)[:-4], fill=(255, 40, 40)); ims.append(a)
W = 2400 // cols; H = int(W * .625); o = Image.new('RGB', (W * cols, H * -(-len(ims) // cols)))
for i, a in enumerate(ims): o.paste(a.resize((W, H), Image.LANCZOS), (i % cols * W, i // cols * H))
o.save(out, quality=86)
