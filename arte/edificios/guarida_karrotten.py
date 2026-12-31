"""La guarida de los Karrotten, 4 x 4: el peñasco de los ojos (MAN). Una sola piedra lisa y alta, veteada de la crema al negro, de la que salen peñones con
párpado que miran para todos lados.

Los lugares salen del dibujo del mapa; la forma del ojo, de la lámina: un huevo de piedra ahuecado adelante, con el borde de arriba caído como un párpado y una
bola adentro. Blancos los de la izquierda, pardos los otros; al pie, dos grandes cerrados, medio enterrados. S(este, sur, alto), como en la ficha.
Semillas 1310 a 1319. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, S, V, de_perfil, manto, medir, mez, pastos, pieza, por, ruido, suave  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mina import cascote  # noqa: E402

EJE, ALTO = S(.0, .34), 3.12
PERFIL = [(.0, 3.12), (.26, 3.05), (.44, 2.80), (.58, 2.42), (.72, 1.98), (.90, 1.48), (1.08, .98), (1.22, .50), (1.30, .16), (1.34, -.08)]
CREMA, PARDO, ROJIZO, NEGRO = (1.40, 1.14, .87), (.88, .55, .36), (.54, .27, .21), (.15, .115, .11)
BLANCO, TOSTADO, CANELA, CENIZA = (1.66, 1.56, 1.38), (1.08, .66, .38), (.80, .43, .25), (.70, .62, .58)


def _abulta(p, u, v, e, d):
    """Ni redondo ni parejo: lomos que bajan, como si la piedra se hubiera derretido, y la punta corrida al oeste."""
    baja = min(1, u * 1.6)
    q = V((d.x * 1.5, d.y * 1.5, p.z * .42))
    s = .20 * ruido(q, 1.0, 5) * baja + .055 * ruido(V((d.x * 3.4, d.y * 3.4, p.z * .5)), 1.0, 9) * baja
    s += .030 * ruido(p, 3.2, 3)
    s += .10 * suave(.70, 1.0, u) * (1 + math.sin(3 * math.atan2(d.y, d.x) + 1))      # abajo se abre en pies
    k = (p.z / ALTO) ** 2
    return p + d * s + V((-.10 * k + .05 * math.sin(p.z * 2.1), .05 * k, 0))


cerro = de_perfil(PERFIL, EJE, deforma=_abulta)


def _piel(p, n, u, v):
    """El color de la lámina: crema donde le da el tiempo, pardo rojizo a media altura y casi negro abajo y del lado oeste, en lenguas que bajan."""
    g = 2 * math.pi * v
    dx, dy = math.sin(g), math.cos(g)
    lengua = ruido((dx * 3.6, dy * 3.6, p.z * .30), 1.0, 21) + .55 * ruido((dx * 9, dy * 9, p.z * .55), 1.0, 22)
    alto = p.z / ALTO + .24 * lengua
    t = mez(NEGRO, ROJIZO, suave(.02, .28, alto))
    t = mez(t, PARDO, suave(.26, .54, alto))
    t = mez(t, CREMA, suave(.50, .84, alto))
    sombra = suave(.25, .95, -dx + .45 * lengua)                                # el oeste, ahumado
    t = mez(t, por(t, (.34, .33, .36)), sombra * (1 - .5 * suave(.75, 1, alto)))
    veta = abs(ruido((dx * 6 + p.z * .9, dy * 6, p.z * .8), 1.0, 25))           # vetas finas, oscuras
    return por(t, 1 - .42 * suave(.10, .0, veta))


@pieza
def penon(m):
    manto(m, cerro, 44, 66, "roca", 1, 6, _piel, lejos=.6, parte=(.46, 1), corre=(.4, 0), cerrado=True, dentro=lambda u, v: EJE + ARRIBA * min(2.9, PERFIL[min(9, int(u * 9))][1]), gajos=(6, 9))


def _lugar(u, v):
    """Un punto del cerro y para dónde sale."""
    p = cerro(u, v)
    a, b = cerro(u + .02, v) - cerro(u - .02, v), cerro(u, v + .02) - cerro(u, v - .02)
    n = a.cross(b).normalized()
    return p, (n if n.dot(p - EJE - ARRIBA * p.z * .8) > 0 else -n)


# El ojo de costado: (radio, cuánto sale para adelante), de lo hondo de la cuenca a la nuca, en medidas del radio mayor
CUENCA = [(.0, .10), (.34, .14), (.58, .34), (.66, .62), (.74, .80), (.86, .72), (.97, .38), (1.0, -.05), (.92, -.52), (.62, -.90), (.0, -1.06)]


@pieza
def ojo(m, c, mira, r, piel, bola=None, alarga=1.12, parpado=.5, caido=0.0):
    """Un peñón con su ojo: c = el medio, mira = para dónde, r = el radio, bola = el color de la bola. parpado = cuánto baja el borde de arriba."""
    c, e = V(c), V(mira).normalized()
    arr = (ARRIBA - e * e.z)
    arr = arr.normalized() if arr.length > .1 else V((0, 1, 0))
    if caido:
        arr = (arr * math.cos(caido) + e.cross(arr) * math.sin(caido)).normalized()
    sem = m.r.uniform(0, 90)

    def deforma(p, u, v, eje, d):
        g = 2 * math.pi * v                                     # v = 0 mira para arriba
        q = p - c
        lar = q.dot(arr)
        p = p + arr * (lar * (alarga - 1))
        frente = suave(.62, .30, u) * suave(.10, .26, u)
        p = p + eje * (r * parpado * .42 * frente * max(0, math.cos(g))) - arr * (r * parpado * .46 * frente * max(0, math.cos(g)) ** 1.5)      # el párpado
        p = p + eje * (r * .10 * frente * max(0, -math.cos(g)))
        return p + (p - c).normalized() * r * (.13 * ruido(p, 1.15 / r, sem) + .035 * ruido(p, 5.0 / r, sem + 3)) * suave(.2, .5, u)

    def tono(p, n, u, v):
        k = 1 + .20 * ruido(p, 2.2 / r, sem + 7) + .12 * ruido(p, 7 / r, sem + 9)
        t = por(piel, k)
        t = mez(t, por(t, (.62, .52, .46)), suave(.3, -.7, (p - c).dot(ARRIBA) / r) * .75)
        return por(t, .22 + .78 * suave(.22, .42, u))           # adentro de la cuenca, oscuro
    f = de_perfil([(a * r, b * r) for a, b in CUENCA], c, e, frente=arr, deforma=deforma)
    manto(m, f, 22, 24, "roca", 1, 2, tono, lejos=.65, parte=(r * .42, min(1, 6.283 * r / 2 / 1.75 / .71)), cerrado=True, dentro=lambda u, v: c)
    if bola:
        cb = c + e * r * .40 - arr * r * .20
        rb = r * .50
        g = de_perfil([(0, rb), (rb * .5, rb * .87), (rb * .87, rb * .5), (rb, 0), (rb * .87, -rb * .5), (rb * .5, -rb * .87), (0, -rb)], cb, arr, frente=e)
        manto(m, g, 12, 20, "roca", 1, 1, lambda p, n, u, v: por(bola, (1.0 + .14 * ruido(p, 4 / r, sem)) * (.50 + .50 * suave(-.5, .5, (p - cb).dot(e) / rb))), dentro=lambda u, v: cb, parte=(.06, .6), cerrado=True)


# (u, v) en el cerro: u = 0 arriba y 1 abajo; v = 0 al sur, 0,25 al este. Después: radio, piel, bola, para dónde se le tuerce la mirada, párpado
OJOS = [
    (.24, .025, .285, CREMA, CREMA, (0, -.35, -.05), .75, .10),
    (.655, .985, .365, CREMA, BLANCO, (.0, -.6, .12), .55, -.12),
    (.17, .79, .275, BLANCO, BLANCO, (-.35, -.35, .0), .25, .15),
    (.050, .42, .250, (1.25, 1.0, .74), CREMA, (.10, 2.2, .1), .4, 0),
    (.35, .30, .235, TOSTADO, CANELA, (.4, -.5, .1), .5, -.2),
    (.52, .785, .335, BLANCO, BLANCO, (-.3, -.55, .05), .35, .10),
    (.605, .165, .345, TOSTADO, TOSTADO, (.35, -.35, .05), .7, .05),
    (.45, .53, .30, CANELA, TOSTADO, (.1, .5, .1), .5, 0),
    (.62, .62, .32, TOSTADO, CANELA, (-.2, .5, .1), .5, 0),
    (.66, .38, .27, CREMA, CREMA, (.4, .4, .1), .5, 0),
]


@pieza
def ojos(m):
    for i, (u, v, r, piel, bola, tuerce, parpado, caido) in enumerate(OJOS):
        m.sembrar(f"ojo{i}")
        p, n = _lugar(u, v)
        ojo(m, p + n * r * .42, n + V(tuerce) * .8, r, piel, bola, 1.10 + .12 * (i % 3), parpado, caido)


def huevo(m, c, eje, r, largo, piel, sem):
    c, e = V(c), V(eje).normalized()

    def tono(p, n, u, v):
        q = (p - c).dot(ARRIBA) / r
        t = mez(por(piel, (.40, .30, .28)), piel, suave(-.55, .55, q + .5 * ruido(p, 2.4, sem)))
        return por(t, 1 + .16 * ruido(p, 6.0, sem + 2) - .30 * suave(.09, .0, abs(ruido(p, 2.6, sem + 5))))
    s = e.cross(ARRIBA).normalized()                        # torneado de costado y estirado: la costura no queda en la punta que se ve

    def estira(p, u, v, eje, d):
        q = (p - c).dot(e)
        p = p + e * q * ((largo / r) * (1 + .10 * q / r) - 1)
        return p + (p - c).normalized() * r * (.10 * ruido(p, 2.0, sem + 8) + .03 * ruido(p, 7.0, sem + 9))
    f = de_perfil([(0, r), (r * .52, r * .86), (r * .88, r * .47), (r, 0), (r * .88, -r * .47), (r * .52, -r * .86), (0, -r)], c, s, frente=ARRIBA, deforma=estira)
    manto(m, f, 20, 30, "roca", 1, 2, tono, lejos=.6, dentro=lambda u, v: c, parte=(.17, 1), cerrado=True)


@pieza
def al_pie(m):
    """Los del suelo: dos bochas grises pegadas al cerro y dos huevos grandes caídos adelante, cerrados."""
    huevo(m, S(1.30, .46, .34), S(.5, .35, .9), .46, .56, CENIZA, 51)
    huevo(m, S(-1.34, .48, .36), S(-.25, .10, .9), .44, .62, (.40, .35, .34), 61)
    huevo(m, S(-.98, 1.42, .30), S(.52, .80, .10), .44, .66, (1.48, .90, .56), 31)
    huevo(m, S(1.16, 1.26, .30), S(.15, -.35, .9), .40, .48, (1.34, .86, .56), 41)


SUELTAS = [(-1.62, 1.02, .10, PARDO), (-1.74, .62, .07, NEGRO), (-.36, 1.80, .075, ROJIZO), (.10, 1.72, .11, PARDO), (.52, 1.78, .06, NEGRO), (.66, 1.60, .09, CREMA), (1.66, 1.02, .09, CENIZA), (1.80, .72, .06, PARDO),
           (1.60, -.18, .12, PARDO), (1.10, -.80, .13, CENIZA), (.30, -1.12, .12, PARDO), (-.60, -.98, .14, CENIZA), (-1.36, -.36, .12, NEGRO), (-1.52, 1.72, .07, PARDO), (1.52, 1.62, .06, ROJIZO)]


@pieza
def sueltas(m):
    for i, (x, z, r, t) in enumerate(SUELTAS):
        m.sembrar(f"suelta{i}")
        cascote(m, S(x, z, -r * .15), r, por(t, 1.1), "roca", .75, 12)


def armar():
    m = Malla(1310)
    for f in (penon, ojos, al_pie, sueltas):
        f(m)
    seco = (1.9, 1.25, .60)
    pastos(m, [(-1.55, 1.30, 5), (-1.75, .80, 4), (-.30, 1.72, 5), (.40, 1.72, 4), (.80, 1.70, 4), (1.62, .85, 5), (1.72, 1.30, 4), (1.50, -.30, 4), (.70, -1.00, 4), (-.90, -.90, 4), (-1.50, -.10, 4), (-.40, 1.92, 3)], .13, .14, seco)
    O.cerrar(m, 21, amp=.006)
    medir("karrotten", [m])
    return {"guarida_karrotten": m}


if __name__ == "__main__":
    import guarida_karrotten_obra
    import guaridas_formas
    taller.sacar("guarida_karrotten", armar, (1024, 1024), 21, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_karrotten": guarida_karrotten_obra}, sys.modules[__name__], guaridas_formas, O))
