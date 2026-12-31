"""Junta lo de 1997 con lo de ahora, escena por escena: python3 arte/intro/armar.py CARPETA [ESCENA...]. Lo de 1997 sale de vieja.py y lo de ahora de fijas.py (guion.py dice qué es qué).
Lo viejo se agranda un número entero de veces, sin suavizar. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'arte/intro')); sys.dont_write_bytecode = True
from guion import ESCENAS
W, H, FRANJA = 3840, 2160, 200
FONDO, ORO = (14, 12, 11), (214, 178, 104)
def letra(n): return ImageFont.truetype(str(R / 'frente3d/arte/menus/letra.ttf') if (R / 'frente3d/arte/menus/letra.ttf').exists() else '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', n)
def texto(d, x, y, t, n, color=ORO): d.text((x, y), t, font=letra(n), fill=color, anchor='mm')
def lado(vieja, nueva):
    im = Image.new('RGB', (W * 2 + 40, H + FRANJA), FONDO); im.paste(vieja, (0, FRANJA)); im.paste(nueva, (W + 40, FRANJA)); d = ImageDraw.Draw(im)
    texto(d, W // 2, FRANJA // 2, '1997', 120); texto(d, W + 40 + W // 2, FRANJA // 2, '7K Reborn', 120); return im
def sola(im): f = Image.new('RGB', (W, H + FRANJA), FONDO); f.paste(im, (0, FRANJA)); texto(ImageDraw.Draw(f), W // 2, FRANJA // 2, '7K Reborn', 120); return f
if __name__ == '__main__':
    d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True); cuales = sys.argv[2:]; hechas = []
    for k, (nombre, seg, arma) in enumerate(ESCENAS, 1):
        f = d / f'{k:02d}-{nombre}.jpg'
        if not cuales or nombre in cuales:
            v = arma(); im = sola(v) if isinstance(v, Image.Image) else lado(*v)
            for q in (93, 90, 86, 80, 74):
                im.save(f, quality=q, subsampling=0 if q > 88 else 2, optimize=True)
                if f.stat().st_size < 20e6: break
            print(f.name, im.size, q, round(f.stat().st_size / 1e6, 1), 'MB', flush=True)
        if f.exists(): hechas.append((k, nombre, seg, f))
    if not cuales:      # el guion: todas en orden, con su número y sus segundos
        col, w, h, aire = 2, 1880, 552, 24; filas = -(-len(hechas) // col); g = Image.new('RGB', (col * (w + aire) + aire, filas * (h + 70 + aire) + aire + 110), FONDO); t = ImageDraw.Draw(g)
        texto(t, g.width // 2, 66, f'7K Reborn — {sum(e[1] for e in ESCENAS)} s', 60)
        for n, (k, nombre, seg, f) in enumerate(hechas):
            x, y = aire + n % col * (w + aire), 110 + aire + n // col * (h + 70 + aire); im = Image.open(f); im.thumbnail((w, h), Image.LANCZOS)
            t.text((x, y + 30), f'{k}', font=letra(50), fill=ORO, anchor='lm'); t.text((x + w, y + 30), f'{seg} s', font=letra(44), fill=ORO, anchor='rm'); g.paste(im, (x + (w - im.width) // 2, y + 64))
        g.save(d / 'guion.jpg', quality=92); print('guion.jpg', g.size)
