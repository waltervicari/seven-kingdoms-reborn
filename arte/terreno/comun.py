# Herramientas comunes de los generadores del terreno (etapa 2, G-07): ruido en mosaico, PNG y EXR.
# Sólo numpy: corre con el Python que trae Blender. Las semillas son fijas: la salida es siempre la misma.
# 7k-moderno, GPL-3.0-or-later
import pathlib, struct, zlib
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "frente3d/arte/terreno"
HORNO = RAIZ / ".sk/terreno"       # imágenes sin pérdida; comprimir.py las pasa a SALIDA (acá no las ve git)
SALIDA.mkdir(parents=True, exist_ok=True)
HORNO.mkdir(parents=True, exist_ok=True)


def azar(semilla):
    return np.random.default_rng(semilla)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mezclar(a, b, t):
    return a + (b - a) * t


def normalizar(v):
    lo, hi = v.min(), v.max()
    return (v - lo) / (hi - lo + 1e-12)


def ecualizar(v):
    """Reparte los valores parejo entre 0 y 1 (sirve para pedir 'el 30 % más alto')."""
    o = np.empty(v.size, np.float64)
    o[np.argsort(v, axis=None, kind="stable")] = np.linspace(0, 1, v.size)
    return o.reshape(v.shape)


def desenfocar(v, s):
    """Gauss en mosaico, filtrando en frecuencia. s en píxeles."""
    if s <= 0:
        return v
    h, w = v.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy))
    if v.ndim == 3:
        return np.stack([np.fft.irfft2(np.fft.rfft2(v[..., i]) * g, (h, w)) for i in range(v.shape[2])], -1)
    return np.fft.irfft2(np.fft.rfft2(v) * g, (h, w))


def ruido(n, ciclos, semilla, octavas=5, caida=0.5):
    """Ruido de gradiente (Perlin) en mosaico de n x n, con `ciclos` por lado. Media 0, aprox. -1..1."""
    if np.isscalar(ciclos):
        ciclos = (ciclos, ciclos)
    r = azar(semilla)
    total, amp, suma = np.zeros((n, n)), 1.0, 0.0
    for o in range(octavas):
        cx, cy = int(ciclos[0] * 2 ** o), int(ciclos[1] * 2 ** o)
        if max(cx, cy) > n // 2:
            break
        ang = r.random((cy, cx)) * 2 * np.pi
        gx, gy = np.cos(ang), np.sin(ang)
        x, y = np.arange(n) * cx / n, np.arange(n) * cy / n
        xi, yi = x.astype(int), y.astype(int)
        xf, yf = (x - xi)[None, :], (y - yi)[:, None]
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)
        def p(dx, dy):
            i, j = (yi + dy) % cy, (xi + dx) % cx
            return gx[i][:, j] * (xf - dx) + gy[i][:, j] * (yf - dy)
        total += amp * mezclar(mezclar(p(0, 0), p(1, 0), u), mezclar(p(0, 1), p(1, 1), u), v)
        suma += amp
        amp *= caida
    return total / suma * 1.5


def voronoi(n, celdas, semilla, jitter=0.95):
    """Celular en mosaico: distancia al 1.º y al 2.º punto (en celdas) y un número al azar por celda."""
    if np.isscalar(celdas):
        celdas = (celdas, celdas)
    cx, cy = celdas
    r = azar(semilla)
    px, py, idv = r.random((cy, cx)) * jitter, r.random((cy, cx)) * jitter, r.random((cy, cx))
    x, y = (np.arange(n) + .5) * cx / n, (np.arange(n) + .5) * cy / n
    X, Y = np.meshgrid(x, y)
    xi, yi = X.astype(int), Y.astype(int)
    d1, d2, id1 = np.full((n, n), 9.), np.full((n, n), 9.), np.zeros((n, n))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            i, j = (yi + dy) % cy, (xi + dx) % cx
            d = np.hypot(xi + dx + px[i, j] - X, yi + dy + py[i, j] - Y)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            id1 = np.where(m, idv[i, j], id1)
            d1 = np.where(m, d, d1)
    return d1, d2, id1


def muestrear(v, x, y):
    """Muestra bilineal en mosaico; x, y en píxeles."""
    h, w = v.shape[:2]
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    if v.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    a, b = v[yi % h, xi % w], v[yi % h, (xi + 1) % w]
    c, d = v[(yi + 1) % h, xi % w], v[(yi + 1) % h, (xi + 1) % w]
    return mezclar(mezclar(a, b, fx), mezclar(c, d, fx), fy)


def normal_de(altura, fuerza):
    """Normal (x, y hacia arriba de la imagen, z) de una altura en mosaico; fuerza en píxeles por unidad de altura."""
    dx = (np.roll(altura, -1, 1) - np.roll(altura, 1, 1)) * .5 * fuerza
    dy = (np.roll(altura, -1, 0) - np.roll(altura, 1, 0)) * .5 * fuerza
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def a_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def a_lineal(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def color(h):
    """'#rrggbb' a lineal."""
    h = h.lstrip("#")
    return a_lineal(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))


def guardar_png(ruta, img):
    """Guarda 0..1 en 8 bits por canal (1, 3 o 4 canales), sin tocar los colores."""
    a = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
    if a.ndim == 2:
        a = a[..., None]
    h, w, c = a.shape
    fila = np.concatenate([np.full((h, 1), 1, np.uint8),
                           np.concatenate([a[:, :1], (a[:, 1:].astype(np.int16) - a[:, :-1]).astype(np.uint8)], 1)
                           .reshape(h, -1)], 1)
    def t(n, d):
        return struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta = pathlib.Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + t(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0))
                     + t(b"IDAT", zlib.compress(fila.tobytes(), 9)) + t(b"IEND", b""))


def guardar_exr(ruta, img):
    """EXR de medio punto flotante, 4 canales, comprimido por líneas (ZIPS)."""
    h, w, _ = img.shape
    orden = [("A", 3), ("B", 2), ("G", 1), ("R", 0)]
    media = img.astype(np.float16)
    def attr(n, t, d):
        return n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<I", len(d)) + d
    chl = b"".join(n.encode() + b"\0" + struct.pack("<IBBBBII", 1, 0, 0, 0, 0, 1, 1) for n, _ in orden) + b"\0"
    caja = struct.pack("<iiii", 0, 0, w - 1, h - 1)
    cab = (struct.pack("<II", 20000630, 2) + attr("channels", "chlist", chl) + attr("compression", "compression", b"\x02")
           + attr("dataWindow", "box2i", caja) + attr("displayWindow", "box2i", caja) + attr("lineOrder", "lineOrder", b"\0")
           + attr("pixelAspectRatio", "float", struct.pack("<f", 1)) + attr("screenWindowCenter", "v2f", struct.pack("<ff", 0, 0))
           + attr("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0")
    trozos = []
    for y in range(h):
        crudo = np.frombuffer(b"".join(media[y, :, i].tobytes() for _, i in orden), np.uint8)
        b = np.concatenate([crudo[0::2], crudo[1::2]])
        d = b.copy()
        d[1:] = (b[1:].astype(np.int16) - b[:-1].astype(np.int16) + 128).astype(np.uint8)
        z = zlib.compress(d.tobytes(), 9)
        if len(z) >= len(crudo):
            z = crudo.tobytes()
        trozos.append(struct.pack("<iI", y, len(z)) + z)
    pos, tabla = len(cab) + 8 * h, []
    for t in trozos:
        tabla.append(pos)
        pos += len(t)
    pathlib.Path(ruta).write_bytes(cab + struct.pack(f"<{h}Q", *tabla) + b"".join(trozos))
