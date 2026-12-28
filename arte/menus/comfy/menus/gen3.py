import pathlib as _p; RAIZ=str(_p.Path(__file__).resolve().parents[4])
import sys; sys.path.insert(0,'.')
exec(open('gen.py').read().split('J=[]')[0])
from PIL import Image
S=RAIZ+'/frente3d/arte/menus/'
def sobre(n):
    a=Image.open(S+n+'.webp').convert('RGBA'); e=1024/max(a.size)
    f=Image.new('RGB',a.size,(128,128,128)); f.paste(a,(0,0),a)
    return f.resize((max(256,round(a.width*e/8)*8),round(a.height*e/8)*8),1)
clara='museum macro photograph of an antique ornamental corner fitting on a plain flat grey background, carved pale limestone inlay with a spiral of raised hand forged polished gold wire, chiselled edges, fine wear, soft light from the top left, tack sharp, photorealistic'
oro='macro product photograph of a small aged solid brass fitting on a plain flat grey background, warm gold metal with fine hammered wear, bevelled edges, tack sharp, photorealistic'
J=[]
for n in ['esquina_clara_arriba_izq','esquina_clara_arriba_der','esquina_clara_abajo_izq','esquina_clara_abajo_der']: J.append((n+'_0',cola(n+'_0',sobre(n),clara,R['esquina'][1],971,.32)))
for n in ['barra','flecha_arriba','flecha_abajo']: J.append((n+'_0',cola(n+'_0',sobre(n),oro,R['perilla'][1],981,.30)))
for n,i in J: im=traer(i,f'm/{n}.png'); print(n,im.size,flush=True)
o=Image.new('RGB',(1600,800),(40,40,40))
for k,(n,i) in enumerate(J):
    t=Image.open(f'm/{n}.png'); t.thumbnail((390,390)); o.paste(t,(k%4*400,k//4*400))
o.save('m/h3.jpg',quality=88)
