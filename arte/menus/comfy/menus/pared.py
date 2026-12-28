import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[4])
import random
from PIL import Image, ImageFilter, ImageDraw, ImageChops, ImageStat, ImageEnhance
S=RAIZ+'/'
o=Image.open(S+'arte/interfaz/limpias/I_IF/OPTIONS.png').convert('RGB')
t=Image.open('m/hoja_0.png').convert('RGB'); t=t.resize((1120,640),1); tw,th=t.size; r=random.Random(7)
sal=t.resize((3840,2160),1)
m=Image.new('L',(tw,th),0); ImageDraw.Draw(m).rectangle((110,80,tw-110,th-80),fill=255); m=m.filter(ImageFilter.GaussianBlur(40))
for y in range(-100,2160,440):
    for x in range(-150,3840,800):
        p=t.transpose(Image.FLIP_LEFT_RIGHT) if r.random()<.5 else t
        sal.paste(p,(x+r.randint(-60,60),y+r.randint(-40,40)),m)
# las manchas y vetas grises del original, detrás
b=o.resize((80,60),1).filter(ImageFilter.GaussianBlur(3)).resize((3840,2160),3).convert('L')
media=ImageStat.Stat(b).mean[0]
ruido=Image.effect_noise((60,34),60).resize((3840,2160),3).filter(ImageFilter.GaussianBlur(20))
luz=b.point(lambda v:int(max(92,min(150,128+(v-media)*.3))))

sal=ImageEnhance.Contrast(sal).enhance(.9); sal=ImageEnhance.Brightness(sal).enhance(.98)
sal=ImageChops.overlay(sal,Image.merge('RGB',(luz,luz,luz)))
sal=sal.filter(ImageFilter.UnsharpMask(2,120,2))
g=Image.effect_noise((1920,1080),38).resize((3840,2160),3).filter(ImageFilter.GaussianBlur(.6)); sal=ImageChops.overlay(sal,Image.merge('RGB',(g,g,g)))
sal=ImageChops.multiply(sal,Image.new('RGB',sal.size,(252,248,240)))
sal.save(S+'frente3d/arte/menus/hoja.webp',quality=90,method=6)
a=sal.resize((1920,1080),1).crop((0,0,600,600)); w=o.resize((1440,1080),1).crop((0,0,600,600))
c=Image.new('RGB',(1210,600)); c.paste(w,(0,0)); c.paste(a,(610,0)); c.save('m/pared-vs.jpg',quality=92)
