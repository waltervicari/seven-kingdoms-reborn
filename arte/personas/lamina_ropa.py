#!/usr/bin/env python3
"""La lámina de una etnia vestida al lado de su original de 1997: lámina, ícono y dibujo del mapa; el soldado, las dos caras y el aldeano, en el juego.

    arte/personas/lamina_ropa.py japonesa Japoneses salida.jpg [--saca]      con --saca, hace antes las cuatro capturas (lam_*.png en capturas/)

7k-moderno. GPL-3.0-or-later."""
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/gente"))
import originales as O
from PIL import Image, ImageDraw

ALTO, ARRIBA, AIRE = 1000, 44, 14
VISTAS = {"soldado": ("soldado", "640x1000", .80, .55, 16, 2), "aldeano": ("aldeano", "640x1000", .80, .52, 16, 2), "cara_s": ("soldado", "620x490", .56, .89, 10, 2), "cara_a": ("aldeano", "620x490", .56, .86, 10, 2)}


def main():
    etnia, titulo, salida = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--saca" in sys.argv:
        for n, (asp, tam, ancho, alto, incl, _) in VISTAS.items():
            subprocess.run(["./sk", "godot", "revision_gente", "--nombre", f"lam_{etnia}_{n}", "--tamano", tam, "--", f"--etnias={etnia}", f"--aspectos={asp}", "--nivel=cerca", f"--ancho={ancho}", f"--alto={alto}", f"--inclina={incl}", "--giro=-24", "--clip=quieto", "--t=0.2"], cwd=RAIZ, check=False)
    foto = lambda n: Image.open(RAIZ / f"capturas/lam_{etnia}_{n}.png").convert("RGB")
    a_alto = lambda i, h: i.resize((round(i.width * h / i.height), h), Image.LANCZOS)
    orig = a_alto(O.grande(etnia, ["ENCYC/UNIT", "ENCYC2/UNIT"]).convert("RGB"), ALTO)
    ico = O.icono("I_UNITLI.RES", "L_", etnia).convert("RGB")
    ico = ico.resize((420, ico.height * 420 // ico.width), Image.NEAREST)
    mapa = O.cuadros(etnia, 2)["M"]["S"][0]
    z = min(420 // mapa.width, (ALTO - ico.height - AIRE) // mapa.height)
    fondo = Image.new("RGBA", (420, ALTO - ico.height - AIRE), O.FONDO)
    m = mapa.resize((mapa.width * z, mapa.height * z), Image.NEAREST)
    fondo.alpha_composite(m, ((420 - m.width) // 2, (fondo.height - m.height) // 2))
    dos = lambda a, b: (lambda t: (t.paste(a, (0, 0)), t.paste(b, (0, ALTO - b.height)), t)[2])(Image.new("RGB", (a.width, ALTO), (28, 28, 30)))
    partes = [(f"{titulo}: la lámina de 1997", orig), ("su ícono y su dibujo en el mapa", dos(ico, fondo.convert("RGB"))), ("el soldado, en el juego", a_alto(foto("soldado"), ALTO)),
              ("las caras: soldado y aldeano", dos(foto("cara_s"), foto("cara_a"))), ("el aldeano, en el juego", a_alto(foto("aldeano"), ALTO))]
    t = Image.new("RGB", (sum(p.width + AIRE for _, p in partes) - AIRE, ALTO + ARRIBA), (28, 28, 30))
    d, x = ImageDraw.Draw(t), 0
    for n, p in partes:
        d.text((x + 8, 10), n, O.LETRA, O.letra(22))
        t.paste(p, (x, ARRIBA))
        x += p.width + AIRE
    pathlib.Path(salida).parent.mkdir(parents=True, exist_ok=True)
    t.save(salida, quality=92)
    print(salida, t.size)


if __name__ == "__main__":
    main()
