"""Lo que comparten los edificios vikingos de trabajo (fábrica, guerra, posada, torre, puerto, mercado): paredes de troncos y de duelas, el techo de tejuela a dos
aguas con sus tablas talladas y un dragón en cada punta, como el de la torre del fuerte, y el faldón de turba. Está en una carpeta aparte para que
construir.sh no lo tome por un edificio. Importar después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import sys

import etnia
import fuerte as F      # antes que cualquier neutro: ellos ponen adelante arte/normandos, donde hay otro fuerte.py
import malla
import obra as O
import partes as Q
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

cerca, puesto, dragon = F.cerca, F.puesto, F.dragon
TRONCO, ROBLE, BREA, VIGA, TEJUELA, PALO = (1.16, .98, .78), (1.12, .92, .74), F.BREA, F.VIGA, F.TEJUELA, Q.PALO
GRANITO = (.66, .68, .71)
REINO = (1.50, 1.42, 1.36)                    # la tejuela pintada, como la del fuerte
TURBA = (1.10, 1.14, .92)


def neutro(nombre):
    """El edificio de todos, cargado aparte: este archivo suele llamarse igual."""
    e = importlib.util.spec_from_file_location(nombre + "_neutro", etnia.RAIZ / f"arte/edificios/{nombre}.py")
    N = importlib.util.module_from_spec(e)
    sys.modules[e.name] = N
    e.loader.exec_module(N)
    return N


# ---------- paredes ----------
def _libres(L, z0, z1, huecos, corte=None):
    libres = [(0.0, L)]
    for x, z, w, h in huecos:
        if z < z1 - .02 and z + h > z0 + .02:
            libres = [q for a, b in libres for q in ((a, min(b, x)), (max(a, x + w), b)) if q[1] - q[0] > .03]
    if corte:
        n, r = 40, []
        for a, b in libres:
            xs = [a + (b - a) * i / n for i in range(n + 1) if corte(a + (b - a) * i / n) > (z0 + z1) / 2]
            if xs and xs[-1] - xs[0] > .04:
                r.append((xs[0], xs[-1]))
        libres = r
    return libres


@pieza
def troncos(m, o, d, L, z0, z1, huecos=(), tapado=(), tono=TRONCO, corte=None, alto=.108, sobra=.045, fondo=.08):
    """Pared de troncos acostados, uno sobre otro, con las puntas que asoman en las esquinas. huecos = [(x, z, ancho, alto)], con lo oscuro adentro; tapado =
    lo mismo, donde se apoya otra cosa; corte(x) = hasta dónde llega."""
    o, d, t = V(o), V(d).normalized(), terna(tono)
    n = d.cross(ARRIBA)
    m.muro(o - n * .040 + ARRIBA * z0, d, L, z1 - z0, "tablon", [(x, z - z0, w, h) for x, z, w, h in huecos], paso=.4, fondo=fondo, tono=(.20, .16, .13), corte=(lambda x: corte(x) - z0) if corte else None)
    k = max(1, round((z1 - z0) / (alto * cerca(1, 1.5))))
    h = (z1 - z0) / k
    for i in range(k):
        for a, b in _libres(L, z0 + h * i, z0 + h * (i + 1), (*huecos, *tapado), corte):
            r = h * .54
            a -= m.r.uniform(.4, 1.0) * sobra if a <= 0 else 0
            b += m.r.uniform(.4, 1.0) * sobra if b >= L else 0
            z, q = z0 + h * (i + .5), m.r.uniform(-.004, .004)
            m.tubo(o + d * a - n * .024 + ARRIBA * (z - q), o + d * b - n * .024 + ARRIBA * (z + q), r, r * m.r.uniform(.90, 1.0), 8, tono=por(t, m.r.uniform(.78, 1.12)))


@pieza
def duelas(m, o, d, L, z0, z1, huecos=(), tono=BREA, corte=None, ancho=.075, soleras=True):
    """Tablas embreadas de pie; corte(x) = hasta dónde llega cada una, para los hastiales. huecos = [(x, z, ancho, alto)]."""
    o, d = V(o), V(d).normalized()
    n, k = d.cross(ARRIBA), max(2, round(L / (ancho * cerca(1, 1.9))))
    for i in range(k):
        a, b = L * i / k, L * (i + 1) / k
        tramos = [(z0, z1)]
        for x, z, w, h in huecos:
            if x < (a + b) / 2 < x + w:
                tramos = [q for p, r in tramos for q in ((p, min(r, z)), (max(p, z + h), r)) if q[1] - q[0] > .01]
        for za, zb in tramos:
            arr = [(a, zb), (b, zb)] if not corte or zb < z1 - 1e-4 else [(a, corte(a)), *([(L / 2, corte(L / 2))] if a < L / 2 - 1e-3 and b > L / 2 + 1e-3 else []), (b, corte(b))]
            if max(z for _, z in arr) < za + .01:
                continue
            q = [(b, za), (a, za), *arr]
            sale = m.r.uniform(0, .006)
            m.cara([o + d * x + ARRIBA * z + n * sale for x, z in q], [uvr("tablon", .1 + (z - z0) % 3, .008 + (x - a) / (b - a) * .125) for x, z in q], n, por(tono, m.r.uniform(.80, 1.24)))
    for x, z, w, h in huecos:
        m.cara([o + d * a + ARRIBA * b - n * .03 for a, b in ((x - .04, z - .02), (x + w + .04, z - .02), (x + w + .04, z + h + .02), (x - .04, z + h + .02))], [uvr("hueco", .1, .05)] * 4, n, (.8, .8, .8))
        for q in (x, x + w):
            m.viga(o + d * q + ARRIBA * (z - .03) + n * .012, o + d * q + ARRIBA * (z + h + .03) + n * .012, .034, .040, arriba=d, tono=por(VIGA, m.r.uniform(.85, 1.0)), oculta=-n)
        for e in (z, z + h):
            m.viga(o + d * (x - .04) + ARRIBA * e + n * .016, o + d * (x + w + .04) + ARRIBA * e + n * .016, .036, .034, tono=por(VIGA, m.r.uniform(.85, 1.0)), oculta=-n)
    for z in (z0 + .025, z1 - .025) if soleras else ():
        m.viga(o - d * .01 + ARRIBA * z + n * .014, o + d * (L + .01) + ARRIBA * z + n * .014, .040, .055, tono=por(VIGA, m.r.uniform(.78, .94)), oculta=-n)


def postes(m, pts, z0, z1, r=.040, tono=VIGA):
    for x, y in pts:
        m.tubo((x, y, z0), (x, y, z1), r, r * .9, 8, tono=por(tono, m.r.uniform(.84, 1.02)), caps=(False, True))


@pieza
def aspa(m, o, d, L, z0, z1, tono=VIGA):
    """Dos vigas cruzadas a la vista sobre las tablas: la marca de la torre del fuerte."""
    o, d = V(o), V(d).normalized()
    n = d.cross(ARRIBA)
    for sg in (0, 1):
        a, b = (0, L) if sg else (L, 0)
        m.viga(o + d * a + ARRIBA * z0 + n * (.012 + .010 * sg), o + d * b + ARRIBA * z1 + n * (.012 + .010 * sg), .030, .046, tono=por(tono, m.r.uniform(.80, .96)), caps=False, bisel=cerca(.18, 0), oculta=-n)


# ---------- techos ----------
@pieza
def dos_aguas(m, L, W, zw, zr, alero=.12, hastial=.12, tonos=(REINO, TEJUELA), punta="dragon", hastiales=(True, True), s=.115, u=3.4, hund=(.045, .028), puntas=(True, True),
              ventana=False):
    """Techo de tejuela muy empinado, con la cumbrera a lo largo de X y el origen en el medio. L x W son los muros; zw, donde terminan; zr, la cumbrera. tonos = el
    agua del frente (-Y) y la de atrás: REINO es la pintada. punta = "dragon" | "tijera" | None. Devuelve z(x, y), la cara de arriba."""
    p = (zr - zw) / (W / 2)
    vx, vy, ze = L / 2 + hastial, W / 2 + alero, zw - p * alero

    def hunde(q):
        q = V(q)
        t = min(1, abs(q.y) / vy)
        return -hund[0] * math.sin(math.pi * t) - hund[1] * (1 - (q.x / vx) ** 2) * (1 - t)
    alto = lambda x, y: zr - p * abs(y) + hunde((x, y, 0))
    for sg, tono in zip((-1, 1), tonos):
        reino = tono is REINO
        m.tejado((-vx, sg * vy, ze) if sg < 0 else (vx, vy, ze), (vx, sg * vy, ze) if sg < 0 else (-vx, vy, ze), (-vx * 1.03, 0, zr) if sg < 0 else (vx * 1.03, 0, zr), (vx * 1.03, 0, zr) if sg < 0 else (-vx * 1.03, 0, zr),
                 tono, hunde, (lambda f, x: True) if reino else None, u=u + sg, grueso=.020, faltan=.010 if reino else .020, suelto=1.15)
        for i in range(cerca(5, 0)):          # las puntas de los cabios, abajo del alero
            x = -vx * .86 + 1.72 * vx * i / 4
            m.viga((x, sg * (vy - .015), alto(x, vy) - .035), (x, sg * (W / 2 - .02), alto(x, W / 2) - .035), .030, .036, tono=por(VIGA, m.r.uniform(.72, .9)), bisel=0)
    for sg, va in zip((-1, 1), hastiales):
        x = sg * L / 2
        if va:
            o, d = V((x, -W / 2, 0)) if sg > 0 else V((x, W / 2, 0)), V((0, sg, 0))
            corte = lambda a: max(zw - .02, alto(vx, a - W / 2) - .035)
            duelas(m, o, d, W, zw - .02, zr, [(W / 2 - .055, zw + (zr - zw) * .22, .11, .15)] if ventana else (), por(BREA, 1.08), corte, soleras=False)
            m.viga(o + ARRIBA * (zw - .01) + V((sg * .016, 0, 0)), o + d * W + ARRIBA * (zw - .01) + V((sg * .016, 0, 0)), .044, .060, tono=por(VIGA, .9), oculta=V((-sg, 0, 0)))
        for lado in (-1, 1):                   # las tablas talladas del borde, que siguen la comba
            n = cerca(4, 2)
            q = [V((sg * (vx + .012), lado * vy * e, alto(vx, vy * e) - .010)) for e in [1.05 * (1 - i / n) for i in range(n + 1)]]
            for a, b in zip(q, q[1:]):
                m.viga(a, b + (b - a) * .03, .028, .092, arriba=ARRIBA, reg="talla", bisel=0, tono=por(VIGA, m.r.uniform(.96, 1.06)), caps=False)
    k = cerca(5, 2)
    for i in range(k):
        x0, x1 = -vx * 1.05 + 2.1 * vx * i / k, -vx * 1.05 + 2.1 * vx * (i + 1) / k
        a, b = V((x0, 0, zr + .036 + hunde((x0, 0, 0)))), V((x1, 0, zr + .036 + hunde((x1, 0, 0))))
        m.viga(a, b + (b - a) * .02, .050, .088, reg="talla", bisel=0, tono=por(VIGA, .98), caps=False)
    for sg, va in zip((-1, 1), puntas):
        if punta == "dragon" and va:
            e = s / .125
            dragon(m, (sg * vx * .98, 0, zr + .02), (sg, 0, 0), [(a * e, b * e, c * e, g * e) for a, b, c, g in ((-.05, .0, .110, .062), (.055, .035, .105, .060), (.115, .125, .092, .056), (.125, .215, .082, .052), (.165, .290, .076, .050))], s,
                   segs=8, franja="talla", tono=por(VIGA, 1.05))
        elif punta == "tijera" and va:
            with puesto(m, sg * (vx + .03), 0, 0, 90 * sg):
                Q.tijeras(m, 0, W * .35, zr - p * W * .175, zr + .01, 1, sobra=.16, ancho=.060, tono=VIGA, s=.050)
    return alto


@pieza
def turba(m, a0, a1, c0, c1, esp=.075, tono=TURBA, panza=.030, sem=3.0, forro="abedul", bulto=.014, perfil=None):
    """Un faldón de tepes de una sola caída, sobre corteza de abedul que asoma por el borde. a0-a1 = el alero, de izquierda a derecha mirándolo de frente; c0-c1 =
    arriba. Los puntos van en la cara de abajo. perfil(t) = cuánto sube la caída en cada altura, de 0 (arriba) a 1 (el alero)."""
    a0, a1, c0, c1 = (V(q) for q in (a0, a1, c0, c1))
    n = (a1 - a0).cross(c0 - a0)
    n = (n if n.z > 0 else -n).normalized()
    W, S, t0 = (a1 - a0).length, ((a0 + a1) / 2 - (c0 + c1) / 2).length, terna(tono)
    nu, nv = cerca(max(4, round(W / .10)), 3), cerca(7, 3)
    al, u0 = min(S, alto_reg("turba") - .02), m.r.uniform(0, 2)
    diente = [m.r.uniform(0, 1) for _ in range(nu + 1)]

    def abajo(i, j):
        t = j / nv + (.045 * diente[i] / S * (j == nv) if S else 0)
        return c0.lerp(a0, t).lerp(c1.lerp(a1, t), i / nu) + n * (panza * math.sin(math.pi * min(1, t))) + ARRIBA * (perfil(min(1, t)) if perfil else 0)

    def f(i, j):
        p = abajo(i, j)
        borde = i in (0, nu) or j in (0, nv)
        e = esp * (.86 if borde else 1) + bulto * (ruido(p, 3.2, sem) + .5 * ruido(p, 7.5, sem + 2))
        return p + n * e, uvr("turba", u0 + W * i / nu, .008 + al * j / nv), por(t0, 1 + .12 * ruido(p, 3.0, sem + 5))
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (abajo(i * nu, j * nv), uvr("tabla", .1 + .5 * i, .02 + .2 * j), (.36, .32, .28)), 1, 1, hacia=-n)
    orilla = [(i, nv) for i in range(nu + 1)], [(0, j) for j in range(nv + 1)], [(nu, j) for j in range(nv + 1)], [(i, 0) for i in range(nu + 1)]
    ej = (a1 - a0).normalized()
    baja = (a0 - c0).normalized()
    ca = min(alto_reg("turba") - .01, esp)
    for fila, fuera in zip(orilla, (baja, -ej, ej, -baja)):
        for q, r in zip(fila, fila[1:]):
            a, b, c, e = f(*q)[0], f(*r)[0], abajo(*r), abajo(*q)
            u, g = m.r.uniform(0, 3), (b - a).length
            m.cara([a, b, c, e], [uvr("turba", u, .01), uvr("turba", u + g, .01), uvr("turba", u + g, ca), uvr("turba", u, ca)], fuera, [por(t0, .92)] * 2 + [por(t0, .55)] * 2)
            if forro:
                w, h, k = m.r.uniform(.02, max(.021, ancho_reg(forro) - g - .02)), .036, fuera * .014
                m.cara([e + k + n * .008, c + k + n * .008, c + k - n * h, e + k - n * h], [uvr(forro, w, .02), uvr(forro, w + g, .02), uvr(forro, w + g, .02 + h * 1.4), uvr(forro, w, .02 + h * 1.4)], fuera, (1.30, 1.26, 1.18))



@pieza
def piramide(m, a, b, z0, z1, tono=TEJUELA, u=1.0, hund=.010, suelto=1.15):
    """Un techo de tejuela de cuatro caídas, o una falda si b no llega a cero: a y b son la mitad del lado, abajo (z0) y arriba (z1). Como las iglesias de madera."""
    reino, baja = tono is REINO, (lambda p: -hund * math.sin(math.pi * min(1, max(0, (z1 - V(p).z) / (z1 - z0)))))
    b = max(b, .008)
    for k, d in enumerate(F.CARAS):
        n = d.cross(ARRIBA)
        m.tejado(d * -a + n * a + ARRIBA * z0, d * a + n * a + ARRIBA * z0, d * -b + n * b + ARRIBA * z1, d * b + n * b + ARRIBA * z1, tono, baja, (lambda f, x: True) if reino else None, u=u + k, grueso=.018, faltan=.015, suelto=suelto)
        O.cumbrera_tablas(m, d * a + n * a + ARRIBA * (z0 + .014), d * b + n * b + ARRIBA * (z1 + .012), .020, 1.0)


@pieza
def caja(m, s, z0, z1, tono=BREA, r=.026, ancho=.075, huecos=None):
    """Un cuerpo cuadrado de tablas embreadas, de medio lado s, con un poste en cada esquina. huecos = {cara: [(x, z, ancho, alto)]}."""
    for k, (o, d, L) in enumerate(O.lados(2 * s, 2 * s)):
        duelas(m, o, d, L, z0, z1, (huecos or {}).get(k, ()), tono, ancho=ancho, soleras=not malla.BAJO)
    postes(m, [(x * s, y * s) for x in (-1, 1) for y in (-1, 1)], z0 - .01, z1 + .01, r)
