"""El muestrario de los edificios comunes: cada franja del atlas con los tonos que se usan, en una pared y en un techo volcado hacia la cámara, con
su mapa propio, que la ensucia igual que en un edificio. Para elegir material mirándolo con la luz de la partida, no por el nombre. De paso, es el
ejemplo más corto de un archivo de arte/edificios/.

    arte/normandos/construir.sh muestrario
    ./sk godot revisar_edificio --nombre muestras --tamano 1920x1500 -- --cual=muestrario --ancho=15 --inclinacion=50 --cerca --luz=dorada

Lo que deja en frente3d/arte/edificios/ no se comitea. La foto está en docs/propuestas/edificios/img/muestrario.jpg. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "normandos"))
import obra as O  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, CALIZA, GRIS, OSCURO, PARDO, Malla, V, pieza, uvr  # noqa: E402

PARDA, CAL = (1.12, .90, .72), (1.22, 1.20, 1.16)      # la madera de las casetas y la piedra de la torre, en fuerte.py
MURO, CERRO, CERRO2 = (.86, .77, .65), (.70, .59, .48), (.46, .38, .31)      # el muro del fuerte, y las dos piedras del cerro de la mina
MUESTRAS = [      # franja, tono y si va del color del reino
    ("sillar", CAL, 0), ("sillar", CALIZA, 0), ("sillar", 1, 0), ("sillar", (.52, .42, .38), 0), ("mampo", CALIZA, 0), ("mampo", 1, 0), ("mampo", GRIS, 0), ("mampo", OSCURO, 0),
    ("roca", CALIZA, 0), ("roca", PARDO, 0), ("roca", GRIS, 0), ("roca", OSCURO, 0), ("roca", MURO, 0), ("roca", CERRO, 0), ("roca", CERRO2, 0), ("ladrillo", 1, 0), ("ladrillo", 1.6, 0), ("revoque", 1, 0), ("revoque", 1.7, 0),
    ("tabla", 1, 0), ("tabla", PARDA, 0), ("tabla", (.62, .56, .52), 0), ("tablon", 1, 0), ("tablon", 2.0, 0), ("tejado", 1, 0), ("tejado", 1.8, 0), ("tejado", 1, 1),
    ("tabla", 1, 1), ("hierro", 1, 0), ("chapa", 1, 0), ("acero", .8, 0), ("acero", 1.4, 0), ("oro", 1, 0), ("lona", 1, 0), ("manto", 1, 0)]
COLUMNAS, PASO, FILA, ANCHO, ALTO, CAIDA, PEND = 7, .85, 1.62, .66, .40, .55, .5


@pieza
def muestra(m, x, y, reg, tono, reino):
    lw, lh = REG[reg][2] / PX - .02, REG[reg][3] / PX - .02
    pie, alero, atras = V((x, y, 0)), V((x, y, ALTO)), V((x, y + CAIDA * math.cos(PEND), ALTO + CAIDA * math.sin(PEND)))
    d = V((ANCHO / 2, 0, 0))
    for a, b, n in ((pie, alero, V((0, -1, 0))), (alero, atras, V((0, -math.sin(PEND), math.cos(PEND))))):
        u, v = min(ANCHO, lw), min((b - a).length, lh)
        m.cara([a - d, a + d, b + d, b - d], [uvr(reg, .01 + p * u, .01 + q * v) for p, q in ((0, 1), (1, 1), (1, 0), (0, 0))], n, tono if isinstance(tono, tuple) else (tono,) * 3,
               x=1.0 if reino else None)
    m.roca(pie - V((0, .05, 0)) + ARRIBA * .01, .03)


def armar():
    m = Malla(1290)
    for i, q in enumerate(MUESTRAS):
        muestra(m, (i % COLUMNAS - (COLUMNAS - 1) / 2) * PASO, ((len(MUESTRAS) // COLUMNAS - 1) / 2 - i // COLUMNAS) * FILA, *q)
    O.cerrar(m, 4, 0.0)
    return {"muestrario": m}


if __name__ == "__main__":
    taller.sacar("muestrario", armar, (1024, 1024), 4, salida=taller.COMUNES)
