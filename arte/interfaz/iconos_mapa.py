"""Los íconos del minimapa, dibujados con curvas propias: una silueta por clase de cosa, para leerla a nueve píxeles. Salen en una sola imagen de cuadros de
128: en el rojo, dónde va el color del reino; en el verde, los detalles claros; en el azul, la luz del bisel; en el alfa, la silueta con su contorno y su
sombra (minimapa_icono.gdshader). Los cuatro que hay que reconocer (pueblo, fuerte, sede y guarida) van además abajo, dibujados píxel por píxel en dos tamaños,
para una pantalla de 1080 y una de 1440: achicados, los de arriba no se entienden. python3 arte/interfaz/iconos_mapa.py [muestra.png]. GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import pathlib
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).parents[2]
FINAL, V = 128, 8                                 # de cada cuadro, y cuántas veces más grande se dibuja
L = 1024
N = 16                                            # ORDEN en minimapa3d.gd


def lienzo():
    i = Image.new("L", (L, L), 0)
    return i, ImageDraw.Draw(i)


def pol(d, puntos, v=255):
    d.polygon([(x * L / 100, y * L / 100) for x, y in puntos], fill=v)


def ova(d, x1, y1, x2, y2, v=255):
    d.ellipse([x1 * L / 100, y1 * L / 100, x2 * L / 100, y2 * L / 100], fill=v)


def rec(d, x1, y1, x2, y2, v=255, r=0.0):
    d.rounded_rectangle([x1 * L / 100, y1 * L / 100, x2 * L / 100, y2 * L / 100], radius=r * L / 100, fill=v)


def lin(d, puntos, ancho, v=255):
    q = [(x * L / 100, y * L / 100) for x, y in puntos]
    a = ancho * L / 100
    d.line(q, fill=v, width=round(a), joint="curve")
    for x, y in q:
        d.ellipse([x - a / 2, y - a / 2, x + a / 2, y + a / 2], fill=v)


def pueblo():                                     # dos casas de techo a dos aguas, una delante de la otra
    f, d = lienzo()
    pol(d, [(50, 14), (90, 46), (82, 46), (82, 82), (38, 82), (38, 40)])
    pol(d, [(32, 34), (62, 60), (56, 60), (56, 86), (12, 86), (12, 60), (4, 60)])
    c, e = lienzo()
    rec(e, 27, 66, 40, 86)
    s, g = lienzo()                               # el corte entre las dos
    lin(g, [(33, 33), (62, 59), (57, 60), (57, 84)], 5)
    return f, c, s


def fuerte():                                     # una torre entre dos lienzos, con almenas
    f, d = lienzo()
    pol(d, [(8, 88), (8, 44), (20, 44), (20, 52), (30, 52), (30, 24), (26, 24), (26, 8), (38, 8), (38, 17), (45, 17), (45, 8), (55, 8), (55, 17), (62, 17), (62, 8), (74, 8), (74, 24), (70, 24), (70, 52),
            (80, 52), (80, 44), (92, 44), (92, 88)])
    c, e = lienzo()
    rec(e, 41, 62, 59, 88)
    ova(e, 41, 53, 59, 71)
    rec(e, 45, 31, 55, 43, r=3)
    s, _ = lienzo()
    return f, c, s


def sede():                                       # un templo: frontón y basamento del color del reino, y columnas claras. El mismo dibujo que los chicos
    f, d = lienzo()
    pol(d, [(50, 4), (97, 34), (97, 42), (3, 42), (3, 34)])
    rec(d, 6, 40, 94, 80)
    rec(d, 2, 78, 98, 94)
    c, e = lienzo()
    s, g = lienzo()
    rec(g, 2, 42.5, 98, 46)
    rec(g, 2, 76, 98, 79.5)
    for x in (6, 29.7, 53.4, 77.1):
        rec(e, x, 45, x + 17, 77)
        rec(g, x + 17, 44, x + 23.7, 78)
    rec(g, 94, 40, 98, 78)
    return f, c, s


def guarida():                                    # una calavera de cráneo redondo, igual a las chicas: nadie bueno vive ahí
    f, d = lienzo()
    ova(d, 8, 5, 92, 77)
    rec(d, 27, 60, 73, 95, r=6)
    c, _ = lienzo()
    s, e = lienzo()
    rec(e, 21, 34, 43, 56, r=7)
    rec(e, 57, 34, 79, 56, r=7)
    pol(e, [(50, 57), (57, 69), (43, 69)])
    for x in (39, 50, 61):
        lin(e, [(x, 79), (x, 95)], 4)
    return f, c, s


def mina():                                       # la boca, en la ladera, con el pico
    f, d = lienzo()
    pol(d, [(4, 88), (24, 40), (38, 26), (52, 12), (66, 28), (80, 44), (96, 88)])
    s, e = lienzo()
    pol(e, [(32, 88), (32, 62), (40, 50), (60, 50), (68, 62), (68, 88)])
    c, e = lienzo()
    lin(e, [(30, 90), (30, 60), (39, 47), (61, 47), (70, 60), (70, 90)], 6.5)
    return f, c, s


def puerto():                                     # un ancla
    f, d = lienzo()
    lin(d, [(50, 26), (50, 86)], 14)
    lin(d, [(28, 40), (72, 40)], 12)
    ova(d, 36, 4, 64, 32)
    lin(d, [(50 + 38 * math.cos(math.radians(a)), 50 + 38 * math.sin(math.radians(a))) for a in range(12, 169, 6)], 14)
    pol(d, [(98, 62), (80, 40), (74, 70)])
    pol(d, [(2, 62), (20, 40), (26, 70)])
    s, e = lienzo()
    ova(e, 44, 12, 56, 24)
    c, _ = lienzo()
    return f, c, s


def bloque():                                     # cualquier otra construcción: el cuadrado del 2D, tallado
    f, d = lienzo()
    rec(d, 8, 8, 92, 92, r=9)
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


def tropa():
    f, d = lienzo()
    ova(d, 14, 14, 86, 86)
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


def barco():
    f, d = lienzo()
    pol(d, [(4, 62), (96, 62), (82, 86), (20, 86)])
    rec(d, 45, 6, 52, 64)
    pol(d, [(56, 8), (92, 54), (56, 54)])
    pol(d, [(41, 16), (41, 54), (12, 54)])
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


def vuela():                                      # lo que anda por el aire: unas alas
    f, d = lienzo()
    pol(d, [(50, 26), (62, 40), (98, 18), (88, 52), (64, 62), (50, 90), (36, 62), (12, 52), (2, 18), (38, 40)])
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


def yacimiento():                                 # una piedra tallada: va siempre en negro, como en el 2D
    f, d = lienzo()
    pol(d, [(30, 12), (70, 12), (94, 40), (50, 92), (6, 40)])
    c, _ = lienzo()
    s, e = lienzo()
    lin(e, [(8, 40), (92, 40)], 3)
    lin(e, [(34, 40), (50, 88), (66, 40), (50, 14), (34, 40)], 3)
    return f, c, s


def pelea():                                      # dos espadas cruzadas, donde el 2D pone una cruz
    f, d = lienzo()
    for m in (1, -1):
        x = lambda q: 50 + m * (q - 50)
        pol(d, [(x(8), 8), (x(22), 10), (x(74), 64), (x(64), 74), (x(10), 22)])
        lin(d, [(x(56), 80), (x(80), 56)], 9)
        lin(d, [(x(70), 70), (x(88), 88)], 11)
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


def tornado():
    f, d = lienzo()
    for x1, y1, x2, y2 in ((6, 6, 94, 32), (16, 26, 82, 48), (28, 43, 74, 61), (38, 57, 66, 73), (42, 70, 58, 95)):
        ova(d, x1, y1, x2, y2)
    s, e = lienzo()
    for x1, x2, y in ((14, 86, 24), (24, 74, 42), (36, 66, 57), (44, 60, 70)):
        lin(e, [(x1, y - 3), ((x1 + x2) / 2, y + 3), (x2, y - 3)], 3.2)
    c, _ = lienzo()
    return f, c, s


def aro():                                        # el latido de lo que atacan
    f, d = lienzo()
    ova(d, 4, 4, 96, 96)
    ova(d, 18, 18, 82, 82, 0)
    c, _ = lienzo()
    s, _ = lienzo()
    return f, c, s


ORDEN = [pueblo, fuerte, sede, guarida, mina, puerto, bloque, tropa, barco, vuela, yacimiento, pelea, tornado, aro]


def correr(i, x, y):
    q = Image.new("L", (L, L), 0)
    q.paste(i, (x, y))
    return q


def cuadro(que):
    """Cada uno, con aire para el contorno: ocupa el 78 % de su cuadro."""
    f, c, s = que()
    f = ImageChops.subtract(f, s)
    def chico(i):
        m = round(L * .78)
        return correr(i.resize((m, m), Image.LANCZOS), (L - m) // 2, (L - m) // 2)
    borrosa = lambda i, r: i.filter(ImageFilter.GaussianBlur(r))
    f, c = chico(f), chico(ImageChops.multiply(c, f))
    gordo = borrosa(ImageChops.lighter(f, chico(s)), 26).point(lambda v: max(0, min(255, (v - 9) * 9)))      # el contorno: unos seis centésimos del cuadro
    sombra = correr(borrosa(gordo, 34), 26, 34).point(lambda v: v * .62)
    b = borrosa(f, 20)
    luz = ImageChops.add(ImageChops.subtract(correr(b, -18, -18), correr(b, 18, 18), 1.6, 128), Image.new("L", (L, L), 0))
    if que is aro:
        gordo, sombra, luz = f, Image.new("L", (L, L), 0), Image.new("L", (L, L), 128)
    return Image.merge("RGBA", (f, c, luz, ImageChops.lighter(gordo, sombra))).resize((FINAL, FINAL), Image.BOX)


# Los chicos, tal cual salen en la pantalla. # el contorno y lo oscuro; o el color; + con más luz; - a la sombra; w lo claro
CHICOS = {pueblo: ("""
....##....
...#++#...
..#++oo#..
.#++oooo#.
#++oooooo#
##------##
.#------#.
.#--##--#.
.#--##--#.
.#--##--#.
.########.""", """
......##......
.....#++#.....
....#++oo#....
...#++oooo#...
..#++oooooo#..
.#++oooooooo#.
#++oooooooooo#
###--------###
..#--------#..
..#--------#..
..#--####--#..
..#--####--#..
..#--####--#..
..#--####--#..
..##########.."""), fuerte: ("""
####.##.####
#++######oo#
#++##oo##oo#
#++oooooooo#
.#++oooooo#.
.#+oooooo-#.
.#+ooooo--#.
.#+oowwo--#.
.#+owwww--#.
.#+owwww--#.
#++owwwwo--#
############""", """
####..####..####
#++#..#oo#..#oo#
#++####oo####oo#
#++oooooooooooo#
#+oooooooooooo-#
.#++ooooooooo-#.
.#++ooooooooo-#.
.#+ooooooooo--#.
.#+oooowwooo--#.
.#+ooowwwwoo--#.
.#+oowwwwwwo--#.
.#+oowwwwwwo--#.
.#+oowwwwwwo--#.
#++oowwwwwwoo--#
#++oowwwwwwoo--#
################"""), sede: ("""
......#......
....##+##....
..##++ooo##..
##++ooooooo##
#############
#ww#ww#ww#ww#
#ww#ww#ww#ww#
#ww#ww#ww#ww#
#ww#ww#ww#ww#
#ww#ww#ww#ww#
#############
#++oooooooo-#
#############""", """
........#........
......##+##......
....##+oooo##....
..##++ooooooo##..
##++ooooooooooo##
#################
#www#www#www#www#
#www#www#www#www#
#www#www#www#www#
#www#www#www#www#
#www#www#www#www#
#www#www#www#www#
#www#www#www#www#
#################
#+++ooooooooo---#
#+++ooooooooo---#
#################"""), guarida: ("""
...######...
.##++oooo##.
.#++oooooo#.
#++oooooooo#
#+ooooooooo#
#+o##oo##oo#
#oo##oo##oo#
#oooo##oooo#
.#oooooooo#.
.##o#oo#o##.
..#o#oo#o#..
..#------#..
...######...""", """
.....######.....
...##++++oo##...
..#+++ooooooo#..
.#++oooooooooo#.
.#+ooooooooooo#.
#++oooooooooooo#
#++o###oo###ooo#
#+oo###oo###ooo#
#ooo###oo###ooo#
#oooooo##oooooo#
.#ooooo##ooooo#.
.##oooooooooo##.
...#oo#oo#oo#...
...#oo#oo#oo#...
...#oo#oo#oo#...
...#--------#...
....########....""")}
CLAVES = {"#": (0, 0, 128, 255), "o": (255, 0, 128, 255), "+": (255, 0, 150, 255), "-": (255, 0, 98, 255), "w": (255, 255, 128, 255), ".": (0, 0, 128, 0)}
DE_CHICO, ALTO = 24, 176                          # el cuadro de cada uno; la imagen se puede partir al medio cuatro veces


def chico(dibujo):
    filas = dibujo.split()
    assert len({len(f) for f in filas}) == 1, filas
    i = Image.new("RGBA", (DE_CHICO, DE_CHICO), CLAVES["."])
    for y, f in enumerate(filas):
        for x, q in enumerate(f):
            i.putpixel((1 + x, 1 + y), CLAVES[q])
    for y in range(DE_CHICO - 1, 0, -1):          # y una sombra de un píxel, abajo a la derecha
        for x in range(DE_CHICO - 1, 0, -1):
            if not i.getpixel((x, y))[3] and i.getpixel((x - 1, y - 1))[3] == 255:
                i.putpixel((x, y), (0, 0, 128, 90))
    return i


t = Image.new("RGBA", (FINAL * N, ALTO))
for k, q in enumerate(ORDEN):
    for j, dibujo in enumerate(CHICOS.get(q, ())):
        t.paste(chico(dibujo), (k * DE_CHICO, FINAL + j * DE_CHICO))
        print("CHICO", k, j, len(dibujo.split()[0]), len(dibujo.split()))
t.paste((255, 0, 128, 255), (len(ORDEN) * DE_CHICO, FINAL, (len(ORDEN) + 1) * DE_CHICO, FINAL + DE_CHICO))      # liso, para los cuadrados
t.paste((0, 0, 128, 255), (len(ORDEN) * DE_CHICO, FINAL + DE_CHICO, (len(ORDEN) + 1) * DE_CHICO, FINAL + 2 * DE_CHICO))
for k, q in enumerate(ORDEN):
    t.paste(cuadro(q), (k * FINAL, 0))
s = RAIZ / "frente3d/arte/interfaz/iconos_mapa.webp"
t.save(s, lossless=True, exact=True, method=6)
if not (i := s.with_name(s.name + ".import")).exists():
    i.write_text((RAIZ / "frente3d/arte/interfaz/pan.webp.import").read_text().split("[params]")[0].split("uid=")[0] + '\n[deps]\n\nsource_file="res://arte/interfaz/iconos_mapa.webp"\n\n[params]\n\ncompress/mode=0\nmipmaps/generate=true\nprocess/fix_alpha_border=false\ndetect_3d/compress_to=0\n')
print("iconos_mapa.webp", t.size, s.stat().st_size)
if len(sys.argv) > 1:                             # cómo se ven, a varios tamaños
    R, G, B, A = t.split()
    def ver(color):
        canal = [ImageChops.composite(Image.new("L", t.size, 250), ImageChops.multiply(B.point(lambda v, k=k: min(255, (.35 + 1.3 * v / 255) * k * 255 + max(v / 255 - .62, 0) * 230)), R), G) for k in color]
        return Image.merge("RGBA", (*canal, A))
    m = Image.new("RGB", (1800, 620), (78, 98, 44))
    y = 6
    for w in (112, 22, 11):
        for color in ((.68, .05, .05), (.95, .55, .08), (.1, .3, .85), (1, 1, 1)):
            i = ver(color)
            for k in range(len(ORDEN)):
                e = i.crop((k * FINAL, 0, (k + 1) * FINAL, FINAL)).resize((w, w), Image.LANCZOS)
                m.paste(e, (6 + k * (w + 6), y), e)
            y += w + 6
    m.crop((0, 0, 1800, 620)).save(sys.argv[1])
