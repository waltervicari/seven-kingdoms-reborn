#!/usr/bin/env python3
"""Láminas para revisar el soldado, sacadas de Godot con la cámara y la luz reales.

  laminas.py tiras SALIDA.jpg       una fila por animación, con cuadros repartidos a lo largo del tiempo
  laminas.py sprite SALIDA.jpg      el sprite original y el modelo, al mismo tamaño en pantalla y ampliados
  laminas.py vistas CARPETA         de cerca (frente y espalda), grupo de 30 y 300 a la cámara de juego
  laminas.py paso SALIDA.jpg        caminata con avance real sobre una grilla: el pie apoyado no se corre
7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
CAP = RAIZ / "capturas"
CLIPS = [("quieto", 25, 1), ("quieto_2", 25, 1), ("quieto_3", 25, 1), ("caminar", 90, 1), ("guardia", 35, 1), ("guardia_2", 35, 1), ("avanzar", 60, 1), ("atacar_1", 55, 0),
         ("atacar_2", 20, 0), ("cubrirse", 40, 0), ("golpeado", 40, 0), ("ballesta", 60, 0), ("morir", 60, 0)]


def godot(nombre, *args):
    subprocess.run([sys.executable, AQUI / "correr_godot.py", "revision_soldado", "--nombre", nombre, "--cuadros", "20", "--", *args],
                   check=True, stdout=subprocess.DEVNULL)
    return Image.open(CAP / f"{nombre}.png").convert("RGB")


def letra(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)


def guardar(im, salida):
    q = 82
    while True:
        im.save(salida, quality=q, optimize=True)
        if pathlib.Path(salida).stat().st_size < 295_000:
            break
        im = im.resize((im.width * 92 // 100, im.height * 92 // 100), Image.LANCZOS)
    print(salida, im.size, pathlib.Path(salida).stat().st_size // 1024, "KB, calidad", q)


def tiras(salida):
    filas = []
    for clip, giro, ciclo in CLIPS:
        im = godot("tira_" + clip, "--vista=tira", f"--anim={clip}", "--n=8", f"--ciclo={ciclo}", f"--giro={giro}", "--paso=1.0", "--dist=6.2", "--inclina=22", "--alto=0.5")
        im = im.crop((0, 330, 1920, 720)).resize((1536, 312), Image.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), clip, fill="white", font=letra(20), stroke_width=2, stroke_fill="black")
        filas.append(im)
    r = Image.new("RGB", (1536, 312 * len(filas)))
    for i, f in enumerate(filas):
        r.paste(f, (0, 312 * i))
    guardar(r, salida)


def sprite(salida):
    """El original mide unos 50 píxeles de alto. Se rinde el modelo a ese tamaño y se amplían los dos por igual."""
    pares = [("NO-M1-1", "quieto", 0, 0), ("NO-M1-3", "caminar", .02, 0), ("NO-M3-3", "caminar", .02, 90), ("NO-G2-1", "guardia", 0, 45), ("NO-A1-2", "atacar_1", .2, 0),
             ("NO-A3-5", "atacar_1", .36, 90), ("NO-B3-3", "ballesta", .22, 90), ("NO-M5-3", "caminar", .02, 180)]
    carpeta = RAIZ / ".sk/sprite_normando"
    subprocess.run([sys.executable, RAIZ / "herramientas/recursos.py", "extraer", RAIZ / "juego/data/SPRITE/NORMAN.SPR", carpeta, "--nacion", "2"], check=True, stdout=subprocess.DEVNULL)
    k, c = 4, 84
    r = Image.new("RGB", (len(pares) * c * k // 2, 2 * c * k // 2 + 40), (84, 104, 60))
    d = ImageDraw.Draw(r)
    for i, (sp, clip, t, giro) in enumerate(pares):
        f = next(carpeta.rglob(f"*{sp}.png"))
        a = Image.open(f)
        ta = a.info.get("transparency")
        a = a.convert("RGBA") if ta is not None else a.convert("RGBA")
        lienzo = Image.new("RGB", (c, c), (84, 104, 60))
        lienzo.paste(a, ((c - a.width) // 2, c - a.height - 8), a)
        r.paste(lienzo.resize((c * k // 2, c * k // 2), Image.NEAREST), (i * c * k // 2, 30))
        # 1 celda = 32 px en el original, pero el soldado dibujado mide unos 50
        im = godot("sprite_" + clip, "--vista=cerca", f"--anim={clip}", f"--t={t}", f"--giro={giro}", "--dist=26", "--alto=0.45", "--inclina=50")
        s = 53 / 49.0
        w = int(c / s)
        im = im.crop((960 - w // 2, 540 - w // 2 - 4, 960 - w // 2 + w, 540 - w // 2 - 4 + w)).resize((c, c), Image.LANCZOS)
        r.paste(im.resize((c * k // 2, c * k // 2), Image.NEAREST), (i * c * k // 2, 30 + c * k // 2))
    d.text((6, 4), "arriba: sprite de 1998   ·   abajo: el modelo, dibujado al mismo tamaño en píxeles", fill="white", font=letra(16))
    guardar(r, salida)


def paso(salida):
    im = godot("paso", "--vista=paso")
    guardar(im.crop((0, 260, 1920, 860)), salida)


def vistas(carpeta):
    c = pathlib.Path(carpeta)
    r = Image.new("RGB", (1800, 1080))
    for i, (anim, t, giro) in enumerate((("quieto", .4, 22), ("guardia", 0, 150))):
        im = godot(f"cerca_{i}", "--vista=cerca", f"--anim={anim}", f"--t={t}", f"--giro={giro}", "--dist=1.7", "--inclina=12")
        r.paste(im.crop((510, 0, 1410, 1080)), (900 * i, 0))
    guardar(r, c / "G-07-soldado-cerca.jpg")
    guardar(godot("grupo", "--vista=grupo"), c / "G-07-soldado-grupo.jpg")
    guardar(godot("combate", "--vista=grupo", "--ancho=8", "--centro=1,-0.8"), c / "G-07-soldado-combate.jpg")
    guardar(godot("trescientos", "--vista=carga"), c / "G-07-soldado-300.jpg")


if __name__ == "__main__":
    {"tiras": tiras, "sprite": sprite, "paso": paso, "vistas": vistas}[sys.argv[1]](sys.argv[2])
