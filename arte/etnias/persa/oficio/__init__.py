"""Lo que comparten los edificios persas que siguen al de todos (arte/edificios): cómo se carga el neutro y se le cambia la piedra por barro, y las partes que se
repiten. Va en su carpeta, y no suelto, para que construir.sh no lo tome por un edificio. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib

import malla
import mapa
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, uvr
from mathutils import Matrix

_antes = mapa.poner, Malla.bloque, Malla.separar          # el fuerte los cambia para lo suyo; acá, los de siempre
import fuerte as F  # noqa: E402
import partes as S  # noqa: E402

mapa.poner, Malla.bloque, Malla.separar = _antes
from fuerte import base, cerca, giro_de, puesto  # noqa: E402,F401

ADOBE = (1.04, .96, .86)
CLARO, HONDO = por(ADOBE, 1.05), por(ADOBE, .90)
EN_VEZ = {"mampo": "barro", "roca": "adobe", "sillar": "adobe"}        # las piedras del neutro, en barro


def _apuntado(t, hs):
    """El arco persa de cuatro centros: arranca redondo y termina en punta."""
    return hs + (1 - hs) * max(0, 1 - abs(t)) ** .60


S.curva = _apuntado


_muros = S.muros


def _muros_girados(m, *a, **k):
    """partes.muros angosta las paredes en los ejes del mundo: para que ande adentro de algo corrido o girado, se arma derecho y después se lleva."""
    M, i, j, m.M = m.M, len(m.P), len(m.manchas), Matrix.Identity(4)
    try:
        return _muros(m, *a, **k)
    finally:
        m.M, G = M, M.to_3x3()
        m.P[i:] = [M @ p for p in m.P[i:]]
        m.N[i:] = [(G @ n).normalized() for n in m.N[i:]]
        m.manchas[j:] = [(M @ q[0], *q[1:]) for q in m.manchas[j:]]


S.muros = _muros_girados


class Barro(Malla):
    """La malla de siempre, que donde el neutro pide piedra pone adobe."""

    def muro(s, o, d, L, H, reg="revoque", *a, **k):
        return super().muro(o, d, L, H, EN_VEZ.get(reg, reg), *a, **k)

    def bloque(s, c, t, reg="piedra", *a, **k):
        return super().bloque(c, t, EN_VEZ.get(reg, reg), *a, **k)

    def torno(s, c, p, n=10, reg="viga", *a, **k):
        return torneado(s, c, p, n, EN_VEZ.get(reg, reg), *a, **k)


def torneado(m, *a, **k):
    """Todo lo torneado pasa por acá: con «torneado» en las juntas de la obra, un tramo redondo llega y cae entero, y no abierto en tablas."""
    return Malla.torno(m, *a, **k)


def _uvr(reg, u, v):
    r = EN_VEZ.get(reg, reg)
    return uvr(r, u, min(v, alto_reg(r) - .01) if r != reg else v)


@pieza
def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=None, prof=.03, corte=None, fondo=.08, puntas=(0, 0)):
    """En vez de la pared de piedras del neutro, una de ladrillo crudo, con las mismas medidas."""
    o, d = V(o), V(d).normalized()
    m.muro(o + d.cross(ARRIBA) * prof * .6, d, L, hiladas[-1], "adobe", huecos, paso=.30, fondo=fondo, tono=tono, corte=corte)


def neutro(nombre, **tonos):
    """El módulo del edificio de todos, con otro nombre (el nuestro se llama igual) y con sus piedras de barro."""
    e = importlib.util.spec_from_file_location(f"{nombre}_neutra", pathlib.Path(__file__).parents[3] / f"edificios/{nombre}.py")
    N = importlib.util.module_from_spec(e)
    e.loader.exec_module(N)
    N.uvr = _uvr
    if hasattr(N, "mamposteria"):
        N.mamposteria = mamposteria
    for k, t in tonos.items():
        assert hasattr(N, k), k
        setattr(N, k, t)
    return N


# ---------- partes que se repiten ----------
def caja(m, x0, x1, y0, y1, z0, z1, tono=ADOBE, sin="", reg="barro", talud=0, **k):
    """Las paredes de un cuerpo, por sus bordes."""
    return S.muros(m, x1 - x0, y1 - y0, z0, z1, tono, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, sin=sin, reg=reg, talud=talud, **k)


def cuerpo(m, cx, cy, s, z0, z1, tono=ADOBE, reg="adobe", tramo=.52, sin=""):
    """Un pilar cuadrado que se afina: s(z) = su medio lado. Por tramos, para que las hiladas no se estiren."""
    k = max(1, math.ceil((z1 - z0) / tramo))
    for i in range(k):
        a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
        S.muros(m, 2 * s(a), 2 * s(a), a, b, tono, talud=s(a) - s(b), cx=cx, cy=cy, reg=reg, sin=sin)


@pieza
def zocalo(m, o, d, L, alto=.13, sale=.03, ancho=.17, sin=(), tono=S.CRUDO):
    """Una hilera de adobes grandes al pie de la pared, que la cuida del agua. sin = [(de, a)], donde hay una puerta."""
    o, d = V(o), V(d).normalized()
    k = max(1, round(L / (ancho * cerca(1, 2))))
    for i in range(k):
        x = L * (i + .5) / k
        if any(a < x < b for a, b in sin):
            continue
        m.bloque(o + d * x + d.cross(ARRIBA) * (sale / 2 - .01) + ARRIBA * (alto / 2 - .01), (L / k - .004, sale + .02, alto * m.r.uniform(.94, 1.05)), "adobe", cerca(.010, 0), giro_de(d), tono=por(tono, m.r.uniform(.82, 1.02)), sin=("z-", "y+"))


@pieza
def pintura(m, w, d, z0, z1, cx=0.0, cy=0.0, sale=.014, sin="", largo=.34):
    """Una faja de barro pintada del color del reino, alrededor de un cuerpo."""
    for q, (o, dr, L) in zip("seno", S.lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        if q in sin:
            continue
        k = max(1, round(L / largo)) if not malla.BAJO else max(1, math.ceil(L / .6))
        for i in range(k):
            m.bloque(o + dr * (L * (i + .5) / k) - dr.cross(ARRIBA) * .018 + ARRIBA * ((z0 + z1) / 2), (L / k + .001, .036, z1 - z0), "pintado", cerca(.006, 0), giro_de(dr), tono=por(S.REINO, m.r.uniform(.92, 1.05)), sin=("y+",))


@pieza
def borde(m, a, b, ancho, z, vidrio=1, tono=CLARO, alto=.05):
    """El lomo de barro que tapa un muro, de a hasta b, con su hilera de turquesa. vidrio = de qué lado va: 1 a la derecha de la marcha, -1, o 0 si no lleva."""
    a, b = V((*a, z)), V((*b, z))
    d = (b - a).normalized()
    n, L = d.cross(ARRIBA), (b - a).length
    k = max(1, round(L / cerca(.42, 1.2)))
    for i in range(k):
        m.bloque(a + d * (L * (i + .5) / k) + ARRIBA * (alto / 2), (L / k + .002, ancho + .035, alto), "barro", cerca(.014, 0), giro_de(d), tono=por(tono, m.r.uniform(.96, 1.04)), jit=.004, sin=("z-",))
    if vidrio:
        S.lomo(m, a + n * (vidrio * ancho * .36) + ARRIBA * (alto + .008), b + n * (vidrio * ancho * .36) + ARRIBA * (alto + .008))


@pieza
def portal(m, w, d, h, aw, ah, tono=ADOBE, hondo=.10, fin="hueco", tono_fin=(.8, .75, .7), ribete=.036, almenas=3, alma=.13, sin="n"):
    """Un pishtaq: el paño que sale y sube más que la pared, con su iwan bordeado de rosetas y las almenas del reino. El frente en y = 0, para -Y."""
    S.pared_arco(m, V((-w / 2, 0, -.02)), V((1, 0, 0)), w, h + .02, w / 2, aw, ah + .02, tono, fondo=hondo, hs=.54, fin=fin, tono_fin=tono_fin, ribete="azulejo", ancho=ribete, tono_ribete=1.05)
    S.muros(m, w, d, -.02, h, por(tono, .96), sin="s" + sin, cy=d / 2, talud=0)
    S.friso(m, w, d, h - .02, .075, 0, d / 2, .010, sin=sin, tono=1.08)
    S.coronar(m, w, d, h, .05, min(.055, d * .4), por(tono, 1.05), 0, d / 2)
    S.piso(m, w - .06, d - .06, h - .02, por(S.PISO, 1.6), 0, d / 2)
    for i in range(almenas):
        F.almena(m, V((-w / 2 + w * (i + .5) / almenas, .032, h)), 0, w / almenas * .84, alma, .052, True)


@pieza
def techo_cupula(m, x, y, z, r, h, tambor=.06, lado=None):
    """La cúpula de turquesa sobre su base cuadrada de barro y un tambor bajo."""
    s = lado or r * 1.12
    m.bloque((x, y, z + tambor / 2), (2 * s, 2 * s, tambor), "barro", .010, tono=CLARO, sin=("z-",))
    return S.cupula(m, (x, y, z + tambor), r, h, ojo=False)


# ---------- redondos ----------
def cano(m, x, y, r, z0, z1, tono=ADOBE, reg="adobe", n=20, tramo=.42):
    """Un cuerpo redondo que se afina: r(z). Por tramos, para que las hiladas no se estiren."""
    k = max(1, round((z1 - z0) / cerca(tramo, .6)))
    for i in range(k):
        a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
        m.torno((x, y, a), [(r(a), 0), (r((a + b) / 2), (b - a) / 2), (r(b), b - a)][::cerca(1, 2)], n, reg, por(tono, m.r.uniform(.97, 1.04)))


@pieza
def aro_rosetas(m, x, y, r, z, alto=.09, tono=1.08, n=20):
    """El friso de la sede alrededor de algo redondo. z = su borde de arriba."""
    n = cerca(n, 12)
    w = 2 * math.pi * r / n * S.FRISO_ALTO / alto
    for i in range(n):
        a, b = (2 * math.pi * (i + e) / n for e in (0, 1))
        p = lambda q, h: V((x + math.cos(q) * r, y + math.sin(q) * r, h))
        m.cara([p(a, z - alto), p(b, z - alto), p(b, z), p(a, z)], [uvr("azulejo", *q) for q in ((i * w, .2125), (i * w + w, .2125), (i * w + w, .001), (i * w, .001))], V((math.cos((a + b) / 2), math.sin((a + b) / 2), 0)), (tono,) * 3)
    for h, s in ((z, .016), (z - alto, .016)):
        m.torno((x, y, h), [(r - .010, -.010), (r + s, -.006), (r + s, .008), (r - .010, .012)], n, "barro", CLARO)


@pieza
def aro_reino(m, x, y, r, z0, z1, n=10):
    """Un cuello redondo de barro pintado del color del reino, en paños."""
    w = 2 * r * math.tan(math.pi / n) * 1.02
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        m.bloque((x + math.cos(a) * (r - .014), y + math.sin(a) * (r - .014), (z0 + z1) / 2), (w, .030, z1 - z0), "pintado", 0, a + math.pi / 2, tono=por(S.REINO, m.r.uniform(.92, 1.05)), sin=("z-", "z+", "y+"))
