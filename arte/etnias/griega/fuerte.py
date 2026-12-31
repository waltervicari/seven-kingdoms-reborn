"""El fuerte griego de 3x3: una acrópolis chica, con su muralla de piedras de muchos lados, la torre, el templo y la puerta de los leones.

Se reconoce como fuerte por lo mismo que los otros: el recinto cerrado con su portón al sur, la torre alta, las armas gigantes atadas al muro del oeste, más
altas que todo, y el escudo enorme al lado del portón. Lo demás es de su sede y de su época:
  la muralla    bloques poligonales sin argamasa, cada uno cortado para calzar con los vecinos (Micenas, Ramnunte, Delfos), y almenas con su tapa
  la puerta     jambas y dintel de una pieza y, arriba, el triángulo que le saca peso, con los dos leones y la columna: la de Micenas
  la torre      cuadrada y de sillares, como las de Mesene y Egóstena: ventanas para las catapultas, con postigos colgados de arriba, y techo de teja
                pintada del reino, como la torre del fuerte del original
  el templo     el de la sede (I_FIRM.RES) y su lámina, en chico: columnas dóricas, el frontón del reino, la fila de cuadros y las palmetas
  el pabellón   el de cuatro pilares con techo del reino, abierto al medio, que la sede tiene al este: acá tapa el altar, y por ahí sale el humo
  las armas     lanzas dory con su regatón de bronce clavado en tierra, labrys (el hacha de dos filos de Creta), un xiphos y una kopis
  el escudo     un aspis de bronce con el fénix, el dios de los griegos en el juego y el dibujo de su bandera
  el trofeo     en la esquina, el casco corintio y la coraza sobre un poste: lo que un ejército griego dejaba donde había ganado; el soldado de la lámina
El color del reino: el techo de la torre, el pabellón, el frontón, las palmetas, los postigos, el peplo colgado de la torre, el escudo, el penacho, las cintas y los paños.

GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

# El muro, contra el reloj: suroeste, sudeste, este, noreste, norte y noroeste. No es una figura pareja: sigue el borde del cerro
SO, SE, E, NE, N, NO = (-.98, -1.20), (1.25, -1.00), (1.35, .10), (1.16, 1.14), (-.10, 1.36), (-1.25, 1.05)
ADARVE, PATIO, TALUD, GRUESO = .60, .20, .060, .20      # por dónde se camina, el piso de adentro, cuánto se abre el pie y el espesor
PUERTA, GIRO_P, MEDIO_P, ALTO_P = (.29, -1.27), 10, .50, 1.27
TORRE, GIRO_T, LADO_T = (.70, .66), 8, .66
TEMPLO, GIRO_S = (-.26, .22), -14
PABELLON = (.90, -.36, 0, 8)

CALIZA = (.96, .81, .62)                      # la piedra del muro: miel, para despegarse del mármol y de la tierra
CLARA = (1.36, 1.29, 1.14)                    # la labrada, en «piedra»
SILLAR = (1.18, 1.14, 1.06)                   # la torre, en «losas»
MARMOL = (1.24, 1.17, 1.05)
ORO = (.74, .64, .56)                         # lo repujado, en «oro»: el mismo bronce, donde lo gastan las manos
BATIDO = (.60, .48, .40)                      # las chapas grandes, en «bronce»: pardo, que con el tono pleno es oro y se confunde con un reino amarillo
BRONCE = (.80, 1.02, .76)                     # «cobre» llevado al bronce viejo; las manchas verdes son las de la franja
ACERO = 1.06
FRESNO = (1.30, 1.02, .74)                    # las astas
LINO = (1.0, .97, .90)
LEONADO, MELENA = (.84, .60, .34), (.56, .35, .19)
Y = V((0, 1, 0))


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ O.en(x, y, giro, z)
    try:
        yield
    finally:
        m.M = M


def base(o, d):
    """La normal para afuera y p(a lo largo, alto, afuera), en una pared que arranca en o y corre hacia d."""
    o, d = V((*o[:2], 0)), V((*d[:2], 0)).normalized()
    n = d.cross(ARRIBA)
    return n, lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c


def giro_a(eje):
    return V(eje).to_track_quat("Z", "Y").to_matrix()


def ensuciar(m, desde, z0, alto, fuerza=.8, sem=0.0):
    """Lo que salpica cada lluvia: barro que sube desde z0, a manchones, sobre todo lo que se agregó a la malla desde ese vértice."""
    for i in range(desde, len(m.C)):
        p = m.P[i]
        k = fuerza * max(0.0, 1 - max(0.0, p.z - z0) / (alto * (1 + .7 * ruido(p, 3.1, sem) + .3 * ruido(p, 9, sem + 2)))) ** 1.2 if p.z < z0 + alto * 2 else 0
        if k > .01:
            m.C[i] = tuple(e * (1 - k * (1 - q)) for e, q in zip(m.C[i], (.66, .50, .35)))


# ---------- la piedra ----------
def recortar(pts, a, b, c):
    """Lo que queda de un polígono convexo del lado a·x + b·y <= c."""
    r = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        s, t = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if s <= 0:
            r.append(p)
        if s * t < 0:
            k = s / (s - t)
            r.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return r


def trama(r, L, z0, z1, an, al):
    """El despiece poligonal: cada piedra es todo lo que queda más cerca de su centro que de los otros. Los pesos las hacen grandes y chicas."""
    nx, nz, c = max(1, round(L / an)), max(1, round((z1 - z0) / al)), []
    for j in range(nz):
        for i in range(nx + j % 2):
            x, z, w, falta = r.uniform(-.34, .34), r.uniform(-.30, .30), r.uniform(-1, 1), r.random()
            if falta > .10 or j == 0:
                c.append(((i + (.5 if j % 2 == 0 else 0) + x) * L / nx, z0 + (j + .5 + z) * (z1 - z0) / nz, w * .0045))
    r_ = []
    for i, (x, z, w) in enumerate(c):
        q = [(0, z0), (L, z0), (L, z1), (0, z1)]
        for j, (x2, z2, w2) in enumerate(c):
            if j != i and q and abs(x2 - x) < an * 3:
                q = recortar(q, 2 * (x2 - x), 2 * (z2 - z), x2 * x2 + z2 * z2 - x * x - z * z - w2 + w)
        k = 0
        while k < len(q) and len(q) > 3:       # los lados de nada se juntan: en la piedra no se ven y cuestan
            a, b = q[k], q[(k + 1) % len(q)]
            if math.dist(a, b) < .026:
                q[k] = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                q.pop((k + 1) % len(q))
            else:
                k += 1
        if len(q) >= 3 and abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) > .003:
            r_.append(q)
    return r_


def tono_piedra(m, p, t=CALIZA, k=1.0):
    """Unas miel, otras grises, alguna rosada; y todas más oscuras contra el suelo, por la humedad."""
    q = m.r.random()
    c = (1, 1, 1) if q < .55 else (.90, .97, 1.08) if q < .80 else (1.10, .97, .86)
    return por(por(t, c), k * m.r.uniform(.82, 1.14) * (.64 + .36 * min(1, max(0, p.z) / .26)))


@pieza
def piedra(m, P, pts, sale=.030, tono=CALIZA, reg="roca", junta=.0045, bisel=.017, humeda=True, lisa=False):
    """Un bloque de cualquier forma convexa sobre una pared: P(a, b, c) lo lleva a su lugar. La cara, casi plana, y los cantos matados, que hacen la junta."""
    n = len(pts)
    cx, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    nn = (P(cx, cz, 1) - P(cx, cz, 0)).normalized()

    def adentro(p, e):
        d = math.dist(p, (cx, cz))
        k = max(.3, 1 - e / max(d, 1e-6))
        return cx + (p[0] - cx) * k, cz + (p[1] - cz) * k
    t = tono_piedra(m, P(cx, cz), tono) if humeda else por(tono, m.r.uniform(.90, 1.08))
    an, al = REG[reg][2] / PX, alto_reg(reg)
    x0, z1 = min(p[0] for p in pts), max(p[1] for p in pts)
    w, h = max(p[0] for p in pts) - x0, z1 - min(p[1] for p in pts)
    e = min(1, (al - .03) / h, (an - .03) / w)
    u0, v0 = m.r.uniform(.03, max(.031, an - w * e - .03)), m.r.uniform(.03, max(.031, al - h * e - .03))
    uv = lambda p: uvr(reg, min(an - .004, max(.004, u0 + (p[0] - x0) * e)), min(al - .004, max(.004, v0 + (z1 - p[1]) * e)))
    ga, gz = (0, 0) if lisa else (m.r.uniform(-.10, .10), m.r.uniform(-.08, .10))      # cada cara mira apenas para otro lado
    sale = sale * (1 if lisa else m.r.uniform(.72, 1.35))
    cara = [adentro(p, junta + cerca(bisel, .006)) for p in pts]
    lat = [(P(*p) - P(cx, cz)).normalized() for p in cara]
    c = [P(*p, sale + (p[0] - cx) * ga + (p[1] - cz) * gz) for p in cara]
    m.cara(c, [uv(p) for p in cara], nn, t, normales=None if malla.BAJO else [(nn + q * .16).normalized() for q in lat])
    if malla.BAJO:
        return
    afu = [adentro(p, junta) for p in pts]
    for i in range(n):
        j = (i + 1) % n
        q = [c[i], c[j], P(*afu[j], 0), P(*afu[i], 0)]
        m.cara(q, [uv(cara[i]), uv(cara[j]), uv(adentro(pts[j], junta - sale)), uv(adentro(pts[i], junta - sale))], nn + lat[i] + lat[j], [por(t, 1.08)] * 2 + [por(t, .52)] * 2,
               normales=[(nn + lat[i] * .7).normalized(), (nn + lat[j] * .7).normalized(), (nn * .5 + lat[j]).normalized(), (nn * .5 + lat[i]).normalized()])


@pieza
def panio(m, P, L, z0, z1, tono=CALIZA, an=.215, al=.158, sale=.030, fuera=None):
    """Un paño de piedras poligonales con su fondo de sombra. fuera(x, z) = dónde no hay piedra."""
    q = [P(0, z0, -.004), P(L, z0, -.004), P(L, z1, -.004), P(0, z1, -.004)]
    n = P(0, 0, 1) - P(0, 0, 0)
    m.cara(q, [uvr("mampo", *e) for e in ((1, .02 + z1 - z0), (1 + L, .02 + z1 - z0), (1 + L, .02), (1, .02))], n, por(tono, .30))
    for pts in trama(m.r, L, z0, z1, an, al):
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        if not fuera or not fuera(cx, cz):
            piedra(m, P, pts, sale, tono)


@pieza
def esquinero(m, c, d, z0, z1, tono=CLARA, reg="piedra", a=(.17, .115), alto=(.10, .15), bisel=.010):
    """Bloques de esquina, uno largo y uno corto, bien escuadrados: es lo que traba dos paños. c = el canto, d = hacia adónde corre la pared que llega."""
    z, i = z0, 0
    g = math.atan2(d[1], d[0])
    while z < z1 - .02:
        h = min(cerca(m.r.uniform(*alto), .20), z1 - z)
        h = z1 - z if z1 - z - h < .05 else h
        w, f = (a[0], a[1]) if i % 2 else (a[1], a[0])
        t = por(tono, m.r.uniform(.86, 1.08) * (.70 + .30 * min(1, (z - z0 + .05) / .25)))
        q = V((c[0], c[1], z + h / 2)) - V((math.cos(g), math.sin(g), 0)) * (w / 2 - .024) + V((-math.sin(g), math.cos(g), 0)) * (f / 2 - .024)
        m.bloque(q, (w, f, h - .006), reg, bisel, g, tono=t, jit=.003, sin=("z-",) if z > z0 else ("z-", "z+"))
        z, i = z + h, i + 1


@pieza
def hiladas(m, o, d, L, z0, z1, tono=SILLAR):
    """Sillares en hiladas parejas: la franja «losas» apilada, que tiene cuatro, con el corte siempre en una junta."""
    n, p = base(o, d)
    alto, an = alto_reg("losas"), REG["losas"][2] / PX
    z = z1
    while z > z0 + 1e-4:
        za = max(z0, z - alto)
        u, nu, nv = m.r.uniform(.01, an - L - .01), cerca(4, 1), cerca(2, 1)

        def f(i, j):
            x, b = L * i / nu, za + (z - za) * j / nv
            q = p(x, b)
            return q, uvr("losas", u + x, .003 + (z - b) * (alto - .006) / alto), por(tono, 1 + .10 * ruido(q, 2.6, 4) + .05 * ruido(q, 7, 9))
        m.grilla(f, nu, nv, hacia=n)
        z = za


def cuadros(m, o, d, L, z, n, alto, sale=.0, tono=CLARA):
    """La fila de la sede: un cuadro del reino y uno de piedra. Cada uno termina donde empieza el otro, así al torcerse el edificio no se meten uno en otro."""
    nn, p = base(o, d)
    w, za, zb = L / (2 * n + 1), z - alto / 2, z + alto / 2
    for i in range(2 * n + 1):
        r, x = i % 2, w * i
        c = sale + (.007 if r else 0)
        m.cara([p(x, za, c), p(x + w, za, c), p(x + w, zb, c), p(x, zb, c)], [uvr("manto" if r else "piedra", .1 + .3 * r + a * w, .02 + b * alto) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], nn, terna(1.15) if r else por(tono, m.r.uniform(.92, 1.06)))
        if r and not malla.BAJO:
            for a in (x, x + w):
                m.cara([p(a, za, sale), p(a, za, c), p(a, zb, c), p(a, zb, sale)], [uvr("manto", .1, .1)] * 4, p(a, 0) - p(x + w / 2, 0), terna(.8))


# ---------- la muralla ----------
def _tramos():
    """Los paños del muro, con la puerta en el medio del primero: (desde, hacia, largo, si es la cara de adelante)."""
    cx, cy = PUERTA
    dx, dy = math.cos(math.radians(GIRO_P)), math.sin(math.radians(GIRO_P))
    a, b = (cx - dx * (MEDIO_P - .03), cy - dy * (MEDIO_P - .03)), (cx + dx * (MEDIO_P - .03), cy + dy * (MEDIO_P - .03))
    r = []
    for p, q in ((SO, a), (b, SE), (SE, E), (E, NE), (NE, N), (N, NO), (NO, SO)):
        L = math.dist(p, q)
        r.append((p, ((q[0] - p[0]) / L, (q[1] - p[1]) / L), L))
    return r


def almena(m, p, g, x, w, z, h, k, tapa=True, fina=True):
    m.bloque(p(x, z + h / 2, -.038), (w, .078, h), "piedra", .009 if fina else 0, g + m.r.uniform(-.03, .03), jit=.004, tono=por(CLARA, k), sin=("z-", "z+") if tapa else ("z-",))
    if tapa:
        m.bloque(p(x, z + h + .012, -.038), (w + .022, .100, .026), "piedra", .006 if fina else 0, g, jit=.004, tono=por(CLARA, k * 1.08), sin=("z-",))


@pieza
def almenas(m, o, d, L, z, sem, rotas=.16):
    """El antepecho y las almenas, cada una con su piedra de tapa. Cuál está rota sale del lugar: es la misma de cerca y de lejos."""
    n, p = base(o, d)
    g = math.atan2(d[1], d[0])
    k, fina = max(1, round(L / cerca(.36, .9))), sem in (0, 1, 6)
    for i in range(k):
        m.bloque(p(L * (i + .5) / k, z + .026, -.038), (L / k - .003, .080, .054), "piedra", 0, g, jit=.003, tono=por(CLARA, m.r.uniform(.80, 1.0)), sin=("z-",))
    k = max(1, round(L / .245))
    for i in range(k):
        x, q = L * (i + .5) / k, random.Random(f"{sem} {i}").random()
        w, h, t = .150 * m.r.uniform(.93, 1.07), .125 * m.r.uniform(.93, 1.06), m.r.uniform(.80, 1.08)
        if q < rotas:
            almena(m, p, g, x, w * .9, z + .052, h * .42, t * .88, False, fina)
        else:
            almena(m, p, g, x, w, z + .052, h, t, True, fina)


@pieza
def lienzo(m, o, d, L, sem):
    n, p = base(o, d)
    P = lambda a, b, c=0.0: p(a, b, TALUD * (1 - b / ADARVE) + c)
    panio(m, P, L, -.04, ADARVE)
    # la cara de adentro y el piso por donde camina la guardia
    m.cara([p(0, PATIO - .02, -GRUESO), p(L, PATIO - .02, -GRUESO), p(L, ADARVE, -GRUESO), p(0, ADARVE, -GRUESO)], [uvr("mampo", *q) for q in ((2, .45), (2 + L, .45), (2 + L, .02), (2, .02))], -n, por(CALIZA, 1.0))
    k = max(1, math.ceil(L / .95))
    for i in range(k):
        xa, xb, u = L * i / k, L * (i + 1) / k, m.r.uniform(.01, .08)
        m.cara([p(xa, ADARVE, 0), p(xb, ADARVE, 0), p(xb, ADARVE, -GRUESO), p(xa, ADARVE, -GRUESO)], [uvr("losas", u + a, b) for a, b in ((0, .010), (xb - xa, .010), (xb - xa, .010 + GRUESO), (0, .010 + GRUESO))], ARRIBA, por(SILLAR, m.r.uniform(.80, .90)))
    for _ in range(int(L / .4)):
        m.mancha(p(m.r.uniform(.05, L - .05), ADARVE - .01, .03), "chorro", m.r.uniform(.05, .10), m.r.uniform(.25, .5), .8)


def muralla(m, suelta):
    """suelta = la malla de las almenas de la izquierda de la puerta, que son las que se caen."""
    t = _tramos()
    for i, (o, d, L) in enumerate(t):
        lienzo(m, o, d, L, i)
        almenas(suelta if i == 0 else m, o, d, L, ADARVE, i)
    for i, ((o, d, L), (o2, d2, _)) in enumerate(zip(t[1:], t[2:] + t[:1])):      # las seis esquinas
        n, n2 = (V((*e, 0)).cross(ARRIBA) for e in (d, d2))
        c = V((*o2, 0)) + (n + n2) * TALUD * .45
        esquinero(m, c, d, -.03, ADARVE + .045, alto=(.13, .19), bisel=0 if i in (1, 2, 3) else .010)


@pieza
def peñas(m):
    """El cerro asoma al pie del muro: la piedra viva sobre la que está fundado, en manchones."""
    for x, y in ((-1.05, -1.17), (-1.26, .40), (-1.31, .98), (.55, 1.31), (1.21, 1.13), (1.38, -.30)):
        for k in range(2):
            m.roca((x + m.r.uniform(-.09, .09), y + m.r.uniform(-.07, .07), -.012), m.r.uniform(.045, .085), m.r.uniform(.6, .9), m.r.uniform(.66, .92), reg="roca")


@pieza
def patio(m):
    """El piso: tierra pisada y seca, y las losas gastadas de la vía que va de la puerta al templo."""
    borde = [SO, (.20, -1.24), SE, E, NE, N, NO]
    k = 6
    for i in range(k):
        for j in range(k):
            x0, y0, s = -1.4 + 2.8 * i / k, -1.4 + 2.8 * j / k, 2.8 / k
            q = [(x0, y0), (x0 + s, y0), (x0 + s, y0 + s), (x0, y0 + s)]
            for a, b in zip(borde, borde[1:] + borde[:1]):
                nx, ny = b[1] - a[1], a[0] - b[0]
                L = math.hypot(nx, ny)
                q = recortar(q, nx / L, ny / L, (nx * a[0] + ny * a[1]) / L - GRUESO + .03) if q else q
            if len(q) > 2:
                u, v = m.r.uniform(.05, .45), m.r.uniform(.005, .02)
                m.cara([V((x, y, PATIO)) for x, y in q], [uvr("cesped", u + x - x0, v + y - y0) for x, y in q], ARRIBA, por((1.55, 1.30, 1.25), m.r.uniform(.94, 1.06)))
    for i, (x, y, g) in enumerate(((.33, -.98, .3), (.22, -.86, .5), (.09, -.77, .6), (-.05, -.68, .6), (-.17, -.60, .5), (-.28, -.51, .3)) if not malla.BAJO else ((.27, -.92, .4), (.02, -.72, .6), (-.23, -.55, .4))):
        w = cerca(1, 1.7)
        m.bloque((x, y, PATIO + .004), (.27, .125 * w, .022), "piedra", .008, g + m.r.uniform(-.08, .08), jit=.008, tono=por(CLARA, m.r.uniform(.74, .92)), sin=("z-",))


# ---------- la puerta ----------
LUZ, LUZ_ARRIBA, ALTO_LUZ, DINTEL = .235, .205, .62, .120
TRIANGULO, PUNTA = .315, 1.245                # medio ancho del hueco sobre el dintel, y hasta dónde llega


@pieza
def macizo(m):
    """Bloques grandes en hiladas, las jambas y el dintel de una pieza, y el hueco en triángulo que le saca peso al dintel."""
    F, z_t = .16, ALTO_LUZ + DINTEL
    n, p = base((0, -F), (1, 0))
    boca = lambda z: LUZ + .085 if z < z_t - .01 else max(0.0, TRIANGULO * (PUNTA - z) / (PUNTA - z_t))
    for x0, x1, za, zb in ((-MEDIO_P, -LUZ, -.02, ALTO_LUZ), (LUZ, MEDIO_P, -.02, ALTO_LUZ), (-MEDIO_P, MEDIO_P, ALTO_LUZ, ALTO_P)):      # el fondo de las juntas
        m.cara([p(x0, za, -.004), p(x1, za, -.004), p(x1, zb, -.004), p(x0, zb, -.004)], [uvr("mampo", *q) for q in ((1 + x0, zb - za + .02), (1 + x1, zb - za + .02), (1 + x1, .02), (1 + x0, .02))], n, por(CALIZA, .30))
    zs = [-.03, .20, .41, z_t, z_t + .17, z_t + .34, ALTO_P]
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        for s in (-1, 1):
            a, b = boca(za + 1e-3), boca(zb - 1e-3) if zb <= z_t + .001 else boca(zb)
            if za < z_t - .01:
                a = b = LUZ + .085 if zb < z_t - .001 or i < 2 else TRIANGULO + .055
            j = a + (MEDIO_P - a) * (.42 if (i + (s > 0)) % 2 else .64)
            hay = [(a, b, j, j)] + ([(j, j, MEDIO_P, MEDIO_P)] if MEDIO_P - a > .20 else []) if MEDIO_P - a > .20 else [(a, b, MEDIO_P, MEDIO_P)]
            for x0, x0b, x1, x1b in hay:
                q = [(s * x0, za), (s * x1, za), (s * x1b, zb), (s * x0b, zb)]
                piedra(m, p, q if s > 0 else q[::-1], .034, por(CALIZA, 1.10))
    for s in (-1, 1):                          # las jambas, inclinadas
        q = [(s * LUZ, -.03), (s * (LUZ + .085), -.03), (s * (LUZ + .080), ALTO_LUZ), (s * LUZ_ARRIBA, ALTO_LUZ)]
        piedra(m, p, q if s > 0 else q[::-1], .062, por(CLARA, .98), "piedra", .002, .012, lisa=True)
        x0, x1 = s * LUZ, s * LUZ_ARRIBA       # el pasaje, que se mete en el muro
        m.cara([p(x0, -.02, .05), p(x1, ALTO_LUZ, .05), p(x1, ALTO_LUZ, -.13), p(x0, -.02, -.13)], [uvr("piedra", *e) for e in ((.1, .01), (.7, .01), (.7, .19), (.1, .19))], (-s, 0, 0), por(CLARA, .62))
    a = TRIANGULO + .055                       # el dintel, algo más alto al medio
    piedra(m, p, [(-a, ALTO_LUZ), (a, ALTO_LUZ), (a, z_t - .012), (0, z_t + .010), (-a, z_t - .012)], .078, CLARA, "piedra", .002, .014, lisa=True)
    m.cara([p(-LUZ_ARRIBA, ALTO_LUZ, .07), p(LUZ_ARRIBA, ALTO_LUZ, .07), p(LUZ_ARRIBA, ALTO_LUZ, -.13), p(-LUZ_ARRIBA, ALTO_LUZ, -.13)], [uvr("piedra", *e) for e in ((.1, .01), (.5, .01), (.5, .19), (.1, .19))], -ARRIBA, por(CLARA, .45))
    for s in (-1, 1):                          # los costados y la espalda
        nn, pp = base((s * MEDIO_P, -s * F), (0, s))
        panio(m, pp, 2 * F, -.03, ALTO_P, por(CALIZA, 1.05), .20, .20)
    nn, pp = base((MEDIO_P, F), (-1, 0))
    panio(m, pp, 2 * MEDIO_P, PATIO - .02, ALTO_P, por(CALIZA, 1.05), .24, .20)
    m.cara([pp(MEDIO_P + a, b, .034) for a, b in ((-LUZ, PATIO), (LUZ, PATIO), (LUZ_ARRIBA, ALTO_LUZ + .08), (-LUZ_ARRIBA, ALTO_LUZ + .08))], [uvr("hueco", .1, .05)] * 4, nn)
    for x, f_ in ((-LUZ - .04, .22), (LUZ + .04, .22)):      # las salpicaduras del barro, al pie de las jambas
        m.mancha(p(x, .03, .05), "barro", f_, 0, .95)
    m.cara([V((a * MEDIO_P, b * F, ALTO_P)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("losas", *q) for q in ((.01, .34), (1.05, .34), (1.05, .02), (.01, .02))], ARRIBA, por(SILLAR, .9))
    for x in (-.44, -.30, .02, .33, .46):
        m.mancha(p(x, ALTO_P - .02, .03), "chorro", m.r.uniform(.05, .09), m.r.uniform(.3, .7), .9)


@pieza
def remate_puerta(m):
    """Arriba de la puerta: la fila de cuadros del reino de la sede, su cornisa con la palmeta, y el puesto de los que la defienden, con las piedras listas."""
    n, p = base((0, -.16), (1, 0))
    cuadros(m, (-MEDIO_P - .03, -.206), (1, 0), 2 * MEDIO_P + .06, ALTO_P + .036, 7, .092)
    m.bloque((0, .008, ALTO_P + .036), (2 * MEDIO_P + .05, .39, .080), "piedra", 0, tono=por(CLARA, .92), sin=("z-", "z+", "y-"))
    z = ALTO_P + .076
    m.cara([V((a * (MEDIO_P + .02), b * .18, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("losas", *q) for q in ((.01, .40), (1.05, .40), (1.05, .03), (.01, .03))], ARRIBA, por(SILLAR, .66))
    for i in range(cerca(4, 2)):               # la cornisa de adelante
        w = (2 * MEDIO_P + .12) / cerca(4, 2)
        m.bloque((-MEDIO_P - .06 + w * (i + .5), -.158, z + .018), (w - .003, .120, .038), "piedra", .008, jit=.002, tono=por(CLARA, m.r.uniform(.96, 1.10)), sin=("z-",))
    z += .036
    for i, (x, w, h) in enumerate(((-.445, .15, .13), (-.215, .15, .125), (.215, .15, .13), (.445, .15, .055))):
        almena(m, lambda a, b, c=0.0: V((a, -.118 - c, b)), 0, x, w, z - .004, h, (.92, 1.02, .88, .96)[i], h > .1)
    for s in (-1, 1):                          # las de los costados
        almena(m, lambda a, b, c=0.0, s=s: V((s * (MEDIO_P + .02 + c), a, b)), math.pi / 2, .085, .15, z - .036, .125, .90, True, False)
    palmeta(m, (0, -.185, z), .185, (0, -1, 0))
    for x, y, r in ((-.27, .06, .036), (-.20, .09, .030), (-.225, .045, .032), (-.235, .070, .034), (.10, .10, .030)) if not malla.BAJO else ((-.235, .07, .06),):      # las piedras para tirar
        m.roca((x, y, z - .040 + (.045 if r == .034 else 0)), r, .85, m.r.uniform(.75, .95), reg="roca")


@pieza
def palmeta(m, p, h=.13, mira=(0, -1, 0), tono=1.10):
    """El remate en abanico de la sede, del color del reino, con su pie en rulos."""
    p, n = V(p), V(mira).normalized()
    lat = n.cross(ARRIBA)
    for k in (-3, -2, -1, 0, 1, 2, 3)[::cerca(1, 2)]:
        an = k * .40
        e, g = ARRIBA * math.cos(an) + lat * math.sin(an), lat * math.cos(an) - ARRIBA * math.sin(an)
        L, w = h * (1 - .10 * abs(k)), h * cerca(.105, .19)
        q = [p + e * h * .10, p + e * L * .68 + g * w, p + e * L * .92 + g * w * .6, p + e * L, p + e * L * .92 - g * w * .6, p + e * L * .68 - g * w]
        q = q if not malla.BAJO else [q[0], q[1], q[3], q[5]]
        for s in (1, -1):
            m.cara([r + n * .010 * s for r in q], [uvr("manto", .3 + (r - p).dot(lat), .3 - (r - p).z) for r in q], n * s, terna(tono * (1.06 if k % 2 else .94)))
    m.bloque(p + ARRIBA * h * .06, (h * .72, .046, h * .20), "piedra", 0, math.atan2(-n.x, n.y) + math.pi, tono=CLARA, sin=("z-",))


LEON = [(-.250, .000), (-.178, .000), (-.180, .018), (-.206, .032), (-.196, .058), (-.164, .100), (-.134, .150), (-.098, .182), (-.056, .130), (-.026, .126), (-.026, .150), (-.064, .174), (-.078, .216), (-.066, .256), (-.032, .262),
        (-.028, .290), (-.050, .318), (-.066, .350), (-.094, .344), (-.128, .286), (-.155, .234), (-.206, .166), (-.240, .114), (-.247, .060), (-.236, .026)]


@pieza
def leones(m):
    """Los dos leones de Micenas, parados contra la columna, en piedra dorada sobre el fondo pintado del reino."""
    from mathutils.geometry import tessellate_polygon
    z0, k = ALTO_LUZ + DINTEL + .006, 1.18
    n, p = base((0, -.16), (1, 0))
    fondo, e_ = .010, .030
    q = [(-TRIANGULO + .01, z0), (TRIANGULO - .01, z0), (0, PUNTA)]
    m.cara([p(*e, fondo) for e in q], [uvr("manto", .4 + a, 1.30 - b) for a, b in q], n, (1.05, 1.0, 1.0))
    uv = lambda x, z: uvr("marmol", .28 + x * .7, .03 + (.36 - z) * .8)
    pts = LEON if not malla.BAJO else [LEON[i] for i in (0, 1, 4, 7, 8, 10, 12, 14, 17, 18, 20, 22, 23)]
    tri = tessellate_polygon([[V((x, z, 0)) for x, z in pts]])
    for s in (-1, 1):
        P = lambda x, z, c=0.0: p(-s * x * k, z0 + z * k, fondo + c)
        for a, b, c in tri:
            m.cara([P(*pts[i], e_) for i in (a, b, c)], [uv(*pts[i]) for i in (a, b, c)], n, LEONADO)
        for a, b in zip(pts, pts[1:] + pts[:1]) if not malla.BAJO else ():
            fuera = P(b[1] - a[1], a[0] - b[0]) - P(0, 0)
            m.cara([P(*a, e_), P(*b, e_), P(*b, 0), P(*a, 0)], [uv(*a), uv(*b), uv(b[0], b[1] + .02), uv(a[0], a[1] + .02)], fuera, por(LEONADO, .48))

        def bulto(x, z, rx, rz, alto, giro, t, lados=8):
            """Una loma ovalada: el anca, el hombro, la melena, la cabeza."""
            c, sn = math.cos(giro), math.sin(giro)
            en = lambda a, f, h: (lambda u, w: P(x + u * c - w * sn, z + u * sn + w * c, h))(rx * f * math.cos(a), rz * f * math.sin(a))
            m.grilla(lambda i, j: (en(2 * math.pi * i / lados, (1, .68, 0)[j], e_ + (-.004, alto * .72, alto)[j]), uv(x + .02 * math.cos(i), z + .02 * j), por(t, (.66, 1.0, 1.10)[j])), lados, 2, hacia=n)
        if malla.BAJO:
            bulto(-.092, .298, .040, .050, .024, .3, MELENA, 5)
        else:
            bulto(-.212, .098, .036, .058, .020, -.35, LEONADO)
            bulto(-.116, .206, .032, .050, .018, -.45, LEONADO)
            bulto(-.094, .296, .042, .052, .022, .30, MELENA)
            bulto(-.062, .294, .026, .027, .036, 0, LEONADO)
            bulto(-.040, .280, .013, .012, .040, 0, por(LEONADO, 1.1), 6)
            for x, z in ((-.214, .012), (-.040, .140)):      # las garras
                bulto(x, z, .026, .013, .014, 0, por(LEONADO, 1.06), 6)
            cola = [(-.240, .080), (-.262, .110), (-.272, .070), (-.268, .030)]
            for a, b in zip(cola, cola[1:]):
                m.viga(P(*a, .012), P(*b, .012), .014, .016, arriba=n, reg="marmol", tono=LEONADO, bisel=0, caps=False)
    q = por(MARMOL, .80)                       # el altar de dos cuerpos, y la columna de Micenas, más ancha arriba, con su pedazo de techo
    m.bloque(p(0, z0 + .034, fondo + .016), (.176, .040, .068), "marmol", .006, tono=por(q, .92), sin=("y+", "z-"))
    m.bloque(p(0, z0 + .098, fondo + .012), (.120, .032, .060), "marmol", 0, tono=q, sin=("y+", "z-"))
    m.bloque(p(0, z0 + .136, fondo + .016), (.146, .040, .020), "marmol", .004, tono=por(q, 1.08), sin=("y+",))
    m.tubo(p(0, z0 + .140, fondo + .010), p(0, z0 + .345, fondo + .010), .018, .027, 8, "marmol", por(q, 1.05), caps=(False, False))
    m.bloque(p(0, z0 + .356, fondo + .016), (.076, .044, .026), "marmol", .005, tono=por(q, 1.1), sin=("y+",))
    m.bloque(p(0, z0 + .386, fondo + .012), (.058, .036, .034), "marmol", 0, tono=q, sin=("y+",))


@pieza
def hojas_puerta(m):
    """Las dos hojas de tablas, con su faja del reino y tachas de bronce. La derecha quedó entornada."""
    n, p = base((0, -.16), (1, 0))
    m.cara([p(a, b, -.125) for a, b in ((-LUZ, -.02), (LUZ, -.02), (LUZ_ARRIBA, ALTO_LUZ), (-LUZ_ARRIBA, ALTO_LUZ))], [uvr("hueco", .1, .05)] * 4, n)
    for s, abre in ((-1, 0.0), (1, .42)):
        w = LUZ_ARRIBA + .008
        o = p(s * (w + .012), .025, -.045)
        dd = V((-s * math.cos(abre), math.sin(abre), 0))
        nn = dd.cross(ARRIBA) * (1 if s < 0 else -1)
        t, H = cerca(4, 2), ALTO_LUZ - .03
        for i in range(t):
            c = o + dd * (w * (i + .5) / t)
            m.tabla(c, c + ARRIBA * H, w / t - .003, .024, nn, (1.02, .82, .64))
        for z in (.085, .52):
            m.viga(o + dd * .006 + nn * .018 + ARRIBA * z, o + dd * (w - .008) + nn * .018 + ARRIBA * z, .018, .042, tono=(1.0, .78, .56), bisel=0, caps=False)
        for z in (.215, .280, .345):
            m.viga(o + dd * .006 + nn * .018 + ARRIBA * z, o + dd * (w - .008) + nn * .018 + ARRIBA * z, .016, .062, reg="tabla", tono=m.r.uniform(.95, 1.2), x=1.0, bisel=.08, caps=False, oculta=-nn)
        G_ = Matrix((dd, nn.cross(dd), nn)).transposed()
        for z in (.085, .52) + cerca((.215, .345), ()):
            for i in range(cerca(3, 2)):
                q = o + dd * (w * (i + .5) / cerca(3, 2)) + nn * .026 + ARRIBA * z
                m.torno(q, [(.018, 0), (.001, .014)], 6, "cobre", por(BRONCE, 1.25), giro=G_)
        m.torno(o + dd * (w * .80) + nn * .028 + ARRIBA * .28, [(.034, 0), (.041, .008), (.034, .016), (.026, .008)], cerca(10, 6), "cobre", por(BRONCE, 1.5), giro=G_)
    m.bloque(p(0, .008, .0), (2 * LUZ + .10, .16, .045), "piedra", .010, tono=por(CLARA, .80), jit=.004, sin=("z-",))


# ---------- la torre ----------
ZT = 1.98                                     # hasta dónde llegan las paredes


@pieza
def torre(m):
    """De sillares, con las esquinas labradas y, arriba, el cuarto de las catapultas: dos ventanas por lado."""
    w = LADO_T
    for k, (o, d, L) in enumerate(O.lados(w, w)):
        n, p = base(o, d)
        z0 = PATIO - .02 if k in (0, 3) else -.03
        hiladas(m, o, d, L, z0, 1.40)
        hiladas(m, o, d, L, 1.40, ZT, por(SILLAR, 1.03))
        O.cordon(m, o - d * .015, d, L + .03, 1.375, .030, .046, 3, 1.22)
        cuadros(m, o, d, L, ZT - .065, 4, .088, .012)
        for x in (.045, .37) if k != 2 else (.21,):      # las ventanas
            ventana_torre(m, p, d, n, x, 1.50, .245, .235, k)
        if k in (0, 1):
            for z in (.80,) if k else (1.08, .62):
                O.aspillera(m, o, d, L * (.5 if z > .7 else .30), z, .14, .026)
        r = random.Random(k)
        for _ in range(cerca(6, 0) if k in (0, 3) else 0):      # los salientes de donde se agarraba cada bloque para subirlo, que nadie llegó a rebajar
            x, z = r.uniform(.16, L - .16), r.choice((.40, .51, .72, .83, .94, 1.15, 1.26))
            m.bloque(p(x, z, .006), (.034, .022, .024), "piedra", 0, math.atan2(d.y, d.x), tono=por(CLARA, .95), sin=("y+",))
        for x in (.12, .40, .56):
            m.mancha(p(x, 1.35, .01), "chorro", m.r.uniform(.05, .09), m.r.uniform(.4, .8), .9)
    for sx, sy, d in ((-1, -1, (0, -1)), (1, -1, (1, 0)), (1, 1, (0, 1)), (-1, 1, (-1, 0))):
        esquinero(m, (sx * w / 2, sy * w / 2), d, PATIO - .02 if (sx, sy) == (-1, -1) else -.02, 1.35, por(CLARA, 1.04), a=(.150, .095), alto=(.12, .19), bisel=0 if sx + sy > 1 else .010)


def ventana_torre(m, p, d, n, x, z, w, h, k):
    """El hueco con su marco, y el postigo colgado de arriba, abierto con un palo: desde lejos son chapas del color del reino."""
    g = math.atan2(d.y, d.x)
    m.cara([p(x, z, .004), p(x + w, z, .004), p(x + w, z + h, .004), p(x, z + h, .004)], [uvr("hueco", .1, .05)] * 4, n)
    m.bloque(p(x + w / 2, z - .018, .012), (w + .05, .050, .036), "piedra", .006, g, tono=CLARA, sin=("y+",))
    for q in (x - .012, x + w + .012) if not malla.BAJO else ():
        m.bloque(p(q, z + h / 2, .008), (.026, .034, h), "piedra", 0, g, tono=por(CLARA, .98), sin=("y+", "z-", "z+"))
    abre = (.80, .95, .62, .88)[(k * 2 + (x > .2)) % 4]
    a = p(x + w / 2, z + h + .004, .020)       # la bisagra
    baja = (n * math.sin(abre) - ARRIBA * math.cos(abre))
    fuera = (n * math.cos(abre) + ARRIBA * math.sin(abre))
    H, t = h * .92, cerca(3, 1)
    for i in range(t):
        e = d * (w * ((i + .5) / t - .5))
        m.viga(a + e, a + e + baja * H, w / t - .003, .018, arriba=fuera, reg="tabla", tono=m.r.uniform(.95, 1.2), x=1.0, bisel=0)
    if not malla.BAJO:
        for s in (.22, .78):
            q = a + baja * H * s + fuera * .012
            m.viga(q - d * w * .48, q + d * w * .48, .020, .010, arriba=fuera, tono=(.9, .7, .5), bisel=0, caps=False, oculta=-fuera)
        q = a + baja * H * .93
        m.tubo(q, p(x + w / 2, z + .012, .012), .008, .008, 4, tono=FRESNO, caps=(False, False))


@pieza
def techo_torre(m):
    """Del color del reino: es lo más alto y lo primero que se ve. De teja cruda, que es naranja, parecía el fuerte de otro."""
    a, pend = LADO_T / 2 + .085, .52
    q = [V((x * a, y * a, ZT + .015 - pend * .085)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    aguas_del_reino(m, q, [V((0, 0, ZT + .015 + pend * LADO_T / 2))] * 4, .034, .008, 21.0, .034, .026)


@pieza
def remates_torre(m):
    for s, t in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        c = LADO_T / 2 + .055
        palmeta(m, (s * c, t * c, ZT + .012), .135, (s * .7, t, 0) if t < 0 else (s, t, 0))


@pieza
def mastil(m, z0):
    """El asta sale por la punta del techo, con su remate de bronce. Devuelve de dónde cuelga la tela."""
    h = 3.36
    m.tubo((0, 0, z0 - .25), (0, 0, h), .024, .016, 7, tono=por(FRESNO, .95), segs=2, combado=.004, caps=(False, False))
    m.torno((0, 0, z0 - .035), [(.075, 0), (.062, .030), (.040, .045), (.036, .080), (.026, .085)], 9, "cobre", BRONCE)
    m.torno((0, 0, h - .01), [(.017, 0), (.034, .012), (.020, .030), (.013, .045), (.036, .080), (.022, .120), (.001, .165)], 8, "cobre", por(BRONCE, 1.35))
    return m.M @ V((0, 0, h - .28))


@pieza
def peplo(m):
    """El manto tejido que se colgaba entero en la fiesta de Atenea: del reino, con su greca abajo y las orillas de lino."""
    o, d = V((-LADO_T / 2, -LADO_T / 2, 0)), V((1, 0, 0))
    n, p = base(o, d)
    x0, w, za, zb = .165, .33, 1.335, .60
    nu, nv, fase = cerca(8, 4), cerca(9, 3), m.r.uniform(0, 6)

    def f(i, j, c=0.0):
        s, t = i / nu, j / nv
        e = .014 * math.sin(fase + s * 11 + t * 2) * (.35 + t) + .012 * t
        return p(x0 + w * s, za + (zb - za) * t - .020 * math.sin(math.pi * s) * t * .6, .046 + e + c), e
    m.grilla(lambda i, j: (f(i, j)[0], uvr("manto", .2 + .74 * j / nv, .05 + w * i / nu), terna(1.12 + 7 * f(i, j)[1])), nu, nv, hacia=n)
    q = lambda s, t, c=.004: (lambda a, b: f(int(s * nu), int(t * nv))[0].lerp(f(min(nu, int(s * nu) + 1), int(t * nv))[0], a).lerp(f(int(s * nu), min(nv, int(t * nv) + 1))[0].lerp(f(min(nu, int(s * nu) + 1), min(nv, int(t * nv) + 1))[0], a), b) + n * c)(s * nu % 1, t * nv % 1)
    for i in range(nu):                        # la greca y el ruedo de lino
        a, b = i / nu, (i + 1) / nu - 1e-6
        for t0, t1, reg, v0, v1 in ((.80, .905, "guarda", .008, .135), (.955, .99999, "lona", .1, .13), (.70, .725, "lona", .1, .12)):
            m.cara([q(a, t0), q(b, t0), q(b, t1), q(a, t1)], [uvr(reg, .3 + w * a, v0), uvr(reg, .3 + w * b, v0), uvr(reg, .3 + w * b, v1), uvr(reg, .3 + w * a, v1)], n, (1.05, 1.02, .96))
    m.tubo(p(x0 - .03, za + .006, .052), p(x0 + w + .03, za + .006, .052), .013, .013, 6, tono=FRESNO)
    for x in (x0 - .03, x0 + w + .03):
        m.torno(p(x, za + .006, .052) - ARRIBA * .014, [(.004, 0), (.022, .010), (.022, .020), (.004, .030)], 7, "cobre", por(BRONCE, 1.3))


# ---------- el templo ----------
W_S, F_S, ALTO_COL = .80, .98, .60            # la fila de columnas: ancho y fondo, y su alto


@pieza
def templo(m):
    """El de la sede, en chico: tres gradas, columnas panzonas todo alrededor, la fila de cuadros y el frontón del reino con sus figuras."""
    z0 = PATIO
    for k in range(3):
        e = .20 - .075 * k
        a, b, h = W_S + e, F_S + e, .042
        z = z0 - .02 + h * k
        k1, k2 = cerca(4, 1), cerca(3, 1)
        for i in range(k1):
            for s in (-1, 1):
                m.bloque((-a / 2 + a * (i + .5) / k1, s * (b / 2 - .07), z + h / 2), (a / k1 - .003, .14, h), "piedra", .007 if s < 0 else 0, jit=.0025, tono=por(CLARA, m.r.uniform(.90, 1.08)), sin=("z-", "y+" if s < 0 else "y-"))
        for i in range(k2):
            for s in (-1, 1):
                m.bloque((s * (a / 2 - .07), -b / 2 + .14 + (b - .28) * (i + .5) / k2, z + h / 2), (.14, (b - .28) / k2 - .003, h), "piedra", 0, jit=.0025, tono=por(CLARA, m.r.uniform(.88, 1.06)), sin=("z-", "x+" if s < 0 else "x-"))
    ze = z0 - .02 + .126                       # el piso de las columnas
    m.cara([V((a * W_S / 2, b * F_S / 2, ze - .002)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("losas", *q) for q in ((.01, .42), (.85, .42), (.85, .01), (.01, .01))], ARRIBA, por(SILLAR, .92))
    zc = ze + ALTO_COL
    r = .046
    lugares = [(-W_S / 2 + .055 + (W_S - .11) * i / 3, -F_S / 2 + .055, True) for i in range(4)]
    lugares += [(s * (W_S / 2 - .055), -F_S / 2 + .055 + (F_S - .11) * j / 3, s > 0 and j == 1) for s in (-1, 1) for j in range(1, 4)]
    for x, y, est in lugares:
        G.columna(m, (x, y, ze), r * m.r.uniform(.97, 1.03), ALTO_COL, por(MARMOL, m.r.uniform(.86, .95)), acanalada=est)
        m.torno((x, y, ze), [(r * 1.13, 0), (r * 1.13, .035), (r * 1.07, .035)], 12, "manto", 1.1) if est and not malla.BAJO else None      # el pie, pintado
    a, y0, y1 = .235, -F_S / 2 + .24, F_S / 2 - .14      # la sala de adentro
    for o, d, L in (((-a, y0), (1, 0), 2 * a), ((a, y0), (0, 1), y1 - y0), ((a, y1), (-1, 0), 2 * a), ((-a, y1), (0, -1), y1 - y0)):
        n, p = base(o, d)
        m.cara([p(0, ze), p(L, ze), p(L, zc), p(0, zc)], [uvr("cal", *q) for q in ((1, .66), (1 + L, .66), (1 + L, .06), (1, .06))], n, por(G.SOMBRA, .92))
    n, p = base((-a, y0), (1, 0))
    m.cara([p(q, z, .004) for q, z in ((a - .095, ze), (a + .095, ze), (a + .085, ze + .47), (a - .085, ze + .47))], [uvr("hueco", .1, .05)] * 4, n)
    for s in (-1, 1):
        m.viga(p(a + s * .105, ze, .012), p(a + s * .095, ze + .47, .012), .030, .024, arriba=n, reg="piedra", tono=CLARA, bisel=0, caps=False)
    m.viga(p(a - .135, ze + .488, .014), p(a + .135, ze + .488, .014), .030, .038, reg="piedra", tono=por(CLARA, 1.05), bisel=0)
    # el entablamento: la viga lisa y la fila de cuadros, por los cuatro lados
    w2, f2 = W_S - .02, F_S - .02
    m.cara([V((x * w2 / 2, y * f2 / 2, zc)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA, (.9, .9, .9))
    for k, (o, d, L) in enumerate(O.lados(w2, f2)):
        n, p = base(o, d)
        g = math.atan2(d.y, d.x)
        j = cerca(3, 1)
        for i in range(j):
            m.bloque(p(L * (i + .5) / j, zc + .030, -.03), (L / j - .002, .085, .060), "piedra", .006 if k < 2 else 0, g, jit=.001, tono=por(CLARA, m.r.uniform(1.0, 1.10)), sin=("y+", "z+"))
        cuadros(m, o, d, L, zc + .102, 6 if k % 2 == 0 else 7, .092, .004)
    return zc + .148


@pieza
def techo_templo(m, z):
    """Las dos aguas de teja, el frontón y las palmetas."""
    w, f = W_S + .01, F_S + .01
    pend, y0 = .47, -f / 2
    G.alas(m, [(0, y0), (0, -y0)], w, z, pend, fuera=.075, dentro=.075, vuela=.055, tono=G.TOSTADA, sem=31.0)
    H = pend * w / 2
    for s in (-1, 1):                          # el frontón de adelante y el de atrás
        n, y = V((0, s, 0)), s * f / 2
        q = [V((a * w * .435, y + s * .010, z + .012 + b * H * .86)) for a, b in ((-1, 0), (1, 0), (0, 1))]
        m.cara(q, [uvr("manto", .5 + p.x, .45 - (p.z - z)) for p in q], n, (1.12, 1.1, 1.1))
        for k in (-1, 1):                      # la moldura inclinada, con su greca
            a, b, e = V((k * (w / 2 + .075), y + s * .062, z - pend * .075 + .002)), V((0, y + s * .062, z + H + .002)), ARRIBA * .056
            m.cara([a, b, b + e, a + e], [uvr("guarda", *p) for p in ((.2, .135), (.2 + (b - a).length, .135), (.2 + (b - a).length, .008), (.2, .008))], n, (1.18, 1.15, 1.08))
        m.bloque((0, y + s * .020, z + .000), (w + .10, .085, .030), "piedra", .006, tono=por(CLARA, 1.10), sin=("y-" if s > 0 else "y+",))
        palmeta(m, (0, y + s * .040, z + H + .055), .155, (0, s, 0))
        for k in (-1, 1):
            palmeta(m, (k * (w / 2 + .045), y + s * .040, z - pend * .045 + .035), .115, (0, s, 0))
    # las figuras talladas de la lámina: una de pie al medio, con su lanza y su escudo; dos que se le arriman y dos caídas en las puntas
    k = 0 if malla.BAJO else 1
    for x, h, cae in ((0, .172, 0), (-.105, .120, .22), (.105, .120, -.22), (-.215, .098, 1.05), (.215, .098, -1.05)):
        e = V((math.sin(cae), 0, math.cos(cae)))
        b = V((x - math.sin(cae) * h * .35, y0 - .014, z + .018))
        R, a = giro_a(e), h * .15
        m.torno(b, [(a * 1.25, 0), (a * .95, h * .30), (a * .62, h * .48), (a * 1.05, h * .70), (a * .40, h * .78), (a * .60, h * .86), (a * .55, h * .95), (.001, h)] if k else [(a * 1.2, 0), (a * .7, h * .5), (a, h * .72), (.001, h)], 7, "marmol", por(MARMOL, 1.10), giro=R)
        for s in (-1, 1) if k else ():         # los brazos
            q = b + e * h * .68
            m.viga(q, q + V((s * h * .26, -.004, -h * .10 if cae else h * (.10 if s > 0 else -.20))), a * .55, a * .55, reg="marmol", tono=por(MARMOL, 1.05), bisel=0, caps=False)
    if k:
        m.torno((-.038, y0 - .034, z + .092), [(.024, 0), (.018, .006), (.001, .009)], 8, "cobre", por(BRONCE, 1.5), giro=giro_a((0, -1, 0)))
        m.viga((.045, y0 - .030, z + .020), (.045, y0 - .030, z + .190), .006, .006, reg="cobre", tono=por(BRONCE, 1.4), bisel=0, caps=False)


# ---------- el pabellón del altar ----------
@contextlib.contextmanager
def tejas_del_reino():
    """Mientras dura, las tejas de partes.py leen la tela lisa, que se tiñe entera. Pintar encima de la franja «teja», que es naranja, da lila en un reino azul."""
    G.uvr = lambda reg, u, v: uvr("manto", .02 + min(u, 5.0) * .55, .02 + min(v, .66))
    try:
        yield
    finally:
        G.uvr = uvr


def aguas_del_reino(m, b, t, esp, hund, sem, r, alto):
    """Cuatro aguas de teja pintada, del alero b a la boca (o la punta) t. Las canales van más oscuras, para que se sigan viendo las tejas."""
    with tejas_del_reino():
        for i in range(4):
            k, W = len(m.C), (b[(i + 1) % 4] - b[i]).length
            G.aguada(m, b[i], b[(i + 1) % 4], t[i], t[(i + 1) % 4], 1.12, esp, hund, sem + i)
            canales = (max(1, round(W / .5)) + 1) * 2 if malla.BAJO else (max(2, round(W / .16)) + 1) * 4      # los primeros vértices que pone aguada()
            m.C[k:k + canales] = [por(q, .50) for q in m.C[k:k + canales]]
            G.cobijera(m, [t[i] + ARRIBA * alto, b[i] + ARRIBA * alto], r, 1.20)


@pieza
def pabellon(m):
    """Cuatro pilares blancos y un techo de teja pintada del reino, con el agujero por donde sale el humo del altar. Devuelve de dónde sale."""
    a, z = .195, PATIO + .47
    m.bloque((0, 0, PATIO + .012), (.56, .56, .050), "piedra", .010, tono=por(CLARA, .92), sin=("z-",))
    for x in (-a, a):
        for y in (-a, a):
            m.bloque((x, y, (PATIO + .03 + z - .06) / 2), (.070, .070, z - PATIO - .09), "marmol", 0, tono=por(MARMOL, m.r.uniform(.92, 1.02)), sin=("z-", "z+"))
            m.bloque((x, y, z - .045), (.100, .100, .034), "marmol", 0, tono=por(MARMOL, 1.05))
    for o, d, L in O.lados(2 * a + .07, 2 * a + .07):
        n, p = base(o, d)
        m.bloque(p(L / 2, z, -.030), (L, .062, .058), "piedra", 0, math.atan2(d.y, d.x), tono=por(CLARA, 1.06), sin=("y+",) if malla.BAJO else ())
    A, B, zb, zt = .315, .085, z + .015, z + .185
    q = lambda s, h, e=0.0: [V((x * s, y * s, h + e)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b, t = q(A, zb), q(B, zt)
    aguas_del_reino(m, b, t, .030, .004, 41.0, .032, .024)
    for o, d, L in O.lados(2 * B + .03, 2 * B + .03):      # el brocal blanco de la boca
        n, p = base(o, d)
        m.bloque(p(L / 2, zt + .030, -.014), (L, .032, .060), "marmol", .006, math.atan2(d.y, d.x), tono=MARMOL)
    for s, tt in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        palmeta(m, (s * (A - .02), tt * (A - .02), zb + .020), .10, (s * .8, tt, 0))
    m.torno((0, 0, PATIO + .035), [(.105, 0), (.098, .020), (.080, .035), (.078, .20), (.105, .225), (.105, .250), (.070, .250), (.060, .225), (.001, .222)], 12, "marmol", (1.05, 1.0, .92))
    m.cara([V((math.cos(i * 1.0472) * .072, math.sin(i * 1.0472) * .072, PATIO + .272)) for i in range(6)], [uvr("brasa", .19 + math.cos(i * 1.0472) * .1, .12 + math.sin(i * 1.0472) * .1) for i in range(6)], ARRIBA, (1.3, 1.2, 1.1))
    m.mancha((0, 0, zt + .05), "hollin", .13, 0, .9)
    return m.M @ V((0, 0, zt + .02))


# ---------- las armas ----------
@pieza
def cinta(m, p, eje, r, largo=.30, ancho=.062, k=2, hacia=(0, -1, 0)):
    """La cinta de la victoria (tainia), del color del reino, atada debajo del hierro: tres vueltas, y las puntas que cuelgan."""
    p, eje = V(p), V(eje).normalized()
    R = giro_a(eje)
    m.torno(p - eje * .045, [(r, 0), (r + .020, .012), (r + .016, .034), (r + .024, .050), (r + .018, .074), (r, .090)], cerca(8, 6), "manto", 1.0, giro=R)
    f = V(hacia) - eje * eje.dot(V(hacia))
    f.normalize()
    lat = eje.cross(f)
    for q in range(k):
        s = (-1, 1, .1)[q % 3]
        L, fase = largo * m.r.uniform(.82, 1.15), m.r.uniform(0, 6)
        nv = cerca(6, 3)

        def g(i, j, c):
            t = j / nv
            o = p + f * (r + .014 + .040 * math.sin(math.pi * t * .8) + .012 * math.sin(fase + t * 7)) + lat * (s * (.012 + .085 * t) + .014 * math.sin(fase + 2 + t * 6))
            return o - ARRIBA * (L * t + .015) + lat * (ancho * (i - .5) * (.7 + .5 * t)) + f * (.004 * i + c), uvr("manto", .3 + q * .4 + L * t, .1 + ancho * i), terna(1.15 + .22 * math.sin(fase + t * 7))
        for sg in (1, -1):
            m.grilla(lambda i, j: g(i, j, .002 * sg), 1, nv, hacia=f * sg)


@pieza
def hoja(m, c, eje, frente, largo, izq, der, esp, reg="acero", tono=ACERO, tramos=9, lomo=0.0):
    """Una hoja con nervio al medio y filo a los dos lados. izq y der = [(parte del largo, medio ancho)]; lomo = grueso del lado que no corta."""
    c, eje = V(c), V(eje).normalized()
    a = V(frente) - eje * eje.dot(V(frente))
    a.normalize()
    n = eje.cross(a)

    def curva(q, s):
        k = 0
        while k < len(q) - 2 and s > q[k + 1][0]:
            k += 1
        (s0, w0), (s1, w1) = q[k], q[k + 1]
        t = min(1, max(0, (s - s0) / (s1 - s0)))
        t = t * .5 + t * t * (3 - 2 * t) * .5
        return w0 + (w1 - w0) * t
    tr = cerca(tramos, max(4, tramos // 2))
    vm, an = REG[reg][3] / PX, REG[reg][2] / PX - .02
    lu = min(largo, an)
    u0 = m.r.uniform(.01, an - lu + .011)
    t = terna(tono)
    for i in range(tr):
        s0, s1 = i / tr, (i + 1) / tr
        g = m.r.uniform(.94, 1.06)
        for q, sa, w_ in ((izq, -1, 1), (der, 1, 1)):
            (w0, w1) = curva(q, s0), curva(q, s1)
            med = [(curva(der, s) - curva(izq, s)) * .5 for s in (s0, s1)]
            e0, e1 = esp * (1 - .55 * s0), esp * (1 - .55 * s1) * (1 if i < tr - 1 else .15)
            for sn in (-1, 1):
                p = [c + eje * largo * s0 + a * med[0] + n * sn * e0, c + eje * largo * s0 + a * sa * w0 + n * sn * lomo * (sa < 0), c + eje * largo * s1 + a * sa * w1 + n * sn * lomo * (sa < 0), c + eje * largo * s1 + a * med[1] + n * sn * e1]
                uv = [uvr(reg, u0 + lu * s, vm * v) for s, v in ((s0, .5), (s0, .5 + sa * .47), (s1, .5 + sa * .47), (s1, .5))]
                m.cara(p, uv, n * sn + a * sa * .25, [por(t, .86 * g), por(t, 1.16 * g), por(t, 1.16 * g), por(t, .86 * g)])
            if lomo and sa < 0:
                p = [c + eje * largo * s + a * sa * w + n * sn * lomo for s, w, sn in ((s0, w0, -1), (s1, w1, -1), (s1, w1, 1), (s0, w0, 1))]
                m.cara(p, [uvr(reg, u0 + lu * s0, .02)] * 4, a * sa, por(t, .9))


@pieza
def asta(m, p, alto, r, inclina, regaton=True):
    """Fresno apenas pulido. El regatón es la punta de bronce de abajo: por ahí se clavaba la lanza en tierra."""
    p, e = V(p), V((*inclina, 1))
    top, eje = p + e * alto, e.normalized()
    z0 = .30 if regaton else -.02
    m.tubo(p + e * z0, top, r * 1.10, r * .84, 8, segs=2, combado=.010, tono=por(FRESNO, m.r.uniform(.86, 1.10)), caps=(False, False))
    if regaton:
        R = giro_a(eje)
        m.torno(p + e * .27, [(r * 1.1, 0), (r * 1.65, .012), (r * 1.5, .040), (r * 1.7, .052), (r * 1.1, .075)], 8, "cobre", por(BRONCE, 1.2), giro=R)
        m.torno(p + e * -.03, [(.004, 0), (r * 1.35, .22), (r * 1.25, .31)], 4, "cobre", por(BRONCE, 1.1), giro=R, fase=.6)
    if not malla.BAJO:                         # la empuñadura, de cuero
        m.tubo(p + e * alto * .47, p + e * (alto * .47 + .16), r + .006, r + .005, 8, "pellejo", (.56, .43, .34), caps=(False, False))
    return top, eje


@pieza
def dory(m, p, alto, largo, ancho, inclina, giro):
    """La lanza del hoplita: hoja ancha con nervio, cubo de hierro y la cinta."""
    r = .038
    top, eje = asta(m, p, alto, r, inclina)
    m.torno(top - eje * .10, [(r * .92, 0), (r * 1.40, .014), (r * 1.30, .050), (r * 1.05, .075), (r * .70, .19)], 8, "hierro", 1.45, giro=giro_a(eje))
    q = [(0, .16), (.10, .34), (.26, .50), (.45, .46), (.75, .22), (1, 0)]
    q = [(s, w * ancho) for s, w in q]
    hoja(m, top + eje * .04, eje, (math.cos(giro), math.sin(giro), 0), largo, q, q, ancho * .13, tramos=7)
    cinta(m, top - eje * .15, eje, r, .30, .060, 2)


@pieza
def labrys(m, p, alto, medio, inclina, giro, k=1.0):
    """El hacha de dos filos de los palacios de Creta: la cintura fina y las dos hojas que se abren en abanico. De acero, como el hacha doble del fuerte
    original: en bronce, de lejos parecía de madera."""
    r = .046 * k
    top, eje = asta(m, p, alto, r, inclina, False)
    a = V((math.cos(giro), math.sin(giro), 0))
    a = (a - eje * eje.dot(a)).normalized()
    n, c = eje.cross(a), top - eje * medio * .95
    ks, vm = cerca(8, 5), REG["acero"][3] / PX
    H, Wd = medio, medio * 1.15
    t = terna(ACERO)
    uv = lambda x, z: uvr("acero", .56 + z * .9, vm * (.5 + .47 * min(1, abs(x) / Wd)))
    for sa in (-1, 1):
        filas = []
        for i in range(ks + 1):
            s = 2 * i / ks - 1
            filas.append([(.030 * k, .20 * H * s, .030 * k), (Wd * .36, .27 * H * s + .04 * H * s ** 3, .024 * k), (Wd * .82, H * (.66 * s + .06 * s ** 3), .015 * k), (Wd * (1 - .13 * s * s), H * (.93 * s + .07 * s ** 3), 0)])
        P = lambda q, sn: c + a * (sa * q[0]) + eje * q[1] + n * (sn * q[2])
        for f, g in zip(filas, filas[1:]):
            for j in range(3):
                tt = por(t, (1.05, .84, 1.30)[j])
                for sn in (-1, 1):
                    m.cara([P(f[j], sn), P(f[j + 1], sn), P(g[j + 1], sn), P(g[j], sn)], [uv(*e[:2]) for e in (f[j], f[j + 1], g[j + 1], g[j])], n * sn + a * sa * (.1 if j < 2 else .5), tt)
        for f, s in ((filas[0], -1), (filas[-1], 1)):      # los cantos de arriba y de abajo
            for j in range(3):
                q = [P(f[j], 1), P(f[j], -1), P(f[j + 1], -1), P(f[j + 1], 1)]
                m.cara(q[:3] if j == 2 else q, [uv(.1, .1)] * (3 if j == 2 else 4), eje * s, por(t, .80))
    R = giro_a(eje)
    m.torno(c - eje * .22 * H, [(r * 1.0, 0), (r * 1.45, .015), (r * 1.45, .44 * H - .015), (r, .44 * H)], 9, "cobre", por(BRONCE, 1.05), giro=R)
    m.torno(top - eje * .01, [(r * .85, 0), (r * 1.30, .012), (r * 1.10, .035), (r * .55, .060), (r * .85, .085), (.001, .115)], 8, "cobre", por(BRONCE, 1.3), giro=R)
    cinta(m, c - eje * (.22 * H + .10), eje, r, .38 * k, .085 * k, 3)


@pieza
def empunadura(m, p, eje, a, L, r):
    """Puño de hueso con sus anillos, y el pomo. p = el medio de la guarda; baja contra el eje."""
    R = giro_a(eje)
    m.torno(p - eje * L, [(.012, 0), (r * 1.9, .020), (r * 2.05, .050), (r * 1.5, .082), (r * .95, .095), (r * 1.25, L * .52), (r * .95, L - .03), (r * 1.3, L)], 9, "lienzo", (.98, .86, .66), giro=R)
    for z in (.30, .50, .70):
        m.torno(p - eje * L * z, [(r * 1.12, 0), (r * 1.38, .006), (r * 1.38, .018), (r * 1.12, .024)], 8, "cobre", por(BRONCE, 1.2), giro=R) if not malla.BAJO else None


@pieza
def xiphos(m, p, alto, inclina, giro):
    """La espada recta, ancha cerca de la punta. Está parada sobre el pomo. alto = todo."""
    p, eje = V(p), V((*inclina, 1)).normalized()
    a = V((math.cos(giro), math.sin(giro), 0))
    a = (a - eje * eje.dot(a)).normalized()
    g = p + eje * .52
    empunadura(m, g, eje, a, .50, .034)
    G_ = Matrix((a, eje.cross(a), eje)).transposed().to_4x4()
    m.bloque(g + eje * .022, (.34, .075, .060), "bronce", .014, base=G_, tono=BATIDO)
    m.bloque(g + eje * .070, (.21, .065, .050), "bronce", .012, base=G_, tono=por(BATIDO, .88))
    q = [(0, .078), (.22, .066), (.45, .078), (.68, .105), (.80, .098), (.92, .050), (1, 0)]
    hoja(m, g + eje * .085, eje, a, alto - .60, q, q, .024, tramos=10)


@pieza
def kopis(m, p, alto, inclina, giro):
    """La espada curva de un solo filo, que pesa en la punta; el puño se cierra en cabeza de pájaro."""
    p, eje = V(p), V((*inclina, 1)).normalized()
    a = V((math.cos(giro), math.sin(giro), 0))
    a = (a - eje * eje.dot(a)).normalized()
    g = p + eje * .42
    empunadura(m, g, eje, a, .40, .032)
    G_ = Matrix((a, eje.cross(a), eje)).transposed().to_4x4()
    m.bloque(g + eje * .020, (.18, .070, .050), "bronce", .012, base=G_, tono=BATIDO)
    lomo = [(0, .055), (.25, .075), (.50, .040), (.75, -.035), (1, -.150)]
    filo = [(0, .055), (.25, .045), (.50, .125), (.70, .205), (.86, .215), (1, .152)]
    hoja(m, g + eje * .040, eje, a, alto - .46, lomo, filo, .022, tramos=10, lomo=.010)


# (cuál, sobre el muro del oeste desde la esquina del noroeste, alto, medidas del hierro, cuánto se inclina al este y al norte, hacia dónde mira la hoja)
# De acá sale que se lean de lejos: el hacha queda sola arriba, las lanzas se abren al este y las dos espadas al oeste, sin taparse
ARMAS = [("dory", .14, 2.46, (.66, .22), .070, .03, -.1), ("labrys", .42, 2.56, (.43,), .034, .01, .05), ("dory", .74, 1.62, (.60, .205), .160, .0, .1), ("xiphos", 1.02, 2.20, (), -.070, .0, -.05), ("dory", 1.34, 1.46, (.56, .19), .120, -.01, -.1),
         ("kopis", 1.62, 1.74, (), -.255, -.01, .12), ("dory", 1.92, 1.20, (.48, .17), .030, -.02, 0)]


@pieza
def armas(m):
    """El manojo de armas gigantes del oeste, más altas que la torre, atadas a dos varas que se agarran del muro."""
    n, p = base(NO, (SO[0] - NO[0], SO[1] - NO[1]))
    pies = []
    for cual, s, h, med, ix, iy, g in ARMAS:
        q, inc = p(s, 0, TALUD + .115), (ix, iy)
        if cual == "dory":
            dory(m, q, h, *med, inc, g)
        elif cual == "labrys":
            labrys(m, q, h, *med, inc, g)
        else:
            (xiphos if cual == "xiphos" else kopis)(m, q + ARRIBA * .045, h, inc, g)
            m.bloque(q + ARRIBA * .015, (.17, .15, .060), "piedra", .012, m.r.uniform(-.4, .4), jit=.008, tono=por(CLARA, .82), sin=("z-",))
        pies.append((q, V((ix, iy, 1))))
    for z in (.44, 1.02):
        for (u, e), (v, f) in zip(pies, pies[1:]):
            u, v = u + e * z - n * .058, v + f * z - n * .058
            s = (v - u) * .09
            m.tubo(u - s + ARRIBA * m.r.uniform(-.02, .02), v + s + ARRIBA * m.r.uniform(-.02, .02), .024, .021, 6, tono=m.r.uniform(.95, 1.3))
        for u, e in pies:
            for j in range(cerca(2, 1)):
                m.torno(u + e * (z - .035 + .038 * j) - n * .018, [(.054, 0), (.070, .016), (.054, .036)] if not malla.BAJO else [(.056, 0), (.070, .03), (.056, .07)], 8, "cuerda", m.r.uniform(.85, 1.1), giro=giro_a(e))
    for s in (.28, 1.20, 1.78):                # los puntales de la vara de abajo, metidos en la junta del muro
        m.viga(p(s, .455, -.02), p(s, .44, TALUD + .085), .044, .044, tono=.9)
    for u, e in pies:
        if m.r.random() < .75:
            m.roca(u + V((m.r.uniform(-.06, .03), m.r.choice((-.06, .05)), .004)), m.r.uniform(.026, .044), m.r.uniform(.55, .8), .8)


@pieza
def paños_muro(m):
    """La faja del reino que en el dibujo del mapa corre al pie de las armas."""
    n, p = base(NO, (SO[0] - NO[0], SO[1] - NO[1]))
    d = V((SO[0] - NO[0], SO[1] - NO[1], 0)).normalized()
    for a, b in ((.24, .58), (.66, .98), (1.10, 1.46), (1.54, 1.86)):
        O.colgadura(m, p((a + b) / 2, .565, .082), d, b - a, m.r.uniform(.34, .42), n=n, rota=.10, vara=True, dorso=False, tono=1.10)


# ---------- el escudo ----------
def _gota(x, y, an, L, w, punta=.5):
    """Una pluma: un huso de seis lados que nace en (x, y) y va hacia an (0 = para arriba, + a la derecha). punta = dónde es más ancha."""
    s, c = math.sin(an), math.cos(an)
    return [(x + s * f * L + c * k * w, y + c * f * L - s * k * w) for f, k in ((0, .35), (punta, 1), (.92, .55), (1, 0), (.92, -.55), (punta, -1), (0, -.35))]


def fenix():
    """El de la bandera, con las alas levantadas: [(contorno, tono)], con el medio del escudo en el 0 y el borde en 1."""
    r = []
    for s in (-1, 1):
        for k in range(6):                     # las plumas largas del ala, de adentro hacia afuera
            a = (2.72, 2.42, 2.12, 1.80, 1.45, 1.10)[k]
            x, y = (.17, .27, .36, .45, .53, .58)[k], (.17, .21, .26, .32, .39, .47)[k]
            r.append((_gota(s * x, y, s * a, (.36, .41, .43, .41, .37, .32)[k], .058, .55), .94))
        for k in range(5):                     # el borde del ala
            x, y, a = ((.10, .16, .95), (.22, .22, .98), (.33, .28, .95), (.43, .35, .80), (.52, .44, .55))[k]
            r.append((_gota(s * x, y, s * a, .20, .062, .5), 1.10))
        for k in range(2):                     # la cola, con el ojo en la punta
            a = math.pi - s * (.30 + .30 * k)
            r.append((_gota(s * .035, -.16, a, .60 - .06 * k, .052, .82), 1.0))
    r.append((_gota(0, -.16, math.pi, .66, .056, .84), 1.05))
    r.append((_gota(0, -.26, 0, .56, .125, .45), 1.04))      # el cuerpo
    r.append((_gota(.0, .22, -.10, .30, .055, .30), 1.06))   # el cuello
    r.append((_gota(.01, .47, -.55, .13, .052, .45), 1.12))  # la cabeza
    r.append((_gota(-.055, .555, -1.75, .10, .020, .25), .90))      # el pico
    for a in (.10, .55, 1.0):
        r.append((_gota(.0, .555, a, .13, .018, .7), 1.05))  # la cresta
    return r


@pieza
def aspis(m, c, n, R, grande=False, tono=1.0):
    """El escudo redondo del hoplita: un cuenco hondo, con el borde ancho y plano de bronce. n = para dónde mira."""
    c, n = V(c), V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    B, k = Matrix((a, b, n)).transposed(), cerca(36 if grande else 14, 18 if grande else 8)
    hondo = lambda q: R * .25 * (1 - q ** 2.6)             # la panza del cuenco, por q = lejos del medio (1 = donde arranca el borde)
    re = R * .84
    vm = REG["bronce"][3] / PX
    P = lambda an, r, z: c + a * (math.cos(an) * r) + b * (math.sin(an) * r) + n * z
    perfil = [(re * .985, .004, .92), (re * 1.015, .020 * R, .70), (R * .955, .035 * R, 1.10), (R, .020 * R, .95), (R * .99, -.05 * R, .60)]
    for (r0, z0, t0), (r1, z1, t1) in zip(perfil, perfil[1:]):      # el borde, en la banda lisa del bronce
        def f(i, j):
            an, rr, z, t = 2 * math.pi * i / k, (r0, r1)[j], (z0, z1)[j], (t0, t1)[j]
            v = .64 + .30 * (abs(2 * ((i * 3) % k) / k - 1) * .3 + .6 * j)
            return P(an, rr, z), uvr("bronce", .02 + 1.22 * i / k, vm * min(.96, v)), por((.66, .56, .50), t * tono * (1 + .12 * ruido((math.cos(an), math.sin(an), j), 2.2, 5)))
        m.grilla(f, k, 1, hacia=lambda q, r0=r0, r1=r1, z0=z0, z1=z1: n * abs(r1 - r0) + (V(q) - c - n * (V(q) - c).dot(n)).normalized() * (z0 - z1 if r1 >= r0 else .5))
    kk, ar = k, cerca(4 if grande else 2, 2 if grande else 1)
    sup = lambda x, y, e=0.0: c + a * (x * re) + b * (y * re) + n * (hondo(min(1, math.hypot(x, y))) + .004 + e)
    ev = min(1.0, (alto_reg("manto") - .03) / (2 * re))

    def cuenco(i, j):
        an, q = 2 * math.pi * i / kk, math.sin(math.pi / 2 * j / ar)
        x, y = math.cos(an) * q, math.sin(an) * q
        return sup(x, y), uvr("manto", .9 + x * re * ev, .357 + y * re * ev), terna(tono * (1.10 + .10 * ruido((x, y, 1), 2.3, 6)))
    m.grilla(cuenco, kk, ar, hacia=n)
    if grande:
        for i in range(cerca(24, 0)):          # las tachas del borde
            m.torno(P(2 * math.pi * (i + .5) / 24, R * .925, .034 * R), [(.019, 0), (.001, .014)], 6, "cobre", por(BRONCE, 1.45), giro=B)
        m.grilla(lambda i, j: (sup(math.cos(2 * math.pi * i / kk) * (.965, .905)[j], math.sin(2 * math.pi * i / kk) * (.965, .905)[j], .005), uvr("lona", .3 + .3 * i / kk, .1 + .05 * j), LINO), kk, 1, hacia=n)      # el filete claro que separa el dibujo del borde
        for capa in (0, 1):
            for q, t in fenix():
                g = q
                if capa == 0:                  # el contorno oscuro, que lo recorta del amarillo
                    if malla.BAJO:
                        continue
                    x0, y0 = sum(e[0] for e in q) / len(q), sum(e[1] for e in q) / len(q)
                    g = [(x + (x - x0) / max(.02, math.hypot(x - x0, y - y0)) * .020, y + (y - y0) / max(.02, math.hypot(x - x0, y - y0)) * .020) for x, y in q]
                elif malla.BAJO:
                    g = [q[0], q[1], q[3], q[5]]
                e = .004 if capa == 0 else .012
                m.cara([sup(x * .92, y * .92, e) for x, y in g], [uvr("lona", .5 + x * .5, .35 + y * .3) for x, y in g] if capa else [uvr("hueco", .1, .05)] * len(g), n, por(LINO, t) if capa else (1.5, 1.2, 1.0))
    else:
        m.torno(c + n * (hondo(0) - .004), [(R * .30, -.010), (R * .24, .010), (R * .10, .022), (.001, .026)], cerca(9, 6), "cobre", por(BRONCE, 1.3), giro=B)
        if not malla.BAJO:
            for i in range(6):                 # seis rayos de lino
                an = math.pi / 3 * i + .3
                q = [(math.cos(an + e) * f, math.sin(an + e) * f) for e, f in ((-.10, .40), (0, .92), (.10, .40))]
                m.cara([sup(x, y, .005) for x, y in q], [uvr("lona", .5 + x * .2, .35 + y * .2) for x, y in q], n, LINO)


@pieza
def escudo_gigante(m):
    """El de la derecha del portón, apoyado en el muro."""
    c, n = V((1.065, -1.355, .530)), V((.07, -.94, .33)).normalized()
    aspis(m, c, n, .535, True)
    for x in (.86, 1.27):                      # dos piedras lo traban para que no ruede
        m.roca((x, -1.50, -.005), .050, .8, .85)
    p = c - n * .06 + V((0, 0, .18))
    m.viga(p, V((p.x + .02, -1.08, .50)), .040, .040, tono=1.0, caps=False)


# ---------- el trofeo ----------
@pieza
def chapa(m, filas, na, tono=1.0, e=1.0):
    """Bronce batido alrededor de un cuerpo: filas = [(alto, medio ancho, cuánto sale adelante, cuánto atrás)], de abajo hacia arriba. Mira al sur."""
    vm, sem = REG["bronce"][3] / PX, m.r.uniform(0, 50)

    def f(i, j):
        an, (z, w, d, b) = 2 * math.pi * i / na, filas[j]
        x, y = math.sin(an) * w, -math.cos(an) * (d if math.cos(an) > 0 else b)
        q = max(0, ruido((x * 9, y * 9, z * 5), 1, sem) + .10) * 1.5      # el verdín, que baja desde donde queda el agua
        return V((x, y, z)) * e, uvr("bronce", .30 + .55 * i / na, vm * (.92 - .30 * j / len(filas))), por(por(BATIDO, tono * (1 + .34 * ruido((x * 14, y * 14, z * 9), 1, sem + 3))), (1 - .50 * q, 1 - .05 * q, 1 + .55 * q))
    m.grilla(f, na, len(filas) - 1, hacia=lambda q: V((q[0], q[1], .02 if q[2] < filas[-1][0] * e * .9 else 1)))


CASCO = [(-.012, .074, .128, .122), (.040, .080, .124, .092), (.090, .087, .113, .088), (.135, .091, .101, .096), (.180, .083, .090, .095), (.220, .058, .062, .070), (.245, .028, .030, .034), (.252, .001, .001, .001)]


@pieza
def casco(m, e=1.0):
    """El casco corintio de la lámina: las dos carrilleras que casi se tocan, los ojos rasgados y el penacho de crin del reino. Origen en el cuello."""
    chapa(m, CASCO if not malla.BAJO else CASCO[::2] + CASCO[-1:], cerca(16, 8), 1.0, e)

    def en(an, z):
        k = next(i for i in range(len(CASCO) - 1) if CASCO[i + 1][0] >= z)
        a, b = CASCO[k], CASCO[k + 1]
        s, an = (z - a[0]) / (b[0] - a[0]), math.radians(an)
        return V((math.sin(an) * (a[1] + (b[1] - a[1]) * s), -math.cos(an) * (a[2] + (b[2] - a[2]) * s), z)) * e + V((math.sin(an), -math.cos(an), .2)) * .0045
    negro = lambda q: m.cara([en(*a) for a in q], [uvr("hueco", .1, .05)] * len(q), (0, -1, 0))
    for s in (-1, 1):                          # los ojos, el tajo de la boca y las rendijas al lado de la nariz
        negro([(s * 11, .104), (s * 26, .102), (s * 46, .118), (s * 56, .142), (s * 40, .152), (s * 13, .142)])
        negro([(0, -.008), (s * 9, -.008), (s * 10, .066), (0, .066)])
        negro([(s * 5, .064), (s * 10, .064), (s * 13, .110), (s * 9, .110)])
        if not malla.BAJO:                     # la ceja repujada
            for a, b in (((8, .158), (30, .168)), ((30, .168), (56, .158))):
                m.viga(en(s * a[0], a[1]), en(s * b[0], b[1]), .012, .012, reg="oro", tono=por(ORO, 1.15), bisel=0, caps=False)
    k, c = cerca(13, 6), V((0, .004, .130)) * e
    g = lambda q: math.radians(36 + 172 * q)
    R = lambda q, f: c + V((0, -math.cos(g(q)) * f * (1 if g(q) < 1.57 else 1.02), math.sin(g(q)) * f)) * e
    tela = lambda q, v: uvr("manto", .2 + q * .5, .1 + v)
    for i in range(k):
        q0, q1 = i / k, (i + 1) / k
        h0, h1 = (.222 + .026 * math.sin(math.pi * (.25 + .75 * q)) for q in (q0, q1))
        t = terna(1.28 if i % 2 else .92)
        for s in (-1, 1):
            a, b = V((s * .012 * e, 0, 0)), V((s * .024 * e, 0, 0))
            m.cara([R(q0, .108) + a, R(q1, .108) + a, R(q1, .136) + a, R(q0, .136) + a], [uvr("lona", .1 + .1 * x, .1 + y) for x, y in ((q0, 0), (q1, 0), (q1, .02), (q0, .02))], (s, 0, 0), (.92, .84, .66))
            m.cara([R(q0, .136) + a, R(q1, .136) + a, R(q1, h1) + b, R(q0, h0) + b], [tela(q0, .08), tela(q1, .08), tela(q1, 0), tela(q0, 0)], (s, 0, 0), [por(t, .72)] * 2 + [por(t, 1.05)] * 2)
        b = V((.024 * e, 0, 0))
        m.cara([R(q0, h0) - b, R(q1, h1) - b, R(q1, h1) + b, R(q0, h0) + b], [tela(q0, 0), tela(q1, 0), tela(q1, .05), tela(q0, .05)], R((q0 + q1) / 2, 1) - c, por(t, 1.12))
    for q, h, s in ((0, .222 + .026 * math.sin(math.pi * .25), -1), (1, .222, 1)):
        a, b = V((.012 * e, 0, 0)), V((.024 * e, 0, 0))
        m.cara([R(q, .108) - a, R(q, .108) + a, R(q, h) + b, R(q, h) - b], [tela(*z) for z in ((0, .1), (.05, .1), (.05, 0), (0, 0))], (0, s, -.3), terna(.95))


@pieza
def trofeo(m):
    """El monumento del campo ganado: un poste con brazos, y encima las armas del vencido: casco, coraza con su pollera de cuero, escudo y lanza."""
    z = ADARVE + .02
    m.bloque((0, 0, z + .035), (.36, .34, .090), "piedra", .012, jit=.004, tono=por(CLARA, .98), sin=("z-",))
    m.bloque((0, 0, z + .105), (.26, .24, .070), "piedra", .010, jit=.004, tono=por(CLARA, 1.08), sin=("z-",))
    z += .13
    O.poste(m, (0, 0, z), (0, 0, z + .52), .024, tono=por(FRESNO, .8), n=6)
    O.poste(m, (-.215, 0, z + .415), (.215, 0, z + .42), .017, tono=por(FRESNO, .85), n=6, caps=(True, True))
    with puesto(m, 0, 0, z):
        filas = [(.195, .108, .080, .074), (.215, .098, .070, .064), (.300, .104, .080, .070), (.365, .126, .096, .080), (.420, .124, .082, .074), (.450, .098, .058, .060), (.468, .048, .042, .042)]
        chapa(m, filas if not malla.BAJO else filas[::2], cerca(14, 8), .96)
        if not malla.BAJO:                     # los pectorales y el arco del vientre
            for s in (-1, 1):
                m.torno((s * .046, -.080, .372), [(.036, 0), (.026, .010), (.001, .014)], 8, "oro", ORO, giro=giro_a((s * .25, -1, .1)))
            for a, b in (((-.082, -.052, .235), (0, -.080, .305)), ((0, -.080, .305), (.082, -.052, .235)), ((0, -.080, .305), (0, -.074, .220))):
                m.viga(a, b, .010, .010, reg="oro", tono=por(ORO, 1.15), bisel=0, caps=False)
        k = cerca(14, 8)
        for i in range(k):                     # las tiras de cuero de la pollera, y una sí y una no del reino
            an = 2 * math.pi * (i + .5) / k
            u = V((math.cos(an), math.sin(an) * .76, 0))
            q = V((-math.sin(an), math.cos(an) * .76, 0)).normalized() * (.112 * math.pi / k * .92)
            a, b, r = V((0, 0, .205)) + u * .106, V((0, 0, .055)) + u * .138, i % 2 == 0
            m.cara([a - q, a + q, b + q * 1.15, b - q * 1.15], [uvr("manto" if r else "lona", *e) for e in ((.1, .1), (.1, .14), (.24, .14), (.24, .1))], u, terna(1.15) if r else (.98, .90, .76))
        with puesto(m, 0, -.004, .475, -8):
            casco(m, 1.12)
        aspis(m, (-.225, -.070, .325), (-.45, -.90, .15), .135)
        m.tubo((.205, -.045, -.01), (.235, .005, .76), .010, .009, 6, tono=FRESNO, caps=(False, False))
        q = [(0, .008), (.3, .024), (1, 0)]
        hoja(m, (.235, .005, .75), (.03, .05, .76), (1, 0, 0), .14, q, q, .008, tramos=3)
    m.mancha((0, -.17, z - .10), "chorro", .10, .30, .8)


# ---------- lo que se usa ----------
@pieza
def antorcha(m, p, n):
    """Canasto de bronce; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    m.viga(p, p + n * .085 + ARRIBA * .01, .016, .016, reg="hierro", bisel=0)
    a = p + n * .085 - ARRIBA * .06
    m.tubo(a, a + ARRIBA * .13, .013, .015, 6, tono=.8)
    m.torno(a + ARRIBA * .115, [(.014, 0), (.032, .020), (.040, .050), (.032, .050), (.012, .022)], 9, "cobre", BRONCE)
    m.mancha(p + ARRIBA * .25, "hollin", .13, 0, .8)
    return m.M @ (a + ARRIBA * .165)


@pieza
def brasero(m, p):
    """El de arriba de la puerta, en la almena rota: con él se avisa de noche. Devuelve la punta."""
    p = V(p)
    m.torno(p, [(.038, 0), (.024, .014), (.020, .030), (.052, .050), (.068, .078), (.060, .078), (.040, .056), (.001, .052)], 10, "cobre", BRONCE)
    m.cara([p + V((math.cos(i * 1.0472) * .050, math.sin(i * 1.0472) * .050, .068)) for i in range(6)], [uvr("brasa", .19 + math.cos(i * 1.0472) * .1, .12 + math.sin(i * 1.0472) * .1) for i in range(6)], ARRIBA, (1.3, 1.2, 1.1))
    m.mancha(p + V((0, 0, .02)), "hollin", .16, 0, .9)
    return m.M @ (p + ARRIBA * .085)


@pieza
def herma(m, x, y, giro):
    """El pilar con cabeza que se ponía en las puertas y los cruces, para que Hermes cuide al que pasa. Con una cinta del reino al cuello."""
    with puesto(m, x, y, 0, giro):
        m.bloque((0, 0, .022), (.13, .13, .050), "piedra", 0, tono=por(CLARA, .85), sin=("z-",))
        m.bloque((0, 0, .175), (.080, .072, .26), "marmol", .007, tono=por(MARMOL, .92), sin=("z-",), jit=.002)
        for s in (-1, 1):
            m.bloque((s * .050, 0, .245), (.030, .030, .030), "marmol", 0, tono=por(MARMOL, .95), sin=("x+" if s < 0 else "x-",))
        m.torno((0, 0, .300), [(.022, 0), (.026, .015), (.036, .035), (.038, .062), (.026, .084), (.001, .092)], 9, "marmol", MARMOL, giro=Matrix.Diagonal(V((1, 1.12, 1))))
        if not malla.BAJO:
            m.torno((0, -.018, .296), [(.004, 0), (.022, .018), (.030, .044), (.024, .050)], 7, "marmol", por(MARMOL, .74))      # la barba
            m.bloque((0, -.044, .354), (.009, .012, .020), "marmol", 0, tono=por(MARMOL, 1.1), sin=("y+",))
        cinta(m, (0, 0, .300), ARRIBA, .024, .14, .030, 2)


@pieza
def escudos_guardia(m):
    """Los de la guardia, colgados a la izquierda del portón."""
    o, d, L = _tramos()[0]
    n, p = base(o, d)
    for x, z, r in ((.25, .335, .135), (.55, .305, .125)):
        aspis(m, p(x, z, TALUD * (1 - z / ADARVE) + .050), n + ARRIBA * .10, r)


@pieza
def olivo(m, x, y):
    """El olivo de Atenea, que en la Acrópolis tenía su cerco."""
    q, pts = V((x + .02, y, PATIO + .24)), []
    m.tubo((x, y, PATIO - .02), q, .046, .030, 7, tono=(1.20, 1.08, .96), segs=2, combado=.012, caps=(False, False))
    for k in range(5):
        a = 2.399 * k + .4
        p = q + V((math.cos(a) * .10, math.sin(a) * .12, .13 + .085 * (k % 3)))
        m.tubo(q - ARRIBA * .03, p, .018, .008, 5, tono=(1.20, 1.08, .96), caps=(False, False))
        pts.append((p, .115, 66))
    G.follaje(m, pts, .034, G.OLIVA, .30, .17, .46, 2.1)


@pieza
def adentro(m):
    """La subida al muro, el depósito de la guardia y lo que quedó tirado."""
    olivo(m, .40, -.33)
    G.tinaja(m, (-.90, .62, PATIO), .26, hundida=.03, tapa=True)
    G.tinaja(m, (-.80, -.62, PATIO), .24, hundida=.03)
    G.anfora(m, (-.68, -.74, PATIO), .20, asas=False)
    G.anfora(m, (-.92, -.47, PATIO), .19, asas=False)
    for k in range(3):                         # las lanzas de la guardia, contra el templo y el muro
        a = V((-.94 + .045 * k, -.20 + .09 * k, PATIO))
        m.tubo(a, a + V((-.09, .05, .72)), .010, .008, 5, tono=FRESNO, caps=(False, False))
        q = [(0, .008), (.35, .026), (1, 0)]
        hoja(m, a + V((-.09, .05, .71)), (-.09, .05, .72), (1, 0, 0), .14, q, q, .008, tramos=2)
    for i in range(cerca(4, 2)):               # los escalones del adarve, al lado de la torre
        h = (ADARVE - PATIO) * (i + 1) / cerca(5, 3)
        m.bloque((1.115, -.70 - .075 * i * cerca(1, 2) + .16, PATIO + h / 2), (.14, .078 * cerca(1, 2), h), "piedra", .008, .10, jit=.004, tono=por(CLARA, m.r.uniform(.78, .95)), sin=("z-", "x+"))


@pieza
def afuera(m):
    """Lo del pie: los escudos de la guardia, un tambor de columna que no llegó a subirse, la vajilla y las losas de la entrada."""
    (o, d, L), g = _tramos()[0], GIRO_P
    n, p = base(o, d)
    for x, y, w, h, gi in ((.15, -1.546, .24, .08, .17), (.43, -1.500, .27, .085, .14)):
        m.bloque((x, y, .010), (w, h, .036), "piedra", .010, gi, jit=.008, tono=por(CLARA, m.r.uniform(.70, .84)), sin=("z-",))
    herma(m, -.290, -1.474, 8)
    for x, y, gi, r in ((-.62, -1.412, .35, .075), (-.45, -1.442, 0, .070)):      # dos tambores de columna, uno acostado y otro parado
        G_ = Matrix.Rotation(gi, 3, "Z") @ Matrix.Rotation(math.pi / 2, 3, "Y") if gi else Matrix.Identity(3)
        c = V((x, y, r * .95 if gi else 0))
        m.torno(c, [(r * .93, 0), (r, .008), (r * .98, .125), (r * .90, .133)], 12, "marmol", por(MARMOL, .84), giro=G_)
        for z, s in ((0, -1), (.133, 1)):
            q = [c + G_ @ V((math.cos(math.pi * i / 4) * r * .92, math.sin(math.pi * i / 4) * r * .92, z)) for i in range(8)]
            m.cara(q, [uvr("marmol", .2 + math.cos(math.pi * i / 4) * r, .2 + math.sin(math.pi * i / 4) * r) for i in range(8)], G_ @ V((0, 0, s)), por(MARMOL, .90))
    G.anfora(m, (-.77, -1.395, 0), .20)
    G.anfora(m, (-.87, -1.365, 0), .17, acostada=.6)
    # la hiedra, donde junta agua: al costado de la puerta, en la esquina de las armas y al pie de la torre
    for x0, y0, z0, dx, dy, k in ((-.215, -1.335, .10, .02, -.02, 5), (1.30, -.86, .12, .01, .04, 4), (-1.02, -1.20, .06, -.03, .02, 4)):
        G.follaje(m, [(V((x0 + dx * i, y0 + dy * i, z0 + .085 * i)), .060 - .006 * i, 14) for i in range(k)], .024, (.40, .58, .26), .25, .34, .72, 1.75)
    r = m.r
    t = _tramos()
    for _ in range(10):
        o, d, L = t[r.randrange(len(t))]
        n, p = base(o, d)
        x = r.uniform(.05, L - .05)
        for _ in range(r.choice((2, 4))):
            q = p(x + r.uniform(-.07, .07), 0, TALUD + r.uniform(.0, .07))
            h = r.uniform(.05, .11)
            if max(abs(q.x), abs(q.y)) < 1.50:
                ob.yuyo(m, tuple(q), h, 5)
    for x, y, z in ((-1.02, .80, ADARVE), (.30, 1.18, ADARVE), (1.22, .30, ADARVE), (.95, -.98, ADARVE), (.72, -1.02, ALTO_P + .08)):
        ob.yuyo(m, (x, y, z), .07, 5)


@pieza
def flechas(m):
    """Las del último ataque, clavadas en el escudo, en el portón y en el muro. De lejos no se ven."""
    if malla.BAJO:
        return
    for q, d in (((1.31, -1.46, .72), (.16, -1, .44)), ((.93, -1.42, .86), (-.14, -1, .50)), ((-.30, -1.41, .47), (.20, -1, .34)), ((-.42, -1.39, .23), (-.05, -1, .22)), ((.60, -1.425, 1.03), (.10, -1, .40)), ((-.86, -1.30, .50), (-.20, -1, .30))):
        q, d = V(q), V(d).normalized()
        m.tubo(q - d * .03, q + d * .17, .0062, .0056, 4, tono=(1.35, 1.15, .80), caps=(False, False))
        a = d.cross(ARRIBA).normalized()
        for e in (a, d.cross(a)):
            for s in (1, -1):
                m.cara([q + d * .110 - e * .016, q + d * .165 - e * .017, q + d * .172 + e * .017, q + d * .112 + e * .016], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .03), (0, .03))], d.cross(e) * s, (.92, .90, .86))


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_)
CARBON = (.26, .22, .20)


@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, e=1.0):
    """Bloques caídos, con pedazos de teja."""
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        g, k = m.r.uniform(0, 3), m.r.random()
        if k < .55:
            m.bloque(c + ARRIBA * .025 * e, (.10 * e * m.r.uniform(.7, 1.3), .07 * e, .055 * e), "piedra", 0, g, (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(CLARA, m.r.uniform(.62, .95)), jit=.012)
        elif k < .80:
            m.roca(c, m.r.uniform(.030, .055) * e, .8, m.r.uniform(.7, .95), reg="roca")
        else:
            m.bloque(c + ARRIBA * .012, (.07, .045, .012), "arcilla", 0, g, (m.r.uniform(-.4, .4), m.r.uniform(-.4, .4)), tono=m.r.uniform(.75, 1.1), jit=.006)


@pieza
def techo_quemado(m):
    """La torre sin techo: las tejas que quedaron en el borde y los tirantes hechos carbón."""
    b, z, H = LADO_T / 2 + .06, ZT + .02, .20
    m.cara([V((x * (b - .05), y * (b - .05), ZT - .04)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (.7, .7, .7))
    for x, y, f in ((-1, -1, .95), (1, -1, .55), (1, 1, .9), (-1, 1, .7), (0, -1, .45), (-1, 0, .8), (0, 1, .7), (1, 0, .5)):
        p = V((x * b, y * b, z))
        m.viga(p, p.lerp(V((0, 0, z + H)), f), .040, .040, tono=por(CARBON, m.r.uniform(.8, 1.6)), bisel=0)
    for x, y, sx, L, q in ((-1, -1, 1, .30, .16), (1, 1, -1, .42, .14)):      # dos pedazos de alero que aguantaron
        a0, a1 = V((x * b, y * b, z)), V((x * b + sx * L, y * b, z))
        c = V((0, -y * q, q * .55))
        with tejas_del_reino():
            G.aguada(m, a0, a1, a0 + c, a1 + c * .7, .62, sem=51.0 + (y > 0), costados=True)
    m.viga((-.30, -.36, ZT - .30), (-.05, -.16, ZT + .10), .045, .045, tono=por(CARBON, 1.3), bisel=0)


def golpes(m):
    """Dañado: la torre abierta, las almenas de la izquierda del portón en el suelo y un boquete en el muro."""
    with puesto(m, *TORRE, 0, GIRO_T):
        techo_quemado(m)
    o, d, L = _tramos()[0]
    n, p = base(o, d)
    escombros(m, -.90, -.15, -1.46, -1.36, 11, 0, 1.15)
    escombros(m, -.80, -.10, -1.16, -1.02, 6, ADARVE)
    aspis(m, (-.62, -1.475, .040), (.25, -.30, 1), .130)
    r = random.Random(7)
    filo = [(.10, .60), (.17, .47), (.15, .36), (.26, .25), (.40, .22), (.50, .30), (.53, .42), (.62, .50), (.66, .60)]
    q = [p(x, z, TALUD * (1 - z / ADARVE) + .046) for x, z in filo]
    c = p(.38, .47, TALUD * .2 + .040)
    for a, b in zip(q, q[1:] + q[:1]):         # la cara que se desprendió: atrás, el relleno de ripio
        m.cara([c, a, b], [uvr("mampo", 1 + e.x, .7 - e.z) for e in (c, a, b)], n, [(.50, .45, .40)] + [(.95, .84, .72)] * 2)
        if a.z < ADARVE - .01 or b.z < ADARVE - .01:
            m.roca(a.lerp(b, .5) - n * .012, r.uniform(.028, .044), .9, r.uniform(.8, 1.0), reg="roca")
    escombros(m, .40, .95, .10, .28, 7, PATIO)


def incendio(m):
    """Muy dañado: el pabellón y el techo del templo quemados, una columna caída sobre las gradas y vigas entre los cascotes."""
    with puesto(m, *TEMPLO, 0, GIRO_S):
        zc = PATIO - .02 + .126 + ALTO_COL + .148
        pend, w = .47, W_S + .01
        for lado, y, L, an, k in ((-1, .10, .46, .30, 0), (1, -.18, .40, .26, 1)):      # dos agujeros en las tejas, con los cabios quemados
            d = V((0, -lado, 0))
            sube = V((-lado, 0, pend)).normalized()
            nn = V((lado * pend, 0, 1)).normalized()
            c = V((lado * w * .25, y, zc + pend * w * .25)) + nn * .066
            r = random.Random(k)
            q = [c + d * (math.cos(2 * math.pi * i / 9) * L / 2 * r.uniform(.72, 1.15)) + sube * (math.sin(2 * math.pi * i / 9) * an / 2 * r.uniform(.72, 1.15)) for i in range(9)]
            for a, b in zip(q, q[1:] + q[:1]):
                m.cara([c, a, b], [uvr("hueco", .1, .05)] * 3, nn, (.5, .5, .5))
                m.viga(a - nn * .004, b + nn * r.uniform(-.004, .008), .046, .014, arriba=nn, reg="arcilla", bisel=0, tono=r.uniform(.30, .70), caps=False)
            for i in range(3):
                x = L * ((i + .5) / 3 - .5) * .8
                m.viga(c + d * x - sube * an * .50 - nn * .004, c + d * (x + .02) + sube * an * .48 - nn * .002, .026, .018, arriba=nn, bisel=0, tono=por(CARBON, r.uniform(.8, 1.6)))
    x, y = -.62, -.62                          # la columna, partida en tambores
    for i, (a, L) in enumerate(((0, .17), (.20, .15), (.38, .12))):
        e = V((math.cos(.45), math.sin(.45), 0))
        c = V((x, y, PATIO + .050)) + e * a
        G_ = giro_a(e + V((0, .06 * i, .03)))
        m.torno(c, [(.044, 0), (.046, .01), (.044, L - .01), (.040, L)], 10, "marmol", por(MARMOL, .85), giro=G_)
        m.cara([c + G_ @ V((math.cos(math.pi * j / 4) * .043, math.sin(math.pi * j / 4) * .043, L)) for j in range(8)], [uvr("marmol", .2, .2)] * 8, e, por(MARMOL, .7))
    with puesto(m, *PABELLON):
        z = PATIO + .47
        for s, t, f in ((-1, -1, .8), (1, -1, .6), (0, -1, .9), (-1, 0, .7)):
            p = V((s * .30, t * .30, z + .060))
            m.viga(p, p.lerp(V((0, 0, z + .28)), f), .034, .034, tono=por(CARBON, m.r.uniform(.8, 1.5)), bisel=0)
        q = [V((-.24, -.27, z + .085)), V((.10, -.28, z + .080)), V((.05, -.14, z + .150)), V((-.12, -.12, z + .165))]
        m.cara(q, [uvr("hueco", .1, .05)] * 4, (0, -.4, 1), (.6, .6, .6))
    for a, b in (((.18, -1.57, .02), (.40, -1.38, .50)), ((-.20, -1.42, .02), (.02, -1.20, .66)), ((.50, .20, PATIO), (.62, .36, .95))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, .55, 1.10, -.62, -.05, 6, PATIO)


_poner = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
LUGARES = {}          # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m, suelta, golpe, fuego = Malla(3301), Malla(3302), Malla(3303), Malla(3304)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muralla(m, suelta); van("muralla")
    ensuciar(m, 0, -.02, .17, .85)
    peñas(m)
    patio(m); van("peñas y patio")
    k = len(m.P)
    with puesto(m, *PUERTA, 0, GIRO_P):
        macizo(m); van("macizo")
        remate_puerta(m)
        leones(m); van("remate y leones")
        hojas_puerta(m)
        LUGARES["Antorcha1"] = antorcha(m, (-.405, -.19, .58), (0, -1, 0))
        LUGARES["Antorcha2"] = brasero(m, (.445, -.085, ALTO_P + .108 + .052))
        van("hojas y antorchas")
    ensuciar(m, k, -.02, .16, .85, 3)
    with puesto(m, *TORRE, 0, GIRO_T):
        torre(m); van("torre")
        peplo(m)
        LUGARES["bandera"] = mastil(m, ZT + .24); van("peplo y mástil")
    with puesto(suelta, *TORRE, 0, GIRO_T):
        techo_torre(suelta)
        remates_torre(suelta)
    escudos_guardia(suelta)
    k = len(m.P)
    with puesto(m, *TEMPLO, 0, GIRO_S):
        z = templo(m); van("templo")
        ensuciar(m, k, PATIO, .20, .62, 5)
        techo_templo(m, z); van("techo del templo")
    with puesto(m, *PABELLON):
        LUGARES["Altar"] = pabellon(m); van("pabellón")
    k = len(m.P)
    armas(m); van("armas")
    paños_muro(m)
    escudo_gigante(m); van("paños y escudo")
    ensuciar(m, k, 0, .15, .80, 7)
    with puesto(m, SO[0] + .16, SO[1] + .18, 0, 38):
        trofeo(m); van("trofeo")
    adentro(m); van("adentro")
    k = len(m.P)
    afuera(m)
    ensuciar(m, k, 0, .07, .75, 9)
    flechas(m); van("afuera")
    golpes(golpe)
    incendio(fuego)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 6, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_techo": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    ob.bandera(l=.98, h=.40, reg="insignia", cola=.10).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.016, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2", "Altar")}}
    taller.sacar("griega_fuerte", armar, (1024, 1024), 6, extras=bandera, salida=etnia.carpeta(D), obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], G, O, ob))
    taller.anotar("edificios/edificio5_etnia3.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
