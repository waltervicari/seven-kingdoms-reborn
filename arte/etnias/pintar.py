"""Pinta el atlas de una etnia, chico y con lo suyo nada más: pintar.py -- NOMBRE [franja...]. Con franjas, sólo ésas sobre lo último que se pintó: para
probar. Los pintores están en arte/etnias/NOMBRE/pintores.py. Correr con el Python de Blender: lo hace construir.sh. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import etnia  # noqa: E402

nombre, *pedido = sys.argv[sys.argv.index("--") + 1:]
D = etnia.abrir(etnia.AQUI / nombre / "datos.py")
import pintores  # noqa: E402,F401
from lienzo import SALIDA, TODOS, Lienzo, f32, png, sembrar  # noqa: E402

suyos = {n: q for n, q in TODOS.items() if q[1].__module__ == "pintores"}      # si importa algo de los normandos, los de ellos no
faltan = set(D.FRANJAS) - set(suyos)
assert not faltan, f"en pintores.py falta {', '.join(sorted(faltan))}: una función por franja, con el mismo nombre"
assert set(suyos) <= set(D.FRANJAS), f"en datos.py falta {', '.join(sorted(set(suyos) - set(D.FRANJAS)))}"
assert all(q in suyos for q in pedido), f"no hay {pedido}; están {', '.join(suyos)}"
L = Lienzo(*D.ATLAS)
SALIDA.mkdir(parents=True, exist_ok=True)
previo = SALIDA / f"atlas_{nombre}.npz"
if pedido:
    q = np.load(previo)
    L.col, L.mas, L.nor, L.orm = (q[k].astype(f32) for k in ("col", "mas", "nor", "orm"))
else:
    L.nor[...] = (0, 0, 1)                 # lo que todavía no usa nadie: liso y gris
    L.col[...], L.orm[...] = .4, (1, .9, 0)
for n, (semilla, f) in suyos.items():
    if not pedido or n in pedido:
        sembrar(semilla)
        f(L)
        print("pintado:", n, flush=True)
np.savez(previo, **{k: getattr(L, k).astype(np.float16) for k in ("col", "mas", "nor", "orm")})
etnia.carpeta(D)
png(SALIDA / f"{nombre}_color.png", np.dstack([L.col, L.alfa()]))
png(SALIDA / f"{nombre}_normal.png", L.nor * .5 + .5)
png(SALIDA / f"{nombre}_orm.png", L.orm)
