import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[4])
import sys; sys.path.insert(0,'.')
exec(open('gen.py').read().split('J=[]')[0])
from PIL import Image, ImageDraw, ImageFilter
S=RAIZ+'/frente3d/arte/menus/'
J=[]
for n in ['esquina_arriba_der','esquina_abajo_izq','esquina_abajo_der']: J.append((n+'_0',cola(n+'_0',base(n),R['esquina'][0],R['esquina'][1],921,.32)))
J.append(('placa_hundida_0',cola('placa_hundida_0',base('placa_hundida'),R['placa'][0],R['placa'][1],931,.35)))
# la pared a 3840x2160, con detalle por pedazos
grande=Image.open('m/hoja_0.png').resize((3840,2160),1)
P=[(x,y) for y in (0,696,1392) for x in (0,1248,2496)]
for k,(x,y) in enumerate(P): J.append((f'h{k}',cola(f'h{k}',grande.crop((x,y,x+1344,y+768)),R['hoja'][0],R['hoja'][1],960+k,.30)))
for n,i in J: traer(i,f'm/{n}.png'); print(n,flush=True)
acum=grande.copy()
for k,(x,y) in enumerate(P):
    t=Image.open(f'm/h{k}.png'); m=Image.new('L',t.size,0)
    ImageDraw.Draw(m).rectangle((48 if x else -100, 36 if y else -100, 1344-48 if x<2496 else 1500, 768-36 if y<1392 else 900),fill=255)
    acum.paste(t,(x,y),m.filter(ImageFilter.GaussianBlur(20)))
acum.save('m/hoja_4k.png',compress_level=1)
