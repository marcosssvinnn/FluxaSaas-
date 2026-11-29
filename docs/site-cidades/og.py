import sys
from PIL import Image, ImageDraw, ImageFont
src='/home/user/FluxaSaas-/site-fluxa/assets/og/cidade-bombinhas.png'
base=Image.open(src).convert('RGB')
# find exact box of white city text in region
px=base.load(); xs=[];ys=[]
for y in range(370,500):
    for x in range(40,800):
        r,g,b=px[x,y]
        if r>200 and g>200 and b>200: xs.append(x);ys.append(y)
print('box',min(xs),min(ys),max(xs),max(ys))
top,bot=min(ys),max(ys)
for slug,name in [(a.split('=')[0],a.split('=')[1]) for a in sys.argv[1:]]:
    im=base.copy(); d=ImageDraw.Draw(im)
    d.rectangle([40,top-6,805,bot+6],fill=(10,39,64))
    size=96
    while True:
        f=ImageFont.truetype('montserrat.ttf',size); f.set_variation_by_axes([800])
        bb=d.textbbox((0,0),name,font=f)
        if bb[2]-bb[0]<=720: break
        size-=2
    h=bb[3]-bb[1]
    d.text((min(xs)-bb[0], bot-bb[3]),name,font=f,fill=(255,255,255))
    im.save(f'/home/user/FluxaSaas-/site-fluxa/assets/og/cidade-{slug}.png',optimize=True)
    print(slug,size)
