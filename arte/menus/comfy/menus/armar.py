import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[4])
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageStat
S=RAIZ+'/frente3d/arte/menus/'
O='m/antes/'
import os, shutil
os.makedirs(O,exist_ok=True)
N=['losa_menu','losa_menu_relieve','esquina_arriba_izq','esquina_arriba_der','esquina_abajo_izq','esquina_abajo_der','placa','placa_hundida','perilla','barra','flecha_arriba','flecha_abajo']+['esquina_clara_'+x for x in ('arriba_izq','arriba_der','abajo_izq','abajo_der')]
for n in N:
    if not os.path.exists(O+n+'.webp'): shutil.copy(S+n+'.webp',O+n+'.webp') if os.path.exists(S+n+'.webp') else None
def webp(im,n,**k): im.save(S+n+'.webp',**k)
# la pared la arma pared.py
# losa: sin costura y suave
a=Image.open('m/losa_1.png').convert('RGB').resize((1024,1024),1)
r=ImageChops.offset(a,512,512)
m=Image.new('L',(1024,1024),0); ImageDraw.Draw(m).rectangle((150,150,874,874),fill=255); m=m.filter(ImageFilter.GaussianBlur(60))
e=Image.new('L',(1024,1024),255); ImageDraw.Draw(e).rectangle((0,0,1023,1023),outline=0,width=40); m=ImageChops.multiply(m,e.filter(ImageFilter.GaussianBlur(20)))
l=Image.composite(a,r,m); l=ImageEnhance.Contrast(l).enhance(.8); l=ImageEnhance.Brightness(l).enhance(.97)
webp(l,'losa_menu',quality=92,method=6)
g=l.convert('L')
def liso(i,rad):   # desenfoque que da la vuelta
    t=Image.new('L',(1536,1536))
    for x in (-768,256,1280):
        for y in (-768,256,1280): t.paste(i,(x,y))
    return t.filter(ImageFilter.GaussianBlur(rad)).crop((256,256,1280,1280))
z=ImageChops.subtract(liso(g,1.2),liso(g,14),1,128)
def canal(dx,dy): return ImageChops.subtract(ImageChops.offset(z,-dx,-dy),ImageChops.offset(z,dx,dy),1,128).point(lambda v:int(128-(v-128)*.55))
rel=Image.merge('RGB',(canal(1,0),canal(0,1),z.point(lambda v:int(128+(v-128)*.6))))
webp(rel,'losa_menu_relieve',lossless=True)
def pieza(n,fuente):
    v=Image.open(O+n+'.webp').convert('RGBA'); al=v.getchannel('A')
    nu=Image.open(f'm/{fuente}.png').convert('RGB').resize(v.size,1)
    nucleo=al.point(lambda x:255 if x>235 else 0).filter(ImageFilter.GaussianBlur(.8))
    o=Image.composite(nu,v.convert('RGB'),nucleo); o.putalpha(al); webp(o,n,quality=95,method=6,exact=True)
for n in N[2:6]+N[9:]: pieza(n,n+'_0')
pieza('placa','placa_0'); pieza('placa_hundida','placa_hundida_0'); pieza('perilla','perilla_0')
# prueba de la costura
c=Image.new('RGB',(2048,2048))
for x in (0,1024):
    for y in (0,1024): c.paste(l,(x,y))
c.resize((800,800),1).save('m/costura.jpg')

# los puntos ocres marcados de la losa, que al repetirse se notan
_a=Image.open(S+'losa_menu.webp').convert('RGB')
_m=_a.convert('HSV').split()[1].point(lambda x:255 if x>62 else 0).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(2))
Image.composite(_a.filter(ImageFilter.MedianFilter(15)),_a,_m).save(S+'losa_menu.webp',quality=92,method=6)
