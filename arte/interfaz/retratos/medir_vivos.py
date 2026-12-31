#!/usr/bin/env python3
"""Cuántos puntos de la pantalla se corre la cara, al tamaño del panel (86x71): cada pedazo de 10x10 con dibujo, buscado alrededor del lugar donde estaba; vale el promedio de la mitad que más
se mueve. medir_vivos.py VIDEO... dice la media y lo más de cada uno. vivos_video.py lo usa para cortar todos los giros en la misma medida. GPL-3.0-or-later. Parte de 7k-moderno."""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

ANCHO, ALTO, LADO, LEJOS = 86, 71, 10, 7


def leer(n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(n), "-vf", f"scale={ANCHO}:{ALTO}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return [r[k:k + ANCHO * ALTO] for k in range(0, len(r), ANCHO * ALTO)]


def pedazos(q):
    o = []
    for y in range(LEJOS, ALTO - LADO - LEJOS + 1, 8):
        for x in range(LEJOS, ANCHO - LADO - LEJOS + 1, 8):
            b = [q[(y + j) * ANCHO + x + i] for j in range(LADO) for i in range(LADO)]
            m = sum(b) / len(b)
            if sum(abs(v - m) for v in b) / len(b) > 7:
                o.append((x, y, [v - m for v in b]))
    return o


def corrida(partes, f):
    d = []
    for x, y, b in partes:
        c = {}

        def distinto(u, v):
            if (u, v) not in c:
                g = []
                for j in range(LADO):
                    a = (y + v + j) * ANCHO + x + u
                    g += f[a:a + LADO]
                m = sum(g) / len(g)
                c[u, v] = sum(abs(p - m - t) for p, t in zip(g, b))
            return c[u, v]
        _, u, v = min((distinto(u, v) + 0.5 * (abs(u) + abs(v)), u, v) for v in range(-LEJOS, LEJOS + 1) for u in range(-LEJOS, LEJOS + 1))
        s = []
        for a, p, r in ((u, (u - 1, v), (u + 1, v)), (v, (u, v - 1), (u, v + 1))):      # y la fracción de punto
            if abs(a) < LEJOS:
                antes, despues = distinto(*p), distinto(*r)
                e = antes + despues - 2 * distinto(u, v)
                a += max(-0.5, min(0.5, (antes - despues) / (2 * e))) if e > 0 else 0
            s.append(a)
        d.append((s[0] ** 2 + s[1] ** 2) ** 0.5)
    d = sorted(d)[len(d) // 2:]
    return sum(d) / max(1, len(d))


def curva(n, cada=1, hasta=None):
    f = leer(n)
    partes = pedazos(f[0])
    return [corrida(partes, f[k]) for k in range(0, len(f) if hasta is None else hasta, cada)]


def dice(n):
    cada = 4 if n.endswith("mkv") else 8
    c = curva(n, cada)
    return f"{n:34} media {sum(c) / len(c):.2f}  lo más {sorted(c)[int(len(c) * 0.95)]:.2f}" + ("  | " + " ".join(f"{k * cada}:{x:.1f}" for k, x in enumerate(c)) if cada == 4 else "")


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as e:
        for r in e.map(dice, sys.argv[1:]):
            print(r, flush=True)
