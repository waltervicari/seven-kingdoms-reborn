import sys,json,io,urllib.request
sys.path.insert(0,'.')
from comfy import *
from PIL import Image
no='text, letters, writing, numbers, runes, watermark, logo, blurry, soft focus, painting, cartoon, plastic, 3d render, people'
R={
 'hoja':('macro photograph of a light warm grey granite stone wall, rough coarse speckled grain, a few broad darker stains and shallow weathered hollows, raking light from the top left, tack sharp, high detail, photorealistic',no+', bricks, tiles, cracks, pebbles, gravel',(.45,.55),901),
 'losa':('macro photograph of a flat pale cream limestone slab, fine honed grain with tiny pits and subtle warm mottling, even soft light, tack sharp, high detail, photorealistic',no+', cracks, veins, bricks, holes, circles',(.45,.55),911),
 'esquina':('museum macro photograph of an antique ornamental corner fitting on a plain flat grey background, aged red terracotta enamel inlay with a spiral of raised hand forged polished gold wire, chiselled edges, fine wear, soft light from the top left, tack sharp, photorealistic',no+', extra ornaments, pattern on background, gems',(.32,.40),921),
 'placa':('photograph of one blank rectangular carved granite stone plaque with a chiselled bevelled stone frame and a thin inlaid aged gold line, on a flat grey background, smooth grainy empty center, soft light from the top left, highly detailed, tack sharp, photorealistic',no+', ornaments, floral, engraving, rivets',(.35,.45),931),
 'perilla':('macro product photograph of one polished solid brass dome knob on a plain flat grey background, warm gold metal with fine wear and a soft highlight, tack sharp, photorealistic',no+', engraving, pattern',(.35,.45),941),
}
def base(n): return Image.open(f'm/{n}_base.png').convert('RGB')
J=[]
def pon(n,r,k,x): J.append((f'{n}_{k}',cola(f'{n}_{k}',base(n),R[r][0],R[r][1],R[r][3],x)))
for k,x in enumerate(R['hoja'][2]): pon('hoja','hoja',k,x)
for k,x in enumerate(R['losa'][2]): pon('losa','losa',k,x)
for k,x in enumerate(R['esquina'][2]): pon('esquina_arriba_izq','esquina',k,x)
for k,x in enumerate(R['placa'][2]): pon('placa','placa',k,x)
for k,x in enumerate(R['perilla'][2]): pon('perilla','perilla',k,x)
for n,i in J: im=traer(i,f'm/{n}.png'); print(n,im and im.size,flush=True)
def g(n,w):
    i=Image.open(f'm/{n}.png'); return i.resize((w,round(i.height*w/i.width)),1)
o=Image.new('RGB',(1400,1650),(40,40,40))
for k in (0,1):
    o.paste(g(f'hoja_{k}',700),(k*700,0)); o.paste(g(f'losa_{k}',500),(k*700+100,405))
    o.paste(g(f'esquina_arriba_izq_{k}',450),(k*700+120,915)); o.paste(g(f'placa_{k}',650),(k*700+20,1370))
    o.paste(g(f'perilla_{k}',120),(k*700+580,915))
o.save('m/h1.jpg',quality=88)
