"""El fuerte chino de 3x3: un recinto cuadrado de tierra apisonada con adarve y almenas de ladrillo, como los de la China de los Song, hacia el año 1000.

Se reconoce como fuerte por lo mismo que los otros nueve: el recinto cerrado con su portón al sur, la torre alta al medio, las armas gigantes atadas al
muro del oeste, más altas que todo, y el escudo enorme al lado del portón. Lo demás es de su sede y de su época:
  la torre       la de la sede (I_FIRM.RES) y su lámina: se angosta, paneles rojos en marco de madera clara, y arriba un farol abierto con techo en punta
  la puerta      un macizo de ladrillo con la entrada en trapecio, armada con postes y dinteles, y arriba un pabellón de techo curvo: el rollo de Zhang
                 Zeduan, de hacia 1100. Las hojas claveteadas y los dos guardianes son los de la lámina de la sede
  la muralla     tongadas de tierra, con las puntas de los palos del encofrado que quedaron adentro; sólo lo que más sufre va en ladrillo
  las armas      guandao (la hoja ancha y curva), ji (la lanza con medialuna) y lanzas con borla de crin
  el escudo      el pangpai del Wujing zongyao, de 1044: alto, de tablas, con una cara de fiera y un puntal atrás
El color del reino va en telas y pintura: la tienda del general, los banderines, las borlas, el escudo, los paños del muro y de la torre, y el portón.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados: se ven el frente y el muro de las armas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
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
import partes as S  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from partes import CRUDA, PARDA, PIEDRA, ROJA, TEJA, mad, puesto  # noqa: E402

GIRO = 12
MURO, TALUD, GRUESO = 1.19, .07, .27          # medio lado por afuera, arriba; cuánto se abre abajo; y el espesor
ADARVE, PATIO = .58, .08                      # por dónde se camina, arriba del muro y adentro
PUERTA, PISO_PUERTA = (.20, -1.12), .88       # el macizo de la puerta: su centro, y a qué altura va el pabellón
TORRE = (.06, .14)
TIERRA = (1.10, 1.06, 1.00)
LADRILLO = (.97, .92, .85)
BRONCE = (.205, .215, .40)                    # viejo, pardo: la franja es muy amarilla, y más claro parece oro y se confunde con un reino amarillo
CLARA = (1.42, 1.28, 1.02)                    # la madera clara que enmarca la torre, con la franja «pintura»
FONDO = (.62, .56, .58)                       # los paneles rojos: oscuros, para que el paño del reino se despegue
OCRE = (1.55, 1.18, .66)
Y = V((0, 1, 0))


def base(o, d):
    """p(a lo largo, alto, afuera) sobre una pared que arranca en o y corre hacia d."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    return n, lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c


def cerca(si, no):
    return no if malla.BAJO else si


def gasto(p, t):
    """El tono de un ladrillo según dónde está: manchones grandes, y más oscuro contra el suelo, por la humedad."""
    return por(t, (1 + .30 * ruido(p, 1.9, 3) + .20 * ruido(p, 5.2, 8)) * (.66 + .34 * min(1, max(0, p[2]) / .34)))


def usado(m, a, b):
    """El tono de una pieza de ladrillo del borde de arriba: unas lavadas por la lluvia, otras con musgo u hollín. Parejas parecen de juguete."""
    k, q = m.r.uniform(a, b), m.r.random()
    return por(LADRILLO, k) if q < .55 else por((.86, .80, .70), k) if q < .80 else por((.78, .82, .72), k * .90)


def soga(m, p, r, eje=ARRIBA):
    """Dos vueltas de soga, en una sola pieza."""
    m.torno(V(p), [(r, 0), (r + .010, .008), (r + .003, .017), (r + .010, .026), (r, .035)], cerca(8, 5), "cuerda", m.r.uniform(.85, 1.1), giro=V(eje).to_track_quat("Z", "Y").to_matrix())


# ---------- la muralla ----------
def ladrillos(m, p, n, xa, xb, za, zb, ancho=lambda z: 0.0, tono=LADRILLO, paso=.30):
    """Pared de ladrillo de cualquier alto: la franja mide 0,43, y se apila. ancho(z) = cuánto sale la pared a esa altura."""
    alto, z, u = alto_reg("ladrillo_gris") - .008, za, m.r.uniform(0, 4)
    while z < zb - 1e-4:
        z1 = min(zb, z + alto)
        nu, nv = max(1, round((xb - xa) / (paso * cerca(1, 2)))), 1 if malla.BAJO or z1 - z < .16 else 2

        def f(i, j):
            q = p(xa + (xb - xa) * i / nu, z + (z1 - z) * j / nv, ancho(z + (z1 - z) * j / nv))
            return q, uvr("ladrillo_gris", u + (xb - xa) * i / nu, .004 + (z1 - z) * (1 - j / nv)), gasto(q, tono)
        m.grilla(f, nu, nv, hacia=n)
        z, u = z1, u + 1.37


@pieza
def lienzo(m, o, d, L, sem, tacos=True):
    """Un paño de muralla: la tierra, comida por la lluvia, con su pie de ladrillo, las puntas del encofrado y el piso del adarve."""
    n, p = base(o, d)
    nu, nv, u = max(1, round(L / cerca(.11, .45))), cerca(7, 2), m.r.uniform(0, 4)

    def f(i, j):
        x, t = L * i / nu, j / nv
        z = -.03 + (ADARVE + .03) * t
        come = .016 * ruido((x * 2.6, t * 2, sem), 1, 3) + cerca(.010, 0) * ruido((x * 8, t * 9, sem), 1, 5) - .030 * max(0, ruido((x * 1.5, 0, sem), 1, 9)) * math.sin(math.pi * t)
        return p(x, z, TALUD * (1 - t) + come * min(1, 6 * t, 6 * (1 - t) + .3)), uvr("tapial", u + x, .008 + .555 * (1 - t)), por(TIERRA, 1.04 - .10 * (1 - t))
    m.grilla(f, nu, nv, hacia=n)
    S.placa(m, lambda a, b, c=0.0: p(L - a, b, -GRUESO - c), 0, L, 0, ADARVE, "tapial", por(TIERRA, .92))
    k = max(1, round(L / .55))
    for i in range(k):
        xa, xb = L * i / k, L * (i + 1) / k
        m.cara([p(xa, ADARVE, 0), p(xb, ADARVE, 0), p(xb, ADARVE, -GRUESO), p(xa, ADARVE, -GRUESO)], [uvr("ladrillo_gris", u + a, b) for a, b in ((xa, .01), (xb, .01), (xb, .01 + GRUESO), (xa, .01 + GRUESO))], ARRIBA, por((.92, .86, .76), m.r.uniform(.86, 1.02)))
    m.viga(p(0, ADARVE + .008, -GRUESO + .02), p(L, ADARVE + .008, -GRUESO + .02), .050, .034, reg="losa", tono=por(PIEDRA, .95), caps=False)
    x = 0.0
    while x < L - .02:                         # el pie: tramos de ladrillo de altos distintos, y falta alguno
        w = min(m.r.uniform(.26, .52), L - x)
        w = L - x if L - x - w < .16 else w
        h = m.r.uniform(.10, .17)
        if m.r.random() > .10:
            m.bloque(p(x + w / 2, h / 2 - .02, TALUD + .004), (w - .003, .062, h + .04), "ladrillo_gris", .010, math.atan2(d[1], d[0]), jit=.006, tono=por(LADRILLO, m.r.uniform(.84, 1.02)), sin=("y+", "z-"))
        x += w
    if tacos:
        for fila, z in enumerate((.235, .425)):
            for i in range(int(L / .235)):
                x = .12 + .235 * i + .10 * fila + m.r.uniform(-.02, .02)
                largo, si = m.r.uniform(.022, .060), m.r.random() < .82 and x < L - .05
                if si and (not malla.BAJO or i % 2 == fila):
                    e = TALUD * (1 - z / ADARVE)
                    m.viga(p(x, z, e - .02), p(x, z - .004, e + largo), .030, .028, reg="viga", bisel=0, tono=m.r.uniform(.62, .95))
                    m.mancha(p(x, z - .01, e), "chorro", .035, m.r.uniform(.10, .22), .8)
    for _ in range(int(L / .5)):
        m.mancha(p(m.r.uniform(.1, L - .1), ADARVE - .01, .01), "chorro", m.r.uniform(.05, .10), m.r.uniform(.25, .5), .75)


@pieza
def parapeto_de_tablas(m, p, x, z, ancho):
    """Donde se cayó la almena, el parapeto con el que se tapaba la brecha en un sitio (mu nütou, en el Wujing zongyao): tablas sobre dos travesaños."""
    w, n = ancho + .05, cerca(5, 2)
    for i in range(n):
        a = x - w / 2 + w * (i + .5) / n
        m.tabla(p(a, z - .06, .024), p(a + m.r.uniform(-.004, .004), z + m.r.uniform(.150, .185), .018), w / n - .003, .018, p(0, 0, 1) - p(0, 0, 0), por((.98, .78, .60), m.r.uniform(.8, 1.1)))
    for h in (.02, .12):
        m.viga(p(x - w / 2 - .01, z + h, .038), p(x + w / 2 + .01, z + h + .006, .038), .018, .024, bisel=0, tono=.9)


@pieza
def almenas(m, o, d, L, z, n_, hueco=.062, alto=.135, desde=.0, rotas=.20, antepecho=.070, falta=()):
    """El antepecho de ladrillo y las almenas, cada una con su saetera y su laja arriba; alguna perdió la punta."""
    n, p = base(o, d)
    g, t = math.atan2(d[1], d[0]), .080
    k, ancho = max(1, round(L / cerca(.42, 1.2))), (L - 2 * desde) / n_ - hueco
    for i in range(k):
        m.bloque(p(L * (i + .5) / k, z + antepecho / 2, -t / 2 + .010), (L / k - .002, t, antepecho), "ladrillo_gris", .008, g, tono=usado(m, .84, 1.06), sin=("z-",))
    for i in range(n_):
        x, h = desde + (L - 2 * desde) * (i + .5) / n_ + m.r.uniform(-.006, .006), alto * m.r.uniform(.92, 1.05)
        rota = random.Random(f"{o[0]:.2f} {o[1]:.2f} {i}").random() < rotas      # la misma de cerca y de lejos
        if i in falta:
            parapeto_de_tablas(m, p, x, z + antepecho, ancho)
            continue
        h = h * .5 if rota else h
        c = z + antepecho
        m.bloque(p(x, c + h / 2, -t / 2 + .010), (ancho, t - .004, h), "ladrillo_gris", (.009 if d[0] > .5 or d[1] < -.5 else 0), g + m.r.uniform(-.055, .055), jit=.006, tono=usado(m, .78, 1.10), sin=("z-",) if not rota and not malla.BAJO else ())
        if malla.BAJO:
            continue
        if not rota:
            m.bloque(p(x, c + h + .008, -t / 2 + .010), (ancho + .016, t + .014, .020), "ladrillo_gris", 0, g, jit=.006, tono=usado(m, .92, 1.22), sin=("z-",))
            m.cara([p(x + a, c + h * .25 + b, .0125) for a, b in ((-.012, 0), (.012, 0), (.012, .055), (-.012, .055))], [uvr("hueco", .1, .05)] * 4, n)


BALUARTE, ALTO_BALUARTE = .50, .70


@pieza
def baluarte(m, cx, cy, afuera):
    """La torre de esquina, maciza, que sale apenas del muro: también de tierra, con las esquinas trabadas, el pie y el antepecho de ladrillo. afuera = las
    paredes (sur 0, este 1, norte 2, oeste 3) que no dan al adarve."""
    w, H = BALUARTE, ALTO_BALUARTE
    for k, (o, d, L) in enumerate(O.lados(w, w, cx, cy)):
        n, p = base(o, d)
        si = k in afuera
        if si:
            sem, u, nu, nv = cx * 3 + k, m.r.uniform(0, 4), cerca(6, 2), cerca(6, 2)

            def f(i, j):
                x, t = L * i / nu, j / nv
                come = (.014 * ruido((x * 3, t * 2.2, sem), 1, 3) + cerca(.008, 0) * ruido((x * 8, t * 9, sem), 1, 5)) * (0 < i < nu) * (0 < j < nv)
                return p(x, -.03 + (H + .03) * t, come), uvr("tapial", u + x, .006 + .560 * (1 - t)), por(TIERRA, 1.04 - .10 * (1 - t))
            m.grilla(f, nu, nv, hacia=n)
            g = math.atan2(d.y, d.x)
            m.bloque(p(L / 2, .055, .002), (L + .035, .060, .17), "ladrillo_gris", .010, g, jit=.004, tono=por(LADRILLO, m.r.uniform(.88, 1.0)), sin=("y+", "z-"))
            m.bloque(p(L / 2, H - .030, -.004), (L + .030, .050, .062), "ladrillo_gris", .008, g, jit=.002, tono=por(LADRILLO, 1.05), sin=("y+", "z+"))
            for x in (.0, L):                  # las esquinas: hiladas largas y cortas
                z, i = .13, k + (x > 0)
                while z < H - .07:
                    h = m.r.uniform(.080, .125) if not malla.BAJO else .19
                    h = min(h, H - .06 - z)
                    a = (.135 if i % 2 else .080) * m.r.uniform(.9, 1.12) if not malla.BAJO else .115
                    if m.r.random() < .93:
                        m.bloque(p(x + (a / 2 - .014 if x == 0 else .014 - a / 2), z + h / 2, -.030), (a, .088, h * .97), "ladrillo_gris", .009 if k != 2 else 0, g, jit=.004, tono=gasto(p(x, z), por(LADRILLO, m.r.uniform(.84, 1.12))), sin=("y+", "z-", "z+") if malla.BAJO else ("y+",))
                    z, i = z + h, i + 1
        else:
            S.placa(m, p, 0, L, PATIO, H, "tapial", por(TIERRA, .92))
        if si:
            almenas(m, o, d, L, H, 2, .062, .13, antepecho=.055)
            m.mancha(p(L * .3, H - .06, .01), "chorro", .08, .5, .8)
            m.mancha(p(L * .75, H - .06, .01), "chorro", .06, .4, .7)
    m.cara([V((cx + a * w / 2, cy + b * w / 2, H)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("ladrillo_gris", 1 + a, .005 + b * .42) for a, b in ((0, 1), (w, 1), (w, 0), (0, 0))], ARRIBA, por((.92, .86, .76), .98))


ESQUINA = MURO + .07 - BALUARTE / 2           # el centro de cada baluarte


def muralla(m, suelta):
    """suelta = la malla donde va el antepecho de la izquierda del portón, que es el que se cae."""
    a, x0, x1 = ESQUINA - BALUARTE / 2 + .01, PUERTA[0] - .47, PUERTA[0] + .47
    paños = [((-a, -MURO, 0), (1, 0, 0), x0 + a, 1), ((x1, -MURO, 0), (1, 0, 0), a - x1, 2), ((MURO, -a, 0), (0, 1, 0), 2 * a, 3), ((a, MURO, 0), (-1, 0, 0), 2 * a, 4), ((-MURO, a, 0), (0, -1, 0), 2 * a, 5)]
    for o, d, L, sem in paños:
        if L > .03:
            lienzo(m, o, d, L, sem)
            almenas(suelta if sem == 1 else m, o, d, L, ADARVE, max(1, round(L / .215)), falta={1: (1,), 3: (4,)}.get(sem, ()))
    for sx, sy, afuera in ((-1, -1, (0, 3)), (1, -1, (0, 1)), (1, 1, (1, 2)), (-1, 1, (2, 3))):
        baluarte(m, sx * ESQUINA, sy * ESQUINA, afuera)


@pieza
def patio(m):
    """El piso de tierra pisada, y las lajas que van de la puerta a la torre."""
    a = MURO - GRUESO + .02
    k = 4
    for i in range(k):
        for j in range(k):
            q = [(-a + 2 * a * (i + e) / k, -a + 2 * a * (j + f) / k) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.cara([V((x, y, PATIO)) for x, y in q], [uvr("cesped", 1.1 + x * .8, .24 + y * .16) for x, y in q], ARRIBA, (1.18, 1.10, 1.22))
    for i in range(cerca(7, 3)):
        w = 1 if not malla.BAJO else 2.3
        y = -.80 + (.095 * i if not malla.BAJO else .22 * i + .06)
        m.bloque((PUERTA[0] - .05 * i / 7 + m.r.uniform(-.015, .015), y, PATIO + .006), (m.r.uniform(.30, .38), .088 * w, .020), "losa", .008, m.r.uniform(-.05, .05), tono=por(PIEDRA, m.r.uniform(.80, 1.0)), sin=("z-",))


# ---------- la puerta ----------
LUZ, LUZ_ARRIBA, ALTO_LUZ = .255, .185, .60   # la entrada en trapecio: medio ancho abajo y arriba, y alto
MEDIO_P, FONDO_P = .48, .23                   # medio ancho y medio fondo del macizo


@pieza
def macizo(m):
    """El cuerpo de ladrillo de la puerta, con talud, y su entrada en trapecio."""
    cx, cy = PUERTA
    sale = lambda z: .055 * (1 - z / PISO_PUERTA)
    boca = lambda z: LUZ + (LUZ_ARRIBA - LUZ) * z / ALTO_LUZ
    H = PISO_PUERTA
    for sg in (-1, 1):                         # el frente y el fondo
        o, d = V((cx, cy + sg * FONDO_P, 0)), V((-sg, 0, 0))
        n, p = base(o, d)
        niveles = [-.03, .30, ALTO_LUZ, H]
        for z0, z1 in zip(niveles, niveles[1:]):
            tramos = [(-1, 1)] if z0 >= ALTO_LUZ - .01 else [(-1, 0), (0, 1)]
            for a, b in tramos:
                nu, nv, u = cerca(6, 2) if a * b else cerca(3, 1), cerca(2, 1), m.r.uniform(0, 4)

                def f(i, j):
                    z = z0 + (z1 - z0) * j / nv
                    A, B = -MEDIO_P - sale(z), MEDIO_P + sale(z)
                    xa, xb = (A, B) if a * b else (A, -boca(max(0, z))) if b == 0 else (boca(max(0, z)), B)
                    x = xa + (xb - xa) * i / nu
                    return p(x, z, sale(z)), uvr("ladrillo_gris", u + x + 1, .006 + z1 - z), gasto(p(x, z), LADRILLO)
                m.grilla(f, nu, nv, hacia=n)
    for sg in (-1, 1):                         # los costados
        o, d = V((cx + sg * MEDIO_P, cy - sg * FONDO_P, 0)), V((0, sg, 0))
        n, p = base(o, d)
        ladrillos(m, p, n, -.05, 2 * FONDO_P + .05, -.03, H, sale, por(LADRILLO, .98), .28)
    for k in range(2):
        q = [(cx - MEDIO_P + MEDIO_P * (k + a), cy + b * FONDO_P) for a, b in ((0, -1), (1, -1), (1, 1), (0, 1))]
        m.cara([V((x, y, H)) for x, y in q], [uvr("ladrillo_gris", x + 1, .22 - y + cy) for x, y in q], ARRIBA, por(LADRILLO, 1.05))
    if not malla.BAJO:                         # ladrillos corridos en los cantos del frente
        for sg in (-1, 1):
            z = .0
            while z < H - .06:
                a = m.r.choice((.050, .095))
                if m.r.random() < .6:
                    m.bloque((cx + sg * (MEDIO_P + sale(z) - a / 2 + .007), cy - FONDO_P - sale(z) + .034, z + .018), (a, .090, .034), "ladrillo_gris", .006, 0, jit=.003, tono=por(LADRILLO, m.r.uniform(.78, 1.18)), sin=("y+",))
                z += .036 * m.r.choice((1, 2, 2))
    n, p = base((cx - MEDIO_P, cy - FONDO_P, 0), (1, 0, 0))
    for x in (.07, .19, .34, .50, .63, .78, .90):
        m.mancha(p(x, H - .02, .01), "chorro", m.r.uniform(.05, .10), m.r.uniform(.3, .7), 1.0)
    for x in (.05, .92):
        m.mancha(p(x, .06, .05), "barro", .22, 0, .9)
    almenas(m, (cx - MEDIO_P, cy - FONDO_P, 0), V((1, 0, 0)), 2 * MEDIO_P, H, 5, .060, .10, rotas=0, antepecho=.050)


@pieza
def entrada(m):
    """Los postes parejos que sostienen el pasaje, los dinteles encimados y las dos hojas claveteadas, una entornada."""
    cx, cy = PUERTA
    n, p = base((cx, cy - FONDO_P, 0), (1, 0, 0))
    frente = .055
    m.cara([p(-LUZ, -.0, -.30), p(LUZ, .0, -.30), p(LUZ_ARRIBA, ALTO_LUZ, -.30), p(-LUZ_ARRIBA, ALTO_LUZ, -.30)], [uvr("hueco", .1, .05)] * 4, n)
    m.cara([p(-LUZ, .032, -.30), p(LUZ, .032, -.30), p(LUZ, .032, frente + .02), p(-LUZ, .032, frente + .02)], [uvr("losa", a, b) for a, b in ((.1, .01), (.6, .01), (.6, .13), (.1, .13))], ARRIBA, por(PIEDRA, .72))
    for sg in (-1, 1):
        k = cerca(4, 2)
        for i in range(k):                     # los postes de un lado
            c = frente - .010 - .36 * i / k
            m.viga(p(sg * (LUZ + .004), -.01, c), p(sg * (LUZ_ARRIBA + .004), ALTO_LUZ + .01, c), .070 if not malla.BAJO else .16, .046, arriba=V((sg, 0, 0)), reg="viga", tono=m.r.uniform(.62, .84), caps=False)
    for i in range(3):                         # los dinteles, cada uno más largo que el de abajo
        a = LUZ_ARRIBA + .035 + .040 * i
        m.viga(p(-a, ALTO_LUZ + .022 + .044 * i, frente * .30 - .012 * i), p(a, ALTO_LUZ + .020 + .044 * i, frente * .30 - .012 * i), .060, .044, reg="viga", tono=m.r.uniform(.66, .92))
    for sg, abre in ((-1, 0.0), (1, .34)):     # las hojas
        w = LUZ - .012
        o = p(sg * w, .018, -.060)
        dd = V((-sg * math.cos(abre), math.sin(abre), 0))
        nn = V((-sg * math.sin(abre), -math.cos(abre), 0)) if sg > 0 else V((0, -1, 0))
        nn = nn if nn.y < 0 else -nn
        t = 4 if not malla.BAJO else 2
        for i in range(t):
            m.tabla(o + dd * (w * (i + .5) / t), o + dd * (w * (i + .5) / t) + ARRIBA * (ALTO_LUZ - .02), w / t - .003, .026, nn, (1.05, .84, .66))
        for za, zb in ((.10, .19), (.36, .45)):  # las dos fajas del reino
            m.tabla(o + dd * .006 + nn * .018 + ARRIBA * (za + zb) / 2, o + dd * (w - .008) + nn * .018 + ARRIBA * (za + zb) / 2, zb - za, .016, nn, (1.15, 1.1, 1.1), x=1.0)
        for i in range(cerca(3, 2)):           # las tachas, como las flores doradas de la lámina
            for j in range(cerca(5, 2)):
                q = o + dd * (w * (i + .5) / cerca(3, 2)) + nn * (.026 if (not malla.BAJO and j in (1, 3)) or malla.BAJO else .013) + ARRIBA * ((.06 + .085 * j + (.0 if j % 2 else 0)) if not malla.BAJO else (.145 + .26 * j))
                r = cerca(.021, .028)
                m.torno(q, [(r, 0), (r * .8, r * .5), (.001, r * .8)], 5, "bronce", por(BRONCE, 1.35), giro=Matrix((dd, nn.cross(dd), nn)).transposed())
        aro = o + dd * (w * .80) + nn * .022 + ARRIBA * .29
        if not malla.BAJO:
            m.torno(aro, [(.030, 0), (.036, .007), (.030, .014), (.022, .008)], 9, "bronce", por(BRONCE, 1.5), giro=Matrix((dd, nn.cross(dd), nn)).transposed())


def pabellon(m):
    """El de arriba de la puerta: tres vanos, y el techo de faldón y hastial con sus dos cuernos."""
    cx, cy = PUERTA
    z0, z1 = PISO_PUERTA, PISO_PUERTA + .35
    S.cuerpo(m, .74, .31, z0, z1, ("vhv", "h", "ccc", "h"), cx=cx, cy=cy + .035, base=False)
    with puesto(m, cx, cy + .035):
        S.faldon_y_hastial(m, .525, .320, z1 - .030, .355, .165, z1 + .085, z1 + .285, TEJA, sem=61.0, h=.16)


# ---------- la torre ----------
TZ0, TZ1 = .40, 1.84                          # el cuerpo de tablas: desde el zócalo hasta la galería
def medio(z):
    return .305 - .085 * (z - TZ0) / (TZ1 - TZ0)


def _cara_torre(k):
    """La pared k, volcada: P(a, z, c) con a de -1 a 1 a lo ancho."""
    d = [V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0))][k]
    n = d.cross(ARRIBA)
    return d, n, lambda a, z, c=0.0: d * (a * medio(z)) + n * (medio(z) + c) + ARRIBA * z


@pieza
def cuerpo_torre(m):
    """Se angosta para arriba: paneles rojos de tablas, gastados, en un marco de madera clara, como los de la sede."""
    S.zocalo(m, .76, .76, TZ0, borde=.040)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.viga((sx * (medio(TZ0) - .012), sy * (medio(TZ0) - .012), TZ0 - .01), (sx * (medio(TZ1) - .012), sy * (medio(TZ1) - .012), TZ1), .066, .066, arriba=Y, reg="pintura", tono=por(CLARA, m.r.uniform(.94, 1.06)), caps=False)
    for k in range(4):
        d, n, P = _cara_torre(k)
        t = cerca(7, 3)
        for i in range(t):                     # las tablas de los paneles
            a, w = -1 + 2 * (i + .5) / t, 2 / t
            for z0, z1 in ((TZ0, 1.10), (1.10, TZ1)) if not malla.BAJO else ((TZ0, TZ1),):
                q = [P(a - w / 2, z0, -.002), P(a + w / 2 - .02, z0, -.002), P(a + w / 2 - .02, z1, -.002), P(a - w / 2, z1, -.002)]
                u, v, s_ = m.r.uniform(0, 3), m.r.uniform(.005, .05), m.r.uniform(.78, 1.16)
                an = (q[1] - q[0]).length
                m.cara(q, [uvr("laca", *e) for e in ((u, v), (u, v + an), (u + z1 - z0, v + an), (u + z1 - z0, v))], n, por(FONDO, s_))
        for z, h in ((TZ0 + .022, .055), (.90, .042), (1.40, .042), (TZ1 - .022, .055)):
            m.viga(P(-1, z, .004), P(1, z, .004), .030, h, reg="pintura", tono=por(CLARA, m.r.uniform(.88, 1.04)), caps=False, oculta=-n, bisel=.14)
        m.viga(P(0, TZ0, .0), P(0, TZ1, .0), .034, .022, arriba=n, reg="pintura", tono=por(CLARA, m.r.uniform(.82, .98)), caps=False, oculta=-n, bisel=0)
        for a in (-.5, .5):                    # las ventanas del último piso
            q = [P(a - .24, 1.47, .006), P(a + .24, 1.47, .006), P(a + .24, 1.67, .006), P(a - .24, 1.67, .006)]
            m.cara(q, [uvr("hueco", .1, .05)] * 4, n)
            if not malla.BAJO:
                for e in (-.24, 0, .24):
                    m.viga(P(a + e, 1.46, .010), P(a + e, 1.68, .010), .014, .014, arriba=n, reg="pintura", tono=por(CLARA, .85), caps=False, oculta=-n, bisel=0)
                for z in (1.465, 1.675):
                    m.viga(P(a - .28, z, .012), P(a + .28, z, .012), .018, .018, reg="pintura", tono=por(CLARA, .92), caps=False, oculta=-n, bisel=0)
            m.mancha(P(a, 1.46, .01), "chorro", .05, .30, .7)
    d, n, P = _cara_torre(1)                   # la puerta de la torre, al este
    q = [P(a, z, .008) for a, z in ((-.40, TZ0 + .04), (.40, TZ0 + .04), (.40, .80), (-.40, .80))]
    m.cara(q, [uvr("puertas", *e) for e in ((.0, .46), (.285, .46), (.285, .004), (.0, .004))], n, (1.05, 1.0, .95))


@pieza
def farol(m):
    """La galería, sobre sus ménsulas, y el farol: columnas doradas, la campana de alarma y el techo en punta."""
    z = TZ1
    for k in range(4):
        d, n, P = _cara_torre(k)
        for i in range(cerca(4, 3)):           # las ménsulas
            a = -1 + 2 * i / (cerca(4, 3) - 1)
            for q, (sale, h) in enumerate(((.045, .034), (.085, .032))) if not malla.BAJO else ((0, (.070, .060)),):
                c = d * (a * (medio(z) + .035 * q)) + n * medio(z) + ARRIBA * (z - .058 + .032 * q)
                m.viga(c - n * .02, c + n * sale, .034, h, reg="laca", bisel=0, tono=mad(m, ROJA, .95))
    b, zp = .325, z + .035
    m.bloque((0, 0, z + .018), (2 * b, 2 * b, .040), "tabla", .008, tono=(1.05, .82, .62))
    for k in range(4):
        d = [V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0))][k]
        n = d.cross(ARRIBA)
        m.viga(d * -b + n * b + ARRIBA * (zp + .125), d * (b + .012) + n * b + ARRIBA * (zp + .125), .026, .024, reg="pintura", tono=por(CLARA, m.r.uniform(.9, 1.05)))
        m.viga(d * -b + n * b + ARRIBA * zp, d * -b + n * b + ARRIBA * (zp + .165), .034, .034, arriba=d, reg="pintura", tono=por(CLARA, 1.02))
        u, v, fase, nu, w = m.r.uniform(.05, 2), m.r.uniform(.02, .05), m.r.uniform(0, 6), cerca(9, 3), 2 * b - .05      # el paño del reino, con pliegues

        def f(i, j):
            x, e = w * (i / nu - .5), .009 * math.sin(fase + i * 2.3) * (.4 + j)
            return d * x + n * (b + .010 + e) + ARRIBA * (zp + .118 - (.130 + .018 * math.sin(fase * 2 + i * 1.9)) * j / 2), uvr("manto", u + w * i / nu, v + .135 * j / 2), terna(1.10 + 8 * e)
        m.grilla(f, nu, 2, hacia=n)
    c, zc = .185, zp + .40
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tubo((sx * c, sy * c, zp - .01), (sx * c, sy * c, zc), .024, .021, 8, reg="viga", tono=por(OCRE, m.r.uniform(.92, 1.08)), caps=(False, False))
    for sg in (-1, 1):
        m.viga((-c - .05, sg * c, zc - .018), (c + .05, sg * c, zc - .018), .034, .040, reg="laca", tono=ROJA)
        m.viga((sg * c, -c - .05, zc - .018), (sg * c, c + .05, zc - .018), .034, .040, reg="laca", tono=ROJA)
    m.cara([V((a * c * 1.3, b_ * c * 1.3, zc + .004)) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    m.torno((0, 0, zc - .27), [(.095, 0), (.088, .02), (.072, .10), (.060, .16), (.030, .185), (.012, .20), (.012, .27)], 12, "bronce", por(BRONCE, 1.1))      # la campana
    S.en_punta(m, .405, zc - .020, zc + .46, TEJA, punta=.090, vuela=.034, sem=62.0, cola=.070, perla=.042)


@pieza
def paños_torre(m):
    """Los dos paños largos del reino, al frente y del lado de las armas."""
    for k in (0, 3):
        d, n, P = _cara_torre(k)
        za, zb, w = 1.375, .56, .28
        nu, nv, fase = cerca(4, 2), cerca(9, 3), m.r.uniform(0, 6)
        lw, lh = REG["pendon"][2] / PX, REG["pendon"][3] / PX

        def f(i, j):
            t, s_ = j / nv, i / nu
            z = za + (zb - za) * t + (.075 * (1 - abs(2 * s_ - 1)) if j == nv else 0)
            e = .012 * math.sin(fase + t * 6 + s_ * 4) * (.3 + t)
            return d * (w * (s_ - .5)) + n * (medio(z) + .040 + e) + ARRIBA * z, uvr("pendon", .008 + (lw - .016) * t, .006 + (lh - .012) * s_), terna(1.05 + 6 * e)
        m.grilla(f, nu, nv, hacia=n)
        m.tubo(P(0, za + .006, .040) - d * (w / 2 + .03), P(0, za + .006, .040) + d * (w / 2 + .03), .012, .012, 6, tono=(1.35, 1.12, .72))


def torre(m):
    with puesto(m, *TORRE):
        cuerpo_torre(m)
        farol(m)
        paños_torre(m)


# ---------- lo de adentro ----------
@pieza
def tienda(m):
    """La tienda del general, del color del reino: se ve de arriba antes que nada. Techo a cuatro aguas que se comba, con las costuras y el volado de lino."""
    cx, cy, a, b, z0, z1 = -.580, -.490, .315, .310, .60, 1.12
    with puesto(m, cx, cy, 0, 0):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.tubo((sx * a, sy * b, PATIO - .02), (sx * a, sy * b, z0 + .02), .017, .015, 6, reg="laca", tono=ROJA, caps=(False, False))
        l = .085                               # media cumbrera
        q = [V((-a - .03, -b - .03, z0)), V((a + .03, -b - .03, z0)), V((a + .03, b + .03, z0)), V((-a - .03, b + .03, z0))]
        c = [V((-l, 0, z1)), V((l, 0, z1)), V((l, 0, z1)), V((-l, 0, z1))]
        nu, nv = cerca(8, 3), cerca(6, 2)
        faja = .20                             # de 0,77 a 0,88 de la caída

        def punto(k, s_, t):
            """Sobre el agua k: s_ a lo largo, t desde arriba."""
            p = c[k].lerp(c[(k + 1) % 4], s_).lerp(q[k].lerp(q[(k + 1) % 4], s_), t)
            return p - ARRIBA * (.085 * math.sin(math.pi * t) * (1 - .35 * abs(2 * s_ - 1)) + .030 * math.sin(math.pi * s_) * t * t)
        for k in range(4):
            u, v, d = m.r.uniform(.02, 1.9), .01, (q[(k + 1) % 4] - q[k]).normalized()
            n = d.cross(ARRIBA)
            L = (q[(k + 1) % 4] - q[k]).length
            for sg, som in ((1, 1.0), (-1, .5)):
                q1 = 1 if sg > 0 or malla.BAJO else 2      # por adentro, con la mitad alcanza
                m.grilla(lambda i, j: (punto(k, i * q1 / nu, j * q1 / nv) - ARRIBA * (.004 + .020 * (q1 - 1) if sg < 0 else 0), uvr("manto", u + L * i * q1 / nu, v + .62 * j * q1 / nv), terna(som * (1.14 + .10 * math.sin(i * 2.2 + k)))), nu // q1, nv // q1, hacia=(n * .6 + ARRIBA) * sg)
            for i in range(nu):                # el volado, cortado en ondas, de lino
                e, f = punto(k, i / nu, 1), punto(k, (i + 1) / nu, 1)
                for sg in (1, -1):
                    m.cara([e, f, f - ARRIBA * .055 + n * .006, (e + f) / 2 - ARRIBA * .085 + n * .008, e - ARRIBA * .055 + n * .006], [uvr("lona", .1 + .1 * i / nu + g, .1 + h) for g, h in ((0, 0), (0, .09), (.055, .09), (.085, .045), (.055, 0))], n * sg, terna(1.0 if sg > 0 else .6))
            for i in range(nu):                # la faja de lino cosida cerca del borde
                m.cara([punto(k, (i + e) / nu, .5 + f * faja) + ARRIBA * .007 for e, f in ((0, 1.9), (1, 1.9), (1, 1.35), (0, 1.35))], [uvr("lona", .1 + .08 * (i + e), .3 + g) for e, g in ((0, .05), (1, .05), (1, 0), (0, 0))], n * .6 + ARRIBA, terna(.98))
            pts = [punto(k, 0, t / 4) + ARRIBA * .006 for t in range(5)] if not malla.BAJO else [punto(k, 0, t) + ARRIBA * .008 for t in (0, .5, 1)]
            for e, f in zip(pts, pts[1:]):     # las costuras de las esquinas
                m.viga(e, f, .034, .012, reg="lona", bisel=0, tono=1.0, caps=False)
        for x0, y0, x1, y1 in ((-a, b, a, b), (-a, -b, -a, b), (a, b, a, -b)):      # las paredes, de lino
            o, e = V((x0, y0, 0)), V((x1, y1, 0))
            d, L = (e - o).normalized(), (e - o).length
            nn, nu2 = d.cross(ARRIBA), cerca(8, 3)
            u, fase = m.r.uniform(.05, .8), m.r.uniform(0, 6)
            for sg in (1, -1):
                m.grilla(lambda i, j: (o + d * (L * i / nu2) + ARRIBA * (PATIO + (z0 - PATIO + .02) * j) + nn * (.012 * math.sin(fase + i * 2.4) * (1 - j)), uvr("lona", u + L * i / nu2, .02 + .5 * (1 - j)), terna((.86 if sg * nn.y <= 0 else .8) + .05 * math.sin(i * 2.4))), nu2, 1, hacia=nn * sg)
        for sx in (-1, 1):                     # las dos hojas de la entrada, recogidas
            m.torno((sx * (a - .035), -b, PATIO), [(.035, 0), (.030, .15), (.020, .24), (.040, z0 - PATIO)], 8, "lona", .92)
        m.cara([V((x, -b * .3, z)) for x, z in ((-a, PATIO), (a, PATIO), (a, z0), (-a, z0))], [uvr("hueco", .1, .05)] * 4, -Y)
        for x in (-l, l):
            m.torno((x, 0, z1 - .01), [(.014, 0), (.028, .03), (.012, .055), (.001, .10)], 7, "bronce", por(BRONCE, 1.4))


@pieza
def toldo(m):
    """Contra el muro del este, el abrigo de la guardia: paños del reino tendidos entre el adarve y una vara, con las costuras de lino."""
    x0, x1, y0, y1, zb, za = .50, .95, -.70, .84, .47, .66
    k = 4
    for i in range(k + 1):
        y = y0 + (y1 - y0) * i / k
        m.tubo((x0 + .01, y, PATIO - .02), (x0, y, zb + .05), .016, .013, 6, tono=(1.35, 1.12, .72), caps=(False, False))
        m.tubo((x1 - .02, y, ADARVE - .02), (x1 - .02, y, za + .03), .014, .012, 6, tono=(1.35, 1.12, .72))
    m.tubo((x0, y0 - .04, zb), (x0, y1 + .04, zb), .014, .014, 6, tono=(1.35, 1.12, .72))
    for i in range(k):
        a, b = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k
        O.lona_ancha(m, (x0 - .02, b, zb + .012), (x0 - .02, a, zb + .012), (x1 - .02, b, za), (x1 - .02, a, za), "manto" if i != 2 else "lona", flecha=.045, fleco=.055, tono=1.12 if i != 2 else .95)


def granero(m):
    """La caseta del noroeste, detrás de las armas."""
    z0, z1 = PATIO, .70
    with puesto(m, -.625, .640, 0, 0):
        S.cuerpo(m, .44, .34, z0, z1, ("pv", "c", "cc", "c"), base=False)
        S.dos_aguas(m, .295, .245, z1 - .030, .97, PARDA, (.215, .17, z1 - .02), sem=64.0, h=.10)


@pieza
def mastil(m):
    """El palo de la enseña, más alto que la torre, plantado en el patio. Devuelve de dónde sale la tela."""
    p, h = V((.44, .74, PATIO)), 3.34
    m.bloque(p + ARRIBA * .05, (.15, .15, .12), "losa", .012, tono=PIEDRA, sin=("z-",))
    m.tubo(p + ARRIBA * .10, V((p.x, p.y, h)), .027, .018, 8, reg="laca", tono=(1.1, 1.05, 1.0), segs=3, combado=.006, caps=(False, False))
    m.torno((p.x, p.y, h - .01), [(.020, 0), (.036, .012), (.022, .03), (.014, .05), (.030, .085), (.018, .14), (.001, .20)], 8, "bronce", por(BRONCE, 1.6))
    borla(m, V((p.x, p.y, h - .005)), ARRIBA, .020, .13, .060)
    return m.M @ V((p.x, p.y, h - .30))


# ---------- las armas ----------
@pieza
def borla(m, p, eje, r, largo=.18, abre=.075):
    """Crin del color del reino atada debajo del hierro. p = la atadura; cae a plomo, pegada al asta."""
    p, eje = V(p), V(eje).normalized()
    n, k = cerca(11, 5), cerca(3, 1)
    a = eje.orthogonal().normalized()
    b = eje.cross(a)
    f0 = m.r.uniform(0, 6)
    perfil = [(0, r + .012), (.30, r + abre * .62), (.72, r + abre), (1, r + abre * .80)] if k == 3 else [(0, r + .014), (1, r + abre * .95)]
    dientes = [m.r.uniform(.80, 1.18) for _ in range(n)]
    for i in range(n):
        for (t0, r0), (t1, r1) in zip(perfil, perfil[1:]):
            q = []
            for t, rr, j in ((t0, r0, i), (t0, r0, i + 1), (t1, r1, i + 1), (t1, r1, i)):
                an = f0 + 2 * math.pi * j / n
                q.append(p - eje * (largo * t * (dientes[j % n] if t == 1 else 1)) + (a * math.cos(an) + b * math.sin(an)) * rr * (1 + (.12 if i % 2 else -.08) * t))
            m.cara(q, [uvr("fleco", *e) for e in ((.05 + t0 * .3, .01 + .012 * (i % 5)), (.05 + t0 * .3, .045 + .012 * (i % 5)), (.05 + t1 * .3, .055 + .012 * (i % 5)), (.05 + t1 * .3, .0 + .012 * (i % 5)))], (q[0] + q[1] + q[2] + q[3]) / 4 - (p - eje * largo * .5), terna(m.r.uniform(.9, 1.2)))
    m.torno(p - eje * .012, [(r, 0), (r + .016, .008), (r + .016, .026), (r, .034)], cerca(9, 5), "cuerda", 1.0, giro=eje.to_track_quat('Z', 'Y').to_matrix())


def _plano(eje, ancha):
    eje = V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    return eje, a.normalized()


def _hoja(m, c, eje, a, n, lomo, filo, esp, tramos, t0=1.0, u=(0.0, 1.0), corta=3):
    """Una hoja plana entre dos curvas: lomo(s) y filo(s) dan (a lo ancho, a lo largo). Con bisel: gruesa en el lomo, nada en el filo."""
    lw, lh = REG["sable"][2] / PX, REG["sable"][3] / PX
    ts = [0, .30, .72, 1] if corta == 3 else [0, .72, 1]
    k = len(ts) - 1

    def f(i, j, sn):
        s, t = i / tramos, ts[j]
        (x0, y0), (x1, y1) = lomo(s), filo(s)
        e = esp * (1 - .25 * s) * (1.0 if t < .5 else .80 if t < .9 else 0) * (1 if s < 1 else .2)
        return c + a * (x0 + (x1 - x0) * t) + eje * (y0 + (y1 - y0) * t) + n * (sn * e), uvr("sable", .006 + (u[0] + (u[1] - u[0]) * s) * (lw - .012), .004 + t * (lh - .008)), terna(t0)
    for sn in (-1, 1):
        m.grilla(lambda i, j: f(i, j, sn), tramos, k, hacia=n * sn)
    for i in range(tramos):                    # el lomo, y los dos extremos
        q = [f(i, 0, 1), f(i, 0, -1), f(i + 1, 0, -1), f(i + 1, 0, 1)]
        m.cara([e[0] for e in q], [e[1] for e in q], (q[0][0] + q[2][0]) / 2 - (f(i, 1, 0)[0] + f(i + 1, 1, 0)[0]) / 2, terna(t0 * .8))
    for i in (0, tramos):
        q = [f(i, 0, 1), f(i, 1, 1), f(i, k, 0), f(i, 1, -1), f(i, 0, -1)]
        m.cara([e[0] for e in q], [e[1] for e in q], f(i, 1, 0)[0] - f(1 if i == 0 else tramos - 1, 1, 0)[0], terna(t0 * .85))


@pieza
def asta(m, p, alto, r, inclina, x=0.0):
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    m.tubo(p - V((*inclina, 1)) * .03, top, r * 1.12, r * .88, 8, segs=3, combado=.012, tono=m.r.uniform(.95, 1.2), caps=(False, False))
    return top, (top - p).normalized()


@pieza
def guandao(m, p, alto, largo, ancho, r, inclina, frente):
    """La hoja de media luna de los generales: ancha, curva, con el lomo dentado por un gancho. alto = hasta donde empieza la hoja."""
    top, eje = asta(m, p, alto, r, inclina)
    eje, a = _plano(eje, frente)
    n, G = eje.cross(a), eje.to_track_quat('Z', 'Y').to_matrix()
    m.torno(top - eje * .13, [(r * .95, 0), (r * 1.45, .015), (r * 1.20, .06), (r * 1.55, .10), (r * 1.35, .15), (r * .6, .19)], 10, "bronce", por(BRONCE, 1.3), giro=G)      # el cubo de bronce
    c, t0 = top + eje * .02, m.r.uniform(.95, 1.08)
    W, H = ancho, largo

    def curva(q, s):
        k = 0
        while k < len(q) - 2 and s > q[k + 1][0]:
            k += 1
        (s0, x0, y0), (s1, x1, y1) = q[k], q[k + 1]
        t = min(1, max(0, (s - s0) / (s1 - s0)))
        t = t * t * (3 - 2 * t) * .4 + t * .6
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    lomo = [(0, -.13, .0), (.2, -.17, .18), (.45, -.08, .42), (.7, .06, .68), (.88, .04, .88), (1, -.10, 1.0)]      # la punta vuelve para el lado del lomo
    filo = [(0, .12, .0), (.2, .52, .12), (.45, .88, .38), (.7, .86, .66), (.88, .56, .88), (1, -.06, 1.005)]
    f = lambda q: lambda s: (lambda e: (e[0] * W, e[1] * H))(curva(q, s))
    _hoja(m, c, eje, a, n, f(lomo), f(filo), .020, cerca(14, 5), t0, corta=cerca(3, 2))
    # el gancho del lomo
    q = [(-.14, .26), (-.44, .60), (-.24, .47), (-.06, .46)]
    for sn in (-1, 1):
        for i, j, k in ((0, 1, 2), (0, 2, 3)):
            m.cara([c + a * (q[e][0] * W) + eje * (q[e][1] * H) + n * (sn * (.012 if e in (0, 3) else .002)) for e in (i, j, k)], [uvr("sable", .3 + q[e][1] * .2, .02 + .06 * (e % 2)) for e in (i, j, k)], n * sn, terna(t0))
    borla(m, top - eje * .125, eje, r, .20, .080)


@pieza
def ji(m, p, alto, largo, ancho, r, inclina, frente, doble=True):
    """Lanza con dos medialunas a los costados, agarradas con sus puentes, los cuernos para afuera."""
    top, eje = asta(m, p, alto, r, inclina)
    eje, a = _plano(eje, frente)
    n, G = eje.cross(a), eje.to_track_quat('Z', 'Y').to_matrix()
    m.torno(top - eje * .10, [(r * .95, 0), (r * 1.40, .015), (r * 1.15, .08), (r * 1.3, .14), (r * .7, .19)], 10, "bronce", por(BRONCE, 1.3), giro=G)
    O.hoja_lanza(m, top + eje * .05, eje, frente, largo, ancho * .44)
    c, R = top - eje * .26, largo * .52
    for sg in (1, -1) if doble else (1,):
        x0 = ancho * .22                       # los cuernos, para afuera
        lomo = lambda s: (sg * (x0 + ancho * .46 * (2 * s - 1) ** 2), R * (2 * s - 1) * .96)
        filo = lambda s: (sg * (x0 + ancho * (.42 + .30 * (2 * s - 1) ** 2)), R * (2 * s - 1) * 1.05)
        _hoja(m, c, eje, a, n, lomo, filo, .015, cerca(8, 4), m.r.uniform(.96, 1.08), corta=2)
        for z in (-.30, .30):
            m.viga(c + eje * (R * z) + a * sg * r * .8, c + eje * (R * z) + a * sg * (x0 + ancho * .12), .022, .034, reg="hierro", tono=1.3, bisel=0, caps=False)
        m.torno(c - eje * .02, [(r, 0), (r * 1.3, .01), (r * 1.3, .04), (r, .05)], 8, "hierro", 1.2, giro=G)
    borla(m, top - eje * .50, eje, r, .19, .075)


@pieza
def lanza(m, p, alto, largo, ancho, r, inclina, frente):
    top, eje = asta(m, p, alto, r, inclina)
    G = eje.to_track_quat('Z', 'Y').to_matrix()
    m.torno(top - eje * .09, [(r * .95, 0), (r * 1.35, .012), (r * 1.15, .07), (r * .62, .17)], 8, "hierro", 1.2, giro=G)
    O.hoja_lanza(m, top + eje * .04, eje, frente, largo, ancho)
    borla(m, top - eje * .085, eje, r, .19, .075)


# (arma, en qué punto del muro oeste (al norte), hasta dónde llega el asta, largo y ancho del hierro, cuánto se inclina al oeste y al norte)
ARMAS = [(guandao, .97, 2.12, 1.00, .46, .012, .010), (ji, .66, 2.40, .56, .46, .085, .0), (lanza, .40, 2.12, .54, .165, -.060, .0),
         (guandao, .12, 1.62, .86, .40, .010, -.01), (lanza, -.12, 1.62, .48, .150, -.095, -.01), (ji, -.36, 1.40, .46, .38, .040, -.015), (lanza, -.62, 1.16, .44, .140, -.050, -.02)]
AFUERA = MURO + TALUD + .062                  # a cuánto del medio va el pie de las armas


@pieza
def armas(m):
    """El manojo de armas gigantes del oeste, más altas que la torre, atadas a dos varas; la de abajo, agarrada a los tacos del muro."""
    pies = []
    for f, y, h, largo, ancho, ix, iy in ARMAS:
        g = m.r.uniform(-.16, .16) - math.radians(GIRO)      # la hoja, de cara a la cámara
        q = V((-AFUERA, y, 0))
        f(m, q, h, largo, ancho, .040, (ix + .035, iy), (-math.cos(g), -math.sin(g), 0) if f is not lanza else (math.cos(g), math.sin(g), 0))
        pies.append((q, V((ix + .035, iy, 1))))
    for z in (.46, 1.08):
        for (p, e), (q, f) in zip(pies, pies[1:]):
            u, v = p + e * z + V((.045, 0, 0)), q + f * z + V((.045, 0, 0))
            s = (v - u) * .08
            m.tubo(u - s + ARRIBA * m.r.uniform(-.02, .02), v + s + ARRIBA * m.r.uniform(-.02, .02), .023, .020, 6, tono=m.r.uniform(.9, 1.3))
        for p, e in pies:
            soga(m, p + e * (z - .02), .046, e)
    for y in (.86, .08, -.62):                 # los tacos largos que la sostienen
        m.viga((-MURO + .02, y, .47), (-AFUERA - .02, y - .01, .465), .046, .046, tono=.9)
    for p, e in pies:
        O.piedras_al_pie(m, [p + V((-.05, .03, 0)), p + V((.02, -.06, 0))], m.r, (.024, .044))


@pieza
def paños_muro(m):
    """La faja del reino que en el dibujo del mapa corre al pie de las armas: paños colgados de una vara, contra la tierra clara."""
    x, z = -MURO - TALUD * .35 - .030, .455
    for y0, y1 in ((.72, .42), (.36, .05), (-.01, -.33), (-.39, -.72)):
        O.colgadura(m, V((x, (y0 + y1) / 2, z)), V((0, -1, 0)), y0 - y1, m.r.uniform(.32, .38), n=V((-1, 0, 0)), rota=.12, vara=False, dorso=False, tono=1.08)


# ---------- el escudo ----------
@pieza
def escudo_tigre(m):
    """El escudo de a pie, enorme, parado en su puntal a la derecha del portón. La cara la pinta pintores.tigre: las medidas son las mismas."""
    W, H = .72, 1.16
    c, n = V((.935, -1.530, .020)), V((-.13, -.97, .185)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)                             # para arriba, sobre la tabla
    e = lambda x, y, z=0.0: c + a * x + b * (H - y) + n * z          # y baja desde la punta de las orejas
    uv = lambda x, y: uvr("tigre", .003 + (REG["tigre"][2] / PX - .006) * y / H, .003 + (REG["tigre"][3] / PX - .006) * (.5 + x / W))
    ancho = lambda t: .325 + .020 * math.sin(math.pi * min(1, t * 1.25)) - .075 * max(0, t - .62) ** 1.5 * 4
    arriba = lambda s: .085 + .050 * s * s
    abajo = lambda s: H - .010 - .055 * s * s
    bulto = lambda x, y: .026 * math.exp(-(((abs(x) - .150) / .070) ** 2 + ((y - .456) / .050) ** 2)) + .050 * math.exp(-((x / .100) ** 2 + ((y - .625) / .085) ** 2)) + .030 * math.exp(-(((abs(x) - .14) / .13) ** 2 + ((y - .365) / .040) ** 2)) - .014 * math.exp(-((x / .15) ** 2 + ((y - .82) / .06) ** 2))
    comba = lambda s: .070 * (1 - s * s)
    nu, nv = cerca(14, 6), cerca(20, 7)

    def f(i, j, atras=False):
        s, t = 2 * i / nu - 1, j / nv
        y = arriba(s) + (abajo(s) - arriba(s)) * t
        x = s * ancho(t)
        return e(x, y, comba(s) - .020 if atras else comba(s) + bulto(x, y)), uv(x, y) if not atras else uvr("tablon", .1 + y, .28 + x * .6), terna(1.0) if not atras else (.75, .66, .58)
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: f(i * nu // 2, j * nv // cerca(4, 1) if not malla.BAJO else j * nv, True), 2, cerca(4, 1), hacia=-n)
    k = cerca(12, 6)
    for sg in (-1, 1):                         # las orejas: van detrás de la tabla y pasan de su borde
        cx, cy, R = .238, .092, .088
        pts = [(sg * (cx + R * math.cos(2 * math.pi * i / k)), cy + R * 1.02 * math.sin(2 * math.pi * i / k)) for i in range(k)]
        m.cara([e(x, y, .018) for x, y in pts], [uv(x, y) for x, y in pts], n)
        m.cara([e(x, y, -.012) for x, y in pts], [uvr("tablon", .1 + y, .1 + x * .3 + .1) for x, y in pts], -n, (.7, .62, .55))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            m.viga(e(x0, y0, .003), e(x1, y1, .003), .020, .040, arriba=n, bisel=0, reg="bronce", tono=por(BRONCE, 1.25), caps=False)
    borde = [f(i, 0)[0] for i in range(0, nu + 1, 2)] + [f(nu, j)[0] for j in range(cerca(2, 1), nv + 1, cerca(2, 1))]
    borde += [f(i, nv)[0] for i in range(nu - 2, -1, -2)] + [f(0, j)[0] for j in range(nv - cerca(2, 1), 0, -cerca(2, 1))]
    for p, q in zip(borde, borde[1:] + borde[:1]):
        m.viga(p - n * .008, q - n * .008, .026, .046, arriba=n, bisel=cerca(.2, 0), reg="bronce", tono=por(BRONCE, m.r.uniform(1.1, 1.4)), caps=False)
    if not malla.BAJO:
        for p in borde[::2]:
            m.torno(p + n * .014, [(.013, 0), (.009, .008), (.001, .011)], 6, "bronce", por(BRONCE, 1.8), giro=Matrix((a, b, n)).transposed())
    top = e(0, .40, -.01)                      # el puntal, y el listón donde apoya
    m.viga(e(-.24, .40, -.012 + comba(.7) * 0), e(.24, .40, -.012), .040, .030, arriba=n, tono=.9)
    m.viga(top, V((top.x + .04, -MURO - TALUD - .035, .02)), .040, .040, tono=1.0)


# ---------- lo que se usa ----------
@pieza
def tambor(m):
    """El tambor de guerra, en su caballete, sobre el baluarte del sudoeste."""
    c = V((-ESQUINA + .02, -ESQUINA + .02, ALTO_BALUARTE + .27))
    eje = V((.10, -.90, .42)).normalized()     # el parche, de cara al que llega
    G = eje.to_track_quat('Z', 'Y').to_matrix()
    R, L = .165, .24
    m.torno(c - eje * L / 2, [(R * .92, 0), (R * 1.10, L * .25), (R * 1.16, L * .5), (R * 1.10, L * .75), (R * .92, L)], 16, "manto", 1.0, giro=G)
    for z in (.0, L - .022):
        m.torno(c - eje * (L / 2 - z), [(R * .93, 0), (R * .985, .004), (R * .985, .018), (R * .93, .022)], 16, "bronce", por(BRONCE, 1.1), giro=G)
    k = cerca(16, 8)
    a, b = G @ V((1, 0, 0)), G @ V((0, 1, 0))
    r = REG["parche"][2] / PX / 2
    for sg in (1, -1):
        m.cara([c + eje * (sg * L * .50) + (a * math.cos(2 * math.pi * i / k) + b * math.sin(2 * math.pi * i / k)) * R * .935 for i in range(k)], [uvr("parche", r + .96 * r * math.cos(2 * math.pi * i / k), r + .96 * r * math.sin(2 * math.pi * i / k)) for i in range(k)], eje * sg, (.92, .86, .78))
    lat = V((-eje.y, eje.x, 0)).normalized()
    alto = c.z + R + .085
    for sg in (-1, 1):                         # el marco: dos postes con su pie, y arriba el travesaño de puntas levantadas
        q = V((c.x, c.y, 0)) + lat * (sg * (R * 1.16 + .030))
        m.viga(q + ARRIBA * ALTO_BALUARTE, q + ARRIBA * alto, .034, .034, reg="laca", tono=mad(m, ROJA, .95), bisel=0, caps=False)
        d = V((eje.x, eje.y, 0)).normalized()
        m.viga(q - d * .12 + ARRIBA * (ALTO_BALUARTE + .02), q + d * .12 + ARRIBA * (ALTO_BALUARTE + .02), .034, .036, reg="laca", tono=mad(m, ROJA, .85), bisel=0)
        m.viga(q + ARRIBA * (c.z + .03), c + lat * (sg * R * 1.0) + ARRIBA * .03, .022, .022, reg="hierro", bisel=0, tono=1.1, caps=False)
        o = V((c.x, c.y, alto))
        m.viga(o, o + lat * (sg * .235) + ARRIBA * .012, .040, .042, reg="laca", tono=ROJA, bisel=0, caps=False)
        m.viga(o + lat * (sg * .230) + ARRIBA * .010, o + lat * (sg * .300) + ARRIBA * .055, .036, .036, reg="caballete", tono=S.FILETE, bisel=0)


@pieza
def banderola(m, p, alto, l=.34, h=.20, d=(1, 0, 0)):
    """Un banderín triangular de dientes, con su flama de lino: está duro, de tela gruesa."""
    p, d = V(p), V(d).normalized()
    n = d.cross(ARRIBA)
    m.tubo(p, p + ARRIBA * alto, .013, .009, 6, tono=(1.35, 1.12, .72), caps=(False, False))
    m.torno(p + ARRIBA * (alto - .005), [(.011, 0), (.018, .015), (.010, .04), (.001, .075)], 6, "bronce", por(BRONCE, 1.6))
    nu, f = cerca(6, 2), m.r.uniform(0, 6)
    u, v = m.r.uniform(.05, 2.2), m.r.uniform(.02, .45)
    for sg in (1, -1):
        def g(i, j):
            s, t = i / nu, j / 2
            z = alto - .02 - h * (t * (1 - s * .55) + s * .275) - .05 * s * s
            return p + d * (.010 + l * s * (1 - .10 * abs(t - .5) * (i == nu) * 4)) + ARRIBA * z + n * (.030 * math.sin(f + s * 6.5 + t) * s + .0015 * sg), uvr("manto", u + l * s, v + h * t), terna(1.18 + .22 * math.cos(f + s * 6.5 + t))
        m.grilla(g, nu, 2, hacia=n * sg)
        e, w = [g(0, j)[0] for j in (0, 2)], .030            # la vaina de lino, contra el palo
        m.cara([e[0] + n * .002 * sg, e[0] + d * w + n * .003 * sg, e[1] + d * w + n * .003 * sg, e[1] + n * .002 * sg], [uvr("lona", *q) for q in ((.1, .1), (.13, .1), (.13, .3), (.1, .3))], n * sg, terna(.95))


def banderolas(m):
    e, z = ESQUINA, ALTO_BALUARTE
    for p, alto, d in (((e + .12, -e + .02, z), .66, (1, .1, 0)), ((e + .05, e + .05, z), .62, (1, 0, 0)), ((-e - .02, e + .08, z), .60, (1, -.1, 0)),
                       ((PUERTA[0] - .43, PUERTA[1] + .16, PISO_PUERTA), .60, (-1, -.15, 0)), ((MURO - .05, .16, ADARVE), .66, (1, .05, 0))):
        banderola(m, p, alto, d=d)


@pieza
def fogata(m):
    """La almenara del baluarte del sudeste: un cajón de ladrillo con brasas, para avisar con humo. Devuelve de dónde sale."""
    c = V((ESQUINA - .06, -ESQUINA + .03, ALTO_BALUARTE))
    m.torno(c, [(.115, 0), (.095, .15), (.100, .17), (.078, .17), (.070, .11), (.001, .10)], 8, "ladrillo", (1.25, 1.15, 1.05))
    m.mancha(c + ARRIBA * .16, "hollin", .13, 0, .9)
    for a in (.4, 2.4, 4.4):
        m.tubo(c + V((math.cos(a) * .06, math.sin(a) * .06, .11)), c + V((-math.cos(a) * .04, -math.sin(a) * .04, .23)), .013, .010, 5, tono=.35)
    return m.M @ (c + ARRIBA * .24)


@pieza
def antorcha(m, p, n):
    """Canasto de hierro; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    m.viga(p, p + n * .085 + ARRIBA * .01, .014, .014, reg="hierro", bisel=0)
    a = p + n * .085 - ARRIBA * .05
    m.tubo(a, a + ARRIBA * .13, .012, .014, 6, tono=.8)
    m.torno(a + ARRIBA * .115, [(.014, 0), (.028, .02), (.034, .048), (.026, .048), (.012, .02)], 8, "hierro", 1.0)
    m.mancha(p + ARRIBA * .25, "hollin", .13, 0, .8)
    return m.M @ (a + ARRIBA * .165)


@pieza
def guardian(m, x, y, mira, e=1.0):
    """Uno de los dos guardianes de bronce de la lámina de la sede: un león sentado, con la melena en rulos, sobre su pedestal con el paño del reino."""
    h = .13
    m.bloque((x, y, h / 2), (.150, .150, h), "losa", .010, tono=por(PIEDRA, .92), sin=("z-",))
    m.bloque((x, y, h * .52), (.158, .158, h * .52), "tablon", 0, tono=(1.1, 1.05, 1.0), x=1.0, sin=("z-", "z+"))
    t = por(BRONCE, 1.0)
    lejos = malla.BAJO
    with puesto(m, x, y, h, -14 * mira):
        b = lambda c, r, z, k=1.0, n=7: m.torno(V(c) * e, [(r * .60 * e, 0), (r * e, z * .32 * e), (r * .90 * e, z * .68 * e), (r * .42 * e, z * .93 * e), (.001, z * e)], n if not lejos else 5, "bronce", por(t, k * m.r.uniform(.92, 1.08)))
        caja = lambda c, w, k=1.0, g=0.0, incl=(0, 0): m.bloque(V(c) * e, V(w) * e, "bronce", .006 * (not lejos), math.radians(g), incl, por(t, k))
        b((0, .036, 0), .050, .098)            # la grupa, sentada
        m.tubo(V((0, .026, .018)) * e, V((0, -.020, .118)) * e, .046 * e, .036 * e, 8 if not lejos else 5, reg="bronce", tono=por(t, .92), caps=(False, False))      # el lomo, que sube derecho
        for s_ in (-1, 1):                     # las manos, plantadas, con su garra; y las patas recogidas
            m.tubo(V((s_ * .029, -.050, .006)) * e, V((s_ * .025, -.022, .088)) * e, .012 * e, .017 * e, 6 if not lejos else 4, reg="bronce", tono=t, caps=(False, False))
            caja((s_ * .030, -.058, .009), (.032, .036, .018), 1.25)
            if not lejos:
                b((s_ * .046, .014, .0), .022, .048, 1.0, 6)
        if not lejos:                          # la cola, una llama parada contra el lomo
            m.tubo(V((0, .080, .030)) * e, V((0, .062, .135)) * e, .017 * e, .004 * e, 6, reg="bronce", tono=por(t, 1.1))
        with puesto(m, 0, -.026 * e, .104 * e, 26 * mira):
            gira = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))        # el eje del torno, hacia adelante
            m.torno(V((0, .024, .030)) * e, [(.030 * e, 0), (.058 * e, .010 * e), (.060 * e, .026 * e), (.040 * e, .040 * e)], 9 if not lejos else 6, "bronce", por(t, .74), giro=gira)      # la melena, un disco parejo atrás de la cara
            b((0, -.022, .0), .040, .066, 1.05, 9)                   # la cabeza, grande
            caja((0, -.056, .024), (.040, .034, .018), 1.40)         # el hocico, y abajo la boca abierta con la quijada
            if not lejos:
                m.bloque(V((0, -.052, .004)) * e, V((.034, .026, .009)) * e, "bronce", 0, tono=por(t, 1.10), sin=("y+",))
                for s_ in (-1, 1):             # las cejas
                    b((s_ * .017, -.046, .036), .013, .020, 1.45, 5)
                for i in range(6):             # los rulos, en rueda
                    an = math.pi * (-.10 + 1.20 * i / 5)
                    m.torno(V((math.cos(an) * .056, .002, .030 + math.sin(an) * .054)) * e, [(.016 * e, 0), (.013 * e, .011 * e), (.001, .015 * e)], 5, "bronce", por(t, 1.2), giro=gira)


def leones(m):
    for sg in (-1, 1):
        guardian(m, PUERTA[0] + sg * .345, -1.480, -sg, 1.15)


@pieza
def flechas(m):
    """Las del último ataque, clavadas en la tierra del muro y en el escudo. De lejos no se ven."""
    if malla.BAJO:
        return
    for p, d in (((-.60, -MURO - .03, .42), (.20, -1, .30)), ((-.42, -MURO - .04, .30), (-.10, -1, .22)), ((-1.02, -MURO - .07, .52), (.10, -1, .36)), ((-.93, -MURO - .07, .31), (.25, -1, .25)), ((.71, -1.49, .24), (.12, -1, .46)), ((1.13, -1.42, .80), (-.10, -1, .52)),
                 ((MURO + .04, -.30, .40), (1, -.1, .3)), ((MURO + .04, .22, .30), (1, .1, .25))):
        p, d = V(p), V(d).normalized()
        m.tubo(p - d * .02, p + d * .17, .0055, .0050, 5, tono=(1.35, 1.15, .80), caps=(False, False))
        a = d.cross(ARRIBA).normalized()
        for e in (a, d.cross(a)):
            for sg in (1, -1):
                m.cara([p + d * .115, p + d * .165, p + d * .172 + e * .016, p + d * .125 + e * .016], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .02), (0, .02))], d.cross(e) * sg, (.92, .90, .86))
                m.cara([p + d * .115, p + d * .165, p + d * .172 - e * .016, p + d * .125 - e * .016], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .02), (0, .02))], d.cross(e) * sg, (.92, .90, .86))


@pieza
def afuera(m):
    """Lo que se usa, al pie: la obra de remendar el muro, a la izquierda del portón, y las tablas sobre el barro."""
    for i, (x, y, g) in enumerate(((.20, -1.455, .02), (.17, -1.525, -.05), (.24, -1.600, .06))):
        e = V((math.cos(g), math.sin(g), 0)) * .22
        m.tabla(V((x, y, .012 + .003 * i)) - e, V((x, y, .012 + .003 * i)) + e, .068, .020, ARRIBA, (.98, .86, .72), rota=.03)
    for x, y, r, h in ((-.42, -1.40, .060, .135), (-.54, -1.415, .050, .11)):
        S.tinaja(m, (x, y, 0), r, h, (.30, .135, .065), x < -.45)
    for i in range(cerca(3, 2)):               # ladrillos nuevos, apilados
        for j in range(3 - i):
            m.bloque((-.80 + .085 * j + .04 * i, -1.40, .021 + .042 * i), (.080, .10, .040), "ladrillo_gris", .005, m.r.uniform(-.06, .06), tono=por(LADRILLO, m.r.uniform(1.0, 1.2)), sin=("z-",))
    S.canasto(m, (-.655, -1.465, 0), .055, .070, 1.1)
    for _ in range(9):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.05, 1.05)
        q = [(s_, -MURO - .16), (MURO + .16, s_), (s_, MURO + .16), (-MURO - .20, s_)][k]
        for _ in range(m.r.choice((2, 4))):
            x, y, h = q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.04, .04), m.r.uniform(.05, .11)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.54:
                ob.yuyo(m, (x, y, 0), h, 5)
    flechas(m)


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_)
CARBON = (.26, .22, .20)


@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.045):
    """Terrones, ladrillos sueltos y tejas al pie de lo que se cayó."""
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        if m.r.random() < .75:
            m.bloque(c + ARRIBA * .018, (.085, .050, .040), "ladrillo_gris", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(LADRILLO, m.r.uniform(.7, 1.05)), jit=.006)
        else:
            q = m.r.uniform(.6, 1.3) * alto
            m.roca(c, q, .75, m.r.uniform(.60, .92), reg="tapial")


@pieza
def agujero(m, c, a, b, w, h, puntas=9, tirantes=3, tejas=True):
    """Un hueco de bordes rotos sobre un techo: a y b, a lo ancho y para arriba, sobre el paño. Lo cruzan los tirantes quemados."""
    c, a, b = V(c), V(a).normalized(), V(b).normalized()
    n = a.cross(b)
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.72, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.72, 1.18)) for i in range(puntas)]
    p = [c + a * x + b * y for x, y in k]
    for i in range(puntas):
        m.cara([c, p[i], p[(i + 1) % puntas]], [uvr("hueco", .1, .05)] * 3, n, (.5, .5, .5))
        q, e = p[i].lerp(p[(i + 1) % puntas], .5), (p[(i + 1) % puntas] - p[i])
        if tejas and (not malla.BAJO or i % 2 == 0):      # el borde: tejas levantadas, o la tela quemada
            m.viga(q - e * .5 + n * .004, q + e * .5 + n * m.r.uniform(.006, .022), .050, .018, arriba=n, reg="lomera", bisel=0, tono=m.r.uniform(.45, .85), caps=False)
        elif not tejas:
            m.viga(p[i] + n * .003, p[(i + 1) % puntas] + n * .003, .040, .010, arriba=n, reg="viga", bisel=0, tono=CARBON, caps=False)
    for i in range(tirantes):
        x = w * ((i + .5) / tirantes - .5) * .8
        m.viga(c + a * (x + m.r.uniform(-.02, .02)) - b * h * .55 + n * .008, c + a * x + b * h * .50 + n * .012, .026, .026, arriba=n, bisel=0, tono=por(CARBON, m.r.uniform(.8, 1.6)))


def golpes(m):
    """Dañado: el antepecho de la izquierda del portón en el suelo, un boquete en el techo de la puerta y otro en el muro."""
    cx, cy, z1 = PUERTA[0], PUERTA[1] + .035, PISO_PUERTA + .35
    d = V((0, .177, .210)).normalized()
    agujero(m, (cx + .13, cy - .098, z1 + .222), (1, 0, 0), d, .30, .20)
    escombros(m, -.92, -.36, -1.41, -1.31, 16, alto=.052)
    escombros(m, -.72, -.32, -1.16, -1.00, 6, ADARVE, .045)
    n, p = base((-.72, -MURO, 0), (1, 0, 0))
    filo = [(.02, .575), (.09, .47), (.07, .38), (.14, .27), (.16, .16), (.19, .26), (.18, .36), (.25, .43), (.24, .50), (.33, .575)]
    q = [p(x, z, TALUD * (1 - z / ADARVE) + .020) for x, z in filo]
    c = p(.16, .42, TALUD * .27 + .012)        # la cáscara que se desmoronó, desde el borde de arriba: se ve la tierra húmeda de adentro
    for i in range(len(q)):
        j = (i + 1) % len(q)
        m.cara([c, q[i], q[j]], [uvr("tapial", 1 + e.x, .3 - e.z * .3) for e in (c, q[i], q[j])], n, [(.20, .16, .13)] + [(.44, .37, .31)] * 2)
        if i % 2:    # y los cascotes que quedaron agarrados al borde
            m.roca(q[i].lerp(q[j], .5) - n * .012, m.r.uniform(.024, .036), .9, m.r.uniform(.85, 1.05), reg="tapial")


def incendio(m):
    """Muy dañado: el techo de la torre abierto, la tienda quemada y vigas caídas sobre el adarve y el portón."""
    with puesto(m, *TORRE):
        zc = TZ1 + .435
        e, c = V((0, -.405, zc - .020)), V((0, 0, zc + .46))
        d = (c - e).normalized()
        agujero(m, e.lerp(c, .46) + V((0, -.036, -.030)), (1, 0, 0), d, .30, .26, tirantes=3)
    with puesto(m, -.580, -.490, 0, 0):
        e, c = V((0, -.34, .60)), V((0, 0, 1.12))
        agujero(m, e.lerp(c, .45) + V((.03, -.010, -.034)), (1, 0, 0), (c - e).normalized(), .32, .32, 11, 0, tejas=False)
        e, c = V((-.345, 0, .60)), V((-.085, 0, 1.12))
        agujero(m, e.lerp(c, .45) + V((-.010, .05, -.030)), (0, -1, 0), (c - e).normalized(), .26, .28, 9, 0, tejas=False)
    for a, b in (((.02, -1.62, .02), (.30, -1.35, .52)), ((.62, -1.10, .02 + PISO_PUERTA), (.80, -.72, .62)), ((-.20, -.30, .10), (-.52, .10, .62))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, 1.00, 1.14, -.60, .30, 7, ADARVE, .050)
    escombros(m, .10, .52, -1.56, -1.42, 6, alto=.050)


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
    m, suelta, golpe, fuego = Malla(6300), Malla(6301), Malla(6302), Malla(6303)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(suelta, 0, 0, 0, GIRO):
        muralla(m, suelta); van("muralla")
        patio(m); van("patio")
        macizo(m); van("macizo")
        entrada(m); van("entrada")
        pabellon(m); van("pabellón")
        torre(m); van("torre")
        tienda(m); van("tienda")
        toldo(m); van("toldo")
        granero(m); van("granero")
        LUGARES["bandera"] = mastil(m); van("mástil")
        armas(m); van("armas")
        paños_muro(m); van("paños")
        escudo_tigre(m); van("escudo")
        tambor(m); van("tambor")
        banderolas(m); van("banderolas")
        LUGARES["Almenara"] = fogata(m); van("almenara")
        for i, sg in enumerate((-1, 1)):
            LUGARES[f"Antorcha{i + 1}"] = antorcha(m, (PUERTA[0] + sg * .345, PUERTA[1] - FONDO_P - .012, .62), (0, -1, 0))
        leones(m); van("antorchas y leones")
        afuera(m); van("afuera")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 6, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_antepecho": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    S.bandera().objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.018, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Almenara", "Antorcha1", "Antorcha2")}}
    obras = taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], S, O, ob)
    ARMAS[:] = [(globals()[f.__name__], *q) for f, *q in ARMAS]      # la lista tenía las de antes de que la obra las envolviera
    taller.sacar("china_fuerte", armar, (1024, 1024), 6, extras=bandera, salida=etnia.carpeta(D), obras=obras)
    taller.anotar("edificios/edificio5_etnia6.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
