"""El fuerte persa de 3x3: un recinto de adobe con cuatro torres redondas coronadas de almenas en escalera, como los de la Persia de los aqueménidas,
hacia el año 500 antes de Cristo, que es de cuando son la sede, el retrato y los soldados del juego.

Se reconoce como fuerte por lo mismo que los otros nueve: el recinto cerrado con su portón al sur, la torre alta al medio, las armas gigantes atadas al
muro del oeste, más altas que todo, y el escudo enorme al lado del portón. Lo demás es de su sede y de su época:
  la torre       la de sillares claros de Pasargada y de Naqsh-e Rostam: pilares en las esquinas, ventanas ciegas de piedra negra, dentículos; va sobre
                 una terraza con su escalinata, como la sede, y termina con el friso verde agua y las almenas del reino de la sede
  el baldaquino  arriba de la torre, un paño del reino sobre cuatro columnas con capitel de dos toros: ahí se sienta el general
  el portón      un arco entre dos paños de ladrillo vidriado con los arqueros de Susa en relieve, y arriba de las hojas el sol calado de la sede
  el altar       blanco, en escalones y con el fuego prendido: está en la lámina de la sede y en el retrato
  las armas      lanzas de hoja, y dos con el hierro para abajo y la granada de plata arriba, como las llevaba la guardia delante del rey; el arco
                 compuesto; la sagaris, un hacha de mango largo con pico; y el carcaj a rayas de los soldados del retrato
  el escudo      el spara: varas de mimbre pasadas por un cuero, que deja un dibujo de galones, con su puntal atrás
El color del reino va en telas y pintura: las almenas altas, el baldaquino, el toldo del patio, los tapices del muro, las plumas y el cuero del escudo.
Lo de la época está escrito de memoria, sin consultar fuentes.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados: se ven el frente y el muro de las armas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO = 13
A, TALUD, GR = 1.10, .060, .24                # medio lado del recinto, por afuera y arriba; cuánto se abre abajo; y el espesor
ADARVE, PATIO = .57, .06                      # por dónde se camina, arriba del muro y adentro
E = .985                                      # el centro de cada torre redonda
GX, GY = .13, -1.235                          # el portón: su medio, y la cara de adelante
GW, GF, GH = .86, .40, .93                    # ancho, fondo y alto del macizo
TC, TZ0, TZ1 = (.06, .24), .42, 1.40          # la torre: su centro, el piso de la terraza y hasta dónde van los sillares
PISO_T = 1.585                                # el piso de arriba, donde va el baldaquino

ADOBE = (1.00, .93, .86)
SILLAR = (.75, .565, .355)                    # la caliza de la torre, con la franja «yeso»: clara, pero dorada como la de la lámina
NEGRA = (.115, .108, .105)                      # la piedra oscura de las ventanas ciegas
PLATA = (.80, .82, .86)
BRONCE = (.23, .22, .36)                      # viejo, pardo: más claro parece oro, y se confunde con un reino amarillo
CEDRO = (.78, .50, .36)
CUERO = (.34, .22, .16)
MIMBRE = (.98, .76, .43)                      # las varas del escudo y de los arcos, con «yeso»: lisas
SUR, ESTE, NORTE, OESTE = range(4)


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def base(o, d):
    """p(a lo largo, alto, afuera) sobre una pared que arranca en o y corre hacia d."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    return n, lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c


def giro_de(d):
    return math.atan2(d[1], d[0])


def eje_(e):
    return V(e).to_track_quat("Z", "Y").to_matrix()


def soga(m, p, r, eje=ARRIBA, vueltas=2):
    """Unas vueltas de soga, en una sola pieza."""
    if malla.BAJO:
        m.torno(V(p), [(r, 0), (r + .010, .010), (r + .010, .018 * vueltas - .010), (r, .018 * vueltas)], 8, "cuerda", .95, giro=eje_(eje))
        return
    q = [(r, 0)]
    for i in range(vueltas):
        q += [(r + .012, .018 * i + .009), (r + .003, .018 * i + .018)]
    m.torno(V(p), q, 7, "cuerda", m.r.uniform(.85, 1.1), giro=eje_(eje))


def almena(m, p, giro, w, h, g, reino, vista=True, tono=None, falta=0):
    """Una almena en escalera, de tres gradas. vista = con los cantos gastados. falta = cuántas gradas perdió: qué almena está rota se dice por su
    lugar, y no al azar, para que sea la misma de cerca y de lejos."""
    m.sembrar(f"almena{p[0]:.2f}{p[1]:.2f}{p[2]:.2f}")
    p, reg = V(p), "pintado" if reino else "barro"
    t = por(tono or (S.REINO if reino else ADOBE), m.r.uniform(.80, 1.08))
    z, suerte = 0.0, m.r.random()
    gradas = ((1.0, .38), (.62, .34), (.28, .28)) if reino or not malla.BAJO else ((.92, .50), (.42, .50), (0, 0))
    for i, (a, b) in enumerate(gradas[:3 - falta]):
        if not a:
            continue
        if falta and i == 2 - falta:
            a, b = a * .8, b * .7
        lavada = reino and i == 2 and suerte < .22         # a la punta se le fue la pintura con la lluvia
        if lavada:
            reg, t = "barro", por(ADOBE, 1.02)
        m.bloque(p + ARRIBA * (z + h * b / 2 - .004), (w * a, g * (1 - .06 * i), h * b + .008), reg, .008 if vista else 0, giro + m.r.uniform(-.03, .03), (0, m.r.uniform(-.03, .03)),
                 tono=por(t, m.r.uniform(.94, 1.06)), jit=.003, sin=("z-",))
        z += h * b


# ---------- la muralla ----------
def barro_de(m, f, nu, nv, hacia, u0, largo, alto, tono=ADOBE, v0=.012, sombra=.12):
    """Un paño de barro sobre f(i / nu, j / nv) -> punto, con j de arriba abajo. Más oscuro contra el suelo, que es lo que se moja."""
    ev = min(1.0, (alto_reg("barro") - .03) / alto)
    m.grilla(lambda i, j: (f(i / nu, j / nv), uvr("barro", u0 + largo * i / nu, v0 + alto * ev * j / nv), por(tono, 1.04 - sombra * j / nv)), nu, nv, hacia=hacia)


@pieza
def lienzo(m, o, d, L, sem, afuera=True):
    """Un paño de muralla: barro alisado a mano y comido por la lluvia, el pie de ladrillo crudo a la vista, las puntas de las vigas que lo atan y el adarve."""
    n, p = base(o, d)
    nu, nv, u = max(1, round(L / cerca(.13, .50))), cerca(6, 2), m.r.uniform(0, 4)

    def f(s, t):
        z = ADARVE + (-.03 - ADARVE) * t
        come = .020 * ruido((s * L * 2.4, t * 2, sem), 1, 3) + cerca(.009, 0) * ruido((s * L * 7, t * 6, sem), 1, 5)
        return p(s * L, z, TALUD * t ** 1.4 + come * min(1, 5 * t))
    barro_de(m, f, nu, nv, n, u, L, ADARVE + .03)
    m.cara([p(0, PATIO, -GR), p(L, PATIO, -GR), p(L, ADARVE, -GR), p(0, ADARVE, -GR)], [uvr("barro", u + a, b) for a, b in ((0, .6), (L, .6), (L, .1), (0, .1))], -n, por(ADOBE, .92))
    k = max(1, round(L / .7))
    for i in range(k):
        xa, xb = L * i / k, L * (i + 1) / k
        m.cara([p(xa, ADARVE, .004), p(xb, ADARVE, .004), p(xb, ADARVE, -GR), p(xa, ADARVE, -GR)], [uvr("barro", u + 2 + a, b) for a, b in ((xa, .3), (xb, .3), (xb, .3 - GR), (xa, .3 - GR))], ARRIBA, por(S.PISO, m.r.uniform(1.45, 1.65)))
    # el pie: la lluvia que rebota se llevó el revoque, y se ven las hiladas
    alto = [m.r.uniform(.09, .20) for _ in range(nu + 1)]
    m.grilla(lambda i, j: (p(L * i / nu, alto[i] * (1 - j) - .02 * j, TALUD * (1 - alto[i] * (1 - j) / ADARVE) + .016 + .012 * j), uvr("adobe", u + L * i / nu, .30 + .22 * j - (alto[i] - .15) * (1 - j)), por(S.CRUDO, .95 - .14 * j)), nu, 1, hacia=n)
    if not malla.BAJO:                         # y el canto del revoque que quedó arriba
        m.grilla(lambda i, j: (p(L * i / nu, alto[i] + .012 * j, TALUD * (1 - alto[i] / ADARVE) + (.016 if j == 0 else .004)), uvr("barro", u + L * i / nu, .5 + .02 * j), por(ADOBE, 1.10)), nu, 1, hacia=n + ARRIBA)
    if afuera:
        S.cabezas(m, (V(o) + n * TALUD * .3, V(d), L), [x for x in (.13 + .21 * i for i in range(int((L - .1) / .21) + 1)) if x < L - .05], .40, .018, .055, por(S.ALAMO, .72))
    for _ in range(int(L / .3)):
        m.mancha(p(m.r.uniform(.05, L - .05), ADARVE - .01, .01), "chorro", m.r.uniform(.04, .10), m.r.uniform(.2, .45), .65)


def antepecho(m, o, d, L, n_, sem, vista=True, rotas=(), z=ADARVE):
    """El parapeto de barro y sus almenas en escalera, sin pintar: el color del reino es de las torres. rotas = {cuál: cuántas gradas perdió}."""
    n, p = base(o, d)
    m.sembrar(f"antepecho{sem}")
    k, u, g = max(1, round(L / cerca(.16, .6))), m.r.uniform(0, 4), .075
    onda = lambda i: .010 * ruido((i * 1.7, sem, 0), 1, 4)
    per = ((.012, -.02, .55), (.010, .070, .50), (-g, .070, .42), (-g, 0, .35))
    m.grilla(lambda i, j: (p(L * i / k, z + per[j][1] + (onda(i) if 0 < j < 3 else 0), per[j][0]), uvr("barro", u + L * i / k, per[j][2]), por(ADOBE, (1.0, 1.10, 1.08, .8)[j])), k, 1, hacia=n)
    m.grilla(lambda i, j: (p(L * i / k, z + .070 + onda(i), .010 - (g + .010) * j), uvr("barro", u + L * i / k, .2 + .08 * j), por(ADOBE, 1.10)), k, 1, hacia=ARRIBA)
    m.grilla(lambda i, j: (p(L * i / k, z + (.070 + onda(i)) * (1 - j), -g), uvr("barro", u + L * i / k, .3 + .07 * j), por(ADOBE, .86)), k, 1, hacia=-n)
    rotas = dict(rotas)
    for i in range(n_):
        if rotas.get(i, 0) < 3:
            almena(m, p(L * (i + .5) / n_, z + .068, -g / 2 + .006), giro_de(d), min(.155, L / n_ * .74), .145, g * .86, False, vista, falta=rotas.get(i, 0))


def radio(z, H, r):
    return r + .075 * max(0, 1 - z / H) ** 1.25


@pieza
def torreon(m, cx, cy, H, r, sem, vista=True, fina=True, rotas=(), n_=8, corona=None):
    """Una torre redonda en talud: el pie de ladrillo, el cuerpo de barro, un cinturón de rosetas vidriadas, la cornisa y su corona de almenas del reino.
    corona = la malla donde van las almenas de adelante, que son las que se caen."""
    n, nv = cerca(20, 11), cerca(6 if vista else 4, 2)
    dir_ = lambda t: V((math.cos(2 * math.pi * t), math.sin(2 * math.pi * t), 0))
    c, u = V((cx, cy, 0)), m.r.uniform(0, 4)
    zf0, zf1 = H - .175, H - .055                                     # el cinturón

    def f(s, t):
        z = zf0 + .01 + (-.03 - zf0 - .01) * t
        q = dir_(s)
        come = .020 * ruido((q.x * .9, q.y * .9, z * 2.4), 1, sem) + cerca(.008, 0) * ruido((q.x * 3, q.y * 3, z * 7), 1, sem + 2)
        return c + q * (radio(max(0, z), H, r) + come * min(1, 5 * t)) + ARRIBA * z
    barro_de(m, f, n, nv, lambda p: V((p[0] - cx, p[1] - cy, .05)), u, 2 * math.pi * r, zf0 + .04)
    alto = [m.r.uniform(.10, .24) for _ in range(n)]
    pie = lambda i, j: c + dir_(i / n) * (radio(alto[i % n] * (1 - j), H, r) + .014 + .014 * j) + ARRIBA * (alto[i % n] * (1 - j) - .02 * j)
    m.grilla(lambda i, j: (pie(i, j), uvr("adobe", u + 2 * math.pi * r * 1.1 * i / n, .30 + .24 * j - (alto[i % n] - .16) * (1 - j)), por(S.CRUDO, .95 - .14 * j)), n, 1, hacia=lambda p: V((p[0] - cx, p[1] - cy, .1)))
    if not malla.BAJO:
        m.grilla(lambda i, j: (c + dir_(i / n) * (radio(alto[i % n], H, r) + (.014 if j == 0 else .002)) + ARRIBA * (alto[i % n] + .012 * j), uvr("barro", u + i * .09, .5 + .02 * j), por(ADOBE, 1.10)), n, 1, hacia=lambda p: V((p[0] - cx, p[1] - cy, .3)))
    # el cinturón vidriado: un número entero de rosetas
    rf = radio(zf0, H, r) + .016
    k = round(2 * math.pi * rf * S.FRISO_ALTO / (zf1 - zf0) * 7) / 7
    ros = lambda i, j: (c + dir_(i / n) * rf + ARRIBA * (zf0 if j else zf1), uvr("azulejo", k * i / n, .2125 if j == 0 else .001), terna(1.0))
    m.grilla(ros, n, 1, hacia=lambda p: V((p[0] - cx, p[1] - cy, 0)))
    if not malla.BAJO:
        m.torno(c + ARRIBA * (zf0 - .020), [(rf - .022, 0), (rf + .010, .006), (rf + .010, .022)], n, "adobe", por(S.CRUDO, 1.04))
    m.torno(c + ARRIBA * (zf1 - .004), [(rf - .002, 0), (rf + .034, .030), (rf + .036, .062), (rf - .060, .064)], 2 * n if malla.BAJO else n, "adobe", por(S.CRUDO, 1.08))
    q = [c + dir_(i / n) * (rf - .020) + ARRIBA * (H - .012) for i in range(n)]
    m.cara(q, [uvr("barro", 1 + p.x - cx, .4 + p.y - cy) for p in q], ARRIBA, por(S.PISO, 1.25))
    for i in range(n_):
        t = (i + .5) / n_
        d = dir_(t)
        adelante = corona is not None and d.y < .1
        almena(corona if adelante else m, c + d * (rf - .012) + ARRIBA * (H + .002), giro_de(V((-d.y, d.x, 0))), .172, .165, .062, True, fina, falta=dict(rotas).get(i, 0))
        if i % 2:
            m.mancha(c + d * (radio(zf0, H, r) + .004) + ARRIBA * (zf0 - .02), "chorro", m.r.uniform(.05, .09), m.r.uniform(.25, .5), .75)
    if vista:                                  # las puntas de las vigas, y unas troneras
        for i in range(7):
            q = dir_(-.44 + .065 * i if cx < 0 else -.40 + .065 * i)
            z = H * .57
            b = c + q * radio(z, H, r) + ARRIBA * z
            m.tubo(b - q * .03, b + q * m.r.uniform(.035, .070), .018, .018, 7, tono=por(S.ALAMO, m.r.uniform(.6, .85)), caps=(False, True))
            m.mancha(b - ARRIBA * .02, "chorro", .030, .16, .55)
        for a in (-.215, -.33) if cx < 0 else (-.30,):
            q = dir_(a)
            z = H * .70
            g = Matrix.Rotation(giro_de(q) + math.pi / 2, 3, "Z")
            R_ = radio(z, H, r) + .003
            for (x0, x1), (z0, z1) in (((-.011, .011), (-.07, .05)), ((-.024, .024), (-.098, -.070))):
                m.cara([c + q * R_ + g @ V((x, 0, 0)) + ARRIBA * (z + zz) for x, zz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], [uvr("hueco", .1, .05)] * 4, q, (.8, .75, .7))


ALTO_T = {(-1, -1): .90, (1, -1): .84, (1, 1): 1.02, (-1, 1): .98}


def muralla(m, alto):
    """alto = la malla de lo que se cae: las almenas de la torre del sudoeste y las del lienzo de la izquierda."""
    a = E - .22
    lienzo(m, (-a, -A, 0), (1, 0, 0), GX - GW / 2 + a + .02, 1, False)
    antepecho(alto, (-a, -A, 0), (1, 0, 0), GX - GW / 2 + a, 2, 1)
    lienzo(m, (A, -a, 0), (0, 1, 0), 2 * a, 3)
    antepecho(m, (A, -a, 0), (0, 1, 0), 2 * a, 7, 3, rotas={1: 1, 4: 2}, vista=False)
    lienzo(m, (a, A, 0), (-1, 0, 0), 2 * a, 4, False)
    antepecho(m, (a, A, 0), (-1, 0, 0), 2 * a, 7, 4, False, rotas={2: 1, 5: 3})
    lienzo(m, (-A, a, 0), (0, -1, 0), 2 * a, 5)
    antepecho(m, (-A, a, 0), (0, -1, 0), 2 * a, 7, 5, False, rotas={5: 1})
    for (sx, sy), H in ALTO_T.items():
        torreon(m, sx * E, sy * E, H, .262, sx * 3 + sy, sy < 0, sx < 0 and sy < 0, {(-1, -1): {}, (1, -1): {}, (1, 1): {5: 1}, (-1, 1): {2: 2}}[sx, sy], corona=alto if (sx, sy) == (-1, -1) else None)


@pieza
def patio(m):
    a, k = A - GR + .02, 3
    for i in range(k):
        for j in range(k):
            q = [(-a + 2 * a * (i + e) / k, -a + 2 * a * (j + f) / k) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.cara([V((x, y, PATIO)) for x, y in q], [uvr("barro", 2 + x * .8, .5 + y * .45) for x, y in q], ARRIBA, (.70, .62, .54))


# ---------- el portón ----------
ARCO = (.36, .60)                             # ancho y alto de la boca


def _plano(m, p, pts, tono, c, reg="yeso", canto=.0):
    """Una pieza chata de ladrillo vidriado, en relieve sobre el paño: pts convexos, en (x, z)."""
    q = [p(x, z, c) for x, z in pts]
    n = p(0, 0, 1) - p(0, 0, 0)
    m.cara(q, [uvr(reg, .30 + .6 * (x - pts[0][0]), .20 + .3 * (z - pts[0][1])) for x, z in pts], n, tono)
    if canto and not malla.BAJO:
        s = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else -1
        for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
            d = p(x1, z1) - p(x0, z0)
            m.cara([p(x0, z0, c), p(x1, z1, c), p(x1, z1, c - canto), p(x0, z0, c - canto)], [uvr(reg, .1, .1), uvr(reg, .12, .1), uvr(reg, .12, .11), uvr(reg, .1, .11)], d.cross(n) * s, por(tono, .7))


@pieza
def arquero(m, p, x, z, alto, mira=1):
    """Un arquero de la guardia, como los de los frisos de Susa: de perfil, con el traje largo a dos colores, la manga ancha, el carcaj a la espalda y la
    lanza derecha, plantada sobre el pie."""
    T = lambda q: [(x + mira * a * alto, z + b * alto) for a, b in q]
    ocre, crema, pardo, piel = (.86, .58, .24), (1.02, .98, .86), (.115, .075, .060), (.82, .53, .37)      # la barba negra contra la cara: si no, la cabeza es un taco
    fig = [([(-.115, .05), (.125, .05), (.10, .42), (-.09, .42)], ocre, .012, 1), ([(-.09, .42), (.10, .42), (.10, .70), (-.09, .70)], por(ocre, 1.12), .014, 1),
           ([(-.040, .05), (.045, .05), (.035, .42), (-.025, .42)], crema, .015, 0),
           ([(-.07, .69), (.10, .69), (.165, .56), (.15, .43), (.01, .42)], crema, .021, 1),
           ([(-.045, .72), (.065, .72), (.080, .84), (.045, .89), (-.045, .88)], piel, .018, 1),
           ([(-.125, .73), (-.02, .71), (-.01, .87), (.05, .90), (-.05, .925), (-.12, .87)], pardo, .021, 0),
           ([(.005, .65), (.085, .69), (.088, .79), (.02, .79)], pardo, .022, 0),
           ([(-.185, .50), (-.10, .46), (-.07, .80), (-.165, .84)], crema, .018, 1),
           ([(.160, .0), (.186, .0), (.186, 1.04), (.160, 1.04)], por(ocre, 1.25), .019, 0),
           ([(.145, 1.03), (.201, 1.03), (.173, 1.19)], (1.0, 1.0, 1.0), .019, 0)]
    if not malla.BAJO:
        fig += [([(-.155, .60), (-.085, .565), (-.078, .61), (-.15, .645)], pardo, .020, 0), ([(-.095, .84), (.06, .87), (.05, .912), (-.105, .885)], ocre, .024, 0),
                ([(-.09, .0), (.02, .0), (.0, .055), (-.08, .055)], crema, .014, 0), ([(.045, .0), (.145, .0), (.12, .055), (.045, .055)], crema, .014, 0),
                ([(.13, .46), (.19, .47), (.19, .54), (.14, .54)], piel, .024, 0), ([(.075, .10), (.10, .10), (.085, .40), (.07, .40)], crema, .015, 0),
                ([(.145, -.015), (.200, -.015), (.206, .02), (.173, .045), (.140, .02)], crema, .021, 0),
                ([(-.135, .30), (-.115, .29), (-.05, .58), (-.07, .59)], pardo, .020, 0), ([(-.10, .86), (-.055, .84), (-.055, .96), (-.085, .97)], pardo, .019, 0)]
    for pts, t, c, can in fig:
        _plano(m, p, T(pts), por(t, m.r.uniform(.92, 1.06)), c + .006, canto=.016 * can)


@pieza
def leon(m, p, x, z, largo, mira=1):
    """El león que camina, de los mismos frisos: crema, con la melena ocre y la cola levantada."""
    T = lambda q: [(x + mira * a * largo, z + b * largo) for a, b in q]
    crema, ocre, pardo = (1.02, .97, .84), (.80, .50, .20), (.34, .22, .15)
    fig = [([(-.36, .30), (.16, .28), (.22, .40), (.16, .50), (-.30, .50), (-.38, .42)], crema, .018, 1),
           ([(.10, .28), (.24, .26), (.33, .36), (.33, .52), (.22, .58), (.10, .52)], ocre, .022, 1),
           ([(.28, .36), (.42, .37), (.44, .43), (.38, .52), (.28, .52)], crema, .026, 1),
           ([(-.36, .33), (-.24, .30), (-.32, .14), (-.40, .0), (-.48, .0), (-.42, .16)], crema, .016, 0), ([(-.26, .31), (-.16, .30), (-.16, .12), (-.14, .0), (-.24, .0), (-.24, .14)], crema, .012, 0),
           ([(.02, .30), (.12, .30), (.04, .12), (-.02, .0), (-.12, .0), (-.05, .14)], crema, .012, 0), ([(.12, .30), (.23, .30), (.25, .14), (.34, .0), (.23, .0), (.17, .13)], crema, .016, 0),
           ([(-.38, .43), (-.35, .47), (-.47, .56), (-.51, .54)], crema, .014, 0), ([(-.51, .53), (-.46, .55), (-.46, .68), (-.52, .70)], ocre, .014, 0)]
    if not malla.BAJO:
        fig += [([(.38, .37), (.45, .37), (.45, .395), (.38, .40)], pardo, .028, 0), ([(.34, .46), (.37, .46), (.37, .485), (.34, .485)], pardo, .028, 0),
                ([(.14, .32), (.22, .32), (.22, .50), (.14, .50)], por(ocre, .72), .024, 0), ([(-.24, .30), (.08, .28), (.08, .32), (-.24, .34)], ocre, .020, 0)]
    for pts, t, c, can in fig:
        _plano(m, p, T(pts), por(t, m.r.uniform(.92, 1.06)), c + .006, canto=.016 * can)


@pieza
def vidriado(m, p, x0, x1, z0, z1, marco=.022):
    """Un paño de ladrillo vidriado de turquesa, apenas salido, en su marco de ladrillo crudo."""
    n, u = p(0, 0, 1) - p(0, 0, 0), m.r.uniform(0, 4)
    nu, nv = cerca(3, 1), cerca(4, 1)
    m.grilla(lambda i, j: (p(x0 + (x1 - x0) * i / nu, z1 + (z0 - z1) * j / nv, .010), uvr("adobe", u + (x1 - x0) * 1.5 * i / nu, .01 + min(.6, (z1 - z0) * 1.25) * j / nv), por(por(S.LADRILLO_TURQUI, (1.0, .80, .84)), 1.04 + .14 * ruido((i * 1.3, j * 1.7, x0 * 9), 1, 3))), nu, nv, hacia=n)
    e = marco / 2
    for a, b, w in (((x0 - e, z0 - marco), (x0 - e, z1 + marco), 0), ((x1 + e, z0 - marco), (x1 + e, z1 + marco), 0), ((x0, z1 + e), (x1, z1 + e), 0), ((x0, z0 - e), (x1, z0 - e), 0)):
        m.viga(p(*a, .008), p(*b, .008), marco, .026, arriba=n, reg="adobe", tono=por(S.CRUDO, m.r.uniform(1.0, 1.14)), caps=False, bisel=.15, oculta=-n)


@pieza
def macizo(m):
    """El cuerpo del portón: el arco, los dos paños vidriados con los arqueros, el friso de rosetas y las almenas."""
    x0, x1, y0, y1 = GX - GW / 2, GX + GW / 2, GY, GY + GF
    aw, ah = ARCO
    n, p = base((x0, y0, 0), (1, 0, 0))
    S.pared_arco(m, V((x0, y0, 0)), V((1, 0, 0)), GW, GH, GW / 2, aw, ah, ADOBE, fondo=.17, hs=.50, ribete="azulejo", ancho=.050, tono_ribete=1.0)
    for o, d, L in (((x1, y0, 0), (0, 1, 0), GF), ((x1, y1, 0), (-1, 0, 0), GW), ((x0, y1, 0), (0, -1, 0), GF)):
        nn, q = base(o, d)
        barro_de(m, lambda s, t: q(s * L, GH + (-.02 - GH) * t, .012 * ruido((s * L * 3, t * 3, L), 1, 6) * (0 < s < 1)), cerca(4, 1), cerca(5, 1), nn, m.r.uniform(0, 4), L, GH, por(ADOBE, .97))
    S.piso(m, GW, GF, GH + .004, por(S.PISO, 1.5), GX, (y0 + y1) / 2)
    nn, q = base((x1, y1, 0), (-1, 0, 0))      # la salida al patio: con las hojas entornadas, oscura
    S.aro(m, V((x1, y1 + .010, 0)), V((-1, 0, 0)), GW / 2, aw, ah, .50, "adobe", por(S.CRUDO, 1.05), .045, .016)
    k = cerca(10, 6)
    m.cara([q(GW / 2 + aw / 2 * s, ah * S.curva(s, .50) if 0 < i < k else PATIO, .014) for i, s in ((i, 2 * i / k - 1) for i in range(k + 1))], [uvr("hueco", .1, .05)] * (k + 1), nn, (.8, .7, .6))
    pw = (GW - aw) / 2                         # lo que queda a cada lado del arco
    for sg in (-1, 1):
        a = GW / 2 + sg * (aw / 2 + .040 + (pw - .040) / 2)
        vidriado(m, p, a - .083, a + .083, .135, .665, .018)
        arquero(m, p, a, .150, .415, -sg)
    k = cerca(6, 3)                            # el zócalo de piedra
    for sg in (-1, 1):
        L = pw + .02
        for i in range(k // 2):
            xx = GW / 2 + sg * (aw / 2 - .012 + L * (i + .5) / (k // 2))
            m.bloque(p(xx, .050, .006), (L / (k // 2) - .004, .060, .130), "yeso", .010, m.r.uniform(-.02, .02), jit=.004, tono=por(S.PIEDRA, m.r.uniform(.80, 1.0)), sin=("z-", "y+"))
    S.friso(m, GW, GF, GH - .055, .125, GX, (y0 + y1) / 2, sale=.016, tono=1.0)
    for (o, d, L) in O.lados(GW + .05, GF + .05, GX, (y0 + y1) / 2):
        kk = cerca(4, 1) if L > .6 else cerca(2, 1)
        for i in range(kk):
            m.bloque(o + d * (L * (i + .5) / kk) - d.cross(ARRIBA) * .026 + ARRIBA * (GH - .018), (L / kk - .002, .064, .060), "adobe", .009, giro_de(d), jit=.003, tono=por(S.CRUDO, m.r.uniform(.98, 1.16)), sin=("y+",))
    g = .066
    for o, d, L, c, v in ((V((x0, y0 + g / 2 - .014, 0)), V((1, 0, 0)), GW, 5, True), (V((x1 - g / 2 + .014, y0 + .10, 0)), V((0, 1, 0)), GF - .10, 2, False), (V((x0 + g / 2 - .014, y1, 0)), V((0, -1, 0)), GF - .10, 2, False)):
        for i in range(c):
            almena(m, o + d * (L * (i + .5) / c) + ARRIBA * (GH + .010), giro_de(d), .150, .160, g, True, v)
    for x in (.05, .20, .41, .62, .80):
        m.mancha(p(x, GH - .19, .02), "chorro", m.r.uniform(.04, .08), m.r.uniform(.15, .4), .7)
    m.mancha(p(.06, .0, .05), "barro", .24, 0, .8)
    m.mancha(p(GW - .06, .0, .05), "barro", .22, 0, .8)


@pieza
def guardia(m):
    """Lo que tiene la guardia arriba del portón: una lona a medio poner sobre dos palos, la alfombra, un cántaro, un atado de lanzas y la boca de la escalera."""
    z, y = GH + .008, GY + GF / 2
    S.alfombra(m, (GX - .20, y + .05, z + .004), .25, .17, .12, "tapete")
    m.bloque((GX + .13, y + .06, z + .016), (.17, .17, .034), "viga", .006, .05, tono=por(S.ALAMO, .7), sin=("z-",))
    m.cara([V((GX + .13 + a * .062, y + .06 + b * .062, z + .036)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    for s in (-1, 1):                          # la punta de la escalera de mano
        m.tubo((GX + .13 + s * .035, y + .10, z - .02), (GX + .13 + s * .035, y + .14, z + .17), .010, .009, 5, tono=por(S.ALAMO, .9), caps=(False, True))
    for e in (.06, .13):
        m.tubo((GX + .085, y + .10 + e * .22, z + e), (GX + .175, y + .10 + e * .22, z + e), .008, .008, 4, tono=por(S.ALAMO, .9))
    S.tinaja(m, (GX - .02, y + .10, z), .036, True)
    for i in range(cerca(5, 3)):
        a = V((GX + .30 + .013 * i, y + .15 - .012 * i, z))
        m.tubo(a, a + V((.030 - .012 * i, .012, .42 + .02 * (i % 3))), .008, .007, 4, tono=por(S.ALAMO, .8), caps=(False, True))


@pieza
def hojas(m):
    """Las dos hojas de cedro con sus chapas de bronce, una entornada, y arriba el sol calado de la sede."""
    aw, ah = ARCO
    n, p = base((GX, GY, 0), (1, 0, 0))
    zd, f = .345, -.110                         # la altura del dintel, y cuánto van metidas
    m.viga(p(-aw / 2, zd + .018, -.050), p(aw / 2, zd + .018, -.050), .070, .040, tono=por(CEDRO, 1.1), caps=False)
    alto = lambda x: ah * S.curva(max(-1, min(1, x / (aw / 2))), .50)
    c0 = zd + .045
    k = 7                                       # los rayos: piedra calada, con la noche atrás
    for i in range(k):
        a = math.pi * i / (k - 1)
        dx, dz = math.cos(a), math.sin(a)
        t = .02
        while abs(dx * t) < aw / 2 - .004 and c0 + dz * t < alto(dx * t) - .004:
            t += .004
        if t > .07:
            m.viga(p(dx * .045, c0 + dz * .045, -.040), p(dx * t, c0 + dz * t, -.040), .020, .026, arriba=n, reg="yeso", tono=por(S.YESO, m.r.uniform(.85, 1.0)), bisel=0, caps=False)
    m.torno(p(0, c0, -.034), [(.055, -.01), (.055, .010), (.040, .016), (.001, .020)], 12, "yeso", S.YESO, giro=eje_(n))
    for sg, abre in ((-1, 0.0), (1, .42)):
        w = aw / 2 - .006
        o = p(sg * w, .020, f)
        dd = V((-sg * math.cos(abre), math.sin(abre), 0))
        nn = V((-sg * math.sin(abre), -math.cos(abre), 0))
        nn = nn if nn.y < 0 else -nn
        t = cerca(4, 2)
        for i in range(t):
            a = o + dd * (w * (i + .5) / t)
            m.viga(a, a + ARRIBA * (zd - .024), w / t - .003, .024, arriba=nn, reg="tabla", tono=por(CEDRO, m.r.uniform(.85, 1.15)), bisel=.12, caps=False)
        for z in (.055, .165, .275):            # las chapas, de bronce y del color del reino
            r = z == .165
            m.viga(o + dd * .004 + nn * .015 + ARRIBA * z, o + dd * (w - .004) + nn * .015 + ARRIBA * z, .012, .046 if r else .026, arriba=nn.cross(dd), reg="tablon" if r else "bronce", tono=(1.2, 1.15, 1.15) if r else por(BRONCE, 1.5), x=1.0 if r else 0.0, bisel=0, caps=False)
    m.cara([p(-aw / 2, .018, -.16), p(aw / 2, .018, -.16), p(aw / 2, .018, .03), p(-aw / 2, .018, .03)], [uvr("yeso", a, b) for a, b in ((.1, .1), (.5, .1), (.5, .3), (.1, .3))], ARRIBA, por(S.PIEDRA, .62))
    for i, (x, w) in enumerate(((-.115, .20), (.10, .225))):   # el umbral, gastado al medio
        m.bloque(p(x, .010, .085 + .012 * i), (w, .15, .045), "yeso", .012, m.r.uniform(-.04, .04), jit=.006, tono=por(S.PIEDRA, m.r.uniform(.74, .90)), sin=("z-",))


# ---------- la torre ----------
def medio(z, w=.325, w1=.300):
    return w + (w1 - w) * (z - TZ0) / (TZ1 - TZ0)


def _cara(k):
    """La pared k de la torre, volcada: P(a, z, c), con a de -1 a 1 a lo ancho."""
    d = (V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0)))[k]
    n = d.cross(ARRIBA)
    return d, n, lambda a, z, c=0.0: d * (a * medio(z)) + n * (medio(z) + c) + ARRIBA * z


@pieza
def terraza(m):
    """La plataforma de la sede, en chico: la escalinata que sube de costado, el borde de piedra y, en el frente, el paño verde agua de la lámina."""
    w, d = .98, .92
    for k, (o, dr, L) in enumerate(O.lados(w, d)):
        n, p = base(o, dr)
        t = cerca(4 if k in (0, 3) else 2, 2)
        for i in range(t):                     # los bloques del pie y del borde
            for z, h in ((.055, .13), (TZ0 - .032, .072)):
                m.bloque(p(L * (i + .5) / t, z, -.024), (L / t - .003, .062, h), "yeso", .010 if k in (0, 3) else 0, giro_de(dr), jit=.003, tono=por(SILLAR, m.r.uniform(.82, 1.0)), sin=("y+", "z-") if z < .1 else ("y+",))
        for i in range(3):
            xa, xb = L * i / 3 + .022, L * (i + 1) / 3 - .022
            if k == 0:
                vidriado(m, p, xa, xb, .13, TZ0 - .085, .0001)
            else:
                m.cara([p(xa, .12, -.004), p(xb, .12, -.004), p(xb, TZ0 - .068, -.004), p(xa, TZ0 - .068, -.004)], [uvr("adobe", 1 + a, b) for a, b in ((xa, .3), (xb, .3), (xb, .05), (xa, .05))], n, por(S.CRUDO, .9))
        for i in range(4):
            x = max(.03, min(L - .03, L * i / 3))
            m.viga(p(x, .10, -.012), p(x, TZ0 - .06, -.012), .058, .046, arriba=n, reg="yeso", tono=por(SILLAR, m.r.uniform(.86, 1.0)), bisel=.15, caps=False, oculta=-n)
    S.piso(m, w - .05, d - .05, TZ0, por(SILLAR, .62), reg="barro")


@pieza
def escalinata(m):
    """La escalera, contra el frente de la terraza: de oeste a este, con su baranda en escalones pintada del reino, como en la sede."""
    n = cerca(7, 5)
    xa, xb, y, w = -.60, -.06, -.46 - .100, .20
    for i in range(n):
        z = PATIO + (TZ0 - PATIO) * (i + 1) / n
        x = xa + (xb - xa) * (i + .5) / n
        l = (xb - xa) / n
        m.bloque((x, y, (PATIO + z) / 2), (l + .003, w, z - PATIO), "yeso", .008, tono=por(SILLAR, m.r.uniform(.80, 1.0)), sin=("z-", "y+", "x+"))
        m.bloque((x, y - w / 2 + .018, z + .036), (l + .003, .040, .080), "pintado", .007, tono=por(S.REINO, m.r.uniform(.94, 1.06)), sin=("z-",))
    m.bloque((xb + .10, y, (PATIO + TZ0) / 2), (.20, w, TZ0 - PATIO), "yeso", .008, tono=por(SILLAR, .92), sin=("z-", "y+", "x-"))


@pieza
def cuerpo_torre(m):
    """Sillares grandes y claros, pilares en las esquinas, y las ventanas ciegas de piedra negra."""
    filas = 6 if not malla.BAJO else 3
    zs = [TZ0 + (TZ1 - TZ0) * i / filas for i in range(filas + 1)]
    for k in range(4):
        d, n, P = _cara(k)
        for i, (z0, z1) in enumerate(zip(zs, zs[1:])):      # entre pilares, dos sillares por hilada, con la junta corrida
            j = m.r.uniform(-.22, .22) + (.12 if i % 2 else -.12)
            for a, b in ((-.62, j), (j, .62)):
                e, t = cerca(.0035, 0), por(SILLAR, m.r.uniform(.84, 1.0))
                q = [P(a, z0, -.020) + d * e + ARRIBA * e, P(b, z0, -.020) - d * e + ARRIBA * e, P(b, z1, -.020) - d * e - ARRIBA * e, P(a, z1, -.020) + d * e - ARRIBA * e]
                u, v = m.r.uniform(.02, .30), m.r.uniform(.02, .20)
                m.cara(q, [uvr("yeso", *s) for s in ((u, v + .2), (u + .35, v + .2), (u + .35, v), (u, v))], n, t)
        if not malla.BAJO:
            m.cara([P(-.7, TZ0, -.026), P(.7, TZ0, -.026), P(.7, TZ1, -.026), P(-.7, TZ1, -.026)], [uvr("yeso", .1, .1)] * 4, n, (.42, .36, .28))
    for sx in (-1, 1):                         # los pilares, con las hiladas trabadas
        for sy in (-1, 1):
            for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
                q, z = medio((z0 + z1) / 2), (z0 + z1) / 2
                a, b = (.155, .125) if i % 2 else (.125, .155)
                m.bloque((sx * (q - a / 2 + .012), sy * (q - b / 2 + .012), z), (a, b, z1 - z0 - cerca(.004, 0)), "yeso", .010 if sy < 0 or sx < 0 else 0, jit=.003, tono=por(SILLAR, m.r.uniform(.86, 1.06)), sin=(("z-", "z+") if malla.BAJO else ()) + ("x-" if sx > 0 else "x+", "y-" if sy > 0 else "y+"))
                for u, w, e in ((V((sx, 0, 0)), V((0, sy, 0)), a), (V((0, sy, 0)), V((sx, 0, 0)), b)):      # los dos cantos que dan al paño hundido
                    k = u * (q - e + .012)
                    m.cara([k + w * s + ARRIBA * zz for s, zz in ((q + .010, z0), (q - .045, z0), (q - .045, z1), (q + .010, z1))], [uvr("yeso", .1, .1), uvr("yeso", .15, .1), uvr("yeso", .15, .02), uvr("yeso", .1, .02)], -u, por(SILLAR, .86))
    for k, zs_ in {0: (.865, 1.135), 1: (.60, .865, 1.135), 2: (.60, 1.0), 3: (.60, .865, 1.135)}.items():
        d, n, P = _cara(k)
        for z in zs_:
            ventana_ciega(m, d, n, P(0, z, -.020), .150, .185, k in (0, 3))
        for a, z in () if malla.BAJO else ((-.44, .58), (.44, .74), (-.42, .90), (.43, 1.06), (-.45, 1.22), (.42, 1.30)):      # los rebajes chicos de aquellas torres, que nadie sabe para qué eran
            m.cara([P(a, z, -.017) + d * x + ARRIBA * y for x, y in ((-.013, 0), (.013, 0), (.013, .052), (-.013, .052))], [uvr("hueco", .1, .05)] * 4, n, (1.6, 1.3, 1.0))
    d, n, P = _cara(0)                         # la puerta, arriba de la escalinata
    puerta_torre(m, d, n, P(0, TZ0, -.018))


def ventana_ciega(m, d, n, o, w, h, vista=True):
    """Un marco doble de piedra negra, metido uno en el otro: no abre a ningún lado."""
    q = lambda x, z, c: o + d * x + ARRIBA * z + n * c
    for e, c, reg, t in ((0, .012, "yeso", NEGRA), (.026, .013, "hueco", (1.0, .92, .85))):
        m.cara([q(x, z, c) for x, z in ((-w / 2 + e, e), (w / 2 - e, e), (w / 2 - e, h - e), (-w / 2 + e, h - e))], [uvr(reg, .1, .1), uvr(reg, .2, .1), uvr(reg, .2, .02), uvr(reg, .1, .02)], n, t)
    if vista and not malla.BAJO:               # el escalón de adentro, que toma apenas la luz
        m.cara([q(x, z, .015) for x, z in ((-w / 2 + .026, .026), (w / 2 - .026, .026), (w / 2 - .026, .034), (-w / 2 + .026, .034))], [uvr("yeso", .1, .1)] * 4, n, por(NEGRA, 2.4))
    m.mancha(q(0, -.02, .01), "chorro", .06, .22, .8)


def puerta_torre(m, d, n, o):
    q = lambda x, z, c: o + d * x + ARRIBA * z + n * c
    w, h = .145, .30
    m.cara([q(x, z, .010) for x, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [uvr("hueco", .1, .05)] * 4, n, (.9, .8, .7))
    g = giro_de(d)
    for x, z, a, b in ((-w / 2 - .020, h / 2, .040, h), (w / 2 + .020, h / 2, .040, h)):
        m.bloque(q(x, z, .012), (a, .050, b), "yeso", .006, g, tono=por(NEGRA, 1.25), sin=("y+", "z-"))
    m.bloque(q(0, h + .022, .018), (w + .11, .064, .044), "yeso", .006, g, tono=por(NEGRA, 1.35), sin=("y+",))
    for z, e in ((h + .052, .020), (h + .070, .040)):     # la cornisa acanalada
        m.bloque(q(0, z, .022 + e * .3), (w + .10 + e, .060 + e * .6, .020), "yeso", .005, g, tono=por(SILLAR, 1.06), sin=("y+",))
    from obra import colgadura
    colgadura(m, q(0, h - .01, .012), d, w - .01, h * .62, n=n, reg="manto", sale=.004, onda=.008, tono=1.10, vara=False, dorso=False)


@pieza
def remate_torre(m):
    """La cornisa: los dentículos, el friso de rosetas, y el piso de arriba con sus almenas del reino."""
    w = 2 * medio(TZ1)
    for k in range(4):
        d, n, P = _cara(k)
        c = cerca(9, 5) if k != 2 else 4
        m.bloque(n * (w / 2 - .010) + ARRIBA * (TZ1 + .012), (w + .050, .060, .030), "yeso", .006, giro_de(d), tono=por(SILLAR, 1.05), sin=("y+",))
        for i in range(c):
            m.bloque(d * (w * ((i + .5) / c - .5)) + n * (w / 2 + .008) + ARRIBA * (TZ1 + .046), (w / c * .56, .050, .040), "yeso", 0, giro_de(d), tono=por(SILLAR, m.r.uniform(.95, 1.10)), sin=("y+", "z+", "z-"))
        m.cara([P(-1, TZ1 + .02, .001), P(1, TZ1 + .02, .001), P(1, TZ1 + .07, .001), P(-1, TZ1 + .07, .001)], [uvr("yeso", .1, .1)] * 4, n, (.40, .34, .27))
    W = w + .085
    for k, (o, d, L) in enumerate(O.lados(W, W)):
        t = cerca(3, 1)
        for i in range(t):
            m.bloque(o + d * (L * (i + .5) / t) - d.cross(ARRIBA) * .034 + ARRIBA * (TZ1 + .080), (L / t - .002, .080, .034), "yeso", .008, giro_de(d), tono=por(SILLAR, m.r.uniform(.98, 1.10)), sin=("y+",))
            m.bloque(o + d * (L * (i + .5) / t) - d.cross(ARRIBA) * .036 + ARRIBA * (PISO_T + .002), (L / t - .002, .080, .032), "yeso", .008, giro_de(d), tono=por(SILLAR, m.r.uniform(.98, 1.10)), sin=("y+",))
    S.friso(m, W - .036, W - .036, PISO_T - .012, PISO_T - .012 - TZ1 - .096, sale=.006, tono=1.02)
    S.piso(m, W - .06, W - .06, PISO_T, por(S.PISO, 1.3))
    b = W / 2 - .030
    for k in range(4):
        d = (V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0)))[k]
        n = d.cross(ARRIBA)
        for i in range(1, 4):
            almena(m, d * (b * (i / 2 - 1)) + n * b + ARRIBA * (PISO_T + .016), giro_de(d), .150, .165, .058, True, k in (0, 3))
        for f, h0, h1 in ((.100, 0, .065), (.066, .065, .120), (.034, .120, .165)) if k != 2 else ():      # la de la esquina, cuadrada: se ve de los dos lados
            m.bloque(d * -b + n * b + ARRIBA * (PISO_T + .014 + (h0 + h1) / 2), (f, f, h1 - h0 + .006), "pintado", .007 if k in (0, 1, 3) else 0, tono=por(S.REINO, m.r.uniform(.92, 1.06)), sin=("z-",))


COL = .232                                    # dónde van las columnas, desde el medio
Z_CAP, Z_PANO = 2.20, 2.345                   # donde apoya la viga en el capitel, y el borde del paño


@pieza
def toros(m, x, y, z, e=1.0):
    """El capitel de los palacios persas: dos medios toros arrodillados, espalda con espalda, con la viga en el lomo. z = donde apoya la viga."""
    q = lambda a, b, c: V((x + a * e, y + b * e, z + c * e))
    t = por((.76, .60, .41), m.r.uniform(.94, 1.04))
    liso = por(t, (1.58, 1.66, 1.80))          # lo mismo, con «piedra»: la franja «yeso», en algo tan chico, parece lana
    vista = y < 0 and not malla.BAJO
    desde = len(m.P)
    n = 8 if vista or malla.BAJO else 6
    m.bloque(q(0, 0, -.085), (.125 * e, .092 * e, .150 * e), "yeso", .012, tono=por(t, .92), sin=())
    for sg in (-1, 1):
        m.tubo(q(sg * .03, 0, -.082), q(sg * .150, 0, -.076), .058 * e, .056 * e, n, reg="piedra", tono=liso, caps=(False, True))          # el pecho
        m.tubo(q(sg * .112, 0, -.082), q(sg * .152, 0, .026), .058 * e, .046 * e, n, reg="piedra", tono=por(liso, 1.06), caps=(False, True))    # el cogote, corto y ancho
        m.tubo(q(sg * .136, 0, .034), q(sg * .216, 0, -.022), .047 * e, .031 * e, n, reg="piedra", tono=por(liso, 1.10))                          # la cabeza
        if vista:
            m.bloque(q(sg * .214, 0, -.022), (.030 * e, .064 * e, .040 * e), "yeso", .009, 0, (0, sg * .7), tono=por(t, .50))              # el hocico
        for s in cerca((-1, 1), (0,)):         # las manos, dobladas
            m.bloque(q(sg * .165, s * .030, -.120), (.080 * e, cerca(.028, .080) * e, .034 * e), "yeso", .007 if vista else 0, tono=por(t, .96))
        for s in (-1, 1):
            a, b, c = q(sg * .146, s * .030, .060), q(sg * .158, s * .084, .070), q(sg * .188, s * .080, .118)
            if malla.BAJO:
                m.tubo(a, c, .016 * e, .008 * e, 5, reg="bronce", tono=por(BRONCE, 2.4), caps=(False, False))
                continue
            m.tubo(a, b, .017 * e, .014 * e, 5, reg="bronce", tono=por(BRONCE, 2.3), caps=(False, False))
            m.tubo(b, c, .014 * e, .004 * e, 5, reg="bronce", tono=por(BRONCE, 2.5), caps=(False, False))
            if vista:
                m.cara([q(sg * .146, s * .040, .042), q(sg * .134, s * .096, .022), q(sg * .162, s * .042, .016)], [uvr("yeso", .1, .1)] * 3, V((sg, 0, .4)), t)
                m.cara([q(sg * .146, s * .040, .042), q(sg * .134, s * .096, .022), q(sg * .162, s * .042, .016)], [uvr("yeso", .1, .1)] * 3, V((-sg, 0, -.4)), por(t, .7))
        if vista:                              # el collar
            m.torno(q(sg * .122, 0, -.050), [(.055 * e, 0), (.062 * e, .008), (.062 * e, .020), (.054 * e, .028)], 10, "bronce", por(BRONCE, 2.0), giro=eje_((sg * .35, 0, .93)))
    m.SIN_MUSGO = getattr(m, "SIN_MUSGO", []) + [(desde, len(m.P))]


@pieza
def columnas(m):
    """Cuatro columnas finas y acanaladas, con su campana al pie, y arriba los toros."""
    z0, h = PISO_T, Z_CAP - .150 - PISO_T
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = V((sx * COL, sy * COL, z0))
            p = [(.056, 0), (.054, .022), (.040, .050), (.030, .058), (.025, h - .070), (.034, h - .060), (.046, h - .036), (.040, h - .018), (.046, h)]
            m.torno(c, [p[i] for i in (0, 2, 4, 6, 8)] if malla.BAJO else p, 12, "yeso", por((.92, .80, .61), m.r.uniform(.94, 1.04)))
            toros(m, sx * COL, sy * COL, Z_CAP)


def baldaquino_marco(m):
    m.sembrar("marco del baldaquino")
    b, z = COL + .080, Z_CAP + .020
    for sg in (-1, 1):
        m.viga((-b - .035, sg * COL, z), (b + .035, sg * COL, z), .044, .044, tono=por(CEDRO, 1.0))
        m.viga((sg * b, -b, z + .040), (sg * b, b, z + .040), .040, .044, tono=por(CEDRO, 1.1))


def pano_z(x, y):
    """El paño: levantado al medio por una vara, vencido entre la vara y el marco."""
    b = COL + .098
    s, t = abs(x) / b, abs(y) / b
    return Z_PANO + .105 * (1 - t) - .045 * math.sin(math.pi * t) * (1 - .4 * s) - .018 * math.cos(math.pi * s / 2) * (1 - t)


@pieza
def baldaquino(m):
    """El paño del general: del color del reino, con dos franjas de lino, la cenefa de rosetas y los flecos."""
    b = COL + .098
    nu, nv = cerca(10, 4), cerca(10, 4)
    u, v = m.r.uniform(.1, 1.9), .02
    for sg, dz, som in ((1, 0, 1.0), (-1, -.006, .5)):
        m.grilla(lambda i, j: (V((-b + 2 * b * i / nu, -b + 2 * b * j / nv, pano_z(-b + 2 * b * i / nu, -b + 2 * b * j / nv) + dz)), uvr("manto", u + 2 * b * i / nu, v + .6 * j / nv), terna(som * (1.14 + .10 * math.sin(i * 2.1 + j * .7)))), nu, nv, hacia=ARRIBA * sg)
    for x in (-.62, .62):                      # las franjas
        k = cerca(8, 4)
        w = .040
        m.grilla(lambda i, j: (V((x * b - w / 2 + w * i, -b + 2 * b * j / k, pano_z(x * b, -b + 2 * b * j / k) + .006)), uvr("lona", .1 + .04 * i, .02 + .55 * j / k), terna(.96)), 1, k, hacia=ARRIBA)
    for k in range(4):                         # la cenefa: una banda de lino y los picos del reino
        d = (V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0)))[k]
        n = d.cross(ARRIBA)
        c = cerca(9, 5)
        for i in range(c):
            e = [d * (b * (2 * (i + g) / c - 1)) + n * (b + .004) for g in (0, .5, 1)]
            z = [pano_z(q.x * .985, q.y * .985) for q in e]
            la = .058 * m.r.uniform(.85, 1.12)
            for sg in (1, -1):
                m.cara([e[0] + ARRIBA * z[0], e[2] + ARRIBA * z[2], e[2] + ARRIBA * (z[2] - la * .72) + n * .004, e[1] + ARRIBA * (z[1] - la * 1.25) + n * .006, e[0] + ARRIBA * (z[0] - la * .72) + n * .004],
                       [uvr("manto", .2 + g, .1 + f) for g, f in ((0, 0), (0, .06), (.04, .06), (.06, .03), (.04, 0))], n * sg, terna(1.0 if sg > 0 else .5))
            if not malla.BAJO:
                m.cara([e[0] + ARRIBA * (z[0] - .004) + n * .004, e[2] + ARRIBA * (z[2] - .004) + n * .004, e[2] + ARRIBA * (z[2] - .022) + n * .006, e[0] + ARRIBA * (z[0] - .022) + n * .006], [uvr("lona", .1, .1), uvr("lona", .16, .1), uvr("lona", .16, .12), uvr("lona", .1, .12)], n, terna(1.0))


@pieza
def mastil(m):
    """El palo de la enseña, en la esquina de atrás de la torre, con el águila de alas abiertas del estandarte de los reyes. Devuelve de dónde sale la tela."""
    p, h = V((.318, .318, PISO_T)), 3.20
    m.tubo(p, V((p.x, p.y, h)), .021, .015, 8, tono=(1.15, .90, .66), segs=3, combado=.006, caps=(False, False))
    for z in (PISO_T + .10, PISO_T + .62):
        soga(m, (p.x, p.y, z), .021)
    t = por(BRONCE, 2.1)
    c = V((p.x, p.y, h))
    m.torno(c - ARRIBA * .01, [(.016, 0), (.026, .010), (.016, .024), (.020, .034), (.001, .040)], 7, "bronce", t)
    b = c + ARRIBA * .075
    m.torno(b - ARRIBA * .045, [(.006, 0), (.020, .020), (.022, .050), (.012, .075), (.014, .090), (.001, .104)], 7, "bronce", t)
    a = V((math.cos(math.radians(-GIRO)), math.sin(math.radians(-GIRO)), 0))
    for sg in (-1, 1):
        for q in ([(.012, .030), (.075, .062), (.090, .028), (.012, -.012)], [(.075, .062), (.150, .040), (.130, -.020), (.090, .028)]):
            for s in (-1, 1):
                m.cara([b + a * (sg * x) + ARRIBA * z + a.cross(ARRIBA) * (.004 * s) for x, z in q], [uvr("bronce", .1 + x, .05 + z * .3) for x, z in q], a.cross(ARRIBA) * s, t)
    return m.M @ V((p.x, p.y, h - .28))


def torre(m, alto):
    """alto = la malla de lo que se cae: el paño del baldaquino."""
    with puesto(m, *TC), puesto(alto, *TC):
        terraza(m)
        escalinata(m)
        cuerpo_torre(m)
        remate_torre(m)
        columnas(m)
        baldaquino_marco(m)
        baldaquino(alto)
        S.alfombra(m, (.0, .0, PISO_T + .010), .34, .26, 0, "tapete")
        LUGARES["bandera"] = mastil(m)


# ---------- lo de adentro ----------
def cuartel(m):
    """Contra el muro del este, donde duerme la guardia: una bóveda larga de ladrillo crudo, con su lomo de turquesa."""
    cx, y0, y1, w, z0, h = .705, -.62, .72, .33, .44, .235
    S.muros(m, w, y1 - y0, PATIO, z0, ADOBE, cx=cx, cy=(y0 + y1) / 2, talud=0, sin="en", oeste=(("p", .62, 0, .13, .24), ("v", 1.02, .18, .08, .10, {"reja": False})))
    S.boveda(m, cx, y0, y1, w + .02, z0, h, sem=3.0)
    S.lomo(m, (cx, y0 + .02, z0 + h - .010), (cx, y1 - .02, z0 + h - .010))


@pieza
def sombra(m):
    """El toldo del patio, del lado de las armas: paños del reino atados del adarve a dos palos, con uno de lino, y abajo la alfombra y los cántaros."""
    x0, x1, y0, y1, zb, za = -.44, -.875, -.16, .80, .54, .70
    k = 3
    for i in range(k + 1):
        y = y0 + (y1 - y0) * i / k
        m.tubo((x0 + .01, y, PATIO - .02), (x0, y, zb + .05), .016, .013, 6, tono=por(S.ALAMO, .9), caps=(False, True))
        m.tubo((x1 + .02, y, ADARVE - .02), (x1 + .02, y, za + .03), .014, .012, 6, tono=por(S.ALAMO, .9))
    m.tubo((x0, y0 - .05, zb), (x0, y1 + .05, zb), .014, .014, 6, tono=por(S.ALAMO, .85))
    for i in range(k):
        a, b = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k
        O.lona_ancha(m, (x0 + .02, a, zb + .012), (x0 + .02, b, zb + .012), (x1 + .02, a, za), (x1 + .02, b, za), "manto" if i != 1 else "lona", flecha=.045, fleco=.050, tono=1.12 if i != 1 else .95)


@pieza
def altar(m):
    """El altar del fuego que está en todas las láminas: blanco, en escalones, con su escalerita y el brasero arriba. Devuelve de dónde sale la llama."""
    t, z = (1.06, 1.03, .96), PATIO
    x, y = -.52, -.555
    for w, h in ((.40, .10), (.32, .09), (.235, .34), (.285, .05), (.33, .055)):
        m.bloque((x, y, z + h / 2), (w, w, h), "yeso", .012, tono=por(t, m.r.uniform(.94, 1.05)), jit=.003, sin=("z-",))
        z += h
    c = V((x, y, z))
    m.torno(c, [(.070, 0), (.050, .020), (.055, .035), (.130, .075), (.138, .105), (.115, .100), (.090, .070), (.001, .062)], 14, "bronce", por(BRONCE, 1.5))
    for k in range(cerca(8, 6)):
        a, r = 2.399 * k, .082 * math.sqrt(k / 8)
        m.tinte = V((2.0, .70, .20) if k % 3 else (.45, .40, .38))
        m.roca(c + V((math.cos(a) * r, math.sin(a) * r, .092 + .012 * (k % 3))), .026, .8, 1.0)
    m.tinte = V((1, 1, 1))
    m.mancha(c + ARRIBA * .09, "hollin", .16, 0, .75)
    return m.M @ (c + ARRIBA * .115)


# ---------- las armas ----------
AFUERA = A + TALUD + .060                     # a cuánto del medio va el pie de las armas


def _marco_de(eje, ancha):
    """Para dónde es ancha y para dónde mira algo chato que va sobre un palo."""
    eje = V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    a.normalize()
    return eje, a, eje.cross(a)


@pieza
def asta(m, p, alto, r, inclina, vendas=(), tono=None):
    """El palo de un arma gigante: cedro oscuro, con vueltas de tela del reino."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    m.tubo(p - V((*inclina, 1)) * .03, top, r * 1.12, r * .88, 8, segs=3, combado=.010, tono=tono or por((1.02, .78, .60), m.r.uniform(.9, 1.1)), caps=(False, False))
    O.vendas(m, p, top, r, vendas)
    return top, (top - p).normalized()


@pieza
def granada(m, c, eje, r, tono=PLATA):
    """La granada de plata del contrapeso, con su corona: por ella se conocía a la guardia del rey."""
    G = eje_(eje)
    m.torno(c, [(r * .40, -r * 1.05), (r * .86, -r * .62), (r, -r * .05), (r * .88, r * .50), (r * .42, r * .88), (r * .30, r * 1.02), (r * .34, r * 1.20)], 14, "acero", tono, giro=G)
    n = cerca(6, 4)
    a, b, e = G @ V((1, 0, 0)), G @ V((0, 1, 0)), V(eje).normalized()
    for i in range(n):                         # las puntas de la corona, abiertas
        d0, d1 = ((a * math.cos(t) + b * math.sin(t)) for t in (2 * math.pi * i / n, 2 * math.pi * (i + 1) / n))
        q = [V(c) + e * r * 1.14 + d0 * r * .33, V(c) + e * r * 1.14 + d1 * r * .33, V(c) + e * r * 1.62 + (d0 + d1).normalized() * r * .56]
        for s in (1, -1):
            m.cara([x + (d0 + d1) * .001 * s for x in q], [uvr("acero", .3, .05), uvr("acero", .34, .05), uvr("acero", .32, .12)], (d0 + d1) * s, por(tono, 1.12 if s > 0 else .7))


@pieza
def lanza(m, p, alto, largo, ancho, r, inclina, frente, vendas):
    top, eje = asta(m, p, alto, r, inclina, vendas)
    m.torno(top - eje * .10, [(r * .95, 0), (r * 1.40, .012), (r * 1.20, .030), (r * 1.20, .085), (r * 1.45, .100), (r * .70, .200)], 9, "bronce", por(BRONCE, 1.6), giro=eje_(eje))
    O.hoja_lanza(m, top + eje * .05, eje, frente, largo, ancho)


@pieza
def lanza_dada_vuelta(m, p, alto, r, bola, inclina, vendas):
    """El hierro para abajo, clavado, y la granada arriba: así desfilaban los mil lanceros que iban delante del rey."""
    top, eje = asta(m, p, alto, r, inclina, vendas)
    m.torno(top - eje * .06, [(r * .95, 0), (r * 1.35, .010), (r * 1.10, .030), (r * 1.35, .050), (r * .95, .075)], 9, "acero", PLATA, giro=eje_(eje))
    granada(m, top + eje * bola * 1.0, eje, bola)


def _hoja(m, c, eje, a, n, lomo, filo, esp, tramos, t0=1.0, u=.25, largo=.5):
    """Una hoja plana entre dos curvas: lomo(s) y filo(s) dan (a lo ancho, a lo largo). Gruesa en el lomo, nada en el filo."""
    ts = cerca((0, .35, .78, 1), (0, .8, 1))
    k, lh = len(ts) - 1, REG["acero"][3] / PX

    def f(i, j, sn):
        s, t = i / tramos, ts[j]
        (x0, y0), (x1, y1) = lomo(s), filo(s)
        e = esp * (1.0 if t < .5 else .75 if t < .9 else .06)
        return c + a * (x0 + (x1 - x0) * t) + eje * (y0 + (y1 - y0) * t) + n * (sn * e), uvr("acero", u + largo * s, lh * (.5 + .46 * t)), por(t0, .86 + .26 * t)
    for sn in (-1, 1):
        m.grilla(lambda i, j: f(i, j, sn), tramos, k, hacia=n * sn)
    for i in (0, tramos):
        q = [f(i, 0, 1), f(i, k - 1, 1), f(i, k, 1), f(i, k - 1, -1), f(i, 0, -1)]
        m.cara([e[0] for e in q], [e[1] for e in q], f(i, 1, 0)[0] - f(1 if i == 0 else tramos - 1, 1, 0)[0], terna(t0 * .85))


@pieza
def sagaris(m, p, alto, talla, r, inclina, frente, vendas):
    """El hacha de los jinetes: mango largo, una hoja angosta que se abre en media luna y, del otro lado, un pico curvo."""
    top, eje = asta(m, p, alto, r, inclina, vendas)
    eje, a, n = _marco_de(eje, frente)
    G, c = eje_(eje), top - eje * .10
    m.torno(c - eje * .13, [(r * .95, 0), (r * 1.45, .015), (r * 1.25, .04), (r * 1.55, .09), (r * 1.55, .18), (r * 1.25, .23), (r * 1.4, .25), (r * .8, .28), (r * .001, .36)], 10, "bronce", por(BRONCE, 1.7), giro=G)
    W = talla
    arriba = lambda s: (W * (.05 + .74 * s - .07 * s ** 6), W * (.080 + .02 * s + .36 * s ** 3.2))
    abajo = lambda s: (W * (.05 + .74 * s - .16 * s ** 6), W * (-.080 - .02 * s - .50 * s ** 3.2))
    # la hoja: del cuello al filo, que es la curva de afuera
    k = cerca(8, 4)
    esp, ss = (.026, .020, .014, .001), (0, .45, .84, 1)
    for sn in (-1, 1):
        def f(i, j):
            s, t = ss[j], i / k
            (x0, y0), (x1, y1) = arriba(s), abajo(s)
            comba = W * .16 * math.sin(math.pi * t) * s ** 2
            return c + a * (x0 + comba) + eje * (y0 + (y1 - y0) * t) + n * (sn * esp[j]), uvr("acero", .15 + .55 * s, .030 + .150 * t), terna((.78, .92, .92, 1.45)[j])
        m.grilla(f, k, 3, hacia=n * sn)
    for f_, s_ in ((arriba, 1), (abajo, -1)):
        for j in range(3):
            q = [f_(ss[j]), f_(ss[j + 1])]
            m.cara([c + a * q[0][0] + eje * q[0][1] + n * esp[j], c + a * q[1][0] + eje * q[1][1] + n * esp[j + 1], c + a * q[1][0] + eje * q[1][1] - n * esp[j + 1], c + a * q[0][0] + eje * q[0][1] - n * esp[j]], [uvr("acero", .3, .1), uvr("acero", .4, .1), uvr("acero", .4, .12), uvr("acero", .3, .12)], eje * s_, terna(.9))
    q = [(-.04, .02, .050), (-.24, .035, .044), (-.46, -.010, .032), (-.64, -.105, .018), (-.76, -.22, .003)]      # el pico
    for (x0, y0, r0), (x1, y1, r1) in zip(q, q[1:]) if not malla.BAJO else ((q[0], q[2]), (q[2], q[4])):
        m.tubo(c + a * (W * x0) + eje * (W * y0), c + a * (W * x1) + eje * (W * y1), r0 * W / .42, r1 * W / .42, 6, reg="acero", tono=1.0, caps=(False, False))
    for i in range(cerca(5, 3)):               # las cintas de la hoja, del reino
        d = a * math.cos(i * 1.3) + n * math.sin(i * 1.3)
        s0 = c - eje * .13 + d * r
        cinta(m, s0, d, m.r.uniform(.22, .34), .034)


def cinta(m, p, d, largo, ancho, tono=1.15):
    """Una cinta del color del reino que cuelga de un arma, apenas volada."""
    d = V(d).normalized()
    lat = d.cross(ARRIBA).normalized()
    f, k, u = m.r.uniform(0, 6), cerca(4, 2), m.r.uniform(.1, 1.5)
    for sg in (1, -1):
        def g(i, j):
            t = j / k
            c = p + d * (.012 + .055 * math.sin(math.pi * t * .7) + .012 * math.sin(f + t * 5) + .0015 * sg) - ARRIBA * (largo * t)
            return c + lat * (ancho * (i - .5) * (1 + .5 * t)), uvr("manto", u + largo * t, .1 + ancho * i), terna(tono * (1 + .12 * math.sin(f + t * 5)) * (1 if sg > 0 else .7))
        m.grilla(g, 1, k, hacia=d * sg)


@pieza
def arco(m, p, medio_, r, inclina, frente):
    """El arco compuesto, armado y con su cuerda: el puño metido, las palas que salen para adelante y las puntas que vuelven, en cabeza de pato. p = la
    punta de abajo; frente = para dónde va la panza."""
    eje, a, n = _marco_de(V((*inclina, 1)), frente)
    c = V(p) + eje * medio_
    M = medio_
    puntos = [(-1.0, .115), (-.955, .035), (-.88, .015), (-.74, .110), (-.56, .235), (-.38, .290), (-.20, .250), (-.08, .195), (0, .180)]
    puntos += [(-y, x) for y, x in puntos[-2::-1]]
    grueso = lambda y: r * (.50 + .75 * math.exp(-((abs(y) - .42) / .26) ** 2) + .30 * math.exp(-(y / .10) ** 2))
    ys = [y for y, _ in puntos]

    def panza(y):
        """Catmull-Rom por los puntos: una curva sola, sin codos."""
        i = max(1, next((i for i, v in enumerate(ys) if v >= y), len(ys) - 1))
        (y0, x0), (y1, x1) = puntos[i - 1], puntos[i]
        ya, xa = puntos[max(0, i - 2)]
        yb, xb = puntos[min(len(puntos) - 1, i + 1)]
        s, h = (y - y0) / (y1 - y0), y1 - y0
        m0, m1 = (x1 - xa) / (y1 - ya) * h, (xb - x0) / (yb - y0) * h
        return (2 * s ** 3 - 3 * s ** 2 + 1) * x0 + (s ** 3 - 2 * s * s + s) * m0 + (3 * s * s - 2 * s ** 3) * x1 + (s ** 3 - s * s) * m1
    k = cerca(26, 12)
    q = [(c + eje * (M * y) + a * (M * panza(y)), grueso(y), y) for y in (math.sin(math.pi / 2 * (2 * i / k - 1)) * .25 + .75 * (2 * i / k - 1) for i in range(k + 1))]
    for (p0, r0, y0), (p1, r1, y1) in zip(q, q[1:]):
        y = (y0 + y1) / 2
        punta, puno = abs(y) > .90, abs(y) < .09
        faja = puno or .30 < abs(y) < .38 or .58 < abs(y) < .65      # forrado del reino: el puño, y dos fajas en cada pala
        t = (1.05, .98, .80) if punta else (.250, .118, .062) if abs(y) < .72 else (.52, .31, .15)
        e = (p1 - p0) * .04
        if faja:
            m.tubo(p0, p1, r0 + .006, r1 + .006, 7, reg="lienzo", tono=.42, x=1.0, caps=(False, False))
        else:
            m.tubo(p0 - e, p1 + e, r0, r1, 7, reg="lona", tono=t, caps=(abs(y0) > .999, abs(y1) > .999))
    m.tubo(c + eje * (M * -.945) + a * (M * .030), c + eje * (M * .945) + a * (M * .030), cerca(.0085, .013), cerca(.0085, .013), 5, reg="cuerda", tono=(1.35, 1.25, 1.05), caps=(False, False))
    if not malla.BAJO:
        for s in (-1, 1):
            soga(m, c + eje * (M * .925 * s) + a * (M * .022), .016, eje, 2)
    return c, eje, a


@pieza
def carcaj(m, p, largo, r, inclina, flechas=8):
    """El de los soldados del retrato: un tubo de duelas claras y oscuras, con sus zunchos, lleno de flechas de plumas del reino."""
    e = V((*inclina, 1)).normalized()
    G, k = eje_(e), cerca(14, 8)
    d = lambda i: G @ V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0))
    p = V(p)
    per = [(.62, 0), (.86, .10), (1.0, .40), (1.0, .75), (1.12, 1.0)] if not malla.BAJO else [(.70, 0), (1.0, .4), (1.12, 1.0)]
    for i in range(k):
        t = (.80, .52, .24) if i % 2 else (.15, .085, .055)
        u = m.r.uniform(0, 3)
        for (a0, z0), (a1, z1) in zip(per, per[1:]):
            q = [p + e * largo * z0 + d(i) * r * a0, p + e * largo * z0 + d(i + 1) * r * a0, p + e * largo * z1 + d(i + 1) * r * a1, p + e * largo * z1 + d(i) * r * a1]
            m.cara(q, [uvr("lona", .1 + u * .2 + largo * .8 * z, .1 + .04 * h) for z, h in ((z0, 0), (z0, 1), (z1, 1), (z1, 0))], d(i + .5), por(t, m.r.uniform(.9, 1.1)))
    q = [p + e * largo * .985 + d(i) * r * 1.10 for i in range(k)]
    m.cara(q, [uvr("hueco", .1, .05)] * k, e, (.6, .5, .5))
    for z, a, x in cerca(((.03, .72, 0), (.34, .98, 1), (.66, 1.0, 1), (.965, 1.12, 0)), ((.34, .98, 1), (.66, 1.0, 1), (.965, 1.12, 0))):
        h = .050 if x else .034
        m.torno(p + e * largo * z, [(r * a, 0), (r * a + .012, .006), (r * a + .012, h - .006), (r * a, h)], 14, "lienzo" if x else "bronce", .42 if x else por(BRONCE, 1.7), x=float(x), giro=G)
    for i in range(cerca(flechas, 4)):
        a = 2.399 * i
        o = p + e * largo * .8 + (G @ V((math.cos(a), math.sin(a), 0))) * r * .78 * math.sqrt((i + .5) / flechas)
        f = (e + V((m.r.uniform(-.09, .09), m.r.uniform(-.09, .09), 0))).normalized()
        L = largo * m.r.uniform(.38, .56)
        m.tubo(o, o + f * L, .0085, .0085, 5, tono=(1.35, 1.15, .80), caps=(False, True))
        for g in (0, 1):
            s = f.orthogonal().normalized()
            s = s if g == 0 else f.cross(s)
            for sn in (1, -1):
                m.cara([o + f * L * .62 - s * .003, o + f * L * .70 - s * .042, o + f * L * .97 - s * .036, o + f * L * .93 + s * .036, o + f * L * .66 + s * .042], [uvr("manto", .2 + x, .1 + y) for x, y in ((0, .04), (.02, 0), (.12, 0), (.11, .08), (.01, .08))], f.cross(s) * sn, terna(1.2 if sn > 0 else .9))


def armas(m):
    """El manojo de armas gigantes del oeste, más altas que la torre, atadas a dos varas que agarran las puntas de las vigas del muro."""
    m.sembrar("armas")
    ancha = lambda g=0: V((math.cos(math.radians(-GIRO + g)), math.sin(math.radians(-GIRO + g)), 0))       # lo chato, de cara a la cámara
    pies = []

    def pie(y, ix, iy, sale=0.0):
        q = V((-AFUERA - sale, y, 0))
        pies.append((q, V((ix, iy, 1))))
        return q
    lanza_dada_vuelta(m, pie(.94, .060, .02), 2.62, .044, .150, (.060, .02), ((1.75, 2.0), (2.30, 2.42)))
    lanza(m, pie(.76, -.040, .01), 2.22, .84, .255, .044, (-.040, .01), ancha(8), ((1.45, 1.62), (1.86, 1.98)))
    lanza(m, pie(.56, .120, .0), 2.22, .72, .215, .040, (.120, .0), ancha(-6), ((1.62, 1.80),))
    sagaris(m, pie(.35, .015, .0), 2.44, .60, .046, (.015, .0), -ancha(6), ((1.35, 1.52), (1.95, 2.07)))
    c, e, a = arco(m, V((-AFUERA - .060, .08, .14)), 1.17, .048, (-.075, -.01), -ancha(-6))
    pies.append((V((-AFUERA - .060, .08, 0)) + a * .20, V((-.075, -.01, 1))))
    lanza(m, pie(-.16, .015, -.01), 1.46, .64, .205, .040, (.015, -.01), ancha(-10), ((1.02, 1.16),))
    lanza_dada_vuelta(m, pie(-.36, -.050, -.02), 1.26, .038, .116, (-.050, -.02), ((.98, 1.10),))
    pies.append((V((-AFUERA - .040, -.56, .0)), V((-.050, -.03, 1))))
    carcaj(m, V((-AFUERA - .055, -.56, .16)), .84, .112, (-.050, -.03))
    for z in (.47, 1.06):                      # las dos varas, por adentro, y una atadura en cada cruce
        q = [p + d * z + V((.050, 0, 0)) for p, d in pies]
        q = q if z < 1 else q[:-1]
        for u, v in zip(q, q[1:]):
            s = (v - u) * .09
            m.tubo(u - s, v + s, .021, .019, 6, tono=por(S.ALAMO, m.r.uniform(.7, 1.0)), caps=(False, False))
        for i, (p, d) in enumerate(pies[:len(q)]):
            if i != 4 and i != len(pies) - 1:
                soga(m, p + d * (z - .025), .046, d, 3)
    for y in (.80, .02, -.62):                 # los palos largos que las sostienen
        m.viga((-A + .02, y, .47), (-AFUERA - .02, y - .01, .465), .046, .046, tono=por(S.ALAMO, .7))
    for p, d in pies:
        O.piedras_al_pie(m, [p + V((-.05, .03, 0)), p + V((.02, -.06, 0))], m.r, (.024, .044))


@pieza
def tapices(m):
    """La faja del reino que en el dibujo del mapa corre al pie de las armas: tapices de estrellas colgados del muro."""
    for y in (.60, .24, -.12, -.48):
        S.tapiz(m, V((-A - TALUD * .55 - .010, y, .43)), V((0, -1, 0)), .29, m.r.uniform(.33, .37), monta=.0, tono=1.18)
    m.tubo((-A - TALUD * .4 - .030, .80, .445), (-A - TALUD * .4 - .030, -.70, .440), .013, .013, 6, tono=por(S.ALAMO, .8))


# ---------- el escudo ----------
@pieza
def spara(m):
    """El escudo de la infantería persa, enorme y parado en su puntal: varas de mimbre pasadas por un cuero crudo, que al secarse las agarra. El cuero,
    pintado del color del reino, deja en la cara un dibujo de galones."""
    W, H = .68, 1.18
    c, n = V((.90, -1.505, .015)), V((-.10, -.965, .225)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    comba = lambda s: .055 * (1 - s * s)       # apenas curvo, a lo ancho
    e = lambda s, z, f=0.0: c + a * (W / 2 * s) + b * z + n * (comba(s) + f)
    k = 18 if not malla.BAJO else 12
    for i in range(k):                         # las varas, cada una con su largo
        s = -1 + 2 * (i + .5) / k
        z0, z1 = m.r.uniform(-.004, .020), H + m.r.uniform(-.030, .035)
        r = W / k * .47
        t = por(MIMBRE, m.r.uniform(.70, 1.08))
        nn = cerca(5, 3)
        u = m.r.uniform(0, 3)
        for sg in (1, -1):                     # media caña adelante y una cara lisa atrás
            q = [(-math.cos(math.pi * j / nn) * r, math.sin(math.pi * j / nn) * r) for j in range(nn + 1)] if sg > 0 else [(-r, 0), (r, 0)]
            m.grilla(lambda x, j: (e(s, z0 + (z1 - z0) * j) + a * q[x][0] + n * q[x][1], uvr("yeso", .03 + u * .15 + .10 * x / 5, .01 + .40 * j), por(t, (.50, .92, 1.12, 1.12, .92, .50)[x] if len(q) == 6 else (.62, 1.10, 1.10, .62)[x]) if sg > 0 else por(t, .55)), len(q) - 1, 1, hacia=n * sg)
        for z in (z1,):
            m.cara([e(s, z) + a * x + n * y for x, y in ((-r, 0), (-r * .5, r * .87), (r * .5, r * .87), (r, 0))], [uvr("testa", .1 + x, .1 + y) for x, y in ((0, 0), (.02, .03), (.05, .03), (.07, 0))], b, (1.2, 1.1, .9))
    col, filas = (12, 6)                       # el cuero: en cada columna tapa dos varas y deja libres las de al lado, corrido un escalón
    paso, al, r = (H - .20) / filas, .098, W / k * .47      # r es el de las varas: con menos, de lejos asoman por el cuero y lo parten en cuadritos
    zig = lambda x: .115 * (1 - abs((x % 6) / 3 - 1))
    for f in range(filas):
        for i in range(col):
            s0, s1 = -1 + 2 * i / col, -1 + 2 * (i + 1) / col
            z0, z1 = (.105 + paso * f + zig(x) for x in (i * 1.0 + .0, i + 1.0))
            t = 1.16 * m.r.uniform(.88, 1.08)
            sube = r + .007 + (.006 if i % 2 else 0)
            ns = cerca(3, 1)
            perf = lambda x: sube - (r * .75 if x in (0, ns) and not malla.BAJO else 0)
            borde = cerca(.010, .012)          # el canto del cuero, oscuro
            for q, z_, col_, x_ in ((0, (borde, al - borde), None, 1.0), (1, (0, borde), CUERO, 0.0), (1, (al - borde, al), CUERO, 0.0)):
                m.grilla(lambda x, j: (e(s0 + (s1 - s0) * x / ns, z0 + (z1 - z0) * x / ns + z_[j], perf(x)), uvr("pintado", .05 + .06 * i % .6 + .05 * x / ns, .05 + .05 * f % .3 + .08 * j) if q == 0 else uvr("viga", .3 + .07 * x, .03 + .01 * j), terna(1.12 * t) if q == 0 else terna(col_)), ns, 1, hacia=n, x=x_)
    for z, h in ((.045, .060), (H - .050, .060)):      # el borde de cuero de arriba y de abajo, cosido
        for i in range(cerca(6, 3)):
            q = cerca(6, 3)
            m.viga(e(-1 + 2 * i / q, z, .012), e(-1 + 2 * (i + 1) / q, z, .012), .052, h, arriba=b, reg="tablon", tono=por((.62, .42, .32), m.r.uniform(.85, 1.1)), bisel=cerca(.2, 0), caps=i in (0, q - 1))
        if not malla.BAJO:
            for i in range(9):
                m.viga(e(-1 + 2 * (i + .5) / 9, z - h * .62, .040), e(-1 + 2 * (i + .75) / 9, z + h * .62, .040), .011, .008, arriba=n, reg="cuerda", tono=1.1, bisel=0, caps=False)
    B = Matrix((a, b, n)).transposed()         # el tachón de bronce del medio, el de los escudos de la guardia en los relieves de Persépolis: sin él parecía una estera
    m.torno(e(0, H * .515, r + .004), [(.158, 0), (.150, .020), (.118, .012), (.070, .020), (.052, .052), (.001, .070)] if not malla.BAJO else [(.158, 0), (.150, .020), (.070, .018), (.050, .054), (.001, .070)],
            cerca(12, 9), "bronce", por(BRONCE, 2.1), giro=B)
    for z in (.40, .80):                       # atrás, los travesaños, y el puntal
        m.viga(e(-.94, z, -.050), e(.94, z, -.050), .040, .040, arriba=n, tono=por(S.ALAMO, .7))
    top = e(0, .80, -.075)
    m.viga(top, V((top.x + .02, -A - .10, .02)), .040, .040, tono=por(S.ALAMO, .85))


# ---------- lo que se usa ----------
@pieza
def estandarte(m, p, alto, l=.25, h=.24, d=(1, 0, 0)):
    """La enseña cuadrada de las compañías, colgada de su travesaño: del reino, con un aspa de lino."""
    p, d = V(p), V(d).normalized()
    n = d.cross(ARRIBA)
    m.tubo(p, p + ARRIBA * alto, .014, .011, 6, tono=(1.15, .90, .66), caps=(False, True))
    c = p + ARRIBA * (alto - .035) + n * .016
    m.tubo(c - d * (l / 2 + .025), c + d * (l / 2 + .025), .010, .010, 5, tono=(1.15, .90, .66))
    k, f, u, v = cerca(5, 2), m.r.uniform(0, 6), m.r.uniform(.05, 2.2), m.r.uniform(.02, .42)
    en = lambda s, t, sg, o=0.0: c + d * (l * (s - .5)) - ARRIBA * (h * t) + n * ((.006 + .016 * math.sin(f + s * 5 + t * 3) * t) + (.002 + o) * sg)
    for sg in (1, -1):
        m.grilla(lambda i, j: (en(i / k, j / k, sg), uvr("manto", u + h * j / k, v + l * i / k), terna(1.14 + .16 * math.cos(f + i * 1.3 + j))), k, k, hacia=n * sg)
        for a, b in (((0, 0), (1, 1)), ((1, 0), (0, 1))):
            m.cara([en(a[0] + g, a[1], sg, .003) for g in ((0, .10) if a[0] == 0 else (0, -.10))] + [en(b[0] + g, b[1], sg, .003) for g in ((0, -.10) if b[0] == 1 else (0, .10))], [uvr("lona", .1, .1), uvr("lona", .13, .1), uvr("lona", .13, .3), uvr("lona", .1, .3)], n * sg, terna(1.0))


@pieza
def pertrechos(m):
    """Arriba de la torre del sudoeste: las piedras de honda, un cántaro y un banco."""
    z = ALTO_T[-1, -1] - .012
    for i in range(cerca(9, 4)):
        a, q = 2.399 * i, .052 * math.sqrt(i / 9)
        m.roca((-E + .07 + math.cos(a) * q, -E + .06 + math.sin(a) * q, z + (.022 if i < 3 else 0)), .026, .9, m.r.uniform(.72, .95))
    S.tinaja(m, (-E - .10, -E + .08, z), .040, False)
    m.viga((-E - .11, -E - .10, z + .045), (-E + .05, -E - .13, z + .045), .055, .020, tono=por(S.ALAMO, .8))
    for x, y in ((-.09, -.105), (.03, -.125)):
        m.viga((-E + x, -E + y, z), (-E + x, -E + y, z + .040), .030, .026, tono=por(S.ALAMO, .6), bisel=0)


def estandartes(m):
    m.sembrar("estandartes")
    for p, alto, d in (((E, -E + .05, ALTO_T[1, -1] - .01), .62, (1, .25, 0)), ((E, E, ALTO_T[1, 1] - .01), .60, (1, .2, 0)), ((-E + .03, E - .02, ALTO_T[-1, 1] - .01), .58, (1, -.1, 0))):
        estandarte(m, p, alto, d=d)


@pieza
def antorcha(m, p, n):
    """Un brasero chico de bronce sobre su brazo; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    m.viga(p, p + n * .095, .018, .018, reg="hierro", bisel=0)
    c = p + n * .095
    m.torno(c - ARRIBA * .020, [(.012, 0), (.020, .015), (.050, .042), (.052, .058), (.040, .056), (.001, .036)], 9, "bronce", por(BRONCE, 1.6))
    m.mancha(p + ARRIBA * .20, "hollin", .12, 0, .8)
    return m.M @ (c + ARRIBA * .045)


@pieza
def remiendo(m):
    """Lo que se usa: están revocando la torre de la izquierda, como todos los otoños. La escalera, el pozo de barro con paja, el canasto y la pila de adobes."""
    a, b = V((-1.03, -1.415, .0)), V((-1.00, -1.268, .86))
    O.escalera_mano(m, a, b, .13, 9, V((1, -.12, 0)).normalized())
    c = V((-.36, -1.43, 0))
    k = cerca(12, 8)                           # el barro, amontonado, con el hoyo del agua al medio
    per = ((1.0, -.01), (.84, .024), (.56, .044), (.26, .058), (.0, .060))
    onda = [m.r.uniform(.80, 1.18) for _ in range(k)]
    m.grilla(lambda i, j: (c + V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0)) * (.140 * per[j][0] * onda[i % k]) + ARRIBA * per[j][1] * (.7 + .3 * onda[(i + 3) % k]), uvr("barro", 1 + .07 * i, .3 + .05 * j), por((.46, .42, .38), 1 + .10 * math.sin(i * 2.3 + j))), k, 4, hacia=ARRIBA)
    for i in range(cerca(9, 4)):
        t = m.r.uniform(0, 6.28)
        q = c + V((math.cos(t) * .10, math.sin(t) * .10, .040))
        m.tubo(q, q + V((m.r.uniform(-.05, .05), m.r.uniform(-.05, .05), .010)), .005, .003, 3, reg="cuerda", tono=(1.4, 1.2, .8), caps=(False, False))
    for i in range(cerca(3, 2)):               # adobes secándose, apilados
        for j in range(4 - i):
            m.bloque((-.82 + .105 * j + .05 * i, -1.375 + .01 * i, .026 + .050 * i), (.095, .125, .046), "adobe", .008, m.r.uniform(-.08, .08), jit=.004, tono=por(S.CRUDO, m.r.uniform(.85, 1.08)), sin=("z-",))
    for x, y, r, v in ((-.18, -1.36, .060, True), (-.255, -1.305, .048, False)):
        S.tinaja(m, (x, y, 0), r, v)


@pieza
def flechas(m):
    """Las del último ataque, clavadas en el barro y en el escudo. De lejos no se ven."""
    if malla.BAJO:
        return
    for p, d in (((-1.20, -1.16, .52), (-.35, -1, .30)), ((-1.12, -1.23, .36), (-.10, -1, .22)), ((-.78, -1.21, .60), (.30, -1, .28)), ((.02, -1.245, .74), (.10, -1, .36)), ((.70, -1.415, .62), (.12, -1, .40)), ((1.05, -1.42, .84), (-.12, -1, .46)),
                 ((A + .04, -.32, .40), (1, -.1, .3)), ((A + .05, .22, .30), (1, .1, .25))):
        p, d = V(p), V(d).normalized()
        m.tubo(p - d * .03, p + d * .17, .0055, .0050, 4, tono=(1.35, 1.15, .80), caps=(False, False))
        a = d.cross(ARRIBA).normalized()
        for e in (a, d.cross(a)):
            for sg in (1, -1):
                m.cara([p + d * .115 - e * .016, p + d * .165 - e * .016, p + d * .172 + e * .016, p + d * .122 + e * .016], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .02), (0, .02))], d.cross(e) * sg, (.92, .90, .86))


@pieza
def alrededor(m):
    """Las tablas sobre el barro, unas flechas clavadas, y yuyos y terrones a manchones."""
    for i, (x, y, g) in enumerate(((.16, -1.465, .05), (.10, -1.555, -.07))):
        e = V((math.cos(g), math.sin(g), 0)) * .22
        m.tabla(V((x, y, .012 + .003 * i)) - e, V((x, y, .012 + .003 * i)) + e, .068, .020, ARRIBA, (.98, .82, .66), rota=.03)
    for _ in range(9):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.05, 1.05)
        q = [(s_, -A - .20), (A + .20, s_), (s_, A + .20), (-A - .24, s_)][k]
        for _ in range(m.r.choice((2, 4))):
            x, y, h = q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.04, .04), m.r.uniform(.05, .11)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.54:
                ob.yuyo(m, (x, y, 0), h, 5)
    for i in range(cerca(7, 5)):
        s = m.r.uniform(0, 6.28)
        x, y = max(-1, min(1, 1.5 * math.cos(s))) * (A + .16), max(-1, min(1, 1.5 * math.sin(s))) * (A + .16)
        m.roca((x, y, .008), m.r.uniform(.022, .042), .7, m.r.uniform(.60, .85))


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_)
CARBON = (.24, .20, .18)


@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.045):
    """Terrones y adobes sueltos al pie de lo que se cayó."""
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        if m.r.random() < .55:
            m.bloque(c + ARRIBA * .018, (.085, .055, .040), "adobe", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(S.CRUDO, m.r.uniform(.7, 1.05)), jit=.006)
        else:
            m.roca(c, m.r.uniform(.6, 1.3) * alto, .75, m.r.uniform(.60, .92), reg="barro")


@pieza
def desprendido(m, en, w, h, puntas=11, hondo=False):
    """Donde se vino abajo el revoque: una mancha de bordes rotos con las hiladas de adobe húmedo a la vista. en(x, z, afuera) -> punto sobre la pared.
    hondo = además se abrió un boquete."""
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.70, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.70, 1.18)) for i in range(puntas)]
    n = en(0, 0, 1) - en(0, 0, 0)
    for i in range(puntas):
        a, b = k[i], k[(i + 1) % puntas]
        q = [(0, 0), a, b]
        m.cara([en(x, z, .012) for x, z in q], [uvr("adobe", 1.5 + x, .30 - z) for x, z in q], n, [por(S.CRUDO, e) for e in (.26, .46, .46)])
        if hondo:
            m.cara([en(x * .55, z * .55, .016) for x, z in q], [uvr("hueco", .1, .05)] * 3, n, (.6, .5, .45))
        if i % 2 or not malla.BAJO:            # los cascotes que quedaron agarrados al borde
            c = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            m.roca(en(*c, .006), m.r.uniform(.018, .032), .9, m.r.uniform(.85, 1.05), reg="barro")


@pieza
def agujero(m, c, a, b, w, h, puntas=9, tela=False):
    """Un hueco de bordes rotos sobre una bóveda o una tela: a y b, a lo ancho y para arriba, sobre el paño."""
    c, a, b = V(c), V(a).normalized(), V(b).normalized()
    n = a.cross(b)
    p = [c + a * (math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.72, 1.18)) + b * (math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.72, 1.18)) for i in range(puntas)]
    for i in range(puntas):
        q, e = p[i], p[(i + 1) % puntas]
        for s in (1, -1) if tela else (1,):
            m.cara([c, q, e], [uvr("hueco", .1, .05)] * 3, n * s, (.5, .5, .5))
        if tela:                               # la tela, quemada
            m.viga(q + n * .003, e + n * .003, .036, .010, arriba=n, reg="viga", bisel=0, tono=CARBON, caps=False)
        elif not malla.BAJO or i % 2 == 0:     # los ladrillos del borde, sueltos
            m.bloque((q + e) / 2 - n * .006, (.095, .050, .046), "adobe", 0, m.r.uniform(0, 3), (m.r.uniform(-.4, .4), m.r.uniform(-.4, .4)), tono=por(S.CRUDO, m.r.uniform(.45, .95)), jit=.005)


@pieza
def pano_roto(m):
    """Lo que queda del baldaquino: la mitad de las armas, con el borde a jirones, y un pedazo que cuelga sobre el frente de la torre."""
    b = COL + .098
    nv = cerca(8, 4)
    fin = [b * m.r.uniform(-.35, .25) for _ in range(nv + 1)]
    u = m.r.uniform(.1, 1.6)
    en = lambda i, j, k: (-b + (fin[j] + b) * i / k, -b + 2 * b * j / nv)
    for sg, dz, som in ((1, 0, 1.0), (-1, -.006, .5)):
        k = cerca(4, 2)
        m.grilla(lambda i, j: (V((*en(i, j, k), pano_z(*en(i, j, k)) + dz - .050 * (i / k) ** 2)), uvr("manto", u + b * i / k, .02 + .6 * j / nv), terna(som * (1.04 + .10 * math.sin(i * 2.1 + j * 1.7)))), k, nv, hacia=ARRIBA * sg)
    y, z = -b - .012, Z_CAP + .050
    k, f0 = cerca(5, 2), m.r.uniform(0, 6)     # el jirón
    la = [.42 * m.r.uniform(.72, 1.1) for _ in range(5)]
    for sg in (1, -1):
        m.grilla(lambda i, j: (V((.020 + .058 * i * (1 - .25 * j / k), y - .030 * math.sin(math.pi * j / k) - .012 * math.sin(f0 + i * 1.9 + j) + .002 * -sg, z - la[i] * j / k)), uvr("manto", .5 + .42 * j / k, .1 + .058 * i), terna((1.08 if sg > 0 else .6) + .14 * math.sin(f0 + i * 1.9 + j))), 4, k, hacia=V((0, -sg, 0)))


def golpes(m):
    """Dañado: la torre del sudoeste y el lienzo de la izquierda sin almenas, el revoque en el suelo y el baldaquino rasgado."""
    m.sembrar("golpes")
    H = ALTO_T[-1, -1]
    for i in range(cerca(9, 7)):               # los dientes que quedaron
        a = math.radians(-190 + 200 * (i + .5) / cerca(9, 7))
        h = m.r.uniform(.025, .105)
        m.bloque((-E + math.cos(a) * .272, -E + math.sin(a) * .272, H + h / 2 - .006), (.155 * m.r.uniform(.8, 1.2), .075, h), "adobe", 0, a + math.pi / 2 + m.r.uniform(-.1, .1), (0, m.r.uniform(-.12, .12)), tono=por(S.CRUDO, m.r.uniform(.70, 1.0)), jit=.010, sin=("z-",))

    def en(az):
        def g(x, z, f=0.0):
            t = math.radians(az) + x / .30
            return V((-E, -E, .53 + z)) + V((math.cos(t), math.sin(t), 0)) * (radio(.53 + z, H, .262) + f)
        return g
    desprendido(m, en(-118), .34, .40, 13)
    n, p = base((-E + .22, -A, 0), (1, 0, 0))
    for i in range(cerca(5, 3)):
        m.bloque(p(.04 + .43 * (i + .5) / cerca(5, 3), ADARVE + .020, -.030), (.095, .070, m.r.uniform(.03, .09)), "adobe", 0, m.r.uniform(-.1, .1), (0, m.r.uniform(-.15, .15)), tono=por(S.CRUDO, m.r.uniform(.70, 1.0)), jit=.010, sin=("z-",))
    escombros(m, -1.02, -.50, -1.375, -1.29, cerca(13, 9), alto=.052)      # más afuera se sale de la huella
    escombros(m, -.70, -.30, -1.05, -.90, 5, ADARVE, .045)
    with puesto(m, *TC):
        pano_roto(m)


def incendio(m):
    """Muy dañado: un boquete en la bóveda del cuartel, el toldo quemado, la cara del portón abierta y vigas negras caídas en el patio y adelante."""
    m.sembrar("incendio")
    b = V((.62, 0, .78)).normalized()
    agujero(m, (.605, .10, .645), (0, -1, 0), b, .44, .30, 11)
    agujero(m, (.735, -.36, .682), (0, -1, 0), V((1, 0, .10)), .24, .22, 8)
    d = V((-.435, 0, .16)).normalized()
    for y, x, w, h in ((.03, -.64, .30, .30), (.60, -.68, .26, .28)):
        agujero(m, (x, y, .55 + (-.44 - x) * .37 - .026), (0, 1, 0), d, w, h, 9, True)
    n, p = base((GX - GW / 2, GY, 0), (1, 0, 0))
    desprendido(m, lambda x, z, f=0.0: p(.685 + x, .775 + z, f + .016), .27, .26, 11, True)
    for a, b_ in (((.42, -1.60, .02), (.14, -1.30, .56)), ((-.12, -.62, .10), (-.42, -.18, .74)), ((.30, -.70, PATIO), (.62, -.30, .72)), ((-.10, -.10, PISO_T + .02), (.34, .34, PISO_T + .52))):
        with puesto(m, *(TC if a[2] > 1 else (0, 0))):
            m.viga(a, b_, .048, .048, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, .28, .62, -1.45, -1.34, cerca(8, 6), alto=.052)
    escombros(m, .55, .85, -.10, .30, 4, .62, .045)


_poner = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
_bloque = Malla.bloque


_separar = Malla.separar


def _separar_sin_musgo(s, *a, **k):
    """Los toros tampoco: el mapa propio le pone musgo a todo lo que es «piedra», y de atrás quedaban verdes."""
    _separar(s, *a, **k)
    suyos = [p for p in s.paneles if any(a <= p[0][0][0] < b for a, b in getattr(s, "SIN_MUSGO", ()))]
    for p in suyos:
        s.paneles.remove(p)
        for t in p[0]:
            for i in t:
                s.G[i] = False


Malla.separar = _separar_sin_musgo


def _sin_derrame(s, centro, tam, reg="piedra", *a, **k):
    """El canto gastado de un bloque puede leer unos píxeles más allá de su franja: en una angosta trae el color de la de al lado (turquesa en el yeso)."""
    b = len(s.UV)
    _bloque(s, centro, tam, reg, *a, **k)
    if reg in ("yeso", "pintado"):
        x, _, w, _ = REG[reg]
        lado = D.ATLAS[0]
        s.UV[b:] = [(min(max(u, (x + 2) / lado), (x + w - 2) / lado), v) for u, v in s.UV[b:]]


Malla.bloque = _sin_derrame
LUGARES = {}          # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m, alto, golpe, fuego = Malla(5300), Malla(5301), Malla(5302), Malla(5303)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + alto.tris - antes}")
        antes = m.tris + alto.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(alto, 0, 0, 0, GIRO):
        muralla(m, alto); van("muralla")
        patio(m); van("patio")
        macizo(m); van("portón")
        hojas(m); guardia(m); van("hojas")
        n, p = base((-E + .27, -A, 0), (1, 0, 0))
        vidriado(m, lambda a, b, c=0.0: p(a, b, c + TALUD * (1 - b / ADARVE) + .012), .045, .375, .185, .445)
        leon(m, lambda a, b, c=0.0: p(a, b, c + TALUD * (1 - b / ADARVE) + .012), .215, .200, .30); van("león")
        torre(m, alto); van("torre")
        cuartel(m); van("cuartel")
        sombra(m); van("toldo")
        LUGARES["Altar"] = altar(m); van("altar")
        armas(m); van("armas")
        tapices(m); van("tapices")
        spara(m); van("escudo")
        estandartes(m); pertrechos(m); van("estandartes")
        LUGARES["Antorcha"] = antorcha(m, (GX - .218, GY - .010, .665), (0, -1, 0))
        remiendo(m); van("remiendo")
        flechas(m); alrededor(m); van("alrededor")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, alto, golpe, fuego):
        if q.tris:
            O.cerrar(q, 5, .012, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {k: q for k, q in (("fuerte", m), ("sano_alto", alto), ("dano1_golpes", golpe), ("dano2_incendio", fuego)) if q.tris}


def bandera():
    ob.bandera(l=1.00, h=.402, reg="insignia", cola=.0).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.016, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Altar", "Antorcha")}}
    taller.sacar("persa_fuerte", armar, (1024, 1024), 5, extras=bandera, salida=etnia.carpeta(D), obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], S, O, ob))
    taller.anotar("edificios/edificio5_etnia5.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
