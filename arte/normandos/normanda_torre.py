"""La torre de ciencia normanda de 2x3: la escalinata, la puerta, la rueda de columnas, el segundo piso con sus ventanas, la esfera y los aros que giran en los
mismos lugares que la neutra (arte/edificios/torre.py). Lo que cambia es lo que se ve de lejos:
  el cuerpo   caliza clara, con arcos de medio punto entre las columnas; arriba, barro encalado partido por la madera
  los techos  un faldón redondo de paja gruesa sobre las columnas y, más arriba, uno de tablilla del reino
  arriba      el borde de piedra con sus almenas, y adentro el disco
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Medidas en casilleros, frente al
sur (-Y), Z arriba. Semilla 1235. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import malla  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
import torre as N  # noqa: E402
from malla import ARRIBA, Malla, V, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

cerca, p, fuera = J.cerca, N.p, N.fuera
COLUMNAS, CORNISA1, PISO, TAMBOR, VANO, REMATE = N.COLUMNAS, N.CORNISA1, N.PISO, N.TAMBOR, N.VANO, N.REMATE
CLARA = (.98, .92, .80)                       # la caliza, sobre la franja «roca»
FUSTE = (1.18, 1.10, .97)
_columnata, _remate = N.columnata, N.remate


@N.en_el_eje
def arqueria(m, tono=FUSTE):
    """Un arco de medio punto en cada paso, con su muro encima. El de la puerta, igual a los otros."""
    r, w, z = COLUMNAS * math.cos(math.pi / 10), .128, CORNISA1 - .185
    k = cerca(5, 3)
    for i in range(10):
        n, d = fuera(36 * i), p(1, 36 * i + 90, 0)
        o = n * r
        L = COLUMNAS * math.sin(math.pi / 10) - .02
        q = lambda x, h, e=0.0: o + d * x + ARRIBA * h + n * e
        arco = [(-L, z), (-w, z)] + [(-w * math.cos(math.pi * j / 6), z + w * math.sin(math.pi * j / 6)) for j in range(1, 6)] + [(w, z), (L, z)]
        for (x0, h0), (x1, h1) in zip(arco, arco[1:]):
            if x1 - x0 > 1e-4:
                m.cara([q(x0, h0, .030), q(x1, h1, .030), q(x1, CORNISA1 + .01, .030), q(x0, CORNISA1 + .01, .030)], [uvr("mampo", .3 + .4 * i + x, .5 - h * .4) for x, h in ((x0, h0), (x1, h1), (x1, CORNISA1), (x0, CORNISA1))], n, por(J.MAMPO, .95))
            m.cara([q(x0, h0, .030), q(x1, h1, .030), q(x1, h1, -.05), q(x0, h0, -.05)], [uvr("mampo", .3 + x, v) for x, v in ((x0, .1), (x1, .1), (x1, .18), (x0, .18))], ARRIBA * -1 if abs(h1 - h0) < 1e-4 else V(q(0, z)) - q((x0 + x1) / 2, (h0 + h1) / 2), por(J.MAMPO, .6))
        for j in range(k):
            a = math.pi * (j + .5) / k
            f = -d * math.cos(a) + ARRIBA * math.sin(a)
            B = Matrix((d * math.sin(a) + ARRIBA * math.cos(a), -n, f)).transposed().to_4x4()
            m.bloque(q(0, z) + f * (w + .022) + n * .020, (math.pi * (w + .022) / k * .97, .060, .044), "sillar", .008, base=B, jit=.002, tono=por(J.SILLAR, m.r.uniform(1.0, 1.24)), sin=("y+",))


def columnata(m, *a, **k):
    _columnata(m, *a, **k)
    arqueria(m)


@N.en_el_eje
def paja_en_rueda(m, r0, z0, r1, z1, esp=.085, sem=2.0, tono=C.DORADA):
    """Un faldón redondo de paja, con el corte grueso a la vista en el alero."""
    nu, nv = cerca(44, 22), cerca(7, 3)
    largo = math.hypot(r0 - r1, z1 - z0)

    def f(i, j):
        g, t = 360 * i / nu, j / nv
        r, z = r1 + (r0 - r1) * t, z1 + (z0 - z1) * t + .030 * math.sin(math.pi * t)
        e = esp * (.80 if j == nv else 1) + .010 * ruido((3 * math.sin(math.radians(g)), 3 * math.cos(math.radians(g)), t * 2), 1.6, sem)
        return p(r + e * .55, g, z + e * .84), uvr("paja", .1 + r0 * math.radians(g), .02 + largo * t), por(tono, 1 + .14 * ruido((4 * math.sin(math.radians(g)), 4 * math.cos(math.radians(g)), t), 1.5, sem + 4))
    m.grilla(f, nu, nv, hacia=lambda q: V((q[0], q[1], 0)).normalized() * .6 + ARRIBA)
    m.grilla(lambda i, j: (f(i, nv)[0] if j == 0 else p(r0 - .03, 360 * i / nu, z0 - .012), uvr("corte", (.1 + r0 * math.radians(360 * i / nu)) % 1.6, .01 + .16 * j), por(tono, 1.0 - .35 * j)), nu, 1, hacia=lambda q: V((q[0], q[1], 0)).normalized())
    m.torno((0, 0, 0), [(r0 - .03, z0 - .012), (r1 - .02, z1 - .03)], cerca(20, 10), "viga", (.35, .28, .22))
    m.rollo_paja([p(r1 + .035, 360 * i / 16, z1 + .060) for i in range(17)], .034, tono, varas=False, n=6)


@N.en_el_eje
def faldon(m, r0, z0, r1, z1, cuantas, reg, tono, filas=2, **k):
    """Abajo, la paja que cubre las columnas; arriba, la tablilla del reino."""
    if filas == 2:
        fuera_, m.M = m.M, m.M @ Matrix.Rotation(math.radians(-N.GIRO), 4, "Z") @ Matrix.Translation((-N.EJE[0], -N.EJE[1], 0))      # paja_en_rueda se pone sola en el eje
        paja_en_rueda(m, .725, CORNISA1 + .095, TAMBOR[0] + .005, VANO[0] - .100)
        m.M = fuera_
        return
    a, b, g = .705, REMATE[0] - .02, N.VENTANAS[0]
    c = math.cos(math.pi / 10)
    for i in range(10):
        g0, g1 = g + 36 * (i - .5), g + 36 * (i + .5)
        m.tejado(p(a / c, g0, TAMBOR[2] + .015), p(a / c, g1, TAMBOR[2] + .015), p(b / c, g0, REMATE[1] + .050), p(b / c, g1, REMATE[1] + .050), (1.12, 1.06, 1.02), lambda q: 0, lambda f, x: True, u=(1.3 + .41 * i) % 7, grueso=.020, faltan=.010, suelto=1.2)
        O.cumbrera_tablas(m, p(a / c, g0, TAMBOR[2] + .030), p(b / c, g0, REMATE[1] + .062), .020, 1.25)


@N.en_el_eje
def cornisa_baja(m, reg, tono):
    """La hilada que cierra los arcos."""
    N.rueda(m, [(COLUMNAS + .050, CORNISA1), (COLUMNAS + .080, CORNISA1 + .020), (COLUMNAS + .080, CORNISA1 + .085), (COLUMNAS - .06, CORNISA1 + .085)], 14, reg, tono, desde=7, parejo=.12)


@N.en_el_eje
def tambor(m, *a):
    """El segundo piso: barro encalado entre maderas, con sus diez ventanas."""
    r, z0, z1 = TAMBOR
    z0, (v0, v1) = z0 - .03, VANO
    m.torno((0, 0, 0), [(r - .085, z0), (r - .085, z1)], 18, "hueco", .8)
    nu = cerca(3, 1)
    for a in N.VENTANAS:
        for g0, g1, za, zb in ((a - 9, a + 9, z0, v0), (a - 9, a + 9, v1, z1 + .03), (a + 9, a + 27, z0, z1 + .03)):
            t = por(C.CAL, m.r.uniform(.94, 1.03))
            m.grilla(lambda i, j: (p(r, g0 + (g1 - g0) * i / nu, zb + (za - zb) * j), uvr("revoque", .2 + r * math.radians(g0 + 60 + (g1 - g0) * i / nu), .01 + z1 + .03 - zb + (zb - za) * j), por(t, 1 - .12 * j)), nu, 1, hacia=fuera((g0 + g1) / 2))
        e = p(1, a + 90, 0)
        for s in (-1, 1):                                # los montantes de la ventana, de arriba abajo
            c = fuera(a) * (r + .004) + e * s * .098
            m.viga(c + ARRIBA * z0, c + ARRIBA * (z1 + .02), .036, .044, arriba=e, tono=C.mad(m, 1.05), bisel=0, caps=False)
            m.cara([c - e * s * .010 + ARRIBA * h - fuera(a) * q for h, q in ((v0, 0), (v1, 0), (v1, .07), (v0, .07))], [uvr("viga", .1, .03)] * 4, -e * s, (.5, .42, .36))
        for z in (v0 - .012, v1 + .012):
            c = fuera(a) * (r + .016) + ARRIBA * z
            m.viga(c - e * .110, c + e * .110, .040, .036, tono=C.mad(m, 1.05), bisel=0)
        g = a + 18                                       # y el aspa del paño ciego
        for s in (-1, 1) if not malla.BAJO else (1,):
            f, e2 = fuera(g) * (r + .006 + .008 * (s > 0)), p(1, g + 90, 0)
            m.viga(f - e2 * .070 * s + ARRIBA * (z0 + .06), f + e2 * .070 * s + ARRIBA * (z1 - .01), .024, .034, tono=C.mad(m, .95), bisel=0, caps=False, oculta=-fuera(g))


@N.en_el_eje
def cornisa_alta(m, *a):
    """Las puntas de las vigas que sostienen el alero."""
    for i in range(cerca(20, 10)):
        g = 360 * i / cerca(20, 10) + 5
        m.viga(p(TAMBOR[0] - .02, g, TAMBOR[2] + .012), p(TAMBOR[0] + .105, g, TAMBOR[2] + .000), .036, .044, tono=C.mad(m, .9), bisel=0)


@N.en_el_eje
def almenas(m, reg="roca", tono=CLARA):
    for i in range(10):
        N.gajo(m, [(REMATE[0] - .004, REMATE[2] - .01), (REMATE[0] - .008, REMATE[2] + .085), (REMATE[0] - .085, REMATE[2] + .085)], 36 * i - 9 + 18 - N.GIRO, 36 * i + 9 + 18 - N.GIRO, reg, por(tono, m.r.uniform(.92, 1.06)), canto=.008)


def remate(m, *a):
    _remate(m, *a)
    almenas(m)


for f in (columnata, faldon, cornisa_baja, tambor, cornisa_alta, remate):
    setattr(N, f.__name__, f)


def _malla(semilla=1):
    m = Malla({1230: 1235, 1231: 1236}.get(semilla, semilla))
    m.madera = C.PARDA
    return m


N.Malla = _malla
ENTERAS = getattr(N, "ENTERAS", ())
TRAJE = {**N.TRAJE, "escalones": ("roca", por(CLARA, .82)), "muro": ("roca", por(CLARA, .92)), "columnas": ("piedra", FUSTE), "cornisas": ("roca", por(CLARA, 1.06)), "remate": ("roca", por(CLARA, .62)), "peana": ("roca", (.34, .32, .32))}


def armar():
    return N.armar(TRAJE)


def turnos(ed, comun):
    """Lo de arriba se apoya en la sombra de adentro del tambor, que no cuenta como apoyo, y esperaba a las cortinas: llegaba todo junto. Acá va por tramos."""
    comun(ed)
    van = {"cornisa_alta": (.625, .680), "faldon": (.660, .725), "remate": (.720, .785), "pie_de_la_esfera": (.788, .808)}
    for n, (a, b) in van.items():
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == n and (n != "faldon" or p.c.z > 1.75)]
        z0, z1 = min(p.c.z for p in ps), max(p.c.z for p in ps)
        for p in ps:
            p.turno = b if p.mat == "hueco" else a + (b - a) * (.75 * (p.c.z - z0) / max(.01, z1 - z0) + .25 * p.azar)
    for p in ed.piezas:
        if p.junta == "esfera":
            p.turno = .815


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("torre_obra.py"), juntas=ENTERAS, SIN_REVES=("escalinata", "alfombra", "remate", "tambor", "pie_de_la_esfera", "puerta", "cornisa_baja", "cortinas"), SIN_REVES_LEJOS=("columnata",), turnos=turnos)
    taller.sacar("normanda_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)},
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, J, C, O, N.ob))
