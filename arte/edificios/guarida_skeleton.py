"""Deezboanz (SKELETON): una calavera gigante que se asoma, con los ojos encendidos en verde, sobre un cuerpo de piedra musgosa que chorrea como un manto. Lo abrazan
unas costillas enormes que salen del suelo, y a la izquierda se levanta un árbol seco.

El montículo, el lugar y la inclinación de la calavera, las costillas y el árbol pardo salen del dibujo del mapa; el cráneo liso, los ojos encendidos, los dientes y el
manto que chorrea, de la lámina de la enciclopedia. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_skeleton_obra  # noqa: E402
import malla  # noqa: E402
from guaridas1_piezas import ARRIBA, Malla, Matrix, V, lugar, mezcla, piedra, pieza, por, ruido, suave, uvr  # noqa: E402

HUESO, HUESO_VIEJO, MARFIL = (1.20, 1.21, 1.18), (.84, .84, .70), (1.24, 1.18, 1.00)
MUSGO, VERDE, TIERRA, PIEDRA = (.26, .36, .17), (.22, .46, .18), (.44, .35, .24), (1.02, .94, .74)
# la calavera: el centro, y para dónde mira (al sudoeste y para abajo)
CENTRO, MIRA, CAIDA, LADEA = V(lugar(.24, .42, 2.86)), -20, -24, 7
LARGO, ANCHO, ALTO = .94, .76, .86                    # de adelante a atrás, y a los lados, y hacia arriba: medios


def _marco():
    """Los ejes de la cabeza: derecha (la del que mira), frente y arriba."""
    R = Matrix.Rotation(math.radians(MIRA), 3, 'Z') @ Matrix.Rotation(math.radians(CAIDA), 3, 'X') @ Matrix.Rotation(math.radians(LADEA), 3, 'Y')
    return R @ V((1, 0, 0)), R @ V((0, -1, 0)), R @ V((0, 0, 1))


DER, FRENTE, ALZA = _marco()


def en_cabeza(x, y, z):
    """Un punto de la cabeza: x a la derecha, y hacia el frente, z hacia arriba, desde su centro."""
    return CENTRO + DER * x + FRENTE * y + ALZA * z


def _bola(p, c, r):
    """Cuánto pesa una bola suave de centro c en el punto p: 1 en el medio y 0 a la distancia r."""
    d = math.sqrt(sum(((a - b) / q) ** 2 for a, b, q in zip(p, c, r)))
    return 1 - G.suave(0, 1, d)


OJO = (.275, .62, -.08)                                # dónde está el izquierdo: a la derecha, adelante y arriba del centro


def craneo(d):
    """Dónde cae la piel del cráneo en la dirección d (x, y, z de la cabeza). La bóveda es un huevo; la cara baja y se angosta; las cuencas y la nariz se hunden."""
    x, y, z = d
    # la bóveda
    f = 1 / math.sqrt((x / ANCHO) ** 2 + (y / (LARGO if y < 0 else .76)) ** 2 + (z / (ALTO if z > 0 else .60)) ** 2)
    # la cara: un bloque más angosto, adelante y abajo
    q = V((x, y, z))
    cara = 1 / (abs(x / .47) ** 3.2 + abs((y) / .90) ** 3.2 + abs(z / .92) ** 3.2) ** (1 / 3.2) if y > -.1 and z < .35 else 0
    peso = suave(-.05, .45, y) * suave(.30, -.25, z)
    r = f * (1 - peso) + max(f * .92, cara) * peso
    p = q * r
    ax = abs(p.x)
    # los pómulos y el arco de las cejas salen; las sienes se hunden
    r += .10 * _bola((ax, p.y, p.z), (.45, .58, -.32), (.20, .30, .13))
    r += .085 * _bola((ax, p.y, p.z), (.27, .76, .15), (.32, .26, .10))
    r -= .085 * _bola((ax, p.y, p.z), (.62, .38, -.06), (.22, .30, .26))
    r -= .10 * _bola((ax, p.y, p.z), (.50, .50, -.56), (.24, .40, .20))
    # las cuencas, hondas, y el agujero de la nariz
    r -= .40 * suave(0, .50, _bola((ax, p.y, p.z), (OJO[0], .72, OJO[2]), (.235, .60, .215)))
    n = _bola((ax, p.y, p.z), (0, .84, -.38), (.135 * (1.25 - .9 * suave(-.50, -.24, p.z)) + .02, .60, .20))
    r -= .26 * suave(0, .55, n)
    r += .010 * ruido(q, 3.0, 4) + .006 * ruido(q, 8, 9)
    return q * r


def de_frente(d):
    """La misma forma, mirando hacia -Y, como la quiere cabeza()."""
    p = craneo(V((d.x, -d.y, d.z)))
    return V((p.x, -p.y, p.z))


def tono_craneo(p, n, s=0, t=0):
    k = .5 * ruido(p, 2.6, 5) + .35 * ruido(p, 6.5, 7)
    q = p - CENTRO
    y, z, x = q.dot(FRENTE), q.dot(ALZA), abs(q.dot(DER))
    c = mezcla(HUESO, HUESO_VIEJO, suave(-.10, .75, k + .35 * suave(.1, -.7, z)))
    c = mezcla(c, (.70, .86, .50), .55 * suave(.35, .9, k + .5 * suave(.0, -.6, y)))             # verdín en la nuca y las sienes
    ojo = _bola((x, y, z), (OJO[0], .55, OJO[2]), (.26, .34, .25))
    nariz = _bola((x, y, z), (0, .62, -.38), (.17, .30, .22))
    hondo = suave(.16, .02, 0)
    r = V((x, y, z)).length
    c = mezcla(c, (.12, .26, .12), .92 * suave(.20, .60, ojo) * suave(.80, .66, r))
    return por(c, 1 - .80 * suave(.35, .75, nariz) * suave(.86, .70, r))


@pieza
def calavera(m):
    """El cráneo, los dientes de arriba y los ojos."""
    G.cabeza(m, CENTRO, Matrix((DER, -FRENTE, ALZA)).transposed(), de_frente, 24, 12, "hueso", tono_craneo, 2, abajo=True)
    # el maxilar y los dientes de arriba
    for i in range(12):
        x = (i - 5.5) / 5.5
        w = .058 - .012 * abs(x)
        y, z = .80 - .24 * abs(x) ** 2.2, -.735 + .03 * abs(x)
        px = x * .315
        falta = i in (3, 9)
        if falta:
            continue
        h = .105 * m.r.uniform(.80, 1.15)
        R = Matrix((DER, FRENTE, ALZA)).transposed() @ Matrix.Rotation(-x * .75, 3, 'Z') @ Matrix.Rotation(m.r.gauss(0, .06), 3, 'Y')
        piedra(m, en_cabeza(px, y, z - h * .55), (w * .56, .050, h), R, "hueso", por(MARFIL, m.r.uniform(.82, 1.08)), 3, 6.0, (.9, 1.05), .03, n=2, nl=1, abajo=True)
    # los ojos: el fondo de las cuencas arde, blanco al medio y verde al borde
    for sg in (-1, 1):
        c = en_cabeza(sg * OJO[0], .40, OJO[2] - .01)
        G.piel(m, lambda s, t: c + DER * (math.cos(6.2832 * t) * .185 * s) + ALZA * (math.sin(6.2832 * t) * .175 * s) + FRENTE * (.16 * math.cos(s * 1.5708)), 5, 14, "nieve", .3, .5,
               lambda p, n, s, t: mezcla((2.0, 2.0, 1.9), (.30, 1.55, .32), suave(.30, .92, s)), medio=c - FRENTE, minimo=(3, 8))


# el cuerpo, de abajo hacia arriba: (x, z, medio ancho, medio fondo, alto)
CUERPO = [(.24, .36, 1.42, 1.10, -.05), (.24, .34, 1.34, 1.04, .16), (.25, .26, 1.22, .96, .50), (.27, .16, 1.14, .90, 1.00), (.30, .06, 1.08, .86, 1.50), (.33, -.04, .98, .78, 1.98), (.36, -.12, .80, .64, 2.40), (.38, -.18, .50, .44, 2.74), (.38, -.18, .01, .01, 2.90)]


def en_cuerpo(s, t, sale=0.0):
    """La piel del cuerpo: s de 0, el pie, a 1, la nuca; t = la vuelta, desde el este y para el norte. Los pliegues bajan torcidos y se abren al pie."""
    x, z, rx, rz, h = G.curva(s, CUERPO)
    g = 2 * math.pi * t
    c, d = math.cos(g), math.sin(g)
    baja = suave(1.0, .15, s)
    w = 6 * g + 5.0 * s + 2.4 * ruido((c * 1.3, d * 1.3, s * 1.5), 1.1, 3)
    q = .13 * baja * (abs(math.sin(w)) ** .7 - .55) + .15 * ruido((c * 1.1, d * 1.1, s * 2.2), 1.2, 6) + .05 * ruido((c * 3, d * 3, s * 3.4), 1.6, 8) + .025 * ruido((c * 6, d * 6, s * 8), 1.6, 9)
    q += .12 * suave(.16, .0, s) * (1 + .7 * ruido((c * 2, d * 2, 0), 1.5, 5)) + sale
    return lugar(x, z, h) + V((c * max(rx - .06 + q, .005), d * max(rz - .06 + q, .005), .05 * ruido((c, d, s * 5), 1.4, 2) * (1 - s)))


@pieza
def manto(m):
    """El cuerpo: una figura encorvada, de piedra que chorreó y se cubrió de musgo. La piedra asoma en los lomos; el musgo llena los pliegues."""
    def tono(p, n, s, t):
        k = .55 * ruido((p.x, p.y, p.z * .5), 3.0, 11) + .35 * ruido((p.x, p.y, p.z * .7), 8, 12)
        c = mezcla(por(MUSGO, .95), TIERRA, suave(.0, .6, k))
        c = mezcla(c, VERDE, .85 * suave(.05, .50, ruido((p.x, p.y, p.z * .5), 1.9, 15) + .25 * k))
        c = mezcla(c, por(PIEDRA, .8), .55 * suave(.30, .75, ruido(p, 1.7, 17) + .4 * k) * suave(.8, .1, p.z))
        return por(c, .70 + .40 * suave(-.2, .5, n.z + .3 * k) + .25 * suave(.4, 2.2, p.z))
    G.piel(m, en_cuerpo, 30, 66, "roca", 3.2, 6.8, tono, medio=lugar(.3, .1, 1.2), lejos=.5, gajos=(5, 9))


@pieza
def chorreado(m):
    """El manto de musgo: tres capas gruesas que bajaron por el cuerpo y se quedaron en lenguas, la de arriba sobre la de abajo."""
    for capa, (arriba, corto, largo, grueso) in enumerate(((.34, .10, .24, .045), (.60, .12, .30, .055), (.86, .13, .30, .060))):
        sem = 3.7 * capa + 1

        def cae(t):                                          # cuánto baja la lengua en cada lugar
            g = 2 * math.pi * t
            c, d = math.cos(g), math.sin(g)
            k = .5 + .75 * ruido((c * (3.4 - .5 * capa), d * (3.4 - .5 * capa), 1.7 * capa), 1.5, sem) + .30 * ruido((c * 8, d * 8, 0), 1.3, sem + 4)     # sin compás: anchas, angostas, de a dos
            return corto + largo * 1.5 * max(0.0, min(1.0, k)) ** 1.5 * (.45 + .9 * abs(ruido((c * 1.3, d * 1.3, 0), 1.2, sem + 2)))

        def f(s, t):
            q = .32 + .82 * t                                 # lo que mira a la cámara y los costados
            panza = grueso * (math.sin(math.pi * min(1, s * 1.02) ** 1.6) ** .6 if s < .98 else 0)
            return en_cuerpo(max(.012, arriba - cae(q) * s), q, .004 + panza)

        def tono(p, n, s, t):
            k = .5 * ruido(p, 3.4, sem + 5) + .4 * ruido(p, 9, sem + 6)
            c = mezcla((.44, .72, .34), (.28, .88, .30), suave(-.1, .6, k))
            c = mezcla(c, (.96, .80, .46), .70 * suave(.25, .75, ruido(p, 2.2, sem + 9)))
            return por(c, (.72 + .5 * suave(.0, .8, s)) * (1 - .45 * suave(.90, 1.0, s)))
        G.piel(m, f, 8, 84, "cesped", .9, 4.6, tono, vuelta=False, medio=lugar(.3, .1, 1.2), lejos=.5, minimo=(4, 40), gajos=(1, 8))


@pieza
def falda(m):
    """La losa pálida del frente, como un plato de piedra que quedó de lo que chorreó, y las raíces de musgo que se abren alrededor."""
    for i, (x, z, a, l, w, h) in enumerate(((-.10, 1.18, 0, .74, .42, .30), (.62, 1.22, 14, .46, .34, .22), (-.66, .96, -24, .44, .34, .30), (1.12, .92, 40, .42, .32, .26), (-.92, .58, -50, .40, .30, .34))):
        t = PIEDRA if i == 0 else mezcla(MUSGO, PIEDRA, .25 + .2 * m.r.random())
        sem = m.r.uniform(0, 50)
        piedra(m, lugar(x, z, h * .18), (l, w, h), Matrix.Rotation(math.radians(a), 3, 'Z'), "cesped" if i in (1, 4) else "roca",
               lambda p, n, t=t, s=sem: por(mezcla(por(MUSGO, .8), t, suave(-.2, .5, n.z - .35 + .6 * ruido(p, 3, s))), .95), 4, 3.6, (.85, 1.1), .16, n=7, nl=3)


@pieza
def costilla(m, puntos, r, sem=0.0, punta=.18):
    """Un hueso curvo que sale del suelo: grueso y rajado abajo, liso y afilado arriba."""
    ps = [lugar(*q) for q in puntos]
    n = len(ps)
    rs = [r * (1.0, .96, .86, .66, .40, .10)[round(i * 5 / (n - 1))] for i in range(n)]

    def tono(p, nn, s, t):
        k = .5 * ruido(p, 4, sem) + .4 * ruido(p, 11, sem + 2)
        return mezcla(mezcla((.62, .66, .42), HUESO_VIEJO, suave(.0, .28, s + .15 * k)), MARFIL, suave(.12, .62, s + .3 * k))
    G.cuerno(m, ps, rs, 16, 9, "hueso", tono, .82, lambda a, s: r * (.10 * math.sin(math.radians(a) * 2 + 9 * s + sem) * (1 - s) + .14 * suave(.10, .0, s)), lejos=.5, minimo=(7, 5))


@pieza
def costillas(m):
    # nacen bien adentro del montículo: de atrás se les veía el corte
    # las de la derecha: una horqueta grande adelante y las que abrazan el cuerpo
    costilla(m, [(1.30, 1.10, -.10), (1.52, 1.02, .22), (1.50, .98, .62), (1.32, .92, 1.00), (1.08, .90, 1.34), (.90, .92, 1.62)], .135, 1)
    costilla(m, [(1.34, 1.00, .02), (1.62, .84, .16), (1.86, .62, .42), (1.98, .42, .80), (1.96, .26, 1.24), (1.84, .16, 1.66)], .125, 2)
    costilla(m, [(1.24, .52, .10), (1.62, .36, .34), (1.92, .18, .72), (2.04, .02, 1.22), (1.98, -.12, 1.74), (1.82, -.22, 2.20)], .130, 3)
    costilla(m, [(.70, -.20, 1.00), (1.34, -.44, 1.72), (1.46, -.46, 2.20), (1.40, -.46, 2.68), (1.24, -.46, 3.06), (1.06, -.46, 3.32)], .115, 4)
    # y las de la izquierda
    costilla(m, [(-.80, -.08, .10), (-1.18, -.08, .46), (-1.42, -.10, .92), (-1.44, -.12, 1.38), (-1.28, -.14, 1.78), (-1.04, -.16, 2.06)], .130, 5)
    costilla(m, [(-.02, -.30, 1.20), (-.62, -.54, 1.90), (-.74, -.56, 2.36), (-.72, -.58, 2.80), (-.58, -.60, 3.14), (-.38, -.62, 3.36)], .105, 6)


@pieza
def arbol(m):
    """El árbol seco: un tronco retorcido que se parte en dos, con las ramas como manos."""
    CORTEZA = (1.10, .66, .40)
    m.sembrar(77)
    fase = 1.3
    en = G.cuerno(m, [lugar(-1.12, .62, -.10), lugar(-1.04, .60, .40), lugar(-1.12, .56, .95), lugar(-1.00, .54, 1.50), lugar(-1.08, .50, 1.98), lugar(-1.02, .48, 2.30)], [.235, .165, .140, .130, .125, .105], 16, 11, "viga",
                  lambda p, n, s, t: por(mezcla((.62, .42, .30), CORTEZA, suave(-.3, .6, ruido((p.x, p.y, p.z * .3), 7, 3) + .3 * n.x)), .95),
                  relieve=lambda a, s: .030 * math.sin(math.radians(a) * 3 + fase + 7 * s) + .018 * math.sin(math.radians(a) * 7 - 9 * s), minimo=(7, 6))
    p, d, r = en(1.0)
    for lado, largo, rr in (((-.75, .10, .55), .74, .092), ((.42, -.12, .95), .66, .088), ((-.10, .35, .9), .52, .060)):
        G.ramas(m, p - d * .08, lado, largo, rr, 3, "viga", CORTEZA, .62, .20, .34, (2, 3), True, 7)
    for k in range(6):                                  # las raíces
        a = math.radians(60 * k + 20)
        q = lugar(-1.12, .62)
        l = m.r.uniform(.30, .48)
        w = V((math.cos(a), math.sin(a), 0))
        G.cuerno(m, [q + w * .10 + ARRIBA * .16, q + w * .22 + ARRIBA * .07, q + w * l + V((w.y, -w.x, 0)) * .06 + ARRIBA * -.03], [.085, .062, .015], 5, 6, "viga", por(CORTEZA, .8), minimo=(3, 4))


@pieza
def pie(m):
    """Lo que quedó de los que vinieron antes: huesos sueltos, dos calaveras chicas y piedras negras."""
    NEGRO, GRIS = (.36, .34, .34), (.70, .66, .60)
    G.cascotes(m, [(-1.62, 1.02), (-1.36, 1.40), (-.98, 1.66), (-.52, 1.80), (.02, 1.86), (.50, 1.80), (.98, 1.72), (1.40, 1.52), (1.74, 1.20), (-1.80, .52), (-1.72, .02), (1.80, 1.60), (-.24, 1.68), (.74, 1.94), (-1.90, 1.50), (1.96, .90)],
               [NEGRO, GRIS, por(MUSGO, 1.1)], "roca", (.05, .13))
    for x, z, a, l in ((-1.30, 1.10, 30, .30), (.30, 1.72, -12, .26), (1.52, 1.40, 70, .28), (-.70, 1.50, 110, .22), (-1.66, .78, 80, .24)):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), .06))
        c = lugar(x, z, .045)
        G.cuerno(m, [c - d * l / 2, c - d * l * .36, c, c + d * l * .36, c + d * l / 2], [.034, .024, .017, .024, .036], 8, 6, "hueso", por(MARFIL, m.r.uniform(.8, 1.0)), minimo=(4, 4))
    for x, z, a, k in ((-1.12, 1.44, -14, .165), (1.34, 1.60, 24, .15)):
        chica(m, lugar(x, z, k * .62), a, k)


def chica(m, c, giro, k):
    """Una calavera de gente, tirada: la misma forma que la grande."""
    R = Matrix.Rotation(math.radians(giro), 3, 'Z') @ Matrix.Rotation(math.radians(-16), 3, 'X')

    def tono(p, n):
        q = R.transposed() @ (p - c) / k
        y = V((abs(q.x), -q.y, q.z))
        o = max(_bola(y, (OJO[0], .60, OJO[2]), (.24, .30, .22)), _bola(y, (0, .66, -.38), (.16, .30, .20)))
        return por(MARFIL, .95 - .85 * suave(.25, .6, o))
    G.cabeza(m, c, R, lambda d: de_frente(d) * k, 10, 6, "hueso", tono, 1, .3)


def armar():
    m = Malla(1340)
    van = G.Cuenta(m)
    manto(m); van("manto")
    chorreado(m); van("chorreado")
    falda(m); van("falda")
    calavera(m); van("calavera")
    costillas(m); van("costillas")
    arbol(m); van("árbol")
    pie(m); van("pie")
    for x, z in (OJO[0], OJO[2]), (-OJO[0], OJO[2]):
        m.mancha(en_cabeza(x, .74, z - .16), "chorro", .07, .34, .55)
    G.cerrar(m, 35, .006, .6)
    van.decir()
    return {"deezboanz": m}


if __name__ == "__main__":
    G.sacar("skeleton", armar, 35, guarida_skeleton_obra, sys.modules[__name__])
    luces = "".join(G.luz(f"Ojo{n}", en_cabeza(sg * OJO[0], .68, OJO[2]), (.50, 1, .42), 1.3, .27) for n, sg in (("Izquierdo", -1), ("Derecho", 1)))
    G.escena("skeleton", 1.8, [en_cabeza(.1, .1, .8), lugar(-1.0, .5, 2.2), lugar(.9, .6, 1.3)], luces)
