"""Mide si la pelea es fluida: el python de Blender, y arte/personas/medir_pelea.py [palabra que tenga el nombre]. Por movimiento, a 30 cuadros por segundo, que es como llega al juego:
  patina    cuánto se corre el pie mientras está apoyado, en milésimas de la altura de la persona (una persona mide 1)
  tirón     el cambio de aceleración más grande, de la mano, la cabeza, la cadera y el pie (alturas por segundo al cubo, en miles)
  gira      cuánto da vuelta de un cuadro al otro el brazo, el antebrazo y la hoja, en grados. Un codo que pega media vuelta se ve acá
  llega     la hoja más adelante, y en qué momento: en "atacar" tiene que ser a los 0,355 s
Y al final, cuánto salta la pose al pasar de un golpe al siguiente. 7k-moderno. GPL-3.0-or-later.
"""
import sys

import numpy as np

import movimientos as MV
from pose import CAB
import esqueleto as E

PARTES = {"mano": "mano_d", "cabeza": "cabeza", "cadera": "cadera", "pie": "pie_i"}


def cuadros(nombre):
    fn, T = MV.CLIPS[nombre]
    n = int(round(T * MV.FPS))
    ciclo = nombre.endswith("-loop")
    return [fn((i % n) / MV.FPS if ciclo else min(i / MV.FPS, T), T).cerrar() for i in range(n + 1 + (3 if ciclo else 0))], T


def giro_entre(a, b):
    return float(np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1))))


def medir(nombre):
    P, T = cuadros(nombre)
    r = {}
    pat = 0.0
    for l in "di":
        # la punta y el talón: el que está en el suelo en dos cuadros seguidos no se tiene que mover
        for q in (CAB[f"punta_{l}"] * [1, 1, 0], CAB[f"pie_{l}"] * [1, 1, 0] + [0, E.TALON, 0]):
            p = np.array([x.punto(f"pie_{l}", q) for x in P])
            for a, b in zip(p, p[1:]):
                if a[2] < .003 and b[2] < .003:
                    pat = max(pat, float(np.hypot(*(b - a)[:2])))
    r["patina"] = pat * 1000
    for n, h in PARTES.items():
        x = np.array([p.h[h] for p in P])
        r[n] = float(np.linalg.norm(np.diff(x, 3, axis=0), axis=1).max() * MV.FPS ** 3 / 1000) if len(x) > 3 else 0
    r["gira"] = [max(giro_entre(a.R[h], b.R[h]) for a, b in zip(P, P[1:])) for h in ("brazo_d", "antebrazo_d", "brazo_i", "antebrazo_i", "espada")]
    pu = np.array([p.h["espada"] + p.R["espada"][:, 2] * .45 for p in P])
    r["llega"] = (float(-pu[:, 1].min()), pu[:, 1].argmin() / MV.FPS)
    # el codo, la mano y la punta de la hoja
    cabo = lambda p: [p.h["antebrazo_d"], p.h["antebrazo_i"], p.h["espada"] + p.R["espada"][:, 2] * .4]
    r["empieza"], r["fin"] = cabo(P[0]), cabo(MV.CLIPS[nombre][0](.355, T).cerrar() if nombre.startswith("atacar") else P[-1])
    r["estira"] = max(p.estira for p in P)
    return r


def main():
    que = [a for a in sys.argv[1:] if not a.startswith("-")]
    print(f"{'':28} patina  tirón: mano cabeza cadera pie   gira: brazo_d ante_d brazo_i ante_i hoja   llega")
    suma = []
    from multiprocessing import Pool
    todos = [n for n in MV.CLIPS if not que or any(q in n for q in que)]
    with Pool(12) as hilos:
        medidas = hilos.map(medir, todos, chunksize=1)
    for n, r in zip(todos, medidas):
        suma.append((n, r))
        print(f"{n:28} {r['patina']:5.1f}   {r['mano']:10.1f} {r['cabeza']:6.1f} {r['cadera']:6.1f} {r['pie']:5.1f}   " + " ".join(f"{g:7.0f}" for g in r["gira"]) + f"   {r['llega'][0]:.2f} a {r['llega'][1]:.2f}  pierna {r['estira']:.2f}")
    peor, todo = 0, dict(suma)
    for n, r in suma:                                               # la costura: el final de uno contra el principio del que puede seguir
        b, _, m = n.partition("__")
        if not b.startswith(("sigue_", "atacar_")):
            continue
        m, l = "__" * bool(m) + m, "_l" * b.endswith("_l")
        j = b.split("_")[1][-1]
        for k in "123":
            s = f"sigue_{j}{k}{l}{m}"
            if s in todo:
                d = max(float(np.linalg.norm(r["fin"][q] - todo[s]["empieza"][q])) for q in range(3))
                if d > peor:
                    peor, donde = d, f"{n} y {s}"
    if peor:
        print(f"la costura más grande: {peor * 1000:.2f} milésimas, entre {donde}")


if __name__ == "__main__":
    main()
