"""Las 78 distribuciones de pueblo del juego, casa por casa, con la misma elección que hace guiones/pueblo3d.gd: python3 arte/normandos/revisar_pueblos.py
para el normando, y revisar_pueblos.py NOMBRE para el de otra etnia, con lo que dice su arte/etnias/NOMBRE/datos.py (CON_COLOR y TECHOS).
Dice si algún pueblo repite una casa, qué casas se pisan y cuánto, si el mástil atraviesa algo, en cuáles se ve el color del reino además de la bandera, y cuántos triángulos de lejos
y de cerca suma cada uno.
Con --ordenar, además acomoda las listas de «casas» en la escena (dos minutos): el juego desempata por el lugar de la casa, así que el orden decide cuál
le toca a cada una. Busca que las casas no se pisen; que el color del reino esté, una o dos veces; que dos techos vecinos no sean iguales, y que haya de
paja y de tablilla.
Las tablas (TOWNLAY y TOWNSLOT) salen de STD.SET. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import collections
import csv
import functools
import json
import math
import pathlib
import random
import re
import struct
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ETNIA = next((a for a in sys.argv[1:] if not a.startswith("--")), "")
CON_COLOR = {"chica_puesto", "media_galeria", "alta_salon"}
TECHOS = {"dorado": ("chica_puesto", "chica_larga", "media_piedra", "alta_salon", "alta_balcon"), "claro": ("chica_arco", "media_galeria", "alta_tres"),
          "plateado": ("chica_piedra", "chica_porche"), "miel": ("chica_colmenas", "media_buhardilla"), "tablones": ("chica_tablas",), "ahumado": ("chica_taller",),
          "tablilla": ("chica_cobertizo", "media_escalera", "media_granero", "alta_torre")}
TECHO = {p: t for t, q in TECHOS.items() for p in q}
SE_PARECEN = {("claro", "dorado"): .7, ("claro", "plateado"): .7, ("dorado", "plateado"): .4, ("dorado", "miel"): .35, ("claro", "miel"): .3, ("tablilla", "tablones"): .4}
DUROS = ("tablilla", "tablones", "ahumado")      # que haya de éstos y de los otros en cada pueblo
RAZA, ARTE, PRE = 1, RAIZ / "frente3d/arte/normandos", ""
if ETNIA:
    sys.path.insert(0, str(RAIZ / "arte/etnias" / ETNIA))
    import datos
    RAZA, ARTE, PRE, CON_COLOR, TECHO, SE_PARECEN, DUROS = datos.RAZA, RAIZ / "frente3d/arte/etnias" / ETNIA, ETNIA + "_", set(datos.CON_COLOR), datos.TECHOS, {}, ()
ESCENA = RAIZ / f"frente3d/escenas/pueblos/pueblo{RAZA}.tscn"
ADORNOS = re.findall(r'"(\w+)"', re.search(r"^adornos = (.*)$", ESCENA.read_text(), re.M)[1])
PLANTAS = re.findall(r'"(\w+)"', (re.search(r"^plantas = (.*)$", ESCENA.read_text(), re.M) or [0, ""])[1])


GIROS = {1: 0, 2: -15, 3: -60, 4: -100}          # los de guiones/pueblo3d.gd
PASO = .05                                       # casilleros: la cuadrícula con que se mide cuánto se pisan dos casas


@functools.lru_cache(None)
def modelos(archivo):
    """Cada nodo de un .glb: sus triángulos, en los ejes de Godot."""
    b = (ARTE / (PRE + archivo)).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, datos = json.loads(b[20:20 + n]), b[28 + n:]

    def leer(i, f):
        a = j["accessors"][i]
        v, f = j["bufferViews"][a["bufferView"]], f or {5125: "<I", 5123: "<H"}[a["componentType"]]
        return list(struct.iter_unpack(f, datos[v.get("byteOffset", 0) + a.get("byteOffset", 0):][:a["count"] * struct.calcsize(f)]))
    r = {}
    for n in j["nodes"]:
        if "mesh" in n:
            r[n["name"]] = q = []
            for p in j["meshes"][n["mesh"]]["primitives"]:
                v, i = leer(p["attributes"]["POSITION"], "<3f"), [k for k, in leer(p["indices"], None)]
                q += [(v[a], v[b], v[c]) for a, b, c in zip(i[::3], i[1::3], i[2::3])]
    return r


def triangulos(archivo):
    return {n: len(q) for n, q in modelos(archivo).items()}


@functools.lru_cache(None)
def bulto(pieza, mira):
    """El lugar que ocupa una casa ya girada: {punto de la cuadrícula: (desde qué altura, hasta cuál)}."""
    a, m = math.radians(GIROS[mira]), {}
    c, s = math.cos(a), math.sin(a)
    for t in modelos("pueblo_lejos.glb")[pieza]:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [((x * c + z * s) / PASO, y, (z * c - x * s) / PASO) for x, y, z in t]
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        for i in range(math.ceil(min(ax, bx, cx)), math.floor(max(ax, bx, cx)) + 1) if abs(d) > 1e-7 else ():
            for k in range(math.ceil(min(az, bz, cz)), math.floor(max(az, bz, cz)) + 1):
                u, v = ((bz - cz) * (i - cx) + (cx - bx) * (k - cz)) / d, ((cz - az) * (i - cx) + (ax - cx) * (k - cz)) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    y = u * ay + v * by + (1 - u - v) * cy
                    q = m.get((i, k), (y, y))
                    m[i, k] = min(q[0], y), max(q[1], y)
    return m


@functools.lru_cache(None)
def se_pisan(p, mp, q, mq, u, v):
    """Cuántos casilleros cuadrados de una casa están metidos en otra, a (u, v) pasos de la cuadrícula."""
    a, b = bulto(p, mp), bulto(q, mq)
    n = 0
    for (i, k), (z0, z1) in a.items():
        o = b.get((i + u, k + v))
        n += o is not None and min(z1, o[1]) - max(z0, o[0]) > .04
    return n * PASO ** 2


def encimes(casas, van, corridas=None):
    """[(cuánto, una casa, la otra)] de un pueblo, como las pone el 2D o apartadas como dice separar()."""
    r, va = [], corridas or [(0, 0)] * len(casas)
    for i, (c, x, y) in enumerate(casas):
        for j, (c2, x2, y2) in enumerate(casas[:i]):
            if abs(x - x2) < 64 and abs(y - y2) < 64:
                r.append((se_pisan(van[i], c % 10, van[j], c2 % 10, *(round(((a - b) / 32 + p - q) / PASO) for a, b, p, q in ((x, x2, va[i][0], va[j][0]), (y, y2, va[i][1], va[j][1])))), van[i], van[j]))
    return [q for q in r if q[0]]


# Lo mismo que en guiones/pueblo3d.gd, con los mismos nombres
CAPAS, ENTRE_CASAS, SE_CORRE, SE_NOTA, REPETIR = (.10, .45, 99), (-.02, 0), .20, .03, .10


@functools.lru_cache(None)
def capas(pieza):
    """El centro y la mitad de la planta de una casa en cada altura: abajo, con sus escalones y su tapia, y la del techo."""
    r = []
    for desde, hasta in zip(CAPAS, CAPAS[1:]):
        v = []
        for t in modelos("pueblo_lejos.glb")[pieza]:
            for p, q in zip(t, t[1:] + t[:1]):              # cada lado del triángulo, la parte que cae en esta altura
                if max(p[1], q[1]) >= desde and min(p[1], q[1]) <= hasta:
                    for e in (p, q):
                        y = min(max(e[1], desde), hasta)
                        k = (y - p[1]) / (q[1] - p[1]) if e[1] != y else 0 if e is p else 1
                        v.append((p[0] + (q[0] - p[0]) * k, p[2] + (q[2] - p[2]) * k))
        lados = [(min(p[e] for p in v), max(p[e] for p in v)) for e in (0, 1)] if v else [(0, 0)] * 2
        r.append(([(a + b) / 2 for a, b in lados], [(b - a) / 2 for a, b in lados]))
    return r


class Casa:
    def __init__(self, pieza, codigo, x, y):
        self.codigo, self.d, g, self.va = codigo, (x / 32 - 2, y / 32 - 2.32), math.radians(GIROS[codigo % 10]), (0.0, 0.0)
        self.co, self.s = math.cos(g), math.sin(g)
        self.ejes = ((self.co, -self.s), (self.s, self.co))
        self.poner(pieza)

    def poner(self, pieza):
        self.pieza, self.lugar = pieza, [((self.d[0] + cx * self.co + cz * self.s, self.d[1] - cx * self.s + cz * self.co), m) for (cx, cz), m in capas(pieza)]


def _por(a, b):
    return a[0] * b[0] + a[1] * b[1]


def _empuje(a, b):
    """Para dónde y cuánto habría que correr a para que no pise a b."""
    r, cuanto = (0.0, 0.0), 0.0
    for (ca, ma), (cb, mb), aire in zip(a.lugar, b.lugar, ENTRE_CASAS):
        if not any(ma) or not any(mb):
            continue
        d, menos = [ca[n] + a.va[n] - cb[n] - b.va[n] for n in (0, 1)], 99
        for e in (*a.ejes, *b.ejes):
            pisa = sum(abs(_por(u, e)) * m for o, k in ((a, ma), (b, mb)) for u, m in zip(o.ejes, k)) - abs(_por(d, e))
            if pisa < menos - .0001:
                menos, eje = pisa, e if _por(d, e) >= 0 else (-e[0], -e[1])
        if menos - aire > cuanto:
            cuanto = menos - aire
            r = eje[0] * cuanto, eje[1] * cuanto
    return r


def _apartar(pares):
    for _ in range(8):
        listo = True
        for a, b in pares:
            q = _empuje(a, b)
            if q == (0.0, 0.0):
                continue
            listo = False
            for o, k in ((a, .5), (b, -.5)):
                va = [o.va[n] + q[n] * k for n in (0, 1)]
                largo = math.hypot(*va)
                o.va = tuple(n * min(1, SE_CORRE / largo) for n in va) if largo else (0.0, 0.0)
        if listo:
            return


def _vecinas(casas):
    return [(a, b) for i, a in enumerate(casas) for b in casas[:i] if math.dist(a.d, b.d) < 1.9]


def _encima(pares):
    return sum(max(math.hypot(*_empuje(a, b)) - .01, 0) for a, b in pares)


def _otra_pieza(par, casas, tabla):
    cerca = [c for c in casas if min(math.dist(c.d, o.d) for o in par) < 2.4]
    pares, eran, gano = _vecinas(cerca), [c.va for c in cerca], None
    habia, mejor = _encima(pares), .01
    for c in par:
        era = c.pieza
        repetida = lambda cual: REPETIR if any(q is not c and q.pieza == cual for q in casas) else 0
        sobraba = repetida(era)
        for otra in dict.fromkeys(tabla[c.codigo]):
            if otra == era:
                continue
            c.poner(otra)
            for q in cerca:
                q.va = (0.0, 0.0)
            _apartar(pares)
            menos = habia - _encima(pares)
            gana = menos + sobraba - repetida(otra)
            if menos > .01 and gana > mejor:
                mejor, gano = gana, (c, otra, [q.va for q in cerca])
        c.poner(era)
    if gano:
        gano[0].poner(gano[1])
    for c, va in zip(cerca, gano[2] if gano else eran):
        c.va = va
    return gano is not None


def separar(casas, van, tabla):
    """Qué pieza queda en cada lugar y cuánto se aparta: lo mismo que _separar_casas(), en un pueblo recién puesto."""
    hay = [Casa(p, *c) for p, c in zip(van, casas)]
    _apartar(_vecinas(hay))
    for _ in range(6):
        cuanto = lambda p: math.hypot(*_empuje(*p))
        if not any(_otra_pieza(p, hay, tabla) for p in sorted((p for p in _vecinas(hay) if cuanto(p) > SE_NOTA), key=cuanto, reverse=True)):
            break
    return [c.pieza for c in hay], [c.va for c in hay]


def pueblos():
    """Cada distribución: (nombre, [(código, x, y)] de las casas, {"FARM", "PLANT" o "FLAG": [(x, y)]})."""
    d = RAIZ / ".sk/tablas"
    if not (d / "TOWNSLOT.csv").exists():
        subprocess.run([sys.executable, str(RAIZ / "herramientas/recursos.py"), "extraer", str(RAIZ / "juego/data/RESOURCE/STD.SET"), str(d)], check=True, stdout=subprocess.DEVNULL)
    lug, tra = (list(csv.DictReader(open(d / f"{n}.csv"))) for n in ("TOWNSLOT", "TOWNLAY"))
    for t in tra:
        q = lug[int(t["FIRSTSLOT"]) - 1:][:int(t["SLOTCOUNT"])]
        lugar = lambda s: (int(s["BASE_X"]), int(s["BASE_Y"]))
        yield t["CODE"], [(int(s["CODE"]), *lugar(s)) for s in q if s["TYPE"] == "HOUSE"], {k: [lugar(s) for s in q if s["TYPE"] == k] for k in ("FARM", "PLANT", "FLAG")}


def elegir(tabla, casas):
    """Lo mismo que _la_menos_vista()."""
    veces, van = collections.Counter(), []
    for codigo, x, y in casas:
        cuales = tabla[codigo]
        orden = [cuales[(x * 7 + y * 13 + k) % len(cuales)] for k in range(len(cuales))]
        van.append(min(orden, key=lambda p: veces[p]))          # min() se queda con la primera de las que empatan
        veces[van[-1]] += 1
    return van


@functools.lru_cache(None)
def caja(pieza, archivo="pueblo.glb"):
    v = [p for t in modelos(archivo)[pieza] for p in t]
    return [f(p[e] for p in v) for f in (min, max) for e in range(3)]


def mastil(casas, van, lugares, va):
    """Dónde queda el mástil: lo mismo que _correr_mastil(). Devuelve cuánto se corrió y el lugar, en casilleros desde el centro."""
    x0, y0, _, largo, _, _ = caja("bandera", "bandera.glb")
    alto = float(re.search(r"alto_bandera = ([\d.]+)", ESCENA.read_text())[1]) + y0 - .08
    cosas = [(x / 32 - 2 + u, y / 32 - 2.32 + v, GIROS[c % 10], caja(p)) for p, (c, x, y), (u, v) in zip(van, casas, va)]
    cosas += [(x / 32 - 2 + 12.5 / 32, y / 32 - 2 + 10.5 / 32, 0, caja("huerta")) for x, y in lugares["FARM"]]

    def libre(a, b):
        if any(math.hypot(a - x / 32 + 2, b - y / 32 + 2) < .18 for x, y in lugares["PLANT"]):
            return False
        for x, z, g, (ax, _, az, bx, by, bz) in cosas:
            c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
            for k in range(5 if by > alto else 1):
                dx, dz = a + largo * k / 4 - x, b - z
                u, v = dx * c - dz * s, dx * s + dz * c
                if math.hypot(max(0, ax - u, u - bx), max(0, az - v, v - bz)) < (.01 if k else .10):
                    return False
        return True
    (x, y), = lugares["FLAG"]
    x, y = x / 32 - 2, y / 32 - 2
    for q, i, k in sorted((i * i + k * k, i, k) for i in range(-30, 31) for k in range(-30, 31)):
        a, b = x + i * .05, y + k * .05
        if max(abs(a), abs(b)) < 1.95 and libre(a, b):
            return math.sqrt(q) * .05, a, b
    return 0.0, x, y


def atraviesa(casas, van, lugares, va, a, b):
    """Qué atraviesa de verdad, contra los modelos y no contra sus cajas, un palo plantado en (a, b)."""
    n = lambda q, x, z: q.get((round((a - x) / PASO), round((b - z) / PASO)))
    r = [p for p, (c, x, y), (u, v) in zip(van, casas, va) if n(bulto(p, c % 10), x / 32 - 2 + u, y / 32 - 2.32 + v)]
    return r + ["la huerta" for x, y in lugares["FARM"] if n(bulto("huerta", 1), x / 32 - 2 + 12.5 / 32, y / 32 - 2 + 10.5 / 32)]


def leer_tabla():
    return {int(a): b.split(",") for a, b in re.findall(r'^(\d\d): "([^"]*)"', ESCENA.read_text(), re.M)}


def _nota(tabla, todos):
    """Cuánto le falta a esta tabla para lo que se busca; 0 es perfecto. Pesan más los pueblos de siete casas: con uno así empieza cada partida."""
    m = 0
    for _, casas, _ in todos:
        van, n = elegir(tabla, casas), len(casas)
        de_reino, duros = sum(p in CON_COLOR for p in van), sum(TECHO.get(p, p) in DUROS for p in van) / n if DUROS else .3
        juntos = 0
        for i, (_, x, y) in enumerate(casas):
            for j, (_, x2, y2) in enumerate(casas[:i]):
                a, b = sorted((TECHO.get(van[i], van[i]), TECHO.get(van[j], van[j])))
                juntos += max(0, 1.55 - math.hypot(x - x2, y - y2) / 32) * (1 if a == b else SE_PARECEN.get((a, b), 0))
        q = (3 if not de_reino else 0 if de_reino <= 2 else 1) + 4.5 * juntos / n + (0 if n < 4 else 1.2 if duros > .55 else .8 if duros < .12 else 0)
        q += sum(60 * k ** 1.5 for k, _, _ in encimes(casas, van))          # una mancha grande es peor que varias chicas
        m += q * (6 if n == 7 else 3 if n >= 5 else 2 if n >= 3 else .5) + 100 * (len(set(van)) < n)
    return m


def ordenar(vueltas=40000):
    r, todos = random.Random(5), list(pueblos())
    tabla = {}
    for c, q in sorted(leer_tabla().items()):
        q = sorted(set(q))
        tabla[c] = q + [p for p in q if p in CON_COLOR and c < 30]          # dos veces: sale más seguido
        r.shuffle(tabla[c])
    mejor = _nota(tabla, todos)
    for _ in range(vueltas):
        q = tabla[r.choice(list(tabla))]
        a, b = r.sample(range(len(q)), 2)
        q[a], q[b] = q[b], q[a]
        n = _nota(tabla, todos)
        if n <= mejor:
            mejor = n
        else:
            q[a], q[b] = q[b], q[a]
    filas = ",\n".join(f'{c}: "{",".join(q)}"' for c, q in tabla.items())
    ESCENA.write_text(re.sub(r"(?s)casas = Dictionary\[int, String\]\(\{.*?\}\)", lambda _: f"casas = Dictionary[int, String]({{\n{filas}\n}})", ESCENA.read_text()))
    print(f"ordenadas: les falta {mejor:.0f}")


if __name__ == "__main__":
    if "--ordenar" in sys.argv:
        ordenar()
    tabla, lejos, cerca = leer_tabla(), triangulos("pueblo_lejos.glb"), triangulos("pueblo.glb")
    fijo = lambda t: sum(t[n] for n in (*ADORNOS, "mastil"))
    planta = lambda t: max((t[n] for n in PLANTAS if n in t), default=0)      # las del monte no cuentan: ya están con los árboles
    repiten, sin, pisan, quedan, apartadas, corridos, mal, otras, por = [], [], [], [], [], [], [], 0, collections.defaultdict(list)
    for nombre, casas, lugares in pueblos():
        van, huertas = elegir(tabla, casas), len(lugares["FARM"])
        pisan += [(*q, nombre) for q in encimes(casas, van)]
        eran = van
        van, va = separar(casas, van, tabla)
        otras += sum(a != b for a, b in zip(eran, van))
        apartadas += [math.hypot(*q) for q in va]
        cuanto, a, b = mastil(casas, van, lugares, va)
        corridos.append((cuanto, nombre))
        mal += [f"{p} ({nombre})" for p in atraviesa(casas, van, lugares, va, a, b)]
        v = collections.Counter(van)
        quedan += [(*q, nombre) for q in encimes(casas, van, va)]
        if max(v.values()) > 1:
            repiten.append(nombre)
        if not CON_COLOR & set(v):
            sin.append((len(casas), nombre))
        por[len(casas)].append([sum(t[p] * n for p, n in v.items()) + huertas * t["huerta"] + len(lugares["PLANT"]) * planta(t) + fijo(t) for t in (lejos, cerca)] + [nombre])
    print("repiten una casa:", ", ".join(repiten) or "ninguno")
    for que, q in (("casas que se pisan donde las pone el 2D", pisan), (f"y apartadas ({sum(q > .005 for q in apartadas)} de {len(apartadas)}, {max(apartadas):.2f} como mucho; {otras} cambian de pieza)", quedan)):
        print(f"{que}: {len(q)} pares, {sum(k[0] for k in q):.2f} casilleros cuadrados en total; las peores: " + ("; ".join(f"{k:.3f} {a} y {b} ({n})" for k, a, b, n in sorted(q, reverse=True)[:6]) or "ninguna"))
    print(f"el mástil se corre en {sum(q > 0 for q, _ in corridos)}, hasta {max(corridos)[0]:.2f} casilleros ({max(corridos)[1]}); atraviesa:", ", ".join(mal) or "nada")
    print("sólo la bandera dice de quién son:", ", ".join(n for _, n in sorted(sin)) or "ninguno", f"({len(sin)} de 78)")
    for n, q in sorted(por.items()):
        print(f"{n:2} casas: de lejos, de {min(q)[0]} a {max(q)[0]} triángulos; de cerca, hasta {max(b for _, b, _ in q)}")
