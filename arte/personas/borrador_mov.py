"""Los movimientos sin Blender ni importar nada, para probar: dos minutos en vez de ocho. Escribe la misma textura que hornear_tropa.gd saca de movimientos.glb.

  PYTHON arte/personas/borrador_mov.py /ruta/x        y después: paseo_gente --huesos=/ruta/x   (el Python de Blender, que trae numpy)

Lo que se comitea es siempre lo de construir.sh movimientos. 7k-moderno. GPL-3.0-or-later.
"""
import json
import multiprocessing
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import esqueleto as E
import movimientos as M

C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)
ORDEN = sorted(E.HUESOS)


def uno(n):
    fn, T = M.CLIPS[n]
    ciclo = n.endswith("-loop")
    Ds = M.matrices(fn, T, ciclo, M.de_verdad(n), n)
    filas = int(np.ceil(T * M.FPS - .01)) + 2
    k = [i % (len(Ds) - 1) if ciclo else min(i, len(Ds) - 1) for i in range(filas)]
    return n.removesuffix("-loop"), T, ciclo, np.stack([np.stack([(C @ Ds[i][h] @ C.T)[:3] for h in ORDEN]) for i in k]).astype(np.float16)


if __name__ == "__main__":
    with multiprocessing.get_context("spawn").Pool(8) as p:      # con "fork", la biblioteca de álgebra a veces se traba
        r = p.map(uno, list(M.CLIPS), chunksize=1)
    clips, filas = {}, 0
    for n, T, ciclo, m in r:
        clips[n] = [filas, T, ciclo]
        filas += len(m)
    H = np.concatenate([m for *_, m in r])
    with open(sys.argv[1] + ".huesos", "wb") as f:
        f.write(struct.pack("<2I", len(ORDEN) * 3, filas) + H.tobytes())
    json.dump({"clips": clips}, open(sys.argv[1] + ".json", "w"))
    print(len(clips), "movimientos,", filas, "filas")
