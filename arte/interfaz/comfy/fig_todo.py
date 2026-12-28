import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[3])
from PIL import Image,ImageDraw,ImageFilter
import glob,os
O=RAIZ+'/frente3d/arte/interfaz/'; S=O
ns=sorted(os.path.basename(f)[2:-4] for f in glob.glob('m/f_*.png'))
# (después, a las apagadas se les subió la claridad: ver LEEME.md)
C=176; W=8; c=Image.new('RGB',(W*C,((len(ns)+W-1)//W)*(C+16)),(232,222,195)); d=ImageDraw.Draw(c)
for k,n in enumerate(ns):
    a=Image.open(O+f'figura_{n}.webp').convert('RGBA'); al=a.getchannel('A')
    nu=Image.open(f'm/f_{n}.png').convert('RGB').resize(a.size,1).filter(ImageFilter.UnsharpMask(1.2,80,2))
    nu.putalpha(al); nu.save(S+f'figura_{n}.webp',quality=95,method=6,exact=True)
    x,y=(k%W)*C,(k//W)*(C+16); c.paste(nu,(x,y),nu); d.text((x+6,y+C),n,fill=(0,0,0))
c.save('m/figuras-todas.png'); print(len(ns),sorted(set(os.path.basename(f)[7:-5] for f in glob.glob(O+'figura_*.webp'))-set(ns)))
