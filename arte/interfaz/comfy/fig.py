import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[3])
import sys; sys.path.insert(0,'.')
from comfy import *
from PIL import Image, ImageOps, ImageFilter
F=RAIZ+'/frente3d/arte/interfaz/'
no='text, letters, numbers, watermark, blurry, soft focus, flat, cartoon, clay, plasticine, plaster, smooth, toy, low detail, vector icon'
base='museum photograph, {}, medieval, richly detailed, worn real materials, sharp fine texture, strong side light from the top left, photorealistic'
# nombre: (qué es, color de partida)
P={'corona':('a jeweled gold king crown with red and blue gemstones',(200,150,50)),
 'ataca':('two crossed forged steel swords with leather wrapped grips and brass guards',(140,145,150)),
 'martillo':('a blacksmith hammer with a forged iron head and an oak wood handle',(125,95,70)),
 'yunque':('a black forged iron anvil and a smith hammer',(95,95,100)),
 'escudo':('a painted wooden zulu war shield with cowhide and two iron spears',(150,100,60)),
 'camello':('a brown two humped camel with woven red saddle cloth, fur detail',(160,115,70)),
 'cobra':('a brown leather money bag tied with cord next to a stack of gold coins',(150,110,60)),
 'regala':('an open human hand with leather sleeve offering gold coins',(190,135,95)),
 'monedas':('two stacks of old hammered gold coins with embossed crosses',(200,155,55)),
 'patrulla':('three medieval spearmen in chainmail and steel helmets with long spears',(125,115,105)),
 'soldado':('a medieval soldier in chainmail with a spear and a round painted wooden shield',(130,110,95)),
 'recluta':('two medieval villagers in wool tunics shaking hands over a wooden table',(150,105,75)),
 'entrena':('a medieval captain in armor drilling three recruits in tunics',(140,110,85)),
 'llave':('an old forged iron key with ornate bow',(110,105,100)),
}
def entrada(n,c):
    a=Image.open(F+f'figura_{n}.webp').convert('RGBA'); al=a.getchannel('A')
    g=ImageOps.grayscale(a.convert('RGB'))
    t=Image.merge('RGB',[g.point(lambda v,k=k:min(255,int(v*k/170))) for k in c])
    f=Image.new('RGB',a.size,(206,196,172)); f.paste(t,(0,0),al)
    return f.resize((a.width*6,a.height*6),1)
J=[(n,cola('f_'+n,entrada(n,c),base.format(q),no,1201,.62)) for n,(q,c) in P.items()]
for n,i in J:
    g=traer(i,f'm/f_{n}.png'); print(n,flush=True)
