"""Las miniaturas que respiran, en grande. El juego las lleva a 172x142, justas para el panel; acá se ven cinco veces más grandes. De cada video se saca cuánto se corrió cada punto y
qué cambió (los ojos al cerrarse), y con eso se mueve la quieta, que es de 736x608: es el mismo movimiento con todo el detalle. No se inventa nada.
python3 arte/intro/vivos_grandes.py NOMBRE...      deja .sk/video/vivos/NOMBRE.npz. Con numpy: en la oficina. GPL-3.0-or-later. Parte de 7k-moderno."""
import math, pathlib, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[2]; W, H, CUADROS = 172, 142, 400      # los primeros: 12,5 s
def borra(a, s):
    r = int(3 * s + 1); g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); g /= g.sum()
    for eje in (0, 1):
        q = np.pad(a, [(r, r) if e == eje else (0, 0) for e in range(a.ndim)], 'edge'); a = sum(g[k] * np.take(q, range(k, k + a.shape[eje]), eje) for k in range(2 * r + 1))
    return a
def corre(a, u, v):      # a, mirado en (x + u, y + v)
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); x = np.clip(x + u, 0, w - 1.001); y = np.clip(y + v, 0, h - 1.001); i, j = x.astype(int), y.astype(int); fx, fy = x - i, y - j
    if a.ndim == 3: fx, fy = fx[..., None], fy[..., None]
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy
def flujo(de, a, u, v):      # la cabeza se mueve casi entera: el corrimiento va parejo; lo chico (los ojos) queda para lo que cambia
    for s, junta, veces in ((9, 6, 5), (6, 4.5, 6)):
        for _ in range(veces):
            w = corre(de, u, v); e = a - w; gy, gx = np.gradient(w, axis=(0, 1)); firme = 1 / (1 + (np.abs(e).mean(2) / 14) ** 2); m = lambda q: borra(q.sum(2) * firme, s)
            xx, yy, xy, ex, ey = m(gx * gx) + 60, m(gy * gy) + 60, m(gx * gy), m(gx * e), m(gy * e); d = xx * yy - xy * xy
            u = borra(u + np.clip((yy * ex - xy * ey) / d, -1, 1), junta) ; v = borra(v + np.clip((xx * ey - xy * ex) / d, -1, 1), junta)
    return u.astype(np.float32), v.astype(np.float32)
def una(n):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(R / f'frente3d/arte/interfaz/retratos_vivos/{n}.ogv'), '-frames:v', str(CUADROS), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(r, np.uint8).reshape(-1, H, W, 3).astype(np.float32); base = f[0]; u = v = np.zeros((H, W), np.float32); salen = []
    for q in f: u, v = flujo(base, q, u, v); salen.append((u, v, borra(q - corre(base, u, v), .6)))
    us, vs, rs = (np.stack(x) for x in zip(*salen)); media = lambda a: (np.concatenate([a[:1], a[:-1]]) + 2 * a + np.concatenate([a[1:], a[-1:]])) / 4
    us, vs, rs = media(us), media(vs), media(rs); d = R / '.sk/video/vivos'; d.mkdir(parents=True, exist_ok=True)
    np.savez(d / f'{n}.npz', u=us.astype(np.float16), v=vs.astype(np.float16), r=np.clip(np.round(rs), -127, 127).astype(np.int8)); return f'{n} {len(f)} se corre {np.abs(us).max():.1f},{np.abs(vs).max():.1f} cambia {np.abs(rs).mean():.2f}, sirve hasta {Vivo(n).tope:.1f} s'
class Vivo:
    def __init__(self, n):
        z = np.load(R / f'.sk/video/vivos/{n}.npz'); self.u, self.v, self.r = z['u'], z['v'], z['r']; self.q = Image.open(R / f'frente3d/arte/interfaz/retratos/{n}.webp').convert('RGB'); self.tam = None
        lejos = np.maximum(np.abs(self.u.astype(np.float32)).max((1, 2)), np.abs(self.v.astype(np.float32)).max((1, 2))) / 5.5; cambia = np.abs(self.r.astype(np.float32)).mean((1, 2, 3)) / 4.2; mal = np.flatnonzero(np.maximum(lejos, cambia) > 1)
        self.tope = max(1.2, (mal[0] if len(mal) else len(self.u) - 2) / 32)      # hasta donde la quieta se deja mover sin que se note; ahí vuelve por donde vino
        n = int(self.tope * 32) + 3; self.u, self.v, self.r = (q[:n].copy() for q in (self.u, self.v, self.r))      # lo demás no se usa, y son varios programas a la vez
    def en(self, segundos, w, h):      # como caras.nueva(): recortada de arriba a 42x34
        if self.tam != (w, h): self.tam = w, h; self.e = w / W; self.h = round(w * H / W); self.a = np.asarray(self.q.resize((w, self.h), Image.LANCZOS)).astype(np.float32)
        t = min(max(0, self.tope - math.sqrt((self.tope - segundos) ** 2 + .05)) * 32, len(self.u) - 1.001); k = int(t); f = t - k; mez = lambda a: a[k].astype(np.float32) * (1 - f) + a[k + 1].astype(np.float32) * f
        gr = lambda a: np.asarray(Image.fromarray(a).resize((w, self.h), Image.BICUBIC)); c = corre(self.a, gr(mez(self.u)) * self.e, gr(mez(self.v)) * self.e); r = mez(self.r); c = c + np.stack([gr(r[..., i]) for i in range(3)], 2)
        return Image.fromarray(np.clip(c + .5, 0, 255).astype(np.uint8)).crop((0, self.h - h, w, self.h))
if __name__ == '__main__':
    with Pool(14) as p:
        for x in p.imap(una, sys.argv[1:]): print(x, flush=True)
