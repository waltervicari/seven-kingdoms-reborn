"""Dónde pone el juego la mercadería, para que el modelo le deje el lugar. En la mina y la fábrica son nueve bultos en el suelo, en tres filas, adelante a
la izquierda; en el mercado, tres tandas de nueve en la plaza. Es la misma cuenta de frente3d/guiones/mercaderia3d.gd: si se cambia una, se cambia la otra.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

PILA = ((1, 86), (8, 84), (15, 86), (1, 79), (8, 77), (15, 79), (1, 72), (8, 70), (15, 72))      # en píxeles, desde la esquina noroeste: los del 2D
CORRIDO = ((-1.7, 1.7), (1.8, .8), (-1.5, .7))              # y lo que se corre cada fila en 3D, para que vayan a tresbolillo
LUGARES = [((x + CORRIDO[k // 3][0] + 5) / 32 - 1.5, 1.5 - (y + CORRIDO[k // 3][1] + 4.5) / 32) for k, (x, y) in enumerate(PILA)]      # (este, norte), en casilleros desde el centro
SECCIONES = ((40, 30), (29, 42), (24, 56))
PILA_DE_MERCADO = ((0, 0), (6, 1), (12, 2), (8, 6), (14, 7), (20, 8), (16, 12), (22, 13), (28, 14))
DEL_MERCADO = [((a + x + 5) / 32 - 1.5, 1.5 - (b + y + 4.5) / 32) for a, b in SECCIONES for x, y in PILA_DE_MERCADO]
RADIO, ALTO = .084, .21


def revisar(m, lugares=LUGARES, aire=.01):
    """Que nada del modelo quede donde van los bultos: mira las caras, no sólo las puntas. Los yuyos y el pedregullo, hasta 0,03 de alto, no molestan."""
    r = RADIO + aire
    mal = {}
    for t in m.T:
        q = [m.P[i] for i in t]
        if max(p.z for p in q) < .03 or min(p.z for p in q) > ALTO + aire:
            continue
        for k, (x, y) in enumerate(lugares):
            if min(p.x for p in q) > x + r or max(p.x for p in q) < x - r or min(p.y for p in q) > y + r or max(p.y for p in q) < y - r:
                continue
            n = max(2, int(max((q[a] - q[b]).length for a, b in ((0, 1), (1, 2), (2, 0))) / .02))
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    p = q[0] + (q[1] - q[0]) * (i / n) + (q[2] - q[0]) * (j / n)
                    d = math.hypot(p.x - x, p.y - y)
                    if .03 < p.z < ALTO + aire and d < mal.get(k, (r, 0))[0]:
                        mal[k] = d, tuple(round(e, 2) for e in (p.x, -p.y, p.z))
    assert not mal, "donde va la mercadería hay otra cosa: " + "; ".join(f"bulto {k + 1}, a {d:.3f} de su centro en {p}" for k, (d, p) in sorted(mal.items()))
