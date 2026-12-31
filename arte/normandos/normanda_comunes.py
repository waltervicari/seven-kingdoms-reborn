"""Lo que comparten los edificios normandos de trabajo (fábrica, guerra, posada, torre, puerto, mercado): el techo de tablilla con un agua del reino, los hastiales de
barro encalado y madera, el faldón de paja de una sola caída y las esquinas de sillar. Salen de las casas (casas.py), la sede y el fuerte. No es un edificio: no se
construye solo. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import casas as C
import malla
import obra as O
from malla import ARRIBA, V, pieza, por, ruido, uvr

SILLAR, MAMPO, CALIZA = (1.20, 1.13, 1.02), (1.42, 1.35, 1.22), (.98, .90, .78)      # la piedra labrada, la blanqueada y la tosca
PLATA = C.TEJA_PLATA


def cerca(si, no):
    return no if malla.BAJO else si


class puesto:
    """with puesto(m, x, y, z, giro): lo que se arma adentro queda corrido y girado."""

    def __init__(s, m, x=0.0, y=0.0, z=0.0, giro=0.0):
        s.m, s.G = m, O.en(x, y, giro, z)

    def __enter__(s):
        s.M = s.m.M
        s.m.M = s.M @ s.G

    def __exit__(s, *_):
        s.m.M = s.M


@pieza
def dos_aguas(m, L, W, zb, zr, alero=.10, hastial=.10, reino=(True, False), tono=PLATA, sem=1, hund=.03, cierres=(1, 1), cal=C.CAL, faltan=.012, remates=True, ventana=None, cabios=True):
    """Techo de tablilla empinado con la cumbrera a lo largo de X y el origen en el medio. L x W son los muros y zb, donde terminan; zr, la cumbrera. reino = si el
    agua del frente (-Y) y la de atrás van pintadas. cierres = el estilo del hastial encalado del oeste y del este, o None. Devuelve z(x, y), la cara de arriba."""
    pend = (zr - zb) / (W / 2)
    media, x0, x1 = W / 2 + alero, -L / 2 - hastial, L / 2 + hastial
    ze = zr - pend * media

    def h(p):
        t, s = min(1, max(0, (p[0] - x0) / (x1 - x0))), min(1, abs(p[1]) / media)
        return -hund * math.sin(math.pi * t) * (1 - .5 * s) + .012 * ruido((p[0], p[1], 0), 2.2, sem) + .006 * ruido((p[0], p[1], 0), 6, sem)
    for sg, va in zip((-1, 1), reino):
        a, b = (x0, x1) if sg < 0 else (x1, x0)
        a0, a1, c0, c1 = V((a, sg * media, ze)), V((b, sg * media, ze)), V((a, 0, zr)), V((b, 0, zr))
        m.tejado(a0, a1, c0, c1, (1.12, 1.06, 1.02) if va else tono, h, (lambda f, x: True) if va else None, u=(sem * 1.9 + sg + 1) % 8, faltan=faltan, grueso=.024, suelto=1.4)
        m.viga(a0 + V((0, 0, h(a0) - .024)), a1 + V((0, 0, h(a1) - .024)), .022, .034, bisel=0, segs=3, tono=C.mad(m))
        for q0, q1 in ((a0, c0), (a1, c1)):                  # tapajuntas del hastial
            m.viga(q0 + V((0, 0, h(q0) - .012)), q1 + V((0, 0, h(q1) - .008)), .028, .064, arriba=V((0, sg * pend, 1)), bisel=.2, tono=C.mad(m, 1.25))
        for i in range(cerca(6, 0) if cabios else 0):
            x = x0 + .05 + (x1 - x0 - .10) * i / 5
            m.viga((x, sg * (media - .012), ze + h((x, media)) - .034), (x, sg * (W / 2 - .02), zb + h((x, W / 2)) - .034), .032, .036, tono=C.mad(m, .85), bisel=0)
    n = 6
    for i in range(n):
        a, b = (V((x0 - .01 + (x1 - x0 + .02) * k / n, 0, 0)) for k in (i, i + 1))
        O.cumbrera_tablas(m, a + V((0, 0, zr + h(a) + .010)), b + V((0, 0, zr + h(b) + .012)), .038, tono=1.35)
    for sg, estilo in zip((-1, 1), cierres):
        if estilo is not None:
            o, d = V((sg * L / 2, -sg * W / 2, 0)), V((0, sg, 0))
            C.hastial(m, o, d, W, zb - .02, pend * .985, cal, estilo=estilo, hueco=ventana)
        if remates:                                          # el espigón de plomo de cada punta
            x = sg * (L / 2 + hastial - .03)
            m.torno((x, 0, zr + h((x, 0)) + .02), [(.030, 0), (.022, .030), (.012, .050), (.026, .070), (.026, .085), (.009, .100), (.001, .190)], 8, "hierro", (1.9, 1.95, 2.0))
    return lambda x, y: zr - pend * abs(y) + h((x, y)) + .03


@pieza
def paja(m, a0, a1, c0, c1, tono=C.DORADA, esp=.080, sem=2.0, hund=.020, burlete=True):
    """Un faldón de paja de una sola caída, con el corte a la vista en los dos costados y un burlete contra el muro. a0-a1 = el alero, de izquierda a derecha."""
    a0, a1, c0, c1 = (V(q) for q in (a0, a1, c0, c1))
    eje = (a1 - a0).normalized()
    q = m.faldon_paja(a0, a1, c0, c1, tono, lambda p: -hund * math.sin(math.pi * min(1, max(0, (V(p) - a0).dot(eje) / (a1 - a0).length))), .024, esp, u=sem)
    for k, fuera in ((0, -eje), (1, eje)):
        C.canto_paja(m, q, k, fuera, tono, esp, .024)
    if burlete:
        n = (a1 - a0).cross(c0 - a0)
        n = (n if n.z > 0 else -n).normalized()
        m.rollo_paja([c0.lerp(c1, i / 5) + n * esp * .95 for i in range(6)], .044, tono, varas=False, n=7)


def esquina(m, x, y, z0, z1, sx, sy, a=.17, b=.11, tono=SILLAR):
    """La cadena de una esquina: sillares que doblan, uno largo para cada lado. sx, sy = para dónde mira."""
    z, i = z0, 0
    while z < z1 - .03:
        h = min(m.r.uniform(.10, .16) * cerca(1, 1.7), z1 - z)
        w, d = (a, b) if i % 2 else (b, a)
        m.bloque((x - sx * (w / 2 - .020), y - sy * (d / 2 - .020), z + h / 2), (w, d, h * .97), "sillar", .010, jit=.004, tono=por(tono, m.r.uniform(.88, 1.08)), sin=("x-" if sx > 0 else "x+", "y-" if sy > 0 else "y+", "z-"))
        z, i = z + h, i + 1
