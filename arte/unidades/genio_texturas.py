#!/usr/bin/env python3
"""Las dos texturas del genio que no salen de su modelo, hechas de ruido y de una luz: ./arte/unidades/genio_texturas.py, con el python3 del sistema (las cuentas las hace el
numpy de Blender, y los .webp, Pillow).

  frente3d/arte/unidades/genio_detalle.webp   512, se repite: el grano más fino, para mirar de muy cerca. Rojo y verde, el relieve de la piel; azul y alfa, el del hilo de seda.
  frente3d/arte/unidades/genio_humo.webp      1024, 4 x 4: una bocanada de humo de volumen que nace, se enrosca y se deshace en 16 cuadros. Rojo, la luz que le llega de
                                              arriba; verde, de la izquierda; azul, de adelante; alfa, cuánto tapa. Con esas tres, genio_humo.gdshader la alumbra de donde sea.
Rehacerlas da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import os
import pathlib
import subprocess

try:
    import bpy  # noqa: F401
    import numpy as np
except ImportError:
    np = None

AQUI = pathlib.Path(__file__).resolve().parents[2] / "frente3d/arte/unidades"
CRUDO = pathlib.Path(__file__).resolve().parents[2] / ".sk/unidades"


def suave(f):
    return f * f * f * (f * (f * 6 - 15) + 10)


def ruido3(p, n, sem):
    """Ruido de gradiente que se repite cada n celdas; p en celdas."""
    G = np.random.RandomState(sem).normal(size=(n, n, n, 3))
    G /= np.linalg.norm(G, axis=-1, keepdims=True)
    i = np.floor(p).astype(int)
    f = p - i
    u = suave(f)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = G[(i[..., 0] + dx) % n, (i[..., 1] + dy) % n, (i[..., 2] + dz) % n]
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
                r = r + w * (g * (f - (dx, dy, dz))).sum(-1)
    return r * 1.5


def detalle(L=512):
    y, x = (np.mgrid[0:L, 0:L] + .5) / L
    # la piel: celdas de Voronoi de dos tamaños, con sus surcos
    alto = np.zeros((L, L))
    for n, cuanto, sem in ((26, 1.0, 1), (52, .55, 2)):
        pts = np.random.RandomState(sem).uniform(size=(n, n, 2))
        px, py = x * n, y * n
        ix, iy = px.astype(int), py.astype(int)
        d1, d2 = np.full((L, L), 9.0), np.full((L, L), 9.0)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = pts[(iy + dy) % n, (ix + dx) % n]
                d = np.hypot(px - (ix + dx + q[..., 0]), (py - (iy + dy + q[..., 1])) * 1.15)
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = np.minimum(d1, d)
        alto += cuanto * np.clip((d2 - d1) / .28, 0, 1) ** .7
    alto += .35 * ruido3(np.stack([x * 64, y * 64, 0 * x], -1), 64, 5)
    # la seda: sarga, hilos en diagonal
    n = 64
    hilo = (.5 + .5 * np.cos(2 * np.pi * y * n)) * (.6 + .4 * np.cos(2 * np.pi * (x * n / 4 + y * n / 4))) + .5 * (.5 + .5 * np.cos(2 * np.pi * x * n)) * (.5 - .5 * np.cos(2 * np.pi * (x * n / 4 + y * n / 4)))
    r = []
    for a, k in ((alto, 2.2), (hilo, 1.6)):
        gx, gy = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2 * k, (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2 * k
        m = np.sqrt(1 + gx * gx + gy * gy)
        r += [.5 - .5 * gx / m, .5 + .5 * gy / m]
    return np.stack(r, -1)


def agrandar(a, L):
    """Con los cuatro vecinos y una curva suave."""
    n = len(a)
    q = np.clip((np.arange(L) + .5) / L * n - .5, 0, n - 1.001)
    i, f = q.astype(int), suave(q % 1) * .5 + (q % 1) * .5
    a = a[i] * (1 - f)[:, None, None] + a[i + 1] * f[:, None, None]
    return a[:, i] * (1 - f)[None, :, None] + a[:, i + 1] * f[None, :, None]


def humo(lado=256, N=112):
    """16 cuadros: una nube en una caja de N^3 que se da vuelta sobre sí misma (anillo), con la luz atenuada por lo que tiene delante."""
    g = (np.arange(N) + .5) / N * 2 - 1
    x, y, z = np.meshgrid(g, g, g, indexing="ij")              # x a la derecha, y arriba, z hacia la cámara
    hoja = np.zeros((4 * lado, 4 * lado, 4))
    bultos = np.random.RandomState(9).uniform(-1, 1, (11, 4))
    for c in range(16):
        t = c / 15
        # el remolino: cada punto viene de más adentro, en un anillo que gira
        ro = np.hypot(x, z) + 1e-6
        a, b = ro - .42, y + .05
        d = np.hypot(a, b)
        gira = (.9 + 2.0 * t) * np.exp(-(d / .42) ** 2)
        a1, b1 = a * np.cos(gira) - b * np.sin(gira), a * np.sin(gira) + b * np.cos(gira)
        r1 = np.maximum(a1 + .42, 0)
        p = np.stack([x / ro * r1, b1 - .05 - .35 * t, z / ro * r1], -1)
        n = 0
        for o, (f, k) in enumerate(((2, .50), (4, .30), (8, .17), (16, .09))):
            q = p * f + 40
            v = ruido3(q, 32, 20 + o)
            n = n + k * (1 - 2 * np.abs(v) if o else v * 1.3 + .1)           # abollonada, como una coliflor
        forma = np.full(x.shape, 9.0)
        for i, (bx, by, bz, br) in enumerate(bultos):
            s = .30 + .22 * t
            forma = np.minimum(forma, np.sqrt((x - bx * s) ** 2 + (y - by * s * .9) ** 2 + (z - bz * s) ** 2) / (.36 + .10 * br + .08 * t))
        borde = 1 - forma + .85 * (n - .22)
        den = np.clip(borde / (.18 + .30 * t), 0, 1) * np.clip((1 - np.sqrt(x * x + y * y + z * z)) * 4.5, 0, 1)
        den = np.clip(den - .55 * t ** 2 * np.clip(.55 - n, 0, 1) * 2, 0, 1)
        o_ = den * (13.0 * (1 - .62 * t)) * (2 / N)
        luz = lambda eje, s: np.exp(-.42 * (np.flip(np.cumsum(np.flip(o_, eje), eje), eje) if s > 0 else np.cumsum(o_, eje)))
        arriba, izq, frente = luz(1, 1), luz(0, -1), luz(2, 1)
        T = np.flip(np.cumsum(np.flip(o_, 2), 2), 2) - o_
        w = np.exp(-T) * (1 - np.exp(-o_))
        A = w.sum(2)
        cu = np.stack([(w * q).sum(2) / np.maximum(A, 1e-4) for q in (arriba, izq, frente)] + [A], -1)      # [x, y, 4]
        cu = np.flip(cu.transpose(1, 0, 2), 0)
        cu[..., :3] = np.where(A.T[::-1, :, None] > .002, cu[..., :3], .6)
        im = agrandar(cu, lado)
        f, k = divmod(c, 4)
        hoja[f * lado:(f + 1) * lado, k * lado:(k + 1) * lado] = im
    return np.clip(hoja, 0, 1)


IMPORTAR = '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://arte/unidades/%s"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality=true\ncompress/normal_map=2\nmipmaps/generate=true\nprocess/fix_alpha_border=false\ndetect_3d/compress_to=0\n'
DOS = {"genio_detalle": (512, "detalle"), "genio_humo": (1024, "humo")}
if np is not None:
    for nombre, (lado, f) in DOS.items():
        a = globals()[f]()
        (CRUDO / f"{nombre}.crudo").write_bytes((a * 255 + .5).astype(np.uint8).tobytes())
else:
    from PIL import Image
    B = os.environ.get("BLENDER", "blender")
    CRUDO.mkdir(parents=True, exist_ok=True)
    subprocess.run([B, "--background", "--factory-startup", "--python-exit-code", "1", "--python", __file__], check=True, stdout=subprocess.DEVNULL)
    for nombre, (lado, _) in DOS.items():
        crudo = CRUDO / f"{nombre}.crudo"
        Image.frombytes("RGBA", (lado, lado), crudo.read_bytes()).save(AQUI / f"{nombre}.webp", quality=92, method=5, exact=True)
        crudo.unlink()
        f = AQUI / f"{nombre}.webp.import"
        if not f.exists():
            f.write_text(IMPORTAR % f"{nombre}.webp")
        print(nombre, lado, (AQUI / f"{nombre}.webp").stat().st_size // 1024, "KB")
