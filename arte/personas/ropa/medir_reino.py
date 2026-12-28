"""Cuánto del color del reino se ve de verdad en cada uno, de los cuatro lados y con lo que tapa lo que lleva. probar_gente.gd hace la cuenta sin mirar qué tapa a qué.

    python3 arte/personas/ropa/medir_reino.py normanda soldado aldeano [--inclina=50]

Saca nueve fotos de revision_gente con ./sk godot (dos reinos por lado: lo que cambia es del reino; y una con ellos corridos: el fondo). Con el python3 del sistema (Pillow).
7k-moderno. GPL-3.0-or-later."""
import pathlib
import subprocess
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parents[3]


def foto(nombre, etnia, aspectos, inclina, *mas):
    subprocess.run(["./sk", "godot", "revision_gente", "--nombre", nombre, "--tamano", "1200x700", "--", f"--etnias={etnia}", "--aspectos=" + ",".join(aspectos), "--nivel=cerca", "--clip=quieto", "--t=0",
                    f"--inclina={inclina}", "--ancho=5", *mas], cwd=RAIZ, check=True, capture_output=True)
    return Image.open(RAIZ / "capturas" / f"{nombre}.png").convert("RGB")


def main():
    a = [q for q in sys.argv[1:] if not q.startswith("--")]
    inclina = next((q.split("=")[1] for q in sys.argv if q.startswith("--inclina=")), "50")
    etnia, dos = a[0], a[1:3]
    if len(dos) != 2:
        raise SystemExit(__doc__)
    fondo, r = foto("reino-fondo", etnia, dos, inclina, "--reino=1", "--giro=20", "--separa=9").load(), {q: [] for q in dos}
    for giro in (20, 110, 200, 290):
        uno, otro = (foto(f"reino-{k}", etnia, dos, inclina, f"--reino={k}", f"--giro={giro}", "--separa=1.6") for k in (1, 2))
        an, al = uno.size
        uno, otro = uno.load(), otro.load()
        for i, quien in enumerate(dos):
            todo = suyo = 0
            for y in range(al):
                for x in range(i * an // 2, (i + 1) * an // 2):
                    p, q, f = uno[x, y], otro[x, y], fondo[x, y]
                    if sum(abs(m - n) for m, n in zip(p, q)) > 45:
                        suyo, todo = suyo + 1, todo + 1
                    elif sum(abs(m - n) for m, n in zip(p, f)) > 40:
                        k = sum(p) / max(sum(f), 1)                      # la sombra es el mismo pasto, más oscuro en todo por igual
                        todo += not (k < .95 and sum(abs(m - n * k) for m, n in zip(p, f)) < 22)
            r[quien].append(round(100 * suyo / max(todo, 1), 1))
    for q, v in r.items():
        print(f"{etnia}, {q}: de frente {v[0]} %, de su derecha {v[1]}, de atrás {v[2]}, de su izquierda {v[3]}")


main()
