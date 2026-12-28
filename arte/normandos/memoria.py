"""Cuánta memoria de la placa van a ocupar las texturas con todo el juego hecho: python3 arte/normandos/memoria.py. El tope es 1.024 MB.

Lo hecho sale de las texturas que hay; lo que falta, de lo que se fija acá. Comprimidas (BC7 y BC5) ocupan 1 byte por píxel, y con sus copias
más chicas, un tercio más. Las otras nueve naciones usan el atlas de base y uno chico suyo (arte/etnias): cada modelo lleva hasta dos materiales. De la
que ya lo tiene se cuenta el suyo; de las demás, uno de 2048 x 2048. Si un edificio necesita más, se cambia acá primero.

La variante de un edificio por etnia (edificioTIPO_etniaRAZA) no está en el total: la última cuenta dice cuánto suma cada una, para decidir cuántas entran.

La obra y el derrumbe mueven las piezas con tablas que también son texturas, sin comprimir ni copias chicas. Cada edificio hecho dice cuánto ocupan las
suyas en su NOMBRE_piezas.json (docs/obra-y-derrumbe.md), y acá se le suma lo que la placa redondea; a los que faltan se les pone lo del más pesado de los hechos. Se cargan con el primero de cada
tipo que se construye o se cae, así que es lo más que puede juntar una partida. Las casas de un pueblo no se simulan: es una tabla para todas (arte/armado/casas.py). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import json
import pathlib

from PIL import Image

D = pathlib.Path(__file__).resolve().parents[2] / "frente3d/arte/normandos"
MEDIDO = 248                # costo3d, 25-12-2026, 1080p: todo, con el atlas de 36 y dos mapas propios de 2,67 MB
RESTO = MEDIDO - 36 - 2 * 2.67      # mundo, pantalla, sombras, interfaz y un soldado. Con el campo nuevo (estilo/campo) dio 153: se deja el más alto
TROPA = 3.4                 # un modelo de unidad: 4 texturas de 1024
REDONDEO = 1.25             # la Vega reserva de a bloques: las del fuerte son 2,05 MB, y Godot dice que ocupan 2,57
# Las personas realistas (arte/personas), enteras: la piel de una persona, la ropa de un aspecto (1024: color 0,67, normal 1,33, y oclusión con el reino en el
# alfa 1,33) y el pelo de una persona (512). Diez etnias, con tres personas y ocho aspectos cada una. A la mitad ocupan la cuarta parte
PIEL, ROPA, PELO = 2 / 3 + 4 / 3 + 2 / 3, 2 / 3 + 4 / 3 + 4 / 3, 2 / 3
PERSONAS = {"media": 30 * PIEL / 4 + 80 * ROPA / 4 + 30 * PELO / 4, "alta": 30 * PIEL + 80 * (2 / 3 + 8 / 3 / 4) + 30 * (1 / 3 + 1 / 3 / 4), "maxima": 30 * PIEL + 80 * ROPA + 30 * PELO}
mb = lambda w, h, mitad=1: w * h / mitad ** 2 * 4 / 3 / 2 ** 20


def de(nombre, mitad=1, carpeta=D):
    return mb(*Image.open(carpeta / f"{nombre}.webp").size, mitad)


def obras():
    """Lo que ocupa la obra de cada uno: los edificios por un lado y los pueblos, una sola tabla para todas sus casas, por otro. En megas."""
    r = {f.name.removesuffix("_piezas.json"): sum(json.loads(f.read_text())["placa"].values()) / 2 ** 20 * REDONDEO for c in (D, D.parent / "edificios") for f in sorted(c.glob("*_piezas.json"))}
    pueblo = lambda n: n.startswith("pueblo")
    return {n: v for n, v in r.items() if not pueblo(n)}, {n: v for n, v in r.items() if pueblo(n)}


base = de("normando_color") + de("normando_normal") + de("normando_orm", 2)
nacion = 2 * mb(2048, 2048) + mb(2048, 2048, 2)
hechas = {d.name: de(f"{d.name}_color", 1, d) + de(f"{d.name}_normal", 1, d) + de(f"{d.name}_orm", 2, d) for d in sorted((D.parent / "etnias").glob("*/")) if (d / f"{d.name}_color.webp").exists()}
fuerte, pueblo = de("fuerte_propio"), de("pueblo_propio")
hechos, pueblos = obras()
filas = [
    ("mundo, pantalla, sombras, interfaz, un soldado (medido)", 1, RESTO),
    ("la gente de las diez etnias, en calidad media", 1, PERSONAS["media"]),
    ("armas, barcos, caravana, monstruos y dioses, estimados", 32, TROPA),
    ("atlas de base: lo normando, los siete comunes y las guaridas", 1, base),
    *((f"atlas de la etnia {n}", 1, k) for n, k in hechas.items()),
    ("atlas de las naciones que faltan, 2048 x 2048: lo suyo y nada más", 9 - len(hechas), nacion),
    ("mapa propio del fuerte", 1, fuerte),
    ("mapa propio de los otros 31 edificios, 1024 x 1024", 31, mb(1024, 1024)),
    ("mapa propio de los diez pueblos", 10, pueblo),
    *((f"obra y derrumbe: {n} (de verdad)", 1, v) for n, v in hechos.items()),
    ("obra y derrumbe de los otros edificios, como el más pesado", 32 - len(hechos), max(hechos.values())),
    (f"obra y caída de las casas de los diez pueblos ({len(pueblos)} hecho)", 10, max(pueblos.values())),
]
if __name__ == "__main__":
    total = 0
    for que, n, cada in filas:
        total += n * cada
        print(f"{que:64} {n:3} x {cada:6.2f} = {n * cada:6.1f}")
    print(f"{'en total':64} {'':12} {total:6.1f} MB; quedan {1024 - total:.0f}")
    for c, tope in (("alta", 1024), ("maxima", 3072)):
        t = total - PERSONAS["media"] + PERSONAS[c]
        print(f"{'lo mismo, con la gente en calidad ' + c:64} {'':12} {t:6.1f} MB, y la gente {PERSONAS[c]:.0f}; quedan {tope - t:.0f} de {tope}")
    for que, n, lado in (("aparte, la variante de los siete comunes y el fuerte para nueve etnias", 72, 1024), ("lo mismo, con mapas propios de 512", 72, 512)):
        print(f"{que:70} {n} x {mb(lado, lado):6.2f} = {n * mb(lado, lado):6.1f}")
