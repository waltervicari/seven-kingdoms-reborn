"""Broosken (HOBGLOB): tres hongos de paja, uno alto atrás y dos adelante. Cada sombrero es una cúpula de hojas secas plegadas como un abanico, que caen en flecos de
punta sobre un cuerpo de la misma paja, más clara y lavada.

Los tres sombreros, sus tamaños y sus lugares salen del dibujo del mapa; los pliegues, los flecos y las piedras con musgo, de la lámina de la enciclopedia.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_hobglob_obra  # noqa: E402
import malla  # noqa: E402
from guaridas1_piezas import Malla, V, hoja, lugar, mezcla, pieza, por, ruido, suave  # noqa: E402

# (x, z, radio del sombrero, dónde empieza el fleco, alto total, radio del cuerpo, cuántas hojas)
HONGOS = [(-.34, -.42, .97, 1.86, 3.00, .62, 46), (-1.10, .92, .76, 1.12, 1.94, .47, 38), (.92, .66, .90, 1.14, 2.10, .58, 44)]
TOSTADA, MIEL, PALIDA, VIEJA = (1.30, .80, .42), (1.86, 1.30, .66), (2.0, 1.84, 1.52), (.66, .42, .28)


@pieza
def sombrero(m, q, sem):
    """La cúpula: dos capas de hojas plegadas que nacen en la coronilla y terminan en punta, la de abajo más larga."""
    x, z, R, z0, H, _, n = q
    c = lugar(x, z)
    h = H - z0

    def bajo(a, s, sale=0.0):
        """Un punto de la cúpula, a "s" de la coronilla (0) al borde (1) y más allá: el fleco cae a plomo."""
        g = min(s, 1.0) * math.pi / 2
        r, y = R * math.sin(g) ** .92, z0 + h * math.cos(g) ** .86
        if s > 1:
            y -= (s - 1) * 1.0
            r += .05 * math.sin(min(1.0, (s - 1) * 5) * math.pi / 2)
        r = (r + sale) * (1 + .045 * ruido((math.cos(a) * 1.5, math.sin(a) * 1.5, y), 1.2, sem))
        return c + V((r * math.cos(a), r * math.sin(a), y + sale * .6 * max(0, math.cos(g)) + .05 * ruido((math.cos(a), math.sin(a), 0), 1.4, sem + 3) * s))
    # lo de abajo, oscuro: lo que se ve entre las hojas
    G.piel(m, lambda s, t: bajo(2 * math.pi * t, .02 + s * 1.0, -.045), 7, 18, "tabla", R * 1.6, R * 5, (.34, .22, .15), medio=c + V((0, 0, z0)), gajos=(2, 6))
    for capa, (s0, s1, cuantas, sale, ancho) in enumerate(((.10, 1.20, n, .0, 1.16), (.045, .70, round(n * .72), .035, 1.10))):
        for i in range(cuantas):
            a = 2 * math.pi * (i + (.5 if capa else 0) + m.r.uniform(-.18, .18)) / cuantas
            fin = s1 * m.r.uniform(.90, 1.10) if capa == 0 else s1 * m.r.uniform(.78, 1.16)
            tuerce = m.r.gauss(0, .035)
            pasos = 7
            ps = [bajo(a + tuerce * (k / pasos) ** 2, s0 + (fin - s0) * k / pasos, sale + .012 * (k % 2)) for k in range(pasos + 1)]
            w = 2 * math.pi * R / cuantas * ancho
            anchos = [w * min(1, .16 + 1.0 * math.sin(min(1.0, (s0 + (fin - s0) * k / pasos)) * math.pi / 2)) * (1 - .92 * max(0, (k / pasos - .72) / .28) ** 1.2) for k in range(pasos + 1)]
            k0 = m.r.uniform(.78, 1.18)
            sol = suave(-.3, 1.0, ruido((math.cos(a) * 1.3, math.sin(a) * 1.3, 0), 1.2, sem + 7) + .25)
            base = mezcla(mezcla(TOSTADA, VIEJA, .55 * m.r.random()), MIEL, sol * .85 if capa else sol * .65)
            tono = lambda s, b=base, k=k0: por(mezcla(por(b, .72), mezcla(b, PALIDA, .75 * suave(.55, 1.0, s)), suave(.0, .35, s)), k)
            hoja(m, ps, anchos, lambda p: p - (c + V((0, 0, z0 - .2))), "tabla", tono, .34)
    # la coronilla: las puntas de todas las hojas, atadas en un moño
    alto = c + V((0, 0, H - .03))
    G.bulbo(m, alto, [(.20, -.04), (.15, .015), (.095, .05), (.075, .10), (.02, .13)], 5, 10, "tabla", por(VIEJA, .9))
    G.atado(m, alto + V((0, 0, .075)), (0, 0, 1), .082, 3, .017, (1.25, .98, .6))
    for k in range(11):
        a = 2 * math.pi * k / 11 + m.r.uniform(-.2, .2)
        d = V((math.cos(a), math.sin(a), 0))
        l = m.r.uniform(.10, .19)
        hoja(m, [alto + d * .04 + V((0, 0, .09)), alto + d * (.07 + l * .3) + V((0, 0, .09 + l * .8)), alto + d * (.08 + l * .8) + V((0, 0, .09 + l))], [.05, .055, .004], d + V((0, 0, .3)), "tabla", por(mezcla(TOSTADA, MIEL, m.r.random()), 1.0), .3)


@pieza
def cuerpo(m, q, sem):
    """El tronco: un haz de hojas claras paradas, plegadas, que se abren un poco al pie, y otra vuelta de puntas que cuelga desde abajo del sombrero."""
    x, z, R, z0, H, r, n = q
    c = lugar(x, z)
    radio = lambda a, y: (r * (1.10 - .16 * suave(0, .5, y / z0) + .10 * suave(.5, 1.0, y / z0))) * (1 + .05 * ruido((math.cos(a) * 1.6, math.sin(a) * 1.6, y * .7), 1.3, sem))
    en = lambda a, y, e=0.0: c + V((math.cos(a) * (radio(a, y) + e), math.sin(a) * (radio(a, y) + e), y))
    G.piel(m, lambda s, t: en(2 * math.pi * t, z0 * 1.12 * s - .03, -.05), 3, 18, "tabla", z0, 2 * math.pi * r, (.30, .22, .17), medio=c + V((0, 0, z0 / 2)), gajos=(2, 6))
    cuantas = round(n * .86)
    for i in range(cuantas):
        a = 2 * math.pi * (i + m.r.uniform(-.15, .15)) / cuantas
        k0 = m.r.uniform(.76, 1.12)
        alto = z0 * 1.16
        w = 2 * math.pi * r / cuantas * 1.14
        gris = m.r.random()
        base = mezcla(PALIDA, (1.70, 1.48, 1.18), gris)
        tono = lambda s, b=base, k=k0: por(mezcla(por(b, .62), b, suave(.0, .35, s)), k * (1 - .45 * suave(.72, 1.0, s)))
        hoja(m, [en(a, alto * s - .02, .004) for s in (0, .33, .66, 1.0)], [w * 1.12, w, w * .96, w], lambda p: V((p.x - c.x, p.y - c.y, 0)), "tabla", tono, .30)
    for i in range(round(cuantas * .72)):              # las puntas que cuelgan, y las que suben del pie
        a = 2 * math.pi * (i + m.r.uniform(-.3, .3)) / (cuantas * .72)
        w = 2 * math.pi * r / cuantas * 1.35
        k0 = m.r.uniform(.86, 1.16)
        largo = z0 * m.r.uniform(.38, .72)
        y = z0 * 1.08
        hoja(m, [en(a, y - largo * s, .030 + .012 * s) for s in (0, .5, 1.0)], [w, w * .86, .004], lambda p: V((p.x - c.x, p.y - c.y, .1)), "tabla", por(PALIDA, k0), .30)
        if m.r.random() < .8:
            largo = z0 * m.r.uniform(.22, .48)
            b = a + .06
            hoja(m, [en(b, -.02 + largo * s, .040 - .02 * s) for s in (0, .5, 1.0)], [w * 1.1, w * .9, .004], lambda p: V((p.x - c.x, p.y - c.y, .1)), "tabla", por(mezcla(PALIDA, MIEL, m.r.random() * .5), k0 * .92), .30)


@pieza
def entrada(m, q, hacia):
    """Por dónde entran: dos hojas grandes corridas, y negro adentro."""
    x, z, R, z0, H, r, n = q
    a = math.radians(hacia)
    d = V((math.cos(a), math.sin(a), 0))
    l = V((-d.y, d.x, 0))
    c = lugar(x, z) + d * (r * 1.13)
    p = [c - l * .15, c + l * .15, c + l * .13 + V((0, 0, .36)), c + V((0, 0, .54)), c - l * .13 + V((0, 0, .36))]
    m.cara(p, [G.uvr("hueco", .1, .1)] * 5, d)
    for sg in (-1, 1):
        for k in range(3):
            hoja(m, [c + l * sg * (.03 + .02 * k) + d * .03 + V((0, 0, .60)), c + l * sg * (.13 + .02 * k) + d * .05 + V((0, 0, .32)), c + l * sg * (.17 + .03 * k) + d * .07 + V((0, 0, -.02))], [.05, .11, .10], d, "tabla", por(MIEL, m.r.uniform(.8, 1.0)), .3)


@pieza
def pie(m):
    G.cascotes(m, [(-1.72, 1.40), (-1.48, 1.66), (-1.18, 1.74), (-.82, 1.62), (-.56, 1.42), (-.34, 1.60), (-.10, 1.36), (.16, 1.52), (.42, 1.66), (.72, 1.62), (1.06, 1.58), (1.40, 1.46), (1.66, 1.18), (1.82, .84), (1.82, .30),
                   (-1.90, .92), (-1.92, .46), (-1.70, .10), (.02, 1.02), (-.28, 1.16), (-.06, .82), (.24, 1.80), (-.62, 1.86), (1.62, 1.62), (-1.30, 1.96), (.96, 1.92)], [(1.10, .92, .72), (.92, .78, .62), (.78, .66, .56)], "roca", (.06, .16))


def armar():
    m = Malla(1320)
    van = G.Cuenta(m)
    for i, q in enumerate(HONGOS):
        sombrero(m, q, 3.1 * i + 1); van(f"sombrero {i + 1}")
        cuerpo(m, q, 3.1 * i + 2); van(f"cuerpo {i + 1}")
    entrada(m, HONGOS[1], -80)
    entrada(m, HONGOS[2], -100); van("entradas")
    pie(m); van("pie")
    G.cerrar(m, 33, .010, .8)
    van.decir()
    return {"broosken": m}


if __name__ == "__main__":
    G.sacar("hobglob", armar, 33, guarida_hobglob_obra, sys.modules[__name__])
    a, b, c = HONGOS
    G.escena("hobglob", 1.2, [lugar(c[0], c[1], c[4]), lugar(a[0], a[1] + .3, a[4] - .1), lugar(b[0], b[1], b[4])])
