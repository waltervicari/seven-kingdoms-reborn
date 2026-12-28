import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[4])
import random
from PIL import Image, ImageFilter, ImageDraw, ImageChops, ImageStat
S=RAIZ+'/'; F=S+'frente3d/arte/menus/'; L=S+'arte/interfaz/limpias/I_IF/'
o=Image.open(L+'OPTIONS.png').convert('RGB')
def mosaico(caja, w, h, semilla):
    """Un fondo parejo con pedazos de una zona lisa del original, fundidos en los bordes."""
    r=random.Random(semilla); t=o.crop(caja); tw,th=t.size
    sal=t.resize((w,h),3)
    m=Image.new('L',(tw,th),0); ImageDraw.Draw(m).rectangle((tw//6,th//6,tw-tw//6,th-th//6),fill=255); m=m.filter(ImageFilter.GaussianBlur(min(tw,th)/12))
    for y in range(-th//2,h,th//3):
        for x in range(-tw//2,w,tw//4):
            p=t
            if r.random()<.5: p=p.transpose(Image.FLIP_LEFT_RIGHT)
            if r.random()<.5: p=p.transpose(Image.FLIP_TOP_BOTTOM)
            sal.paste(p,(x+r.randint(-8,8),y+r.randint(-6,6)),m)
    return sal
# pared: el granito de arriba y de los costados
g=mosaico((130,14,680,88),800,450,3)
b=o.resize((80,60),1).filter(ImageFilter.GaussianBlur(4)).resize((800,450),3).convert('L')
media=ImageStat.Stat(b).mean[0]
luz=b.point(lambda v:int(max(96,min(154,128+(v-media)*.45))))
g=ImageChops.overlay(g,Image.merge('RGB',(luz,luz,luz)))
g.resize((1344,768),3).save('m/hoja_base.png')
# losa: la piedra lisa de adentro del tablero grande
g=mosaico((66,103,176,160),256,256,5)
g.resize((1024,1024),3).save('m/losa_base.png')
# piezas: la de ahora sobre gris liso (mismo dibujo y medida, que es el del original)
for n in ['esquina_arriba_izq','esquina_arriba_der','esquina_abajo_izq','esquina_abajo_der','placa','placa_hundida','perilla']:
    a=Image.open(F+n+'.webp').convert('RGBA'); w,h=a.size
    esc=1024/max(w,h); W,H=(int(round(w*esc/8))*8,int(round(h*esc/8))*8)
    f=Image.new('RGB',a.size,(128,128,128)); f.paste(a,(0,0),a)
    f.resize((W,H),1).save(f'm/{n}_base.png')
