#!/usr/bin/env python3
"""Los dibujos originales de un arma, un barco, la caravana, un monstruo o un dios, juntos en una hoja, para tenerlos a mano al modelarlo: el mapa (SPRITE) en
marcha para los ocho lados, quieto, atacando y muriendo, su ícono (I_UNITLI.RES) y su lámina de la enciclopedia. Y lo que sus movimientos tienen que durar.

  arte/unidades/original.py catapulta hoja.png                          una
  arte/unidades/original.py todas CARPETA                               las 34, una hoja cada una
  arte/unidades/original.py catapulta lado.jpg --con capturas/x.png     el dibujo del mapa, la lámina y una captura del modelo, lado a lado
  arte/unidades/original.py lista                                       nombres, medidas y tiempos de todas, sin imágenes

Los nombres son los de frente3d/guiones/unidades.gd. Con el python3 del sistema (Pillow). El color de reino es --reino (1 a 7).
7k-moderno. GPL-3.0-or-later.
"""
import argparse
import pathlib
import re
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
import recursos as R
from PIL import Image, ImageDraw, ImageFont

DATOS = RAIZ / "juego/data"
FONDO, LETRA, SUAVE = (74, 92, 54), (235, 230, 210), (190, 196, 160)
ACCIONES = {"M": "marcha", "S": "quieto", "A1": "ataque 1", "A2": "ataque 2", "A3": "ataque 3", "D": "muerte"}
LADOS = ["S", "SE", "E", "NE", "N"]                # los otros tres son éstos en espejo
CLASES = {"CARAVAN": "caravana", "WEAPON": "arma", "SHIP": "barco", "MONSTER": "monstruo", "GOD": "dios"}
PASO = 1 / 12                                      # segundos que dura un cuadro del original


def tabla(nombre):
    return R.leer_dbf(R.abrir_set()[nombre]).filas


def nombres():
    """nombre -> UNIT_*, de la única lista que hay."""
    t = (RAIZ / "frente3d/guiones/unidades.gd").read_text(encoding="utf-8")
    t = t[t.index("const NOMBRES := {"):]
    return {n: int(i) for i, n in re.findall(r'(\d+): "(\w+)"', t[:t.index("}")])}


def letra(n):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", n)
    except OSError:
        return ImageFont.load_default()


class Cosa:
    def __init__(s, nombre, reino=2):
        s.nombre, s.reino = nombre, reino
        s.u = tabla("UNIT")[nombres()[nombre] - 1]
        s.clase = CLASES[s.u["CLASS"]]
        s.sprite = s.u["SPRITE"]
        s.sombra = next((q["SUB_SPRITE"] for q in tabla("SUB_SPR") if q["SPRITE"] == s.sprite), None)

    def cuadros(s, sprite=None):
        """{acción: {dirección: [(imagen, dx, dy, número de cuadro)]}}"""
        ruta = DATOS / "SPRITE" / f"{sprite or s.sprite}.SPR"
        pal, r = R.paleta_de(str(ruta))[0], {}
        for im in R.Recurso(str(ruta)).imagenes():
            k = dict(q.split("=", 1) for q in im.nota.split() if "=" in q)
            if k.get("acc"):
                r.setdefault(k["acc"], {}).setdefault(k["dir"], []).append((R.a_pil(im, pal, s.reino).convert("RGBA"), int(k["dx"] or 0), int(k["dy"] or 0), int(k["cuadro"])))
        return {a: {d: sorted(v, key=lambda q: q[3]) for d, v in de.items()} for a, de in r.items()}

    def del_reino(s):
        """Qué parte del dibujo en marcha cambia de color con el reino."""
        t, suyo, todo = R.tabla_nacion(1), 0, 0
        for im in R.Recurso(str(DATOS / "SPRITE" / f"{s.sprite}.SPR")).imagenes():
            if "acc=M" in im.nota:
                suyo += sum(t[b] != b for b in im.pix)
                todo += sum(b != R.TRANSPARENTE for b in im.pix)
        return suyo / max(todo, 1)

    def tiempos(s):
        """Lo que duran sus cuadros: la muerte y, de cada ataque, cuánto dura y cuándo pega o sale el proyectil."""
        acc = {a["ACTION"]: int(a["FRAMECOUNT"]) for a in tabla("SACTION") if a["SPRITE"] == s.sprite}
        r = [f"muere en {acc['D'] * PASO:.2f} s ({acc['D']} cuadros)"] if "D" in acc else []
        vistos = set()
        for a in tabla("UNITATTK"):
            k = int(a["ATTK_ID"] or 0)
            if a["SPRITE"] == s.sprite and k not in vistos:
                vistos.add(k)
                tira = a["BUL_SPRITE"].strip()
                r.append(f"atacar_{k}: {acc.get(f'A{k}', 0) * PASO:.2f} s, {f'tira {tira}' if tira else 'pega'} a los {max(int(a['OUT_FRAME'] or 1) - 1, 0) * PASO:.2f} s, a {a['ATTK_RANGE']} casilleros")
        return r

    def ataques(s):
        """Cuántos ataques distintos tiene: los atacar_N que le hacen falta."""
        return max((int(a["ATTK_ID"] or 0) for a in tabla("UNITATTK") if a["SPRITE"] == s.sprite), default=0)

    def guarida(s):
        """De un monstruo, el firm_build_id de su guarida (EDIFICIO_MODELO): su escena es edificio10_ESE.tscn."""
        de = next((m["FIRMBLDCOD"] for m in tabla("MONSTER") if m["UNIT"] == s.sprite), None)
        return next((i for i, f in enumerate(tabla("FBUILD"), 1) if f["FIRM"] == "MONSTER" and f["RACE"] == de), 0)

    def icono(s):
        ruta = str(DATOS / "RESOURCE/I_UNITLI.RES")
        for im in R.Recurso(ruta).imagenes():
            if im.nombre == s.u["LICONNAME"]:
                return R.a_pil(im, R.paleta_de(ruta)[0], opaca=True).convert("RGBA")

    def lamina(s):
        cual = {"monstruo": "MONSTER", "dios": "GOD"}.get(s.clase, "UNIT")
        archivo = next((g["RACE"] for g in tabla("GOD") if g["UNIT"] == s.sprite), s.sprite) if s.clase == "dios" else s.sprite
        for f in (DATOS / "ENCYC" / cual / f"{archivo}.ICN", DATOS / "ENCYC2" / cual / f"{archivo}.ICN"):
            if f.exists():
                return R.a_pil(R.Recurso(str(f)).imagenes()[0], R.paleta_de(str(f))[0], opaca=True).convert("RGBA")

    def tira(s, cuadros, zoom, abajo=None):
        """Los cuadros en fila, cada uno en su lugar respecto del casillero: así se ve cuánto se mueve. abajo = los del dibujo que va debajo (la estela)."""
        todos = cuadros + (abajo or [])
        x0, y0 = min(q[1] for q in todos), min(q[2] for q in todos)
        w, h = max(q[1] + q[0].width for q in todos) - x0, max(q[2] + q[0].height for q in todos) - y0
        t = Image.new("RGBA", ((w + 4) * len(cuadros), h), (0, 0, 0, 0))
        for i, q in enumerate(cuadros):
            for im, dx, dy, _ in ([abajo[i % len(abajo)]] if abajo else []) + [q]:
                t.alpha_composite(im, (i * (w + 4) + dx - x0, dy - y0))
        return t.resize((t.width * zoom, t.height * zoom), R.VECINO)

    def filas(s):
        """[(título, imagen)], para la hoja."""
        c, sub, r = s.cuadros(), s.cuadros(s.sombra) if s.sombra else {}, []
        abajo = lambda a, d: sub.get(a, sub.get("M", {})).get(d)
        if "M" in c:
            q = [(d, c["M"][d]) for d in LADOS if d in c["M"]]
            r.append((f"marcha, para cada lado: {' '.join(d for d, _ in q)}", unir([s.tira(v[:1], 4, abajo("M", d)) for d, v in q])))
            for d in ("E", "SE"):
                if len(c["M"].get(d, [])) > 1:
                    r.append((f"marcha al {d}, cuadro por cuadro", s.tira(c["M"][d], 2, abajo("M", d))))
        for a in list(ACCIONES)[1:]:
            for d, v in c.get(a, {}).items():
                if d in ("SE", "", "E") and not (a == "S" and len(v) < 2):
                    r.append((f"{ACCIONES[a]}{' al ' + d if d else ''}: cuadros {' '.join(str(q[3]) for q in v)}", s.tira(v, 2, abajo(a, d))))
        return r


def unir(ims, aire=16):
    t = Image.new("RGBA", (sum(i.width + aire for i in ims), max(i.height for i in ims)), (0, 0, 0, 0))
    x = 0
    for i in ims:
        t.alpha_composite(i, (x, t.height - i.height))
        x += i.width + aire
    return t


def hoja(nombre, reino):
    s = Cosa(nombre, reino)
    filas = s.filas()
    der = [i.resize((an, i.height * an // i.width), Image.LANCZOS) for i, an in ((s.lamina(), 560), (s.icono(), 230)) if i]
    ancho = max(f.width for _, f in filas) + 30
    t = Image.new("RGB", (ancho + 580, max(100 + sum(f.height + 30 for _, f in filas), 100 + sum(i.height + 10 for i in der))), FONDO)
    d = ImageDraw.Draw(t)
    d.text((10, 8), f"{nombre}  ({s.u['NAME']}, UNIT {nombres()[nombre]}, {s.sprite}: {s.clase})", LETRA, letra(20))
    d.text((10, 38), f"color del reino: {s.del_reino():.0%} del dibujo.   " + ".   ".join(s.tiempos()), SUAVE, letra(13))
    d.text((10, 56), (f"su guarida es la escena edificio10_{s.guarida()}.tscn.   " if s.guarida() else "") + "32 píxeles del original = un casillero; el soldado mide unos 40 de alto", SUAVE, letra(13))
    y = 84
    for titulo, f in filas:
        d.text((10, y), titulo, LETRA, letra(13))
        t.paste(f, (10, y + 18), f)
        y += f.height + 30
    y = 84
    for i in der:
        t.paste(i, (ancho, y), i)
        y += i.height + 10
    return t


def al_lado(nombre, reino, captura):
    """El original y el modelo, para mirarlos juntos: ésta es la que se muestra."""
    s = Cosa(nombre, reino)
    c, sub = s.cuadros(), s.cuadros(s.sombra) if s.sombra else {}
    ims = [unir([s.tira(c["M"][d][:1], 4, sub.get("M", {}).get(d)) for d in ("SE", "E", "NE") if d in c["M"]])]
    suyo, lamina, icono = Image.open(captura).convert("RGBA"), s.lamina(), s.icono()
    ims = [i.resize((an, i.height * an // i.width), Image.LANCZOS) for i, an in ((ims[0], 620), (lamina, 620), (None if lamina else icono, 184)) if i]
    alto = max(sum(i.height + 10 for i in ims) + 40, 700)
    suyo = suyo.resize((suyo.width * alto // suyo.height, alto), Image.LANCZOS)
    t = Image.new("RGB", (640 + suyo.width, alto), FONDO)
    d = ImageDraw.Draw(t)
    d.text((10, 8), f"{nombre}: 1997 y ahora", LETRA, letra(20))
    y = 40
    for i in ims:
        t.paste(i, (10, y), i)
        y += i.height + 10
    t.paste(suyo, (640, 0), suyo)
    return t


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cual", choices=[*nombres(), "todas", "lista"], metavar="NOMBRE")
    p.add_argument("salida", type=pathlib.Path, nargs="?")
    p.add_argument("--reino", type=int, default=2)
    p.add_argument("--con", type=pathlib.Path, help="una captura del modelo")
    a = p.parse_args()
    if a.cual == "lista":
        for n in nombres():
            s = Cosa(n)
            m = [q for v in s.cuadros()["M"].values() for q in v]
            print(f"{n:13} {s.u['NAME']:16} {s.sprite:9} {s.clase:9} {max(q[0].width for q in m):3} x {max(q[0].height for q in m):3} px   reino {s.del_reino():4.0%}   {';  '.join(s.tiempos())}{f';  su guarida: edificio10_{s.guarida()}.tscn' if s.guarida() else ''}")
        return
    if not a.salida:
        p.error("falta dónde guardarla")
    for n in nombres() if a.cual == "todas" else [a.cual]:
        f = a.salida / f"{n}.png" if a.cual == "todas" else a.salida
        f.parent.mkdir(parents=True, exist_ok=True)
        (al_lado(n, a.reino, a.con) if a.con else hoja(n, a.reino)).save(f, **({"quality": 88} if f.suffix == ".jpg" else {}))
        print(f)


if __name__ == "__main__":
    main()
