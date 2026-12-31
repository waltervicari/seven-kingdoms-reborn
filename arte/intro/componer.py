"""Junta la imagen de la intro, cuadro por cuadro: lo de 1997, lo de ahora y el paso de uno al otro. python3 arte/intro/componer.py ANCHO [--cada N] [ESCENA...]
Deja un video por escena en .sk/video/ANCHO/. Antes, en casa: componer.py --fijas. Con numpy: en la oficina. GPL-3.0-or-later. Parte de 7k-moderno.
El original nunca se suaviza ni se corre: cada punto de 1997 es un cuadrado entero en 4K. El paso va por bloques de esos puntos: se prenden con la línea de luz y abajo ya está lo de ahora."""
import math, pathlib, subprocess, sys
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
R = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'arte/intro'))
import caras, guion
from escenas import *
def fijas():
    d = R / '.sk/fijas'; d.mkdir(exist_ok=True); v, n = guion.menu(); v.save(d / 'portada-v.png'); n.save(d / 'portada-n.png'); guion.fuertes()[0].save(d / 'fuertes-v.png'); print('listo')
if '--fijas' in sys.argv: fijas(); sys.exit()
import numpy as np
from vivos_grandes import Vivo
W = int(sys.argv[1]); H = W * 9 // 16; E = W / 3840; V = R / f'.sk/video/{W}'; ORO, AGUA = (255, 206, 120), (190, 235, 255)
px = lambda x: round(x * E)
def suave(a, b, t): t = max(0., min(1., (t - a) / (b - a))); return t * t * (3 - 2 * t)
# --- de dónde sale cada cosa
def film(n, k): return Image.open(V / n / f'{min(k, DURA[n] + FUNDE + 1):04d}.jpg').convert('RGB')
VIEJAS = {'ciudad': (82, 90, 102, 101.25, 40), 'puerto': (12, 96, 24.4, 103.4, 24), 'batalla': (68, 110, 83, 118.5, 30), 'obra': (82, 101, 88.5, 108, 12)}      # dónde empieza el panorama; el medio y el ancho del calco
@lru_cache(3)
def panorama(n, paso):
    x0, z0, x, z, a = VIEJAS[n]; im = Image.open(R / f'.sk/viejas/{n}/{paso:05d}.png').convert('RGB'); alto = 13.5 if n == 'obra' else a * 9 / 16; i, j = round((x - a / 2 - x0) * 32), round((z - alto / 2 - z0) * 32)
    c = im.crop((i, j, i + round(a * 32), j + round(alto * 32))); return grande(c, W // 2 if n == 'obra' else W)
def grande(c, w): return c.resize((w, H), Image.NEAREST if w % c.width == 0 else Image.BOX if w < c.width else Image.LANCZOS)
def antes(n, k): return panorama(n, max(4, min(480, int((k * 80 / 60 - 1) // 4 * 4))) if n == 'obra' else max(1, int(k * PASOS.get(n, 12) / 60 - .5)))
@lru_cache(8)
def fija(n): im = Image.open(R / f'.sk/fijas/{n}.png').convert('RGB'); return im if W == 3840 else im.resize((W, H), Image.LANCZOS)
# --- los rótulos: van pegados a su imagen, y el paso los cambia solo
@lru_cache(4)
def _rotulo(t):
    f = ImageFont.truetype(str(R / 'frente3d/letras/LiberationSerif-Bold.ttf'), px(104)); im = Image.new('L', (px(900), px(200))); d = ImageDraw.Draw(im); d.text((px(40), px(30)), t, font=f, fill=255)
    s = im.filter(ImageFilter.GaussianBlur(px(12))).point(lambda i: min(255, int(i * 1.9))); r = Image.new('RGBA', im.size, (0, 0, 0, 0)); r.putalpha(s); r.paste(Image.new('RGBA', im.size, (236, 200, 122, 255)), (0, 0), im); return r
_aparte = None      # en los fundidos, los rótulos no se dibujan con su escena: se anotan acá y los pone cuadro()
def rotula(im, t, x=90, y=1930, fuerza=1.):
    if fuerza <= 0: return im
    if _aparte is not None: _aparte.append((t, x, y, fuerza)); return im
    r = _rotulo(t)
    if fuerza < 1: r = r.copy(); r.putalpha(r.getchannel('A').point(lambda i: int(i * fuerza)))
    im = im.copy(); im.paste(r, (px(x), px(y)), r); return im
VIEJO, NUEVO = '1997', '7K Reborn'
# --- el paso
@lru_cache(4)
def _suerte(b): return np.random.default_rng(7).random((-(-2160 // b), -(-3840 // b))).astype(np.float32)
@lru_cache(4)
def _malla(b): return np.meshgrid(np.arange(b / 2, 3840 + b / 2, b, dtype=np.float32)[:-(-3840 // b)], np.arange(b / 2, 2160 + b / 2, b, dtype=np.float32)[:-(-2160 // b)])
def paso(v, n, lejos, bloque, color=ORO, revuelto=150, brillo=None):
    """lejos(x, y): cuánto hace que pasó la luz por ese punto de la pantalla de 3840, en puntos; negativo, lo que falta. brillo(x, y): cuánta luz, de 0 a 1."""
    b = bloque; x, y = _malla(b); d = lejos(x, y); s = _suerte(b)[:d.shape[0], :d.shape[1]]; ya = d > (s - .5) * revuelto
    m = Image.fromarray((ya * 255).astype(np.uint8)).resize((d.shape[1] * b, d.shape[0] * b), Image.NEAREST).crop((0, 0, 3840, 2160)); m = m if W == 3840 else m.resize((W, H), Image.BOX)
    im = Image.composite(n, v, m); dz = d - (s - .5) * revuelto      # el bloque que se acaba de dar vuelta queda prendido un momento
    chispa = np.where(ya, np.exp(-np.maximum(dz, 0) / 34), np.exp(-np.maximum(-dz, 0) / 12)) * .8 * (brillo(x, y) if brillo else 1)
    z = Image.fromarray((np.clip(chispa, 0, 1) * 255).astype(np.uint8)).resize((d.shape[1] * b, d.shape[0] * b), Image.NEAREST).crop((0, 0, 3840, 2160)).resize((W, H), Image.BOX)
    x, y = _malla(16); d = lejos(x, y); halo = Image.fromarray((np.clip(.2 * np.exp(-(d / 260) ** 2) + .34 * np.exp(-(d / 34) ** 2), 0, 1) * 255 * (brillo(x, y) if brillo else 1)).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    luz = ImageChops.add(z.point(lambda i: int(i * .6)), halo); return ImageChops.add(im, Image.merge('RGB', [luz.point(lambda i, c=c: i * c // 255) for c in color]))
def destello(im, f, color=(225, 232, 255)): return im if f <= 0.004 else ImageChops.add(im, Image.new('RGB', im.size, tuple(int(c * f) for c in color)))
# --- las escenas: k es el cuadro de la escena
def portada(k):
    v, n = fija('portada-v'), fija('portada-n'); a, b = 112, 200
    im = rotula(v, VIEJO) if k < a else rotula(n, NUEVO)
    if a <= k < b + 12: q = -500 + 5400 * ((k - a) / (b - a)); im = _rotulos(paso(v, n, lambda x, y: (q - x - y * .35) * .94, 16, revuelto=130), suave(a + 4, a + 44, k))      # uno sale antes de que entre el otro
    return ImageEnhance.Brightness(im).enhance(suave(0, 28, k)) if k < 28 else im
def ciudad(k):
    a, b = 140, 236
    if k < a: return rotula(antes('ciudad', k), VIEJO)
    n = film('ciudad', k)
    if k > b + 12: return rotula(n, NUEVO)
    q = -400 + 4900 * (k - a) / (b - a); return _rotulos(paso(antes('ciudad', k), n, lambda x, y: q - x - y * .12, 24), suave(a + 4, a + 44, k))
def puerto(k):      # el mar nuevo entra como una ola, desde la derecha
    a, b = 88, 172
    if k < a: return rotula(antes('puerto', k), VIEJO)
    n = film('puerto', k)      # la ola llega al rótulo recién al final: cambia solo, por la mitad
    if k > b + 14: return rotula(n, NUEVO)
    q = 4350 - 5200 * (k - a) / (b - a); return _rotulos(paso(antes('puerto', k), n, lambda x, y: x - q - 130 * np.sin(y / 330 + k * .05) - 60 * np.sin(y / 141 - k * .09), 25, AGUA, 170), suave(a + 14, b - 14, k))
def obra(k):
    d = 1920 * (1 - suave(336, 398, k)); n = film('obra', k)
    if d <= 0: return rotula(n, NUEVO)
    D = px(d); im = Image.new('RGB', (W, H)); im.paste(n, (px(d * 1600 / 1920), 0)); im = rotula(im, NUEVO, 90 + d); im.paste(antes('obra', k), (D - W // 2, 0)); im = rotula(im, VIEJO, fuerza=1 - suave(330, 352, k))
    g = Image.new('L', (W, 1)); g.putdata([int(255 * min(1, .75 * math.exp(-((x - D) / (26 * E)) ** 2) + (abs(x - D) < 4 * E))) for x in range(W)]); g = g.resize((W, H)); f = min(1, d / 120)
    return ImageChops.add(im, Image.merge('RGB', [g.point(lambda i, c=c: int(i * c / 255 * f)) for c in ORO]))
def fuertes(k):
    a, cada = 150, 18.75; v = fija('fuertes-v')
    if k < a: return rotula(v, VIEJO)
    n = film('fuertes', k); fin = a + 9 * cada
    if k > fin + 66: return rotula(n, NUEVO)
    lugares = [(1920 + (-12 + i % 5 * 6) * 128, 1080 + ((-4 if i < 5 else 4) + .5) * 128) for i in range(10)]
    def lejos(x, y):
        d = np.full(x.shape, -9999., np.float32)
        for i, (cx, cy) in enumerate(lugares):
            t = k - a - i * cada
            if t >= 0: d = np.maximum(d, 470 * (1 - math.exp(-t / 9)) + 2.2 * max(0, k - fin - 14) ** 1.85 - np.hypot(x - cx, (y - cy) * 1.0))
        return d
    def brillo(x, y):      # cada círculo se apaga al frenar y alumbra sólo su propio borde, no el de los que ya cambiaron; al final se abren todos juntos
        d = np.zeros(x.shape, np.float32); borde = lejos(x, y)
        for i, (cx, cy) in enumerate(lugares):
            t = k - a - i * cada
            if t >= 0: suyo = 470 * (1 - math.exp(-t / 9)) + 2.2 * max(0, k - fin - 14) ** 1.85 - np.hypot(x - cx, y - cy); d = np.maximum(d, math.exp(-t / 9) * np.exp((suyo - borde) / 60))
        return np.maximum(d, .5 * suave(fin + 14, fin + 32, k))
    return _rotulos(paso(v, n, lejos, 32, revuelto=90, brillo=brillo), suave(a + 4 * cada, a + 6 * cada, k))
_vivos = {}
def viva(q, t, dura, i, w, h):      # lo que más se mueve, pasada la mitad de lo que está a la vista
    n = q[0] if q[0] in caras.MITICOS else f'unidad{q[0]}{"_" + q[1] if q[1] else ""}'
    if n not in _vivos: _vivos[n] = Vivo(n)
    z = _vivos[n]; return z.en(max(0, z.tope - dura * (.45 + i * .37 % .3)) + t, w, h)
@lru_cache(60)
def vieja(q, w, h): im = caras.vieja(*q); return grande_a(im, w, h)
def grande_a(im, w, h): return im.resize((w, h), Image.NEAREST) if w >= im.width * 6 else im.resize((w, h), Image.BICUBIC)
def pared(quienes, columnas, veces, aire, gira, k, dura):      # gira(i): en qué cuadro se da vuelta cada una
    filas = -(-len(quienes) // columnas); w, h = 42 * veces, 34 * veces; im = Image.new('RGB', (W, H), caras.FONDO); x0, y0 = (3840 - columnas * w - (columnas - 1) * aire) / 2, (2160 - filas * h - (filas - 1) * aire) / 2
    for i, q in enumerate(quienes):
        g = gira(i)
        if g is None: continue
        t = (k - g) / 20; x, y = x0 + i % columnas * (w + aire), y0 + i // columnas * (h + aire); a, b = px(x), px(y); aw, ah = px(w), px(h)
        c = vieja(q, aw, ah) if t < .5 else viva(q, (k - g) / CPS, dura, i, aw, ah)
        if 0 < t < 1:
            e = abs(math.cos(math.pi * t)); m = max(1, round(aw * e)); c = ImageEnhance.Brightness(c.resize((m, ah), Image.BILINEAR)).enhance(.55 + .45 * e + (.5 * math.sin(math.pi * t) if t > .5 else 0)); a += (aw - m) // 2
        im.paste(c, (a, b))
    return im
def acerca(im, e): return im if e <= 1.0001 else im.transform((W, H), Image.AFFINE, (1 / e, 0, W / 2 * (1 - 1 / e), 0, 1 / e, H / 2 * (1 - 1 / e)), Image.BICUBIC)
def _rotulos(im, f, y=1930): return rotula(rotula(im, VIEJO, y=y, fuerza=1 - 2 * f), NUEVO, y=y, fuerza=2 * f - 1)
def cargos(k):      # la cara de todos los demás, una sola, se abre en las seis; el rey y el general ya tenían la suya
    q = [(1, c) for c in caras.CARGOS]; abre = suave(56, 100, k); w, h, aire = 840, 680, 60; x0, y0 = 150, 370; gira = lambda i: 131 + i * 9.4
    if k >= 104: return _rotulos(pared(q, 4, 20, 60, gira, k, 2.5), suave(150, 210, k))
    im = pared(q, 4, 20, 60, lambda i: 9999 if i < 2 else None, k, 1)
    for i in range(2, 8):      # la grande se achica hacia su lugar, y las otras crecen, cada una desde su rincón, justo en lo que deja libre: nunca se tocan
        e = 2 - abre if i == 2 else abre; m, n = px(w * e), px(h * e)
        if min(m, n) < 2: continue
        a, b = x0 + i % 4 * (w + aire), y0 + i // 4 * (h + aire); im.paste(vieja((1, ''), m, n), (px(a), px(b)) if i == 2 else (px(a + w) - m, px(b + h) - n))
    for i in (0, 1): im.paste(vieja((1, caras.CARGOS[i]), px(w), px(h)), (px(x0 + i * (w + aire)), px(y0)))
    return rotula(im, VIEJO)
def etnias(k): return _rotulos(acerca(pared(caras.DIEZ, 5, 17, 40, lambda i: 75 + (i % 5 + i // 5) * 12.5, k, 3), 1 + .035 * suave(170, 400, k)), suave(90, 160, k), 2008)
def miticos(k):
    q = [(n,) for n in caras.MITICOS]; a = 113; im = pared(q, 5, 17, 40, lambda i: a - 12 if k >= a else 9999, max(k, a + 8) if k >= a else k, 5.6); im = _rotulos(acerca(im, 1 + .045 * suave(a + 10, 560, k)), 1. if k >= a else 0., 2008)
    return destello(im, max(0, 1 - (k - a) / 16) ** 1.6 if k >= a else 0)
def batalla(k):
    a = 113; im = rotula(antes('batalla', k), VIEJO) if k < a else rotula(film('batalla', k), NUEVO); return destello(im, .85 * max(0, 1 - (k - a) / 13) ** 1.6 if k >= a else 0)
def paisaje(k): return rotula(film('paisaje', k), NUEVO, fuerza=1 - suave(230, 285, k))
def titulo(k): im = Image.open(V / f'titulo/{min(k, DURA["titulo"] - 1):04d}.jpg').convert('RGB'); return im if im.width == W else im.resize((W, H), Image.LANCZOS)
QUE = {n: globals()[n] for n, _ in ESCENAS}; ORDEN = [n for n, _ in ESCENAS]
def callada(n, k):      # la imagen sin rótulos, y los rótulos que llevaba
    global _aparte
    _aparte = []; im = QUE[n](k); r, _aparte = _aparte, None; return im, r
SALE, ENTRA = 8, (9, 19)      # en un fundido, un rótulo termina de salir en SALE, y recién después entra el otro
def cuadro(x):
    n, k = x; i = ORDEN.index(n)
    if not i or k > ENTRA[1] or n in CORTE: return QUE[n](k).tobytes()
    im, entran = callada(n, k); p = ORDEN[i - 1]; salen = callada(p, DURA[p] + min(k, FUNDE))
    if k < FUNDE: im = Image.blend(salen[0], im, suave(-1, FUNDE, k))
    for r in entran: im = rotula(im, *r[:3], fuerza=r[3] * (1 if r in salen[1] else suave(*ENTRA, k)))      # el que está en las dos no se mueve
    for r in salen[1]:
        if r not in entran: im = rotula(im, *r[:3], fuerza=r[3] * (1 - suave(-1, SALE, k)))
    return im.tobytes()
if __name__ == '__main__' and '--foto' in sys.argv:      # sólo unos cuadros, para mirarlos: --foto CARPETA ESCENA:K...
    d = R / sys.argv[3]; d.mkdir(parents=True, exist_ok=True)
    for x in sys.argv[4:]: n, k = x.split(':'); Image.frombytes('RGB', (W, H), cuadro((n, int(k)))).save(d / f'{n}-{int(k):03d}.jpg', quality=93)
    sys.exit()
if __name__ == '__main__':
    from multiprocessing import Pool
    a = sys.argv[2:]; cada = 1
    if '--cada' in a: i = a.index('--cada'); cada = int(a[i + 1]); del a[i:i + 2]
    for n in a or ORDEN:
        sale = V / f'{n}.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(CPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '7', str(sale)], stdin=subprocess.PIPE)
        with Pool(9 if W > 2000 else 16) as q:
            for c in q.imap(cuadro, [(n, k) for k in range(0, DURA[n], cada)], chunksize=2): p.stdin.write(c)
        p.stdin.close(); print(n, 'ok' if p.wait() == 0 else 'FALLA', flush=True)
