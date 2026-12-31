"""Cuánta memoria de la placa van a ocupar las texturas con todo el juego hecho: python3 arte/normandos/memoria.py. El tope es 1.024 MB.

Lo hecho sale de las texturas que hay; lo que falta, de lo que se fija acá. Comprimidas (BC7 y BC5) ocupan 1 byte por píxel, y con sus copias
más chicas, un tercio más. Las otras nueve naciones usan el atlas de base y uno chico suyo (arte/etnias): cada modelo lleva hasta dos materiales. De la
que ya lo tiene se cuenta el suyo; de las demás, uno de 2048 x 2048. Si un edificio necesita más, se cambia acá primero.

Las variantes de los siete edificios comunes, una por etnia (edificioTIPO_etniaRAZA), y los nueve fuertes van en el total: las hechas, con su mapa; las que
faltan, con uno de 1024. El total supone las diez etnias a la vez, y toda su gente. Una partida tiene hasta siete reinos: la última cuenta deja sólo las siete que más ocupan.

Es más de lo que se ve en el juego, a propósito. Con todos los edificios cargados Godot medía 1.026 MB en media; esta cuenta da 1.071: 36 son de gente que en esa partida no
apareció. Desde el 29-12-2026 la partida carga sólo los edificios que tiene (Entidades3D.leer_fichas), y las tablas de la obra y el derrumbe, sólo mientras se usan: 828.

La obra y el derrumbe mueven las piezas con tablas que también son texturas, sin comprimir ni copias chicas. Cada edificio hecho dice cuánto ocupan las
suyas en su NOMBRE_piezas.json (docs/obra-y-derrumbe.md), y acá se le suma lo que la placa redondea; a los que faltan se les pone lo del más pesado de los hechos. Se cargan con el primero de cada
tipo que se construye o se cae, así que es lo más que puede juntar una partida. Las casas de un pueblo no se simulan: es una tabla para todas (arte/armado/casas.py). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import json
import pathlib
import re

from PIL import Image

D = pathlib.Path(__file__).resolve().parents[2] / "frente3d/arte/normandos"
ETNIAS = ("maya", "griega", "vikinga", "persa", "china", "japonesa", "egipcia", "mogola", "zulu")
# Medido el 29-12-2026 con la partida llena de costo3d, a 1080p y en media: Godot dice 881 MB, y las texturas de archivo que tenía cargadas suman 603; las de los
# derrumbes, que se arman al leerlas, 35. De esas 603, 36 son del suelo, la interfaz, los objetos y la obra, que van acá. Hasta ese día decía 207, de cuando
# había un soldado y nada más, y las unidades se estimaban en 3,4 cada una: pesan más del doble. Por eso daba 160 MB menos que Godot
RESTO = 881 - 603 - 35 + 36
REDONDEO = 1.25             # la Vega reserva de a bloques: las del fuerte son 2,05 MB, y Godot dice que ocupan 2,57
TOPE_COMUN = 1.0            # lo que puede pesar la obra de un edificio común o su variante: es lo que se supone de los que faltan
# Las personas realistas (arte/personas), enteras: la piel de una persona, la ropa de un aspecto (1024: color 0,67, normal 1,33, y oclusión con el reino en el
# alfa 1,33) y el pelo de una persona (512). Diez etnias, con tres personas y ocho aspectos cada una,
# y tres pieles más por cada aspecto con caras propias (rostros=: el rey egipcio). A la mitad ocupan la cuarta parte
PIELES = 30 + 3
PIEL, ROPA, PELO = 2 / 3 + 4 / 3 + 2 / 3, 2 / 3 + 4 / 3 + 4 / 3, 2 / 3
PERSONAS = {"media": PIELES * PIEL / 4 + 80 * ROPA / 4 + 30 * PELO / 4, "alta": PIELES * (2 / 3 + 2 / 4) + 80 * (2 / 3 + 8 / 3 / 4) + 30 * (1 / 3 + 1 / 3 / 4), "maxima": PIELES * PIEL + 80 * ROPA + 30 * PELO}
mb = lambda w, h, mitad=1: w * h / mitad ** 2 * 4 / 3 / 2 ** 20


def de(nombre, mitad=1, carpeta=D):
    return mb(*Image.open(carpeta / f"{nombre}.webp").size, mitad)


def reales(carpeta):
    """Lo que ocupan en la placa las texturas de una carpeta, como las importa Godot: BC7 y BC5, un byte por píxel; BC1 (el color sin alfa y sin alta calidad), medio."""
    t = 0
    for f in sorted((D.parent / carpeta).glob("**/*.webp")):
        i = pathlib.Path(f"{f}.import")
        if not i.exists():
            continue
        i, imagen = i.read_text(), Image.open(f)
        medio = "compress/high_quality=true" not in i and "compress/normal_map=1" not in i and (imagen.mode != "RGBA" or imagen.getextrema()[3][0] == 255)
        tope = int((re.search(r"^process/size_limit=(\d+)", i, re.M) or [0, 0])[1]) or max(imagen.size)      # Godot la achica al importarla
        t += mb(*imagen.size, max(imagen.size) / min(tope, max(imagen.size))) * (0.5 if medio else 1)
    return t


def obras():
    """Lo que ocupa la obra de cada uno: los edificios por un lado y los pueblos, una sola tabla para todas sus casas, por otro. En megas."""
    r = {f.name.removesuffix("_piezas.json"): sum(json.loads(f.read_text())["placa"].values()) / 2 ** 20 * REDONDEO for c in (D, D.parent / "edificios", *sorted((D.parent / "etnias").iterdir())) for f in sorted(c.glob("*_piezas.json"))}
    pueblo = lambda n: "pueblo" in n
    return {n: v for n, v in r.items() if not pueblo(n)}, {n: v for n, v in r.items() if pueblo(n)}


COMUNES = ("mina", "fabrica", "mercado", "guerra", "posada", "torre", "puerto")


def variantes(obra, comun):
    """{etnia: [mapas propios, obras, cuántas hechas]} de sus siete comunes y su fuerte. obra = las hechas; comun = lo que se le pone a la obra que falta."""
    r = {}
    for n in ("normanda", *ETNIAS):
        c = D if n == "normanda" else D.parent / "etnias" / n
        suyas = [f"{n}_{q}" for q in COMUNES + (() if n == "normanda" else ("fuerte",))]      # el fuerte normando es el de base
        hay = [q for q in suyas if (c / f"{q}_propio.webp").exists()]
        r[n] = [sum(de(f"{q}_propio", 1, c) if q in hay else mb(1024, 1024) for q in suyas), sum(obra.get(q, comun if "fuerte" not in q else max(obra.values())) for q in suyas), len(hay)]
    return r


base = de("normando_color") + de("normando_normal") + de("normando_orm", 2)
nacion = 2 * mb(2048, 2048) + mb(2048, 2048, 2)
hechas = {d.name: de(f"{d.name}_color", 1, d) + de(f"{d.name}_normal", 1, d) + de(f"{d.name}_orm", 2, d) for d in sorted((D.parent / "etnias").glob("*/")) if (d / f"{d.name}_color.webp").exists()}
fuerte, pueblo = de("fuerte_propio"), de("pueblo_propio")
hechos, pueblos = obras()
suya = lambda n: n.split("_")[0] in ("normanda", *ETNIAS)
sedes = {n: v for n, v in hechos.items() if n == "sede" or n.endswith("_sede")}
comunes = {n: v for n, v in hechos.items() if n in COMUNES or suya(n) and n.split("_")[1] in COMUNES}
guaridas = {n: v for n, v in hechos.items() if n.startswith("guarida_")}
mas, comun = max(hechos.values()), max(TOPE_COMUN * REDONDEO, *comunes.values())
cada_una = variantes(hechos, comun)
filas = [
    ("mundo, pantalla, sombras e interfaz (medido)", 1, RESTO),
    ("la gente de las diez etnias, en calidad media", 1, PERSONAS["media"]),
    ("la gente de antes, que todavía se usa donde falta la realista", 1, reales("gente")),
    ("armas, barcos, caravana, monstruos y dioses (de verdad)", 1, reales("unidades")),
    ("atlas de base: lo normando, los siete comunes y las guaridas", 1, base),
    *((f"atlas de la etnia {n}", 1, k) for n, k in hechas.items()),
    ("atlas de las naciones que faltan, 2048 x 2048: lo suyo y nada más", 9 - len(hechas), nacion),
    ("mapa propio del fuerte", 1, fuerte),
    ("mapa propio de los otros 31 edificios, 1024 x 1024", 31, mb(1024, 1024)),
    ("mapa propio de los diez pueblos", 10, pueblo),
    *((f"obra y derrumbe: {n} (de verdad)", 1, v) for n, v in hechos.items() if n in ("fuerte", *COMUNES) or n in sedes),
    ("obra y derrumbe de las sedes que faltan, como el más pesado", 10 - len(sedes), mas),
    ("obra y derrumbe de los comunes que faltan, con el tope de uno", len([n for n in COMUNES if n not in hechos]), comun),
    ("derrumbe de las guaridas (de verdad)", 1, sum(guaridas.values())),
    ("derrumbe de las guaridas que faltan, como el más pesado", 13 - len(guaridas), mas),
    *((f"variantes {n}: {hay} de {7 if n == 'normanda' else 8} hechas, sus mapas y sus obras", 1, m + o) for n, (m, o, hay) in cada_una.items()),
    (f"obra y caída de las casas de los diez pueblos ({len(pueblos)} hecho)", 10, max(pueblos.values())),
]
if __name__ == "__main__":
    total = 0
    for que, n, cada in filas:
        total += n * cada
        print(f"{que:68} {n:3} x {cada:6.2f} = {n * cada:6.1f}")
    print(f"{'en total':68} {'':12} {total:6.1f} MB; quedan {1024 - total:.0f}")
    for c, tope in (("alta", 1024), ("maxima", 3072)):
        t = total - PERSONAS["media"] + PERSONAS[c]
        print(f"{'lo mismo, con la gente en calidad ' + c:68} {'':12} {t:6.1f} MB, y la gente {PERSONAS[c]:.0f}; quedan {tope - t:.0f} de {tope}")
    pesan = {n: m + o + (hechas[n] if n in hechas else 0) for n, (m, o, _) in cada_una.items()}
    menos = sum(sorted(pesan.values())[:3])
    for c, tope in (("media", 1024), ("alta", 1024), ("maxima", 3072)):
        t = total - menos - PERSONAS["media"] + PERSONAS[c]
        print(f"{'una partida, con las siete etnias que más ocupan, gente en ' + c:68} {'':12} {t:6.1f} MB; quedan {tope - t:.0f} de {tope}")
