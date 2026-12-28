"""Le pone a un retrato (.sk/retratos/NOMBRE.png, sin fondo) lo que tienen los íconos de 1997, medido en I_UNITLI.RES: el filete dorado de un punto, con brillos en las
esquinas y en la mitad de cada lado; el borde rojo vivo de adentro, y el fondo rojo muy oscuro, apenas moteado (verde el de las armas, y azul verdoso el de los barcos). Y lo deja en frente3d/arte/interfaz/retratos/NOMBRE.webp.
python3 arte/interfaz/retratos/marco.py caravana. No copia puntos del original. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[3]
SALE = RAIZ / "frente3d/arte/interfaz/retratos"
K = 16                              # puntos nuestros por cada uno del original, que mide 46 x 38
A, B = 46 * K, 38 * K
IMPORTAR = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://arte/interfaz/retratos/%s"

[params]

compress/mode=2
compress/high_quality=true
compress/normal_map=2
mipmaps/generate=true
mipmaps/limit=-1
process/fix_alpha_border=true
detect_3d/compress_to=0
"""


def mezcla(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def tramos(t, paradas):
    for (a, c), (b, d) in zip(paradas, paradas[1:]):
        if t <= b:
            return mezcla(c, d, (t - a) / (b - a))
    return paradas[-1][1]


# (cerca, lejos): el rojo de la gente, los dioses y la caravana; el verde de las armas y el azul verdoso de los barcos
ROJO, VERDE, MAR = ((92, 6, 4), (50, 2, 2)), ((10, 92, 22), (3, 40, 12)), ((6, 96, 100), (2, 44, 52))
FONDOS = {**dict.fromkeys(("catapulta", "balista", "canon", "puercoespin", "lanzallamas", "unicornio"), VERDE), **dict.fromkeys(("mercante", "transporte", "carabela", "galeon"), MAR)}


def fondo(cerca, lejos):
    z = random.Random(5)
    im = Image.new("RGB", (A, B))
    im.putdata([mezcla(cerca, lejos, min(1, (((x / A - .62) * 1.1) ** 2 + (y / B - .55) ** 2) ** .5 * 1.5)) for y in range(B) for x in range(A)])
    motas = Image.new("L", (46, 38))
    motas.putdata([z.randrange(96, 160) for _ in range(46 * 38)])
    motas = motas.resize((A, B), Image.BICUBIC).convert("RGB")
    return ImageChops.multiply(im, motas.point(lambda v: min(255, v + 95)))


def borde_rojo(im, desde=K):
    rojo = Image.new("L", (A, B), 0)
    ImageDraw.Draw(rojo).rectangle((desde, desde, A - desde - 1, B - desde - 1), outline=255, width=K * 3 // 4)
    rojo = rojo.filter(ImageFilter.GaussianBlur(K * .45))
    im.paste(Image.new("RGB", (A, B), (176, 10, 4)), mask=rojo.point(lambda v: v * 3 // 4))


def filete(im):
    """Un punto de oro, en relieve."""
    d = ImageDraw.Draw(im)
    ORO = [(0, (250, 226, 74)), (.06, (206, 160, 100)), (.22, (160, 122, 54)), (.40, (196, 158, 92)), (.5, (250, 232, 96))]      # de la esquina a la mitad del lado
    PERFIL = [(0, .52), (.16, .80), (.34, 1.22), (.55, 1.0), (.82, .66), (1, .34)]                                       # de afuera a adentro
    for i in range(K):
        t = (i + .5) / K
        f = next(p + (q - p) * (t - a) / (b - a) for (a, p), (b, q) in zip(PERFIL, PERFIL[1:]) if t <= b)
        for largo, punto in ((A, lambda x, i: ((x, i), (x, B - 1 - i))), (B, lambda y, i: ((i, y), (A - 1 - i, y)))):
            for x in range(i, largo - i):
                u = min(x, largo - 1 - x) / (largo - 1)
                c = tramos(min(u, .5), ORO)
                for n, donde in enumerate(punto(x, i)):
                    luz = f if n == 0 else f * .86                                    # la luz viene de arriba y de la izquierda
                    d.point(donde, tuple(min(255, round(v * luz)) for v in c))


SIN_FILETE = {"caravana"}                 # el marco de oro lo pone el panel por fuera (RetratoInterfaz): con el filete adentro, salen dos


def retrato(nombre):
    figura = Image.open(RAIZ / f".sk/retratos/{nombre}.png").convert("RGBA")
    assert figura.size == (A, B), f"{nombre}: tiene que medir {A} x {B}"
    im = fondo(*FONDOS.get(nombre, ROJO))
    borde_rojo(im, 0 if nombre in SIN_FILETE else K)
    hay = figura.getchannel("A")
    sombra = ImageChops.offset(hay, K // 3, K // 3).filter(ImageFilter.GaussianBlur(K * .8))        # un halo oscuro: el contorno se lee también a 46 x 38
    im.paste(Image.new("RGB", (A, B), (14, 0, 0) if nombre not in FONDOS else (0, 6, 4)), mask=sombra.point(lambda v: v * 4 // 5 if nombre not in FONDOS else v // 2))
    im.paste(figura.convert("RGB"), mask=hay)
    if nombre not in SIN_FILETE:
        filete(im)
    SALE.mkdir(parents=True, exist_ok=True)
    s = SALE / f"{nombre}.webp"
    im.save(s, quality=94, method=6)
    if not (importar := s.with_name(s.name + ".import")).exists():
        importar.write_text(IMPORTAR % s.name)
    print(f"{s.name}: {A} x {B}, {s.stat().st_size / 1e3:.0f} KB")


for n in sys.argv[1:]:
    retrato(n)
