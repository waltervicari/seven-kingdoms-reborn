"""Pfith (GITH): una punta de lanza gigante, de acero blanco, clavada en el medio sobre un mango trenzado. Alrededor, cuatro chozas de piedra negra, con la boca llena de
dientes de madera y el techo a dos aguas de cuero amarillo, grueso, en varias capas.

La lanza, las cuatro chozas en cruz y el amarillo salen del dibujo del mapa; el aro de metal pulido, el alambre que lo ata, el cuero en capas, las bocas como fauces y
los dos panales, de la lámina de la enciclopedia. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_gith_obra  # noqa: E402
import malla  # noqa: E402
from guaridas1_piezas import ARRIBA, Malla, Matrix, V, lugar, mezcla, piedra, pieza, por, ruido, suave, uvr  # noqa: E402

AMARILLO, CLARO, SUCIO = (1.78, 1.28, .30), (2.0, 1.66, .54), (.74, .50, .18)
NEGRA, GRIS = (.36, .35, .38), (.78, .78, .84)
MADERA = (1.25, .84, .52)
# (x, z, largo, ancho, alto de la pared, alto del techo, hacia dónde corre la cumbrera en grados desde el este)
CHOZAS = [(-1.02, .74, 1.50, 1.18, .58, .56, -44), (.92, .92, 1.26, 1.04, .54, .54, 46), (1.16, -.26, 1.20, .98, .60, .52, -34), (-.80, -.66, 1.16, .96, .92, .58, 40)]
LANZA = (.06, .22)


@pieza
def choza(m, x, z, L, W, hp, ht, giro, boca=(1,)):
    """Una choza: la pared de piedra negra con bocas de arco, dientes de madera y el techo de cueros."""
    a = math.radians(giro)
    d, l = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))      # a lo largo de la cumbrera, y a lo ancho
    if l.y > 0:
        l = -l                                              # l mira siempre a la cámara
    c = lugar(x, z)
    ll, ww = L * .86, W * .80
    muros = [(l, d, ww / 2, ll), (-l, d, ww / 2, ll), (d, l, ll / 2, ww), (-d, l, ll / 2, ww)]
    for i, (n, t, sale, largo) in enumerate(muros):
        ve = n.y < .3                                       # los del fondo no se ven: una piedra grande y listo
        if n.y > .75:
            continue
        arco = i in (0, 2, 3) and ve
        paso = .235
        k = max(2, round(largo / paso))
        filas = max(2, round(hp / .22))
        for f in range(filas):
            for j in range(k + (f % 2)):
                u = (j + .5 - .5 * (f % 2)) / k - .5
                if abs(u) > .52:
                    continue
                y = hp * (f + .5) / filas
                if arco and abs(u * largo) < .20 + .05 * (f == 0) and y < hp * .80:
                    continue
                r = .5 * largo / k
                p = c + n * (sale + m.r.uniform(-.02, .03)) + t * (u * largo) + ARRIBA * (y - .02)
                q = m.r.random()
                k0 = m.r.uniform(.8, 1.25)
                tono = lambda pp, nn, q=q, k0=k0: por(mezcla(NEGRA, GRIS, .75 * suave(.1, .9, nn.z + .5 * ruido(pp, 6, q * 50))), k0)
                piedra(m, p, (r * 1.16, .10, hp / filas * .62), Matrix.Rotation(math.atan2(t.y, t.x) + m.r.gauss(0, .10), 3, 'Z') @ Matrix.Rotation(m.r.gauss(0, .12), 3, 'Y'), "roca", tono, 7, 8.0, n=3, nl=2)
        # por detrás de las piedras, negro
        q = [c + n * (sale - .05) + t * (e * largo / 2) + ARRIBA * h for e, h in ((-1, 0), (1, 0), (1, hp + .1), (-1, hp + .1))]
        m.cara(q, [uvr("hueco", .1, .1)] * 4, n)
        if n.y > -.99 and i > 1:                             # el hastial, hasta la cumbrera
            m.cara([c + n * (sale - .03) - t * largo / 2 + ARRIBA * hp, c + n * (sale - .03) + t * largo / 2 + ARRIBA * hp, c + n * (sale - .03) + ARRIBA * (hp + ht * .9)], [uvr("tabla", .2, .1), uvr("tabla", .8, .1), uvr("tabla", .5, .4)], n, (.40, .32, .28))
        if arco:
            fauces(m, c + n * (sale + .05), t, n, .25, hp * .86)
    techo(m, c, d, l, L, W, hp, ht)


@pieza
def fauces(m, c, t, n, w, h):
    """La boca: un labio de piedra en arco y los dientes de madera, de arriba y de abajo."""
    puntos = [c + t * (math.cos(g) * w) + ARRIBA * (h * .42 + math.sin(g) * h * .56) for g in (math.pi * k / 6 for k in range(7))]
    puntos = [c + t * w - ARRIBA * .06] + puntos + [c - t * w - ARRIBA * .06]
    G.cuerno(m, puntos, [.080, .068, .064, .068, .075, .068, .064, .068, .080], 16, 7, "roca", lambda p, nn, s, tt: por(mezcla(NEGRA, GRIS, .8 * suave(-.1, .8, nn.z + .5 * ruido(p, 8, 3))), 1.05), relieve=lambda a, s: .016 * math.sin(s * 60) + .010 * math.sin(math.radians(a) * 3), lejos=.5, minimo=(7, 4))
    k = 5
    for i in range(k):
        x = (i - (k - 1) / 2) / (k / 2) * w * .86
        alto = h * (.96 - .45 * (x / w) ** 2)
        b = c + t * x + n * .012
        G.cuerno(m, [b - ARRIBA * .06, b + ARRIBA * alto * .5 + n * .03, b + ARRIBA * alto + n * .0], [.026, .023, .012], 3, 5, "viga", por(MADERA, m.r.uniform(.75, 1.15)), minimo=(1, 3))


def costura(m, q):
    G.cinta(m, q, .008, "cuerda", (.62, .46, .30), 3)


@pieza
def techo(m, c, d, l, L, W, hp, ht, capas=3):
    """Cueros gruesos en escalera, a dos aguas: cada capa cuelga de la cumbrera y termina más abajo que la de encima, con el borde mordido y la panza que hacen los palos."""
    sem = m.r.uniform(0, 60)
    for sg in (1, -1):
        for capa in range(capas):
            fin = (1.0, .66, .36)[capa] * m.r.uniform(.95, 1.05)
            alza = .035 + .050 * capa
            largo = L * (1 - .05 * capa) * m.r.uniform(.97, 1.03)
            corre = m.r.uniform(-.03, .03)

            def f(s, t, e=0.0, fin=fin, alza=alza, largo=largo, corre=corre, sg=sg, capa=capa):
                u = (s - .5) * largo + corre
                borde = fin * (1 + .055 * math.sin(s * 23 + sem + capa * 2) + .05 * ruido((s * 5, capa, sg), 1.6, sem))
                v = t * borde
                punta = .10 * (abs(s - .5) * 2) ** 4                        # las esquinas se levantan
                y = hp + ht * (1 - v) + .03 - .06 * math.sin(math.pi * s) + punta * ht
                y -= .045 * math.sin(math.pi * v) * (1 + .6 * math.sin(s * 13 + sem))                # panza entre palo y palo
                q = c + d * (u * (1 + .05 * v)) + l * (sg * v * W / 2 * 1.10) + ARRIBA * y
                nn = (l * sg * ht + ARRIBA * W * .5).normalized()
                return q + nn * (alza * (.6 + .4 * min(1, t * 3)) + .012 * ruido(q, 5, sem) - e)

            def tono(p, n, s, t, capa=capa):
                k = .5 * ruido(p, 2.6, sem) + .4 * ruido(p, 7, sem + 3)
                q = mezcla(AMARILLO, CLARO, suave(-.05, .75, k + .25 * (n.z - .6)))
                q = mezcla(q, SUCIO, .85 * suave(.45, 1.0, t * .55 + .6 * -k + .1 * (2 - capa)))
                return q
            G.piel(m, f, 12, 6 if capa == 0 else 4, "pellejo", largo, W * .6 * fin, tono, vuelta=False, medio=c + ARRIBA * (hp - .4), lejos=.75, minimo=(4, 3), gajos=(3, 1))
            canto = {}
            G.piel(m, lambda s, t: f(s, 1.0, .052 * t), 12, 1, "pellejo", largo, .06, por(SUCIO, .9), vuelta=False, medio=c + ARRIBA * (hp + .2), minimo=(4, 1), gajos=(3, 1), junta=canto)       # el canto de abajo
            G.orillas(m, canto)
            for e in (0, 1):                                                                # y los de las puntas
                G.piel(m, lambda s, t, e=e: f(e, s, .052 * t), 5, 1, "pellejo", W * .6 * fin, .06, por(AMARILLO, .62), vuelta=False, medio=c + ARRIBA * (hp + .1), minimo=(2, 1))
            if not malla.BAJO:                                                              # la costura
                q = [f(s / 15, .93, -.006 - .006 * (s % 2)) for s in range(16)]
                costura(m, q)
    cumbre = [c + d * ((s - .5) * L * 1.10) + ARRIBA * (hp + ht + .13 - .06 * math.sin(math.pi * s) + .05 * abs(s - .5) * 2) for s in (0, .25, .5, .75, 1)]
    G.cuerno(m, cumbre, [.050, .060, .055, .060, .045], 8, 7, "viga", por(MADERA, .85), relieve=lambda a, s: .007 * math.sin(math.radians(a) * 3 + 8 * s), minimo=(3, 5))
    for s in (.16, .5, .84):
        p = c + d * ((s - .5) * L * 1.05) + ARRIBA * (hp + ht + .11 - .05 * math.sin(math.pi * s))
        G.atado(m, p, d, .062, 3, .015, (1.2, .95, .6))
    for s in (.10, .90):                                                                    # piedras colgadas que tiran del cuero
        p = c + d * ((s - .5) * L) + l * (W * .60)
        G.cinta(m, [p + ARRIBA * (hp + .02), p + ARRIBA * (hp - .20)], .009, "cuerda", 1.0, 3)
        piedra(m, p + ARRIBA * (hp - .25), (.06, .055, .07), None, "roca", GRIS, 5, 6.0, n=2, nl=1)


@pieza
def lanza(m):
    """El rombo de acero, un poco torcido hacia el oeste y para atrás: un marco grueso y pulido, la hoja hundida adentro y un nervio con otro rombo."""
    x, z = LANZA
    pie = lugar(x, z)
    eje = V((-.115, .06, 1)).normalized()
    frente = (V((.16, -1, .42)) - eje * V((.16, -1, .42)).dot(eje)).normalized()
    lado = eje.cross(frente).normalized() * -1
    base, alto, ancho = pie + eje * .86, 2.46, .50
    R = [(0, 0), (.36, 1), (1, 0)]                                                          # el contorno: (a lo largo, medio ancho)

    def en(k, adentro=0.0, sale=0.0):
        """k de 0 a 4 da la vuelta: punta de abajo, hombro derecho, punta, hombro izquierdo."""
        i = int(k) % 4
        P = [(0, 0), (.40, 1), (1, 0), (.40, -1)]
        a, b = P[i], P[(i + 1) % 4]
        u, v = a[0] + (b[0] - a[0]) * (k % 1), a[1] + (b[1] - a[1]) * (k % 1)
        q = 1 - adentro
        u = .42 + (u - .42) * q
        return base + eje * (alto * u) + lado * (ancho * v * q) + frente * sale
    BRILLO, HOJA = (1.36, 1.38, 1.42), (1.10, 1.14, 1.22)
    grueso = .085
    # las dos caras: bisel de afuera, lomo del marco, bisel de adentro y hoja
    filas = [(0.0, 0.0, .95), (.10, grueso, 1.05), (.22, grueso * 1.02, 1.0), (.29, .030, .70), (.52, .034, .86), (.58, .062, 1.0), (.66, .036, .78), (1.0, .050, .95)]
    def filo():
        for cara in (1, -1):
            if cara < 0:
                filas_ = filas[:4] + [(1.0, .034, .8)]
            else:
                filas_ = filas
            for (a0, s0, t0), (a1, s1, t1) in zip(filas_, filas_[1:]):
                for i in range(4):
                    n = 1 if malla.BAJO else 4
                    for j in range(n):
                        k0, k1 = i + j / n, i + (j + 1) / n - (1e-6 if j == n - 1 else 0)
                        q = [en(k0, a0, s0 * cara), en(k1, a0, s0 * cara), en(k1, a1, s1 * cara), en(k0, a1, s1 * cara)]
                        L_, H_ = (q[1] - q[0]).length, (q[2] - q[1]).length
                        u = .03 + (j / n) * min(.70, L_ * n * .5)
                        v = .02 + .05 * ((i + int(a0 * 10)) % 3)
                        h = min(.09, H_)
                        c = lambda p, t: por(mezcla(HOJA, BRILLO, suave(.1, .8, (p - base).dot(eje) / alto + .35 * ruido(p, 3, 2))), t)
                        m.cara(q, [uvr("plata", u, v + h), uvr("plata", u + L_ * .5, v + h), uvr("plata", u + L_ * .5, v), uvr("plata", u, v)], frente * cara, [c(q[0], t0), c(q[1], t0), c(q[2], t1), c(q[3], t1)])
    G.entero(m, filo)

    def mango():
        # el mango: trenza de cuero y alambre, y el nudo que ata el marco
        for k in range(3):
            n = 26 if not malla.BAJO else 13
            f = 2 * math.pi * k / 3
            ps = [pie + eje * (-.10 + 1.12 * i / n) + (lado * math.cos(f + 8.5 * i / n) + frente * math.sin(f + 8.5 * i / n)) * .060 for i in range(n + 1)]
            G.cuerno(m, ps, [.066] * (n + 1), n, 6, ("pellejo", "plata", "pellejo")[k], ((.80, .56, .36), (1.15, 1.18, 1.25), (1.05, .78, .50))[k], lejos=1.0, minimo=(6, 4))
        for y, r, v in ((.90, .150, 4), (.74, .135, 3), (.30, .135, 3), (1.03, .16, 2)):
            G.atado(m, pie + eje * y, eje + lado * (.12 if y > .9 else 0), r, v, .021, (1.6, 1.62, 1.7))
        G.cuerno(m, [base + lado * -.24 + eje * .20 + frente * .05, base + frente * .13 + eje * .02, base + lado * .24 + eje * .22 + frente * .05], [.030, .045, .030], 8, 6, "plata", (1.1, 1.12, 1.16), minimo=(4, 4))
    G.entero(m, mango)
    calce(m, pie)


def calce(m, pie):
    for k in range(9):                                                                      # el pie, calzado con piedras negras
        a = 2 * math.pi * k / 9
        r = m.r.uniform(.10, .16)
        piedra(m, pie + V((math.cos(a), math.sin(a), 0)) * .25 + ARRIBA * r * .5, (r, r * .9, r * 1.1), None, "roca", por(mezcla(NEGRA, GRIS, m.r.random() * .5), 1.0), 7, 8.0, n=3, nl=1)


@pieza
def panal(m, p, r, h, inclina):
    """Una roca en panal, parada sobre un techo: llena de celdas."""
    base = Matrix.Rotation(inclina[0], 3, 'X') @ Matrix.Rotation(inclina[1], 3, 'Y')
    G.bulbo(m, p, [(r * .55, -.05), (r * .92, h * .22), (r, h * .50), (r * .84, h * .80), (r * .40, h * .97), (0, h)], 12, 16, "granos", lambda q, n, s, t: mezcla((1.10, .60, .24), (1.55, 1.05, .50), suave(-.2, .8, n.z + .4 * ruido(q, 5, 1))),
            lambda a, s, q: r * (.10 * math.sin(math.radians(a) * 2 + 4 * s) + .05 * math.sin(math.radians(a) * 7 + 18 * s)), base, minimo=(6, 8))


@pieza
def pie_(m):
    G.cascotes(m, [(-1.92, 1.02), (-1.72, 1.36), (-1.30, 1.66), (-.80, 1.80), (-.34, 1.62), (.06, 1.58), (.30, 1.82), (.76, 1.80), (1.20, 1.70), (1.62, 1.42), (1.86, 1.02), (1.94, .52), (2.02, .06), (-1.96, .36), (-1.98, -.20),
                   (-1.60, 1.72), (1.86, 1.62), (-.10, 1.24), (.02, .86), (-.30, .96), (.36, .50), (-.36, .40), (1.90, -.50)], [NEGRA, GRIS, (.60, .52, .46)], "roca", (.05, .14))
    for x, z, a in ((-1.86, .72, 60), (.42, 1.68, -30), (1.74, 1.24, 100), (-1.10, 1.78, 15)):
        c, d = lugar(x, z, .05), V((math.cos(math.radians(a)), math.sin(math.radians(a)), .1))
        G.cuerno(m, [c - d * .16, c, c + d * .16], [.030, .024, .008], 4, 5, "viga", por(MADERA, .8), minimo=(1, 3))


def armar():
    m = Malla(1360)
    van = G.Cuenta(m)
    for i, q in enumerate(CHOZAS):
        choza(m, *q); van(f"choza {i + 1}")
    lanza(m); van("lanza")
    x, z, L, W, hp, ht, _ = CHOZAS[3]
    panal(m, lugar(x - .10, z + .06, hp + ht - .05), .27, .74, (.05, -.16))
    panal(m, lugar(x + .24, z - .22, hp + ht - .10), .18, .46, (.0, .20)); van("panales")
    pie_(m); van("pie")
    G.cerrar(m, 37, .008, .8)
    van.decir()
    return {"pfith": m}


if __name__ == "__main__":
    G.sacar("gith", armar, 37, guarida_gith_obra, sys.modules[__name__])
    G.escena("gith", 1.5, [lugar(-1.0, .8, 1.1), lugar(.92, .95, 1.1), lugar(1.16, -.2, 1.1)])
