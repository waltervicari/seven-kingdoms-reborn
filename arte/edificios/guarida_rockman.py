"""Rokken (ROCKMAN): un corral de peñascos en herradura. Dos montones altos atrás, de bloques parados; en el de la derecha, bien arriba, una cueva negra. Adelante, el
patio en sombra, cruzado por hileras de cantos claros que bajan como parapetos, y rampas de piedra a los costados.

La herradura, la cueva y las hileras claras salen del dibujo del mapa; las vetas rojizas, grises y negras y los bloques partidos a golpes, de la lámina de la
enciclopedia, donde es una torre escalonada. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_rockman_obra  # noqa: E402
from guaridas1_piezas import ARRIBA, Malla, Matrix, V, lugar, mezcla, piedra, pieza, por, ruido, suave  # noqa: E402

CLARO, PARDO, ROJIZO, OSCURO = (1.56, 1.14, .78), (.92, .57, .36), (.74, .37, .24), (.38, .24, .17)
CUEVA = (.66, .46, 2.10)                        # el centro de su boca (x, z, alto)
# los cerros: (x, z, radio, alto, qué tan parado)
CERROS = [(-1.14, -.50, .74, 2.40, 3.2), (-.66, -.86, .60, 2.62, 3.2), (.62, -.22, .84, 2.98, 3.6), (1.48, .12, .50, 1.98, 3.0), (1.52, .98, .46, 1.05, 2.6), (.92, 1.28, .62, .84, 2.4),
          (.30, 1.42, .42, .62, 2.2), (-1.50, .18, .46, 1.20, 2.6)]


def alto(x, z):
    """La loma: el más alto de los cerros en cada lugar."""
    h = .10 + .05 * ruido((x, z, 0), 1.4, 2)
    for cx, cz, r, H, k in CERROS:
        d = math.hypot(x - cx, z - cz) / r
        if d < 1.6:
            h = max(h, H * max(0.0, 1 - d ** k) ** (1 / 1.6))
    return h


def dentro(x, z):
    return alto(x, z) > .20 and math.hypot(x, z) < 2.2


def tono_piedra(m):
    """Cada piedra, su color: casi todas pardas, algunas rojizas o casi negras. Lo que mira para arriba, claro y lavado por la lluvia."""
    base = m.r.choices((PARDO, ROJIZO, OSCURO, mezcla(PARDO, CLARO, .5)), (.48, .22, .18, .12))[0]
    k, s = m.r.uniform(.80, 1.20), m.r.uniform(0, 99)

    def f(p, n):
        q = suave(.10, 1.0, n.z + .25 * ruido(p, 4, s)) * suave(.1, 1.2, p.z + .5)
        return por(mezcla(base, CLARO, q * .70), k * (.72 + .28 * suave(.1, 1.3, p.z)))
    return f


@pieza
def cerros(m):
    """Los peñascos que tapan la loma, parados contra ella: los de atrás, altos como dedos."""
    sitio = G.reparto(m.r, alto, dentro, lambda x, z, h: .165 + .070 * suave(.3, 1.6, h), 9000, .66)
    bx, bz, bh = CUEVA
    for p, n, r in sitio:
        if math.hypot(p.x - bx, p.z - bh) < .50 + r * .6 and p.y < .50:         # la boca de la cueva queda libre
            continue
        atras = n.y > .55 and n.z < .5                 # lo que mira al norte se ve sólo si giran la cámara: menos piedras, y más grandes
        if atras:
            r *= 1.12
        parado = suave(.75, .25, n.z)                         # contra lo empinado, la piedra va parada; arriba, acostada
        eje = (n * (1 - parado) + ARRIBA * parado + V((m.r.gauss(0, .10), m.r.gauss(0, .10), 0))).normalized()
        R = G.eje_en(eje) @ Matrix.Rotation(m.r.uniform(0, 6.28), 3, 'Z')
        tam = (r * m.r.uniform(.92, 1.18), r * m.r.uniform(.85, 1.1), r * (1 + .75 * parado) * m.r.uniform(.9, 1.2))
        piedra(m, p - n * r * .32, tam, R, "veta" if m.r.random() < .62 else "roca", tono_piedra(m), 8, 6.5, (.76, 1.0), .06, n=2 if atras else 4 if r > .19 else 3, nl=1 if atras else 2 if r < .22 else 3, parada=True, abajo=False)


@pieza
def fondo(m):
    """La loma de abajo, negra: lo que se ve por las juntas."""
    def adentro(x, z):                               # la misma loma, comida un paso para adentro: que no asome entre las piedras del pie
        return min(alto(x + a, z + b) for a, b in ((0, 0), (.13, 0), (-.13, 0), (0, .13), (0, -.13), (.09, .09), (-.09, .09))) * .92 - .12
    G.loma(m, adentro, lambda x, z: alto(x, z) > .15 and math.hypot(x, z) < 1.95, "roca", (.17, .13, .11), .17)


@pieza
def cueva(m):
    """La boca: un arco de peñascos grandes alrededor de un agujero negro."""
    x, z, h = CUEVA
    G.piel(m, lambda s, t: lugar(x + math.cos(2 * math.pi * t) * .43 * (1 - s * .15), z + .10 - s * .42 - .22 * math.sin(2 * math.pi * t), h + math.sin(2 * math.pi * t) * .42 * (1 - s * .15)), 2, 12, "hueco", .1, .1, (.5, .4, .4), adentro=True,
           medio=lugar(x, z - .1, h))
    m.cara([lugar(x + .38 * math.cos(g), z - .30 - .20 * math.sin(g), h + .38 * math.sin(g)) for g in (2 * math.pi * k / 10 for k in range(10))], [G.uvr("hueco", .1 + .05 * math.cos(g), .07 + .04 * math.sin(g)) for g in (2 * math.pi * k / 10 for k in range(10))], (0, -1, 0))
    g = -48.0                                        # desparejos y de la misma roca que el cerro: claros y parejos parecían dientes
    while g < 226:
        r = m.r.uniform(.125, .235)
        paso = math.degrees(r * 1.75 / .57)
        q = math.radians(g + paso / 2)
        c = lugar(x + math.cos(q) * (.53 + r * .28), z + .06 + m.r.uniform(-.06, .05) - .30 * math.sin(q), h + math.sin(q) * (.50 + r * .28))
        piedra(m, c, (r * .95, r * 1.15, r * m.r.uniform(1.0, 1.45)), Matrix.Rotation(math.pi / 2 - q + m.r.gauss(0, .22), 3, 'Y'), "veta" if m.r.random() < .5 else "roca", tono_piedra(m), 8, 7.0, n=4, nl=2, parada=True, abajo=True)
        g += paso


@pieza
def parapeto(m, a, b, ha, hb, n, r=.15, pie=True):
    """Una hilera de cantos claros que baja del punto a al b, sobre una pared en sombra."""
    a, b = V(lugar(*a)), V(lugar(*b))
    d = (b - a)
    lado = d.cross(ARRIBA).normalized()
    ang = math.atan2(d.y, d.x)
    for i in range(n):
        f = (i + .5) / n
        c = a.lerp(b, f) + lado * m.r.uniform(-.05, .05)
        h = ha + (hb - ha) * f
        q = d.length / n / 2
        k = r * m.r.uniform(.72, 1.28)
        piedra(m, c + ARRIBA * (h - k * .4), (q * 1.12, k * 1.05, k * .72), Matrix.Rotation(ang + m.r.gauss(0, .12), 3, 'Z') @ Matrix.Rotation(-math.atan2(hb - ha, d.length) + m.r.gauss(0, .06), 3, 'Y'), "roca",
               por((1.22, .90, .62), m.r.uniform(.72, 1.18)), 6, 5.0, n=3, nl=2)
        z = h - k * .8
        while pie and z > .02:                            # las de abajo, pardas
            hh = min(z + .06, m.r.uniform(.20, .30))
            for lz in (-1, 1):
                piedra(m, c + lado * lz * .05 + ARRIBA * (z - hh / 2 + .02), (q * 1.12, r * .85, hh / 2 * 1.15), Matrix.Rotation(ang + m.r.gauss(0, .12), 3, 'Z'), "veta", por(m.r.choice((PARDO, ROJIZO, OSCURO)), m.r.uniform(.7, 1.0)), 6, 7.0,
                       n=2, nl=1, parada=False)
            z -= hh


@pieza
def pie(m):
    G.cascotes(m, [(-1.90, .62), (-1.70, 1.02), (-1.36, 1.30), (-1.52, 1.62), (-.96, 1.60), (-.62, 1.86), (-.22, 1.94), (.28, 1.98), (.70, 1.96), (1.20, 1.90), (1.62, 1.66), (1.86, 1.40), (1.92, .92), (1.90, .30), (1.86, -.36),
                   (-1.90, .10), (-1.90, -.72), (-.30, .98), (-.62, .84), (-.10, .62), (-.42, .40)], [PARDO, ROJIZO, por(CLARO, .8)], "veta", (.05, .13))


def armar():
    m = Malla(1310)
    van = G.Cuenta(m)
    fondo(m); van("loma")
    cerros(m); van("peñascos")
    cueva(m); van("cueva")
    parapeto(m, (-.62, .04), (-.18, .66), 1.22, .62, 4, .15)
    parapeto(m, (-.12, .68), (1.10, .72), .66, .84, 6, .17)
    parapeto(m, (-.52, .92), (.60, 1.16), .40, .52, 5, .14, False); van("parapetos de adentro")
    parapeto(m, (-1.96, .16), (-1.30, .66), .66, .52, 4, .15)
    parapeto(m, (-1.14, .98), (-.10, 1.64), .52, .30, 6, .14); van("rampas")
    pie(m); van("pie")
    G.cerrar(m, 32, .012, .7)
    van.decir()
    return {"rokken": m}


if __name__ == "__main__":
    G.sacar("rockman", armar, 32, guarida_rockman_obra, sys.modules[__name__])
    G.escena("rockman", 1.2, [lugar(CUEVA[0], CUEVA[1] + .1, CUEVA[2]), lugar(-1.0, -.5, 2.3), lugar(.9, 1.2, .8)])
