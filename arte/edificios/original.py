"""Los edificios del juego original sobre su huella, para comparar la silueta y para medirlos.

Uso:
  original.py [CARPETA]              una tira por edificio: obra 1, 2, 3 y terminado, con la cuadrícula de casilleros
                                     (por defecto en docs/propuestas/edificios: original-NOMBRE.png, y original.jpg con todos)
  original.py --fichas [NOMBRE...]   las láminas de docs/propuestas/edificios/fichas.md, en img/: obra, terminado, color del reino y trabajo
  original.py --derrumbe             docs/propuestas/edificios/img/derrumbe.jpg: los seis cuadros con los que cae cada uno (I_FIRMDI.RES)
  original.py --etnia NOMBRE [ARCHIVO]
                                     todo lo original de una etnia en una hoja: sus doce casas del mapa sobre la cuadrícula, con el código y las medidas, su
                                     sede, la lámina de su sede, la de su gente y su retrato. Por defecto, original-etnia-NOMBRE.png, al lado de las tiras
  original.py --medir [NOMBRE...]    las medidas de cada dibujo: cuánto se sale de la huella y cuánto tiene del color del reino
  original.py --ampliar NOMBRE CUADRO ARCHIVO.png [ZOOM] [X0 Y0 X1 Y1]
                                     un cuadro (u1, u2, u3, fin, reino, t1, t2...) ampliado, entero o un recorte en casilleros desde el centro

Los dibujos son los de Enlight (I_FIRM.RES, GPL-2.0), a 32 píxeles por casillero. Se ven como en el juego sin elegir el edificio: el índice 0xF2 es
el contorno de lo elegido (sin elegir, transparente) y 0xF3 el contorno sobre la sombra (sin elegir, sombra): Game::get_color_remap_table.
En las fichas, la obra lleva las cuatro banderas que el juego le pone en las esquinas (Firm::draw_full_size); en las tiras, no.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import csv
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

RAIZ = pathlib.Path(__file__).parents[2]
RES = RAIZ / "juego/data/RESOURCE"
CASILLERO, MARGEN, ZOOM = 32, 24, 4
FONDO, LETRA = (30, 28, 26), (235, 225, 200)
PASTO = (108, 126, 48)                    # en las láminas de las fichas, un solo tono: se lee mejor y pesa menos
RAZAS = {"normanda": "NORMAN", "maya": "MAYA", "griega": "GREEK", "vikinga": "VIKING", "persa": "PERSIAN", "china": "CHINESE", "japonesa": "JAPANESE",
         "egipcia": "EGYPTIAN", "india": "INDIAN", "zulu": "ZULU"}
FRYHTAN = ("SKELETON", "LYW", "HOBGLOB", "GIANTET", "GITH", "ROCKMAN", "GREMJERM", "FIREKIN", "GNOLL", "GOBLIN", "LIZARD", "MAN", "HEADLESS")
# nombre: (FIRM en FBITMAP, raza u orientación, cuadro de trabajo que se superpone al fijo en las tiras)
CUALES = {"mina": ("MINE", "", 0), "fabrica": ("FACTORY", "", 3), "mercado": ("MARKET", "", 0), "torre": ("RESEARCH", "", 0), "guerra": ("WAR", "", 0),
          "posada": ("INN", "", 0), "puerto_n": ("HARBOR", "N", 1), "puerto_e": ("HARBOR", "E", 1), "puerto_s": ("HARBOR", "S", 1), "puerto_o": ("HARBOR", "W", 1),
          "fuerte": ("CAMP", "", 0), **{f"sede_{n}": ("BASE", r, 0) for n, r in RAZAS.items()}, **{f"guarida_{r.lower()}": ("MONSTER", r, 0) for r in FRYHTAN}}
# la lámina de la enciclopedia: archivo de juego/data y, si trae varias, qué rectángulo. Los nombres de las guaridas, en OENCYTXT.cpp
CUADROS = ((5, 57, 304, 286), (310, 57, 609, 286), (5, 340, 304, 568), (310, 340, 609, 568), (157, 339, 457, 568))
LAMINAS = {"mina": "FIRM/MINE", "fabrica": "FIRM/FACTORY", "mercado": "FIRM/MARKET", "torre": "FIRM/SCIENCE", "guerra": "FIRM/WARFACT", "posada": "FIRM/INN",
           "puerto_s": "FIRM/HARBOR", "fuerte": "FIRM/FORT", **{f"sede_{n}": f"SEAT/{r}" for n, r in RAZAS.items()}}
GUARIDAS = {r.lower(): (n, k) for n, rs in ((1, ("GREMJERM", "FIREKIN", "LYW", "LIZARD")), (2, ("SKELETON", "GITH", "", "", "GIANTET")), (3, ("HOBGLOB", "ROCKMAN", "", "", "MAN")),
                                            (4, ("HEADLESS", "GOBLIN", "", "", "GNOLL"))) for k, r in enumerate(rs) if r}
NOMBRES = {"skeleton": "Deezboanz", "lyw": "Rattus", "hobglob": "Broosken", "giantet": "Haubudam", "gith": "Pfith", "rockman": "Rokken", "gremjerm": "Doink", "firekin": "Wyrm",
           "gnoll": "Droog", "goblin": "Ick", "lizard": "Sauroid", "man": "Karrotten", "headless": "Holgh"}
TIRAS = [n for n in CUALES if not n.startswith("guarida") and (n == "sede_normanda" or not n.startswith("sede"))]
# dónde apila la mercadería cada uno, en píxeles desde la esquina de la huella: slot_point_array de OFIRMDRW.cpp (mina y fábrica) y de OF_MARKIF.cpp
PILA = [(1, 86), (8, 84), (15, 86), (1, 79), (8, 77), (15, 79), (1, 72), (8, 70), (15, 72)]
PILA_MERCADO = [(0, 0), (6, 1), (12, 2), (8, 6), (14, 7), (20, 8), (16, 12), (22, 13), (28, 14)]
SECCIONES = [(40, 30), (29, 42), (24, 56)]
ICONO = 10


def mascara(idx, cuales):
    """Blanco donde el índice de paleta cumple."""
    return idx.point([255 if cuales(i) else 0 for i in range(256)])


def extraer(archivo, carpeta, *mas, de=RES):
    subprocess.run([sys.executable, RAIZ / "herramientas/recursos.py", "extraer", de / archivo, carpeta, *mas], check=True, stdout=subprocess.DEVNULL)
    return carpeta


class Datos:
    """Lo que hace falta de STD.SET, I_FIRM.RES, I_SPICT.RES e I_RAW.RES, con los índices de paleta intactos."""
    def __init__(s, t):
        std = extraer("STD.SET", t / "std")
        lee = lambda n: list(csv.DictReader(open(std / f"{n}.csv")))
        s.cuadros, s.tipos, s.demoras = lee("FBITMAP"), lee("FBUILD"), lee("FFRAME")
        s.firm, s.spict, s.raw = extraer("I_FIRM.RES", t / "firm"), extraer("I_SPICT.RES", t / "spict"), extraer("I_RAW.RES", t / "raw")
        s.t = t

    def enciclopedia(s, nombre):
        """La lámina de la enciclopedia, ya sin el texto que traía pintado (herramientas/limpiar_enciclopedia.py)."""
        n = nombre.split("_")[1] if nombre.startswith("guarida") else ""
        cual = f"MONSTER/STRUCT_{GUARIDAS[n][0]}" if n else LAMINAS[nombre]
        datos = RAIZ / "juego/data"
        archivo = next(d / f"{cual}.ICN" for d in (datos / "ENCYC", datos / "ENCYC2") if (d / f"{cual}.ICN").exists())
        im = Image.open(extraer(archivo.name, s.t / "ency" / cual, de=archivo.parent) / f"{archivo.stem}.png").convert("RGB")
        return im.crop(CUADROS[GUARIDAS[n][1]]) if n else im


class Edificio:
    def __init__(s, nombre, datos):
        clase, raza, s.trabajo = CUALES[nombre]
        s.nombre, s.datos = nombre, datos
        s.suyas = [f for f in datos.cuadros if f["FIRM"] == clase and f["RACE"] == raza]
        s.ancho, s.alto = int(s.suyas[0]["LOC_WIDTH"]), int(s.suyas[0]["LOC_HEIGHT"])
        s.suelo, s.obra = s.de("G"), s.de("U")
        s.quieto = s.de("I")[:1] or s.de("A")[:1]          # idle_bitmap_recno, o el primer cuadro
        s.siempre = clase == "HARBOR"                      # FirmHarbor::is_operating devuelve 1: nunca está quieto
        a = s.de("A")
        s.entero = next(f for f in datos.tipos if f["FIRM"] == clase and f["RACE"] == raza)["FULL_SIZE"] == "1"
        s.cuadros = [[f] for f in a] if s.entero else [[a[0], f] for f in a[1:]]      # si no, el primero es la parte fija y los demás van encima
        d = [f["DELAY"] for f in datos.demoras if f["FIRM"] == clase and f["RACE"] == raza]
        s.demora = d if s.entero else d[1:]

    def de(s, modo):
        return [f for f in s.suyas if f["MODE"] == modo]

    def capas(s, cual):
        """u1..u3: la obra. t1...: trabajando. fin: terminado y quieto (el puerto, con sus fuegos). tira: con un cuadro de trabajo encima."""
        if cual[0] == "u":
            k = int(cual[1:])
            return (s.suelo if k == len(s.obra) else []) + [s.obra[k - 1]]     # Firm::draw: el suelo aparece recién con la última etapa
        if cual[0] == "t" and cual != "tira":
            return s.suelo + s.cuadros[int(cual[1:]) - 1]
        encima = [s.de("A")[s.trabajo]] if s.trabajo and (cual == "tira" or s.siempre) else []
        return s.suelo + s.quieto + encima

    def leer(s, archivo):
        im = Image.open(archivo)
        s.paleta = im.getpalette()
        return Image.frombytes("L", im.size, im.tobytes()).point([255 if i == 0xF2 else 0 if i == 0xF3 else i for i in range(256)])

    def indices(s, capas, margen=MARGEN, banderas=False):
        """El dibujo como índices de paleta (imagen de grises), con los del contorno de elegido ya cambiados. 255 = transparente."""
        r = Image.new("L", (s.ancho * CASILLERO + 2 * margen, s.alto * CASILLERO + 2 * margen), 255)

        def poner(d, x, y):
            r.paste(d, (margen + x, margen + y), mascara(d, lambda i: i != 255))
        b = s.leer(s.datos.spict / "FLAG-S0.png")
        if banderas:                    # las de atrás primero; las de adelante, después del dibujo. 25 es FLAG_HEIGHT, aunque la imagen mide 22
            poner(b, 0, 0)
            poner(b, s.ancho * CASILLERO - 9, 0)
        for f in capas:
            poner(s.leer(s.datos.firm / f"{f['FILENAME']}.png"), int(f["OFFSET_X"] or 0), int(f["OFFSET_Y"] or 0))
        if banderas:
            poner(b, 0, s.alto * CASILLERO - 25)
            poner(b, s.ancho * CASILLERO - 9, s.alto * CASILLERO - 25)
        return r

    def cargar(s, idx, margen=MARGEN):
        """Agrega la mercadería al máximo: 9 bultos por pila. En el mercado, una pila de cada: materia prima y producto."""
        iconos = {"mina": ["011"], "fabrica": ["005"], "mercado": ["010", "006", "012"]}.get(s.nombre, [])      # ORAWRES.h: 4 a 6 productos, 10 a 12 materias primas
        for pila, n in zip(mercaderia(s), iconos):
            d = s.leer(s.datos.raw / f"{n}.png")
            for x, y in pila:
                idx.paste(d, (margen + x, margen + y), mascara(d, lambda i: i != 255))
        return idx

    def pintar(s, idx, fondo, reino=0xA0, solo_reino=False):
        """Índices a colores, con el color de un reino (0xA0: el rojo). solo_reino: lo demás en gris."""
        t = [tuple(s.paleta[3 * i:3 * i + 3]) for i in range(256)]
        for j in range(4):
            t[0xE0 + j], t[0xE4 + j] = t[reino + j], t[reino + 0x20 + j]
        if solo_reino:
            t = [(round(90 + (.3 * a + .59 * b + .11 * c) * .55),) * 3 for a, b, c in t]
            t[0xE0:0xE8] = [(255, 0, 200)] * 8
        c = Image.merge("RGB", [idx.point([q[k] for q in t]) for k in range(3)])
        c.paste(fondo, None if isinstance(fondo, Image.Image) else (0, 0, *c.size), mascara(idx, lambda i: i == 255))
        return c


def cuadricula(c, e, zoom, margen=MARGEN, ejes=False, letra=None, regla=False):
    d = ImageDraw.Draw(c, "RGBA")
    x0, y0, w, h = margen * zoom, margen * zoom, e.ancho * CASILLERO * zoom, e.alto * CASILLERO * zoom
    for i in range(e.ancho + 1):
        d.line([(x0 + i * CASILLERO * zoom, y0), (x0 + i * CASILLERO * zoom, y0 + h)], (255, 255, 255, 110))
        if ejes:
            d.text((x0 + i * CASILLERO * zoom, y0 - 4), f"{i - e.ancho / 2:+.1f}".replace(".", ","), (255, 255, 255), letra, "ms")
    for i in range(e.alto + 1):
        d.line([(x0, y0 + i * CASILLERO * zoom), (x0 + w, y0 + i * CASILLERO * zoom)], (255, 255, 255, 110))
        if ejes:
            d.text((x0 - 4, y0 + i * CASILLERO * zoom), f"{i - e.alto / 2:+.1f}".replace(".", ","), (255, 255, 255), letra, "rm")
    if regla:           # para medir: una marca cada cuarto de casillero, numerada, también afuera de la huella
        for eje, n in ((0, e.ancho), (1, e.alto)):
            for k in range(-2, 4 * n + 3):
                q, t = (margen + k * 8) * zoom, f"{k / 4 - n / 2:+.2f}".replace(".", ",")
                d.line([(q, 0), (q, c.height)] if eje == 0 else [(0, q), (c.width, q)], (255, 255, 255, 70 if k % 2 == 0 else 35))
                for borde in (2, (c.height if eje == 0 else c.width) - 36):
                    d.text((q + 2, borde) if eje == 0 else (borde, q + 1), t, (255, 255, 0), letra)
    return c


def ampliar(im, zoom):
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def tiras(salida, todos, pasto):
    salida.mkdir(parents=True, exist_ok=True)
    hechas = []
    for nombre in TIRAS:
        e = todos(nombre)
        cuales = [f"u{k + 1}" for k in range(len(e.obra))] + ["fin"]
        w, h = e.ancho * CASILLERO + 2 * MARGEN, e.alto * CASILLERO + 2 * MARGEN
        fondo = Image.new("RGB", (w, h))
        for x in range(0, w, pasto.width):
            for y in range(0, h, pasto.height):
                fondo.paste(pasto, (x, y))
        tira = Image.new("RGB", (len(cuales) * w * ZOOM, h * ZOOM + 22), FONDO)
        for k, q in enumerate(cuales):
            tira.paste(cuadricula(ampliar(e.pintar(e.indices(e.capas("tira" if q == "fin" else q)), fondo), ZOOM), e, ZOOM), (k * w * ZOOM, 22))
        ImageDraw.Draw(tira).text((6, 5), f"{nombre}: {e.ancho} x {e.alto} casilleros; obra 1, 2 y 3, y terminado", LETRA)
        tira.save(salida / f"original-{nombre}.png")
        hechas.append(tira)
    hoja = Image.new("RGB", (max(x.width for x in hechas) * 2, sum(max(a.height for a in hechas[k:k + 2]) for k in range(0, len(hechas), 2))), FONDO)
    y = 0
    for k in range(0, len(hechas), 2):
        for j, x in enumerate(hechas[k:k + 2]):
            hoja.paste(x, (j * hoja.width // 2, y))
        y += max(a.height for a in hechas[k:k + 2])
    hoja.resize((hoja.width // 2, hoja.height // 2), Image.LANCZOS).save(salida / "original.jpg", quality=85)


def mercaderia(e):
    """Las pilas de mercadería, en píxeles desde la esquina de la huella: una lista de lugares por pila."""
    if e.nombre in ("mina", "fabrica"):
        return [PILA]
    if e.nombre == "mercado":
        return [[(a + x, b + y) for x, y in PILA_MERCADO] for a, b in SECCIONES]
    return []


def cambia(e, minimo=60):
    """Dónde cambia el dibujo mientras trabaja: una caja en píxeles de la hoja. Compara colores, no índices: varios cuadros están vueltos a tramar."""
    a = e.pintar(e.indices(e.quieto), PASTO)
    caja = None
    for q in e.cuadros:
        d = ImageChops.difference(a, e.pintar(e.indices(q), PASTO)).split()
        b = ImageChops.lighter(ImageChops.lighter(*d[:2]), d[2]).point(lambda v: 255 if v > minimo else 0).filter(ImageFilter.MedianFilter(3)).getbbox()
        if b:
            caja = b if caja is None else (min(caja[0], b[0]), min(caja[1], b[1]), max(caja[2], b[2]), max(caja[3], b[3]))
    return caja


def panel(e, q, zoom, titulo, solo_reino=False, carga=False, recorte=None):
    letra, chica = letras()
    idx = e.indices(e.capas(q), banderas=q[0] == "u")
    if carga:
        e.cargar(idx)
    c = cuadricula(ampliar(e.pintar(idx, PASTO, solo_reino=solo_reino), zoom), e, zoom, ejes=zoom >= 4, letra=chica)
    if recorte:
        c = c.crop(tuple(v * zoom for v in recorte))
    d = ImageDraw.Draw(c, "RGBA")
    d.rectangle((0, 0, d.textlength(titulo, letra) + 8, 18), (30, 28, 26, 200))
    d.text((4, 2), titulo, LETRA, letra)
    return c


def letras():
    try:
        return tuple(ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", t) for t in (13, 11))
    except OSError:
        return (ImageFont.load_default(),) * 2


def hoja(filas, archivo, calidad=66):
    """Renglones de paneles, partidos al ancho del primero (con 8 píxeles de tolerancia, por los espacios)."""
    ancho, renglones = sum(p.width + 4 for p in filas[0]) - 4, []
    for f in filas:
        r = []
        for p in f:
            if r and sum(q.width + 4 for q in r) + p.width > ancho + 8:
                renglones.append(r)
                r = []
            r.append(p)
        if r:
            renglones.append(r)
    ancho = max(sum(p.width + 4 for p in f) - 4 for f in renglones)
    im = Image.new("RGB", (ancho, sum(max(p.height for p in f) + 4 for f in renglones) - 4), FONDO)
    y = 0
    for f in renglones:
        x = 0
        for p in f:
            im.paste(p, (x, y))
            x += p.width + 4
        y += max(p.height for p in f) + 4
    archivo.parent.mkdir(parents=True, exist_ok=True)
    im.save(archivo, quality=calidad, optimize=True, progressive=True)
    print(f"{archivo.name}: {im.width} x {im.height}, {archivo.stat().st_size // 1024} KB")


def trabajo(e, zoom):
    """Los cuadros de trabajo, recortados a lo que cambia."""
    if len(e.cuadros) < 2:
        return []
    x0, y0, x1, y1 = cambia(e)
    lado = max(0, 40 - (x1 - x0)) // 2
    r = (max(0, x0 - 3 - lado), max(0, y0 - 9), x1 + 3 + lado, y1 + 3)
    return [panel(e, f"t{k + 1}", zoom, f"{k + 1}", recorte=r) for k in range(len(e.cuadros))]


def fichas(todos, salida, cuales):
    """Las hojas: una por edificio común, una con los cuatro puertos, una por sede y dos con las guaridas."""
    obra = lambda e, zoom: [panel(e, f"u{k + 1}", zoom, f"obra {k + 1}") for k in range(len(e.obra))]
    primera = lambda e, z, n: [e.datos.enciclopedia(e.nombre), panel(e, "fin", z, n), panel(e, "fin", z, "color del reino", solo_reino=True)]
    for n in cuales:
        if n.startswith(("puerto", "guarida")):
            continue
        e = todos(n)
        if n.startswith("sede"):
            hoja([primera(e, 4 if n == "sede_normanda" else 3, n), obra(e, 3)], salida / f"{n}.jpg", 66 if n == "sede_normanda" else 58)
            continue
        carga = [panel(e, "fin", 3, "mercadería al máximo", carga=True)] if mercaderia(e) else []
        hoja([primera(e, 4, n), obra(e, 3) + carga, trabajo(e, 3)], salida / f"{n}.jpg")
    if any(n.startswith("puerto") for n in cuales):
        p = [todos(f"puerto_{k}") for k in "snoe"]
        hoja([primera(p[0], 4, "puerto al sur (S)"), [panel(e, "fin", 3, t) for e, t in zip(p[1:], ("al norte (N)", "al oeste (W)", "al este (E)"))], obra(p[0], 3) + trabajo(p[0], 3)], salida / "puerto.jpg")
    g = [n for n in cuales if n.startswith("guarida")]
    par = lambda e, n: [e.datos.enciclopedia(e.nombre), panel(e, "fin", 2, f"{NOMBRES[n]} ({n})")]
    for k in range(0, len(g), 8):
        hoja([sum((par(todos(n), n.split("_")[1]) for n in g[i:i + 2]), []) for i in range(k, min(k + 8, len(g)), 2)], salida / f"guaridas_{k // 8 + 1}.jpg", 62)


def derrumbe(todos, salida, zoom=2):
    """Una fila por edificio: terminado, y los seis cuadros de FirmDie. Cada cuadro dura su demora más uno, en pasos de la simulación."""
    d = todos(next(iter(TIRAS))).datos
    cuadros = list(csv.DictReader(open(d.t / "std" / "FDBITMAP.csv")))
    dibujos = extraer("I_FIRMDI.RES", d.t / "firmdi")
    filas, letra = [], letras()
    for nombre in TIRAS:
        e = todos(nombre)
        clase, raza = CUALES[nombre][:2]
        idx = [e.indices(e.capas("fin"))]
        for f in sorted((f for f in cuadros if f["FIRM"] == clase and f["RACE"] == raza), key=lambda f: int(f["FRAME"])):
            r = Image.new("L", idx[0].size, 255)
            im = e.leer(dibujos / f"{f['FILENAME']}.png")
            r.paste(im, (MARGEN + int(f["OFFSET_X"] or 0), MARGEN + int(f["OFFSET_Y"] or 0)), mascara(im, lambda i: i != 255))
            idx.append(r)
        fila = Image.new("RGB", (len(idx) * idx[0].width * zoom, idx[0].height * zoom), FONDO)
        for k, r in enumerate(idx):
            fila.paste(ampliar(e.pintar(r, (108, 128, 48)), zoom), (k * r.width * zoom, 0))
        ImageDraw.Draw(fila).text((4, 2), nombre, LETRA, font=letra if not isinstance(letra, tuple) else letra[0])
        filas.append(fila)
    hoja_ = Image.new("RGB", (max(f.width for f in filas), sum(f.height for f in filas)), FONDO)
    y = 0
    for f in filas:
        hoja_.paste(f, (0, y))
        y += f.height
    salida.mkdir(parents=True, exist_ok=True)
    hoja_.save(salida / "derrumbe.jpg", quality=78)


def etnia(todos, nombre, archivo, zoom=5):
    """Las casas (I_TOWN.RES), apoyadas donde las apoya el juego: el medio de la base del dibujo, que es la cruz amarilla. En 3D el centro de la casa va 0,32
    casilleros más atrás (pueblo3d.gd, FONDO)."""
    raza = RAZAS["india" if nombre == "mogola" else nombre]
    e = todos(f"sede_{'india' if nombre == 'mogola' else nombre}")
    dibujos, letra = extraer("I_TOWN.RES", e.datos.t / "town"), letras()[0]
    casas = sorted((f for f in csv.DictReader(open(e.datos.t / "std" / "TOWNBULD.csv")) if f["RACE"] == raza), key=lambda f: int(f["CODE"]))
    todas = [(f["CODE"], e.leer(dibujos / f"{f['FILENAME']}.png")) for f in casas]
    M, w, h = 10, max(d.width for _, d in todas) + 20, max(d.height for _, d in todas) + 20
    filas = []
    for k in range(0, len(todas), 4):
        fila = []
        for codigo, d in todas[k:k + 4]:
            idx = Image.new("L", (w, h), 255)
            idx.paste(d, ((w - d.width) // 2, h - M - d.height), mascara(d, lambda i: i != 255))
            q = ampliar(e.pintar(idx, PASTO), zoom)
            r = ImageDraw.Draw(q, "RGBA")
            cx, cy = w / 2 * zoom, (h - M) * zoom
            for n in range(-8, 9):            # cada cuarto de casillero, y más marcada la de uno entero
                for linea in (((cx + n * 8 * zoom, 0), (cx + n * 8 * zoom, q.height)), ((0, cy - n * 8 * zoom), (q.width, cy - n * 8 * zoom))):
                    r.line(linea, (255, 255, 255, 120 if n % 4 == 0 else 35))
            r.line([(cx - 9, cy), (cx + 9, cy)], (255, 230, 0), 3)
            r.line([(cx, cy - 9), (cx, cy + 9)], (255, 230, 0), 3)
            x0, y0, x1, y1 = mascara(idx, lambda i: i not in (0, 255)).getbbox()      # sin la sombra
            t = f"{codigo}: {(x1 - x0) / 32:.2f} de ancho, {(y1 - y0) / 32:.2f} de alto".replace(".", ",")
            r.rectangle((0, 0, r.textlength(t, letra) + 8, 18), (30, 28, 26, 220))
            r.text((4, 2), t, LETRA, letra)
            fila.append(q)
        filas.append(fila)
    ancho = 4 * (filas[0][0].width + 4) - 4
    datos = RAIZ / "juego/data"
    laminas = [("la sede, en la enciclopedia", e.datos.enciclopedia(e.nombre))]
    for que, cual in (("su gente, en la enciclopedia", "UNIT"), ("su dios, en la enciclopedia", "GOD"), ("el retrato, al elegir nación", None)):
        donde = [datos / "IMAGE" / f"{raza}.ICN"] if cual is None else [datos / d / cual / f"{raza}.ICN" for d in ("ENCYC", "ENCYC2")]
        for a in donde:
            if a.exists():
                laminas.append((que, Image.open(extraer(a.name, e.datos.t / "lam" / str(cual), de=a.parent) / f"{a.stem}.png").convert("RGB")))
                break
    otra = [panel(e, "fin", 3, "la sede, en el mapa"), panel(e, "fin", 3, "color del reino", solo_reino=True)]
    for que, im in laminas:
        r = ImageDraw.Draw(im, "RGBA")
        r.rectangle((0, 0, r.textlength(que, letra) + 8, 18), (30, 28, 26, 220))
        r.text((4, 2), que, LETRA, letra)
        otra.append(im)
    renglones, x = [[]], 0
    for p in otra:
        if x + p.width > ancho and renglones[-1]:
            renglones.append([])
            x = 0
        renglones[-1].append(p)
        x += p.width + 4
    filas += renglones
    im = Image.new("RGB", (max(ancho, *(sum(p.width + 4 for p in f) for f in filas)), sum(max(p.height for p in f) + 4 for f in filas)), FONDO)
    y = 0
    for f in filas:
        x = 0
        for p in f:
            im.paste(p, (x, y))
            x += p.width + 4
        y += max(p.height for p in f) + 4
    archivo.parent.mkdir(parents=True, exist_ok=True)
    im.save(archivo)
    print(f"{archivo}: {im.width} x {im.height}")


def medir(e):
    """La caja de cada dibujo en casilleros desde el centro (sin contar la sombra), cuánto se sale de la huella, y la parte del reino."""
    M = 40
    cx, cy = M + e.ancho * CASILLERO / 2, M + e.alto * CASILLERO / 2
    print(f"\n{e.nombre}: huella {e.ancho} x {e.alto}" + (f"; trabaja en {len(e.cuadros)} cuadros de {', '.join(e.demora)} pasos" if len(e.cuadros) > 1 else ""))
    en = lambda b: f"x {(b[0] - cx) / 32:+.2f} a {(b[2] - cx) / 32:+.2f}  z {(b[1] - cy) / 32:+.2f} a {(b[3] - cy) / 32:+.2f}"
    casos = [(f"u{k + 1}", [f]) for k, f in enumerate(e.obra)] + [("fin", e.quieto)] + [("suelo", e.suelo)] * bool(e.suelo)
    for q, capas in casos + ([(f"t{k + 1}", f) for k, f in enumerate(e.cuadros)] if len(e.cuadros) > 1 else []):
        idx = e.indices(capas, M)
        ve, r = mascara(idx, lambda i: i not in (0, 255)), mascara(idx, lambda i: 0xE0 <= i <= 0xE7)
        x0, y0, x1, y1 = ve.getbbox()
        cuantos = lambda m: m.histogram()[255]
        s = [M - x0, x1 - M - e.ancho * CASILLERO, M - y0, y1 - M - e.alto * CASILLERO]
        t = f"  {q:5s} {en((x0, y0, x1, y1))}  ({x1 - x0} x {y1 - y0} px)  sale: oeste {s[0]}, este {s[1]}, norte {s[2]}, sur {s[3]} px"
        if r.getbbox():
            t += f"  reino {100 * cuantos(r) / cuantos(ve):.1f} %: {en(r.getbbox())}"
        print(t)
    if len(e.cuadros) > 1:
        print("  cambia al trabajar:", en([v + M - MARGEN for v in cambia(e)]))


def main():
    a = sys.argv[1:]
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        datos = Datos(t)
        todos = lambda n: Edificio(n, datos)
        if a[:1] == ["--medir"]:
            for n in a[1:] or CUALES:
                medir(todos(n))
        elif a[:1] == ["--etnia"]:
            if a[1:2] == [] or a[1] not in (*RAZAS, "mogola"):
                sys.exit(f"Falta de cuál: {', '.join(RAZAS)} (la india es la mogola)")
            etnia(todos, a[1], pathlib.Path(a[2]) if len(a) > 2 else RAIZ / f"docs/propuestas/edificios/original-etnia-{a[1]}.png")
        elif a[:1] == ["--fichas"]:
            fichas(todos, RAIZ / "docs/propuestas/edificios/img", a[1:] or list(CUALES))
        elif a[:1] == ["--derrumbe"]:
            derrumbe(todos, RAIZ / "docs/propuestas/edificios/img")
        elif a[:1] == ["--ampliar"]:
            e, q, salida = todos(a[1]), a[2], a[3]
            zoom = int(a[4]) if len(a) > 4 else 8
            c = cuadricula(ampliar(e.pintar(e.indices(e.capas("fin" if q == "reino" else q)), PASTO, solo_reino=q == "reino"), zoom), e, zoom, regla=True)
            if len(a) > 8:
                x0, y0, x1, y1 = (float(v) for v in a[5:9])
                f = lambda v, n: int((MARGEN + (v + n / 2) * CASILLERO) * zoom)
                c = c.crop((f(x0, e.ancho), f(y0, e.alto), f(x1, e.ancho), f(y1, e.alto)))
            c.save(salida)
        else:
            pasto = Image.open(extraer("I_TPICT1.RES", t / "tpict") / "TERA_DG.png").convert("RGB")
            tiras(pathlib.Path(a[0]) if a else RAIZ / "docs/propuestas/edificios", todos, pasto)


if __name__ == "__main__":
    main()
