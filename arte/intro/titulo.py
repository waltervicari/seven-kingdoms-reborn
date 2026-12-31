"""El final de la intro: sobre la pared de la portada se prende el logo, le pasa un brillo, y cae la chapa «REBORN». Termina con todo donde lo pone el menú (menu_portada.gd).
python3 arte/intro/titulo.py CARPETA [--cada N] [--cuadro N] [--4k]. GPL-3.0-or-later. Parte de 7k-moderno."""
import math, random, sys, pathlib
from multiprocessing import Pool
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
R = pathlib.Path(__file__).resolve().parents[2] / 'frente3d/arte/menus'
F = 2 if '--4k' in sys.argv else 1
W, H, U, X0 = 1920 * F, 1080 * F, 1.8 * F, 240 * F       # píxeles por punto del menú, y dónde empieza su hoja de 800x600
CUADROS, CLAVA, VUELVE = 225, 75, 135    # en treintavos: 7,5 s; a los 2,5 s cae la chapa; desde ahí el título va a su lugar
LOGO, CHAPA = (168, 0, 466, 182), (530, 104, 186, 110)
def suave(a, b, t): t = max(0, min(1, (t - a) / (b - a))); return t * t * (3 - 2 * t)
def carga():
    global fondo, logo, chapa, brasas
    f = Image.open(R / 'fondo.webp').convert('RGB'); e = max(W / f.width, H / f.height); f = f.resize((round(f.width * e), round(f.height * e)), Image.LANCZOS)
    fondo = f.crop(((f.width - W) // 2, (f.height - H) // 2, (f.width - W) // 2 + W, (f.height - H) // 2 + H))
    logo, chapa = (Image.open(R / f'{n}.webp').convert('RGBA') for n in ('logo', 'reborn'))
    random.seed(5); brasas = [(random.uniform(0, W), random.uniform(0, H), F * random.uniform(40, 130), F * random.uniform(-25, 25), F * random.uniform(1, 3.2), random.random() * 6) for _ in range(90)]
def cuadro(i):      # sesenta por segundo
    k = i / 2; t = k / 30; v = suave(VUELVE, CUADROS - 25, k); grande = 1.62 - .07 * suave(0, VUELVE, k); e = grande + (1 - grande) * v      # de grande y al medio, a su lugar
    cx, cy = (LOGO[0] + LOGO[2] / 2) * U + X0, LOGO[3] / 2 * U
    dx, dy = (W / 2 + 0 - cx) * (1 - v), (H * .47 - cy) * (1 - v)
    golpe = k - CLAVA; tiembla = 14 * F * math.exp(-golpe / 5) if golpe >= 0 else 0
    sx, sy = tiembla * math.sin(k * 2.9), tiembla * math.cos(k * 3.7)
    luz = suave(0, 45, k) * (.42 + .58 * v)
    im = ImageEnhance.Brightness(fondo).enhance(luz)
    if tiembla > F: im = ImageChops.offset(im, round(sx * .5), round(sy * .5))
    # las brasas de la batalla, que se apagan antes de llegar al menú
    capa = Image.new('RGB', (W, H)); d = ImageDraw.Draw(capa); vive = suave(0, 20, k) * (1 - v)
    for x, y, sube, corre, r, f in brasas:
        px, py = (x + corre * t + 12 * F * math.sin(t * 1.7 + f)) % W, (y - sube * t) % H; b = vive * (.55 + .45 * math.sin(t * 5 + f)); d.ellipse((px - r, py - r, px + r, py + r), fill=(int(255 * b), int(130 * b), int(35 * b)))
    im = ImageChops.add(im, ImageChops.add(capa, capa.filter(ImageFilter.GaussianBlur(5 * F))))
    def pone(p, caja, crece=1., alfa=1., brillo=None):
        w, h = caja[2] * U * e * crece, caja[3] * U * e * crece
        x = cx + dx + ((caja[0] + caja[2] / 2) * U + X0 - cx) * e + sx - w / 2; y = cy + dy + ((caja[1] + caja[3] / 2) * U - cy) * e + sy - h / 2
        q = p.resize((round(w), round(h)), Image.LANCZOS)
        if brillo is not None and -.3 < brillo < 1.3:      # el reflejo que lo cruza
            banda = Image.new('L', q.size); g = ImageDraw.Draw(banda); m = brillo * q.width; a = q.width * .035
            for j in range(12, 0, -1): z = a * j / 4; g.polygon([(m - z + q.height * .3, 0), (m + z + q.height * .3, 0), (m + z - q.height * .3, q.height), (m - z - q.height * .3, q.height)], fill=int(150 * (1 - j / 13)))
            c = q.convert('RGB'); claro = ImageChops.multiply(c, Image.merge('RGB', (banda,) * 3)); claro = ImageChops.add(claro, claro); r = ImageChops.add(c, claro); r.putalpha(q.getchannel('A')); q = r
        if alfa < 1: q.putalpha(q.getchannel('A').point(lambda i: int(i * alfa)))
        x0, y0 = math.floor(x), math.floor(y); im.paste(q, (x0, y0), q)
    sale = suave(3, 32, k)
    if sale:
        p = logo
        if sale < 1: r, g, b = logo.convert('RGB').split(); q = 1 - sale; r = Image.merge('RGB', (r.point(lambda i: int(i * (1 + 1.1 * q))), g.point(lambda i: int(i * (1 - .35 * q))), b.point(lambda i: int(i * (1 - .5 * q))))); r.putalpha(logo.getchannel('A')); p = r      # entra al rojo, y se enfría
        pone(p, LOGO, 1 + .05 * (1 - sale), sale, (k - 38) / 32)
    if golpe >= -7:
        c = max(0, -golpe / 7); pone(chapa, CHAPA, 1 + 2.6 * c * c, 1 - .75 * c, (golpe - 30) / 26)
    if 0 <= golpe < 9:                                      # el fogonazo del golpe
        b = 1 - golpe / 9; z = Image.new('RGB', (W // 4, H // 4)); g = ImageDraw.Draw(z); mx, my = (cx + dx + ((CHAPA[0] + CHAPA[2] / 2) * U + X0 - cx) * e) / 4, (cy + dy + ((CHAPA[1] + CHAPA[3] / 2) * U - cy) * e) / 4; r = (40 + golpe * 9) * F
        g.ellipse((mx - r * 1.5, my - r, mx + r * 1.5, my + r), fill=(int(210 * b), int(150 * b), int(80 * b))); im = ImageChops.add(im, z.filter(ImageFilter.GaussianBlur(22 * F)).resize((W, H), Image.BICUBIC))
    im.save(f'{D}/{i:04d}.jpg', quality=96, subsampling=0)
D = sys.argv[1]
if __name__ == '__main__':
    pathlib.Path(D).mkdir(parents=True, exist_ok=True); dice = lambda q: int(sys.argv[sys.argv.index(q) + 1]) if q in sys.argv else 0
    with Pool(5, carga) as q: q.map(cuadro, [dice('--cuadro')] if '--cuadro' in sys.argv else range(0, 2 * CUADROS, dice('--cada') or 1), chunksize=4)
