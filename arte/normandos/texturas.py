"""Pinta el atlas: color + pintura de reino, normal, y oclusión/rugosidad/metal. Cada material está en un pintar_*.py, con su semilla.
Correr con el Python de Blender (tiene numpy). Con nombres detrás de «--», pinta sólo esos sobre lo ya guardado en .sk/normandos/atlas.npz:
texturas.py -- paja corte. Sin nombres, todo de cero (45 segundos). Para dejarlo en el repo, siempre de cero.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pintar_comunes  # noqa: E402,F401
import pintar_escama  # noqa: E402,F401
import pintar_fuerte  # noqa: E402,F401
import pintar_madera  # noqa: E402,F401
import pintar_piedra  # noqa: E402,F401
import pintar_telas  # noqa: E402,F401
import pintar_guaridas1  # noqa: E402,F401,I001  (última, para no chocar con las que se suman a la vez)
from lienzo import SALIDA, TODOS, Lienzo, f32, png, ruido, sembrar, suave  # noqa: E402


def humo():
    """Una bocanada blanda con jirones."""
    sembrar(99)
    n = 128
    Y, X = np.mgrid[0:n, 0:n].astype(f32) / n * 2 - 1
    r = np.hypot(X, Y) + .16 * ruido(n, n, 1.6)
    a = suave(.92, .15, r) * np.clip(.72 + .22 * ruido(n, n, 1.7), 0, 1)
    png(SALIDA / "humo_color.png", np.dstack([np.ones((n, n, 3), f32) * np.clip(.86 + .06 * ruido(n, n, 1.6), 0, 1)[..., None], a * suave(1, .8, np.hypot(X, Y))]))


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    pedido = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert all(q in TODOS for q in pedido), f"no hay {pedido}; están {', '.join(TODOS)}"
    L = Lienzo()
    previo = SALIDA / "atlas.npz"
    if pedido:
        q = np.load(previo)
        L.col, L.mas, L.nor, L.orm = (q[k].astype(f32) for k in ("col", "mas", "nor", "orm"))
    for n, (semilla, f) in TODOS.items():
        if not pedido or n in pedido:
            sembrar(semilla)
            f(L)
            print("pintado:", n, flush=True)
    np.savez(previo, col=L.col.astype(np.float16), mas=L.mas.astype(np.float16), nor=L.nor.astype(np.float16), orm=L.orm.astype(np.float16))
    humo()
    png(SALIDA / "normando_color.png", np.dstack([L.col, L.alfa()]))
    png(SALIDA / "normando_normal.png", L.nor * .5 + .5)
    png(SALIDA / "normando_orm.png", L.orm)


if __name__ == "__main__":
    main()
