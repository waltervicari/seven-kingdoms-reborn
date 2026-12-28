#!/usr/bin/env python3
# limpiar_enciclopedia.py - quita el texto en inglés pintado en las láminas de la enciclopedia.
# Python 3 + numpy. Si este Python no trae numpy, se relanza con el de la copia de Blender del proyecto.
# Licencia: GPL-2.0-or-later (misma que el juego).
"""
Uso:
  limpiar_enciclopedia.py                       limpia las 65 láminas y reescribe los .ICN y .COL de juego/data/
  limpiar_enciclopedia.py UNIT/ZULU GOD/MAYA    sólo esas
  limpiar_enciclopedia.py --capturas CARPETA    además, PNG antes/después de cada zona y de cada lámina
  limpiar_enciclopedia.py --comprobar           no escribe: dice si juego/data/ es lo que saldría hoy
Opciones: --procesos N (4)   --salida CARPETA (en vez de juego/data)   --zoom N (2)

Lee siempre el original de git (original-2.15.7), nunca el archivo ya limpio: correrlo dos veces da lo mismo.
Dónde están las letras lo dice arte/enciclopedia/zonas.csv, un rectángulo por renglón:
  lamina,grupo,x,y,ancho,alto,letra,opciones
Los rectángulos de un mismo grupo se resuelven juntos (el halo se mide una vez para todos).
Opciones, separadas por espacios:
  fondo=N              rellena el rectángulo con ese color de la paleta (guaridas: 0, negro)
  cartel=X:Y:AN:AL     letras gruesas sin halo; se rellena copiando sólo de ese rectángulo
  halo=no|si|ANCHOxMANOS   sin halo, o con: el programa mide el ancho y la fuerza, salvo que se los den (2.25x3.6)
  guia=X:Y:X2:Y2:AN    algo recto y angosto que pasa por debajo (una lanza): ahí se rellena sólo en esa dirección.
                       Varias, separadas con /
  duda=N               cuánto desconfiar de lo que asoma bajo el halo; por omisión 0.12. Más alto (0.4 a 1.2) deja más lisos los
                       cielos, pero borra dibujo: sólo donde la foto es lisa
  dibujo=X:Y:AN:AL     con duda= alto, rectángulo donde la foto sí tiene dibujo y se desconfía lo de siempre. Varios, con /
  rehacer=X:Y:AN:AL    rectángulo chico donde queda una marca: se tira lo que haya y se rellena desde los bordes. Varios, con /
  calcar=X:Y:AN:AL:DX:DY   donde había letra, repone el dibujo que hay DX:DY más allá, sobre el color que quedó: para
                       columnas de jeroglíficos, que se repiten. Varios, con /
  trazo=N              luz máxima (0-255) con que se reconoce una letra; por omisión 32, y 50 si hay halo
  borde=N              píxeles que se rellenan alrededor del trazo; por omisión 1.5

Cómo trabaja. Las letras son negras o blancas, de 2 o 3 px, con un halo del color contrario; debajo del halo la
foto sigue estando. Para cada grupo: (1) encuentra el trazo; (2) mide cuánto tapa el halo según cuánta letra hay
cerca, comparando con la foto de alrededor, y lo descuenta; (3) el trazo mismo se rellena primero siguiendo la
dirección en que los dos lados coinciden (así una lanza cruza la letra) y después copiando el grano de un lugar
parecido de la misma foto; (4) busca restos cerca del trazo y los suma al relleno; (5) vuelve a la paleta de la
lámina, usando sólo colores que la foto ya usaba.
Las blancas se resuelven en negativo, con el mismo código.
"""

import argparse
import csv
import os
import struct
import subprocess
import sys
import time
import zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = "7kaa-2.15.7-linux-x86-64/tools/blender-4.2.3-linux-x64/4.2/python/bin/python3.11"


def relanzar():
    """el Python del sistema no trae numpy y no se instala nada: sirve el que viene con Blender"""
    d = RAIZ
    while d != os.path.dirname(d):
        d = os.path.dirname(d)
        p = os.path.join(d, BLENDER)
        if os.path.exists(p) and os.path.realpath(p) != os.path.realpath(sys.executable):
            os.execve(p, [p, "-B"] + sys.argv, dict(os.environ))
    sys.exit("Falta numpy, y no encuentro el Python de Blender (%s)." % BLENDER)


for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(v, "1")
try:
    import numpy as np
except ImportError:
    relanzar()

ORIGINAL = "original-2.15.7"
ZONAS = os.path.join(RAIZ, "arte", "enciclopedia", "zonas.csv")
ANCHO, ALTO = 614, 576
LUZ = np.array([.30, .59, .11], np.float32)
MARGEN = 46             # foto que se mira alrededor de cada grupo
HALO = 6                # px alrededor de una zona de los que no se copia grano
DUDA = .12              # ver la opción duda=
MARCO = {232: (0, 0, 0), 255: (255, 255, 255)}      # colores del marco que FIRM/INN.COL trae cambiados


# ---------------------------------------------------------------- archivos

def original(ruta):
    return subprocess.run(["git", "-C", RAIZ, "show", "%s:%s" % (ORIGINAL, ruta)],
                          check=True, capture_output=True).stdout


def rutas():
    """{lamina: ruta del .ICN en el repo}"""
    s = subprocess.run(["git", "-C", RAIZ, "ls-tree", "-r", "--name-only", ORIGINAL, "juego/data/ENCYC", "juego/data/ENCYC2"],
                       check=True, capture_output=True, text=True).stdout.split()
    return {"/".join(f[:-4].split("/")[-2:]): f for f in s if f.endswith(".ICN")}


def leer_zonas():
    z = {}
    with open(ZONAS, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            op = dict(o.split("=", 1) for o in r["opciones"].split())
            g = z.setdefault(r["lamina"], {}).setdefault(r["grupo"], {"letra": r["letra"], "op": {}, "rects": []})
            if g["letra"] != r["letra"]:
                sys.exit("%s grupo %s mezcla letra %s y %s" % (r["lamina"], r["grupo"], g["letra"], r["letra"]))
            g["op"].update(op)
            x, y, an, al = (int(r[k]) for k in ("x", "y", "ancho", "alto"))
            g["rects"].append((max(0, x), max(0, y), min(ANCHO, x + an), min(ALTO, y + al)))
    return z


def png(ruta, rgb):
    al, an = rgb.shape[:2]
    crudo = np.concatenate([np.zeros((al, 1), np.uint8), rgb.astype(np.uint8).reshape(al, an * 3)], 1).tobytes()
    def parte(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(ruta, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", an, al, 8, 2, 0, 0, 0))
                + parte(b"IDAT", zlib.compress(crudo, 3)) + parte(b"IEND", b""))


# ---------------------------------------------------------------- filtros

def extremo(a, r, f):
    """máximo o mínimo en un cuadrado de 2r+1"""
    for eje in (0, 1):
        n = a.shape[eje]
        p = np.pad(a, [(r, r) if i == eje else (0, 0) for i in range(2)], mode="edge")
        a = f.reduce([p[k:k + n] if eje == 0 else p[:, k:k + n] for k in range(2 * r + 1)])
    return a


def desenfocar(a, s):
    """gaussiana; las anchas, con tres promedios de caja, que cuestan lo mismo para cualquier ancho"""
    a = a.astype(np.float32)
    if s < 3:
        r = int(3 * s + .5)
        k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s))
        k = (k / k.sum()).astype(np.float32)
        for eje in (0, 1):
            n = a.shape[eje]
            p = np.pad(a, [(r, r) if i == eje else (0, 0) for i in range(a.ndim)], mode="edge")
            a = sum(v * (p[i:i + n] if eje == 0 else p[:, i:i + n]) for i, v in enumerate(k))
        return a
    r = max(1, int(round(((4 * s * s + 1) ** .5 - 1) / 2)))
    for eje in (0, 1):
        for _ in range(3):
            n = a.shape[eje]
            p = np.pad(a, [(r + 1, r) if i == eje else (0, 0) for i in range(a.ndim)], mode="edge")
            c = np.cumsum(p, axis=eje, dtype=np.float64)
            t = 2 * r + 1
            a = ((c[t:t + n] - c[:n] if eje == 0 else c[:, t:t + n] - c[:, :n]) / t).astype(np.float32)
    return a


def promedio(F, c, s):
    """promedio local de F que sólo escucha a los píxeles con confianza c"""
    w = desenfocar(c, s)
    return desenfocar(F * c[..., None], s) / np.maximum(w, 1e-6)[..., None], w


def suave(F, c, escalas):
    """promedio local con la escala más fina que tenga de dónde sacar datos"""
    sal = np.zeros_like(F)
    falta = np.ones(F.shape[:2], np.float32)
    for i, s in enumerate(escalas):
        v, w = promedio(F, c, s)
        k = falta if i == len(escalas) - 1 else np.clip(w / .15, 0, 1) * falta
        sal += v * k[..., None]
        falta = falta - k
        if falta.max() < 1e-4:
            break
    return sal


def distancia(m, R=10):
    """distancia al trazo más cercano, hasta R: primero por renglón y después entre renglones"""
    al, an = m.shape
    lejos = np.float32(1e4)
    p = np.pad(m, ((0, 0), (R, R)))
    h = np.full(m.shape, lejos, np.float32)
    for dx in range(-R, R + 1):
        np.minimum(h, np.where(p[:, R + dx:R + dx + an], np.float32(dx * dx), lejos), out=h)
    p = np.pad(h, ((R, R), (0, 0)), constant_values=lejos)
    d = np.full(m.shape, lejos, np.float32)
    for dy in range(-R, R + 1):
        np.minimum(d, p[R + dy:R + dy + al] + np.float32(dy * dy), out=d)
    return np.where(d <= R * R, np.sqrt(d), np.float32(99))


# ---------------------------------------------------------------- letras negras sobre halo blanco

def trazo(L, luz, con_halo):
    """píxeles de letra: negros, angostos y (si hay halo) rodeados de claro; crece por los bordes suavizados"""
    C = extremo(extremo(L, 3, np.maximum), 3, np.minimum)
    T = np.clip((C - L) / np.maximum(C, 1), 0, 1).astype(np.float32)
    m = (L <= luz) & (T > .5)
    if con_halo:
        m &= C >= 125
        puede, pasos = (T > .5) & (L < 95), 2       # el resto lo encuentra medir_halo
    else:
        puede, pasos = (T > .3) & (L < 150), 4
    for _ in range(pasos):
        m = crecer(m) & puede | m
    return m, np.where(m, T, 0)


def crecer(m):
    return extremo(m.astype(np.uint8), 1, np.maximum).astype(bool)


def cubre(B, k):
    """el halo es la forma de las letras, borrosa, pintada k veces una encima de otra"""
    return 1 - (1 - np.clip(B, 0, .985)) ** k


def descontar(A, w, blanco):
    return np.clip((A - blanco * w[..., None]) / (1 - w[..., None]), 0, 255)


def emparejar(F, w, D, zona):
    """lo que quede de velo: si a igual opacidad el resultado sale en promedio más claro o más oscuro que la foto
    de al lado, se corrige esa diferencia"""
    usa = (D > 1.6) & (D < 14) & zona
    cerca = promedio(F, np.where((D > 1.6) & (w < .25), (1 - w) ** 2, 1e-6).astype(np.float32), 10)[0]
    n = 12
    t = np.clip(w * n - .5, 0, n - 1)
    k = np.minimum((w * n).astype(int), n - 1)[usa]
    peso = np.bincount(k, minlength=n) + 60.
    peso[0] = 1e9
    sesgo = np.stack([np.bincount(k, (F - cerca)[usa][:, i], n) / peso for i in range(3)], 1)
    j = np.minimum(t.astype(int), n - 2)
    f = (t - j)[..., None]
    return np.clip(F - (sesgo[j] * (1 - f) + sesgo[j + 1] * f), 0, 255).astype(np.float32)


def medir_halo(A, L, M, T, zona, fijo):
    """opacidad del halo (0 a 1) en cada píxel: A = halo w + foto (1 - w). Busca el ancho del borroneado y cuántas
    manos tiene, comparando con la foto de alrededor; pesan más los lugares lisos. De paso afina el trazo: con el
    halo y el fondo conocidos se sabe cuánta tinta hay en cada píxel."""
    q = A[zona]
    techo = q[(q @ LUZ).argmax()]           # el blanco de la paleta de esta lámina
    blanco = techo
    nucleo = M
    D = distancia(M)
    c = (D > 9).astype(np.float32)
    F = A
    s0, k0 = fijo or (None, None)
    for vuelta in range(4):
        usa = (D > 1.6) & (D < 11) & zona
        S = suave(F, c + 1e-5, (6, 12, 24) if vuelta < 1 else (4, 8, 16, 24))
        var = suave(((F - S) ** 2).mean(2, keepdims=True), c + 1e-5, (6, 12, 24))[..., 0]
        du, x, p = (blanco - S)[usa], (A - S)[usa], (1 / (var + 64))[usa]
        xx, xd, dd = ((x * x).mean(1) * p).sum(), (x * du).mean(1) * p, (du * du).mean(1) * p
        if fijo:
            anchos, manos = [s0], [k0]
        elif s0 is None:
            anchos, manos = (1.1, 1.3, 1.5, 1.75, 2, 2.25, 2.5, 2.75, 3, 3.5, 4, 4.5), (2, 2.5, 3, 3.5, 4, 4.5, 5)
        else:
            anchos, manos = [s0 + v for v in (-.3, -.15, 0, .15, .3)], [k0 + v for v in (-.5, -.25, 0, .25, .5)]
        mejor = None
        for s in anchos:
            if s < .5:
                continue
            lb = np.log(1 - np.clip(desenfocar(T, s), 0, .985))[usa]
            for k in manos:
                w = 1 - np.exp(k * lb)
                e = xx - 2 * (w * xd).sum() + (w * w * dd).sum()
                if mejor is None or e < mejor[0]:
                    mejor = (e, s, k)
        s0, k0 = mejor[1], mejor[2]
        w = cubre(desenfocar(T, s0), k0).astype(np.float32)
        # el color del halo no siempre es ese blanco: la paleta lo pudo teñir. Sale de los píxeles donde más tapa
        q = usa & (w > .3)
        if q.sum() > 300:
            p, wq = (w / (var + 64))[q][:, None], w[q][:, None]
            blanco = np.clip((p * (A[q] - (1 - wq) * S[q])).sum(0) / (p * wq).sum(), .8 * techo.max(), 255).astype(np.float32)
        F = descontar(A, w, blanco)
        tinta = D < 1.5
        c = np.where(tinta | (w > .82), 0, (1 - w) ** 2).astype(np.float32)
        if vuelta == 3:
            break
        S = cruzar(F, c, w, tinta, c == 0, suave(F, c, (1.5, 3, 6, 12, 24)), 8)
        S = np.where((c == 0)[..., None], S, promedio(F, c, 1.2)[0])
        previsto = (blanco * w[..., None] + S * (1 - w[..., None])) @ LUZ
        T = np.clip(1 - L / np.maximum(previsto, 1), 0, 1)
        m = nucleo
        for _ in range(3):
            m = crecer(m) & (T > .22) | m
        T = np.where(m, T, 0).astype(np.float32)
        M = T > .3
        D = distancia(M)
    return w, M, D, blanco, "%.2fx%.2f@%d-%d-%d" % ((s0, k0) + tuple(int(v) for v in blanco))


def cruzar(F, c, w, tinta, hueco, S, LADOS=16, guia=None):
    """relleno del hueco por la dirección en que los dos lados se parecen más"""
    al, an = hueco.shape
    ys, xs = np.nonzero(hueco)
    n = len(ys)
    if not n:
        return F
    P = promedio(F, c, .8)[0]
    bueno = c > .1
    # debajo de un halo fuerte la foto casi no se ve, pero alcanza para decir si ahí iba algo claro u oscuro
    dato = np.where(tinta, 0, 4 * (1 - w) ** 2)[ys, xs]
    PASOS = 15
    if guia is not None:
        LADOS, PASOS = 1, 40
    coste = np.full((LADOS, n), 1e9, np.float32)
    valor = np.zeros((LADOS, n, 3), np.float32)
    for i, a in enumerate([np.pi * i / LADOS for i in range(LADOS)] if guia is None else [guia]):
        ux, uy = np.cos(a), np.sin(a)
        lado = []
        for sg in (1, -1):
            t = np.full(n, 99, np.int32)
            for q in range(PASOS, 0, -1):
                yy = ys + int(round(sg * uy * q))
                xx = xs + int(round(sg * ux * q))
                ok = (yy >= 0) & (yy < al) & (xx >= 0) & (xx < an)
                ok &= bueno[np.clip(yy, 0, al - 1), np.clip(xx, 0, an - 1)]
                t[ok] = q
            muestras = []
            for mas in (0, 2, 4):
                yy = np.clip(np.rint(ys + sg * uy * (t + mas)).astype(int), 0, al - 1)
                xx = np.clip(np.rint(xs + sg * ux * (t + mas)).astype(int), 0, an - 1)
                b = bueno[yy, xx][:, None]
                muestras.append(np.where(b, P[yy, xx], muestras[0] if muestras else S[yy, xx]))
            lado.append((t, muestras))
        (t1, m1), (t2, m2) = lado
        ok = (t1 < 99) & (t2 < 99)
        dif = sum(((p - q) ** 2).mean(1) for p, q in zip(m1, m2)) / 3
        p = (t2 / np.maximum(t1 + t2, 1))[:, None]
        valor[i] = m1[0] * p + m2[0] * (1 - p)
        coste[i] = np.where(ok, dif + 1.2 * (t1 + t2) ** 2 + dato * ((valor[i] - F[ys, xs]) ** 2).mean(1), 1e9)
    base = coste.min(0)
    p = np.exp(-(coste - base) / (2 * 11. ** 2))
    p *= coste < 1e8
    tot = p.sum(0)
    v = (valor * p[..., None]).sum(0) / np.maximum(tot, 1e-6)[:, None]
    sal = F.copy()
    sal[ys, xs] = np.where((tot > 0)[:, None], v, S[ys, xs])
    return sal


def copiar_grano(F, c, hueco, fuente, azar, vueltas=3, R=42):
    """relleno por ejemplos: cada píxel del hueco toma el de un lugar cuyo entorno se parece al suyo"""
    al, an = hueco.shape
    ys, xs = np.nonzero(hueco)
    n = len(ys)
    if not n or fuente.sum() < 50:
        return F
    r = 3
    oy, ox = np.array([(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if (dy + dx) % 2 == 0]).T
    vec = np.full((al, an), -1)
    vec[ys, xs] = np.arange(n)
    llenar = lambda a: np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    Fp = llenar(F).reshape(-1, 3)
    anp = an + 2 * r
    delta = oy * anp + ox
    aqui = (ys + r) * anp + xs + r
    Sf = desenfocar(F, 1.5)
    X = F
    ofy, ofx = np.zeros(n, int), np.zeros(n, int)
    for t in range(vueltas):
        St = desenfocar(X, 1.5)[ys, xs]
        T = llenar(X).reshape(-1, 3)[aqui[:, None] + delta]
        W = llenar(np.where(hueco, .15 if t == 0 else .3, c).astype(np.float32)).reshape(-1)[aqui[:, None] + delta] + 1e-4
        W /= W.sum(1)[:, None]
        def coste(cy, cx):
            sy, sx = ys + cy, xs + cx
            ok = (sy >= 0) & (sy < al) & (sx >= 0) & (sx < an)
            sy, sx = np.clip(sy, 0, al - 1), np.clip(sx, 0, an - 1)
            ok &= fuente[sy, sx]
            d = Fp[((sy + r) * anp + sx + r)[:, None] + delta] - T
            d = (np.einsum("ijk,ijk->ij", d, d) * W).sum(1)
            return np.where(ok, d + .5 * ((St - Sf[sy, sx]) ** 2).sum(1) + .03 * (cy * cy + cx * cx), 1e12)
        mejor = coste(ofy, ofx) if t else np.full(n, 1e12)
        def probar(cy, cx):
            nonlocal mejor, ofy, ofx
            d = coste(cy, cx)
            m = d < mejor
            mejor, ofy, ofx = np.where(m, d, mejor), np.where(m, cy, ofy), np.where(m, cx, ofx)
        for k in range(14 if t == 0 else 4):
            if t and k >= 2:
                probar(ofy + azar.integers(-5, 6, n), ofx + azar.integers(-5, 6, n))
            else:
                probar(azar.integers(-R // 2, R // 2 + 1, n), azar.integers(-R, R + 1, n))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 3), (0, -3)):
            j = vec[np.clip(ys + dy, 0, al - 1), np.clip(xs + dx, 0, an - 1)]
            j = np.where(j < 0, np.arange(n), j)
            probar(ofy[j], ofx[j])
        sy, sx = np.clip(ys + ofy, 0, al - 1), np.clip(xs + ofx, 0, an - 1)
        v = np.clip(F[sy, sx] + St - Sf[sy, sx], 0, 255)
        X = X.copy()
        X[ys, xs] = np.where((mejor < 1e11)[:, None], v, St)
    return X


def rectangulos(op, clave):
    return [tuple(int(v) for v in r.split(":")) for r in op.get(clave, "").split("/") if r]


def limpiar_grupo(foto, g, ajeno, azar):
    """foto: float RGB, se corrige en el lugar. ajeno: lo que tiene letras, de donde no se copia grano."""
    op = g["op"]
    x0, y0 = min(r[0] for r in g["rects"]), min(r[1] for r in g["rects"])
    x1, y1 = max(r[2] for r in g["rects"]), max(r[3] for r in g["rects"])
    X0, Y0, X1, Y1 = max(0, x0 - MARGEN), max(0, y0 - MARGEN), min(ANCHO, x1 + MARGEN), min(ALTO, y1 + MARGEN)
    ver = foto[Y0:Y1, X0:X1]
    A = ver.copy() if g["letra"] == "negra" else 255 - ver
    zona = np.zeros(A.shape[:2], bool)
    for r in g["rects"]:
        zona[r[1] - Y0:r[3] - Y0, r[0] - X0:r[2] - X0] = 1
    L = A @ LUZ
    borde = float(op.get("borde", 1.5))
    dato = {}
    if "cartel" in op:
        cx, cy, can, cal = (int(v) for v in op["cartel"].split(":"))
        M = zona & (L < 110)
        hueco = distancia(M) < 2.3
        fuente = np.zeros_like(zona)
        fuente[cy - Y0:cy + cal - Y0, cx - X0:cx + can - X0] = 1
        fuente &= ~hueco
        w = np.zeros(L.shape, np.float32)
        D = distancia(M)
        F = A
        c = np.where(hueco, 0, 1).astype(np.float32)
        c[~(fuente | hueco)] = 0
    else:
        M = trazo(L, float(op.get("trazo", 32)), False)[0] & zona
        D = distancia(M)
        anillo = (D > 1.6) & (D < 2.5)
        d = 255 - suave(A, (D > 8) + 1e-5, (6, 12, 24))
        fuerza = float(((A - 255 + d) * d)[anillo].sum() / ((d * d)[anillo].sum() + 1))
        halo = op.get("halo", "si" if fuerza > .1 else "no")
        dato["halo"] = "%.2f" % fuerza if halo != "no" else "no"
        if halo != "no":
            M, T = trazo(L, float(op.get("trazo", 50)), True)
            w, M, D, blanco, dato["ancho"] = medir_halo(A, L, M & zona, np.where(zona, T, 0), zona, [float(v) for v in halo.split("x")] if "x" in halo else None)
        else:
            w, blanco = np.zeros(L.shape, np.float32), 255
        F = descontar(A, w, blanco)
        if halo != "no":
            F = emparejar(F, w, D, zona)
        hueco = (D < borde) | (w > .82)
        for x, y, an, al in rectangulos(op, "rehacer"):
            hueco[max(0, y - Y0):y + al - Y0, max(0, x - X0):x + an - X0] = 1
        c = np.where(hueco, 0, (1 - w) ** 2)
        # restos: cerca del trazo, lo que se aparta de su entorno más de lo que varía la foto; más lejos, sólo si es muy oscuro
        cerca = zona | (distancia(zona, 5) < 6)
        for _ in range(2):
            S = suave(F, c, (2, 4, 8, 16))
            r = ((F - S) @ LUZ) * (1 - w)
            sd = np.sqrt(np.maximum(suave((r * r)[..., None], c, (8, 16))[..., 0], 0))
            tope = np.maximum(12, 2.3 * sd)
            mal = ~hueco & cerca & (((D < 4) & (np.abs(r) > tope)) | (r < -np.maximum(26, 3.5 * sd)))
            hueco = hueco | mal
            c = np.where(hueco, 0, c)
        fuente = (~ajeno[Y0:Y1, X0:X1] | ((D > 6) & (w < .05))) & ~hueco
    c = c.astype(np.float32)
    S = suave(F, c, (1.5, 3, 6, 12, 24))
    if w.any():
        # al descontar el halo también crecen el punteado de la paleta y cualquier error de medida. Donde la foto es
        # lisa mandan los píxeles con poco halo; donde tiene dibujo, se deja pasar el dibujo
        d = np.abs(blanco - S).mean(2)
        duda = np.full(w.shape, float(op.get("duda", DUDA)), np.float32)
        for x, y, an, al in rectangulos(op, "dibujo"):
            duda[max(0, y - Y0):y + al - Y0, max(0, x - X0):x + an - X0] = DUDA
        ruido = 40 * (1 / (1 - w) ** 2 - 1) + (desenfocar(duda, 2) * w * d / (1 - w)) ** 2
        S = suave(F, np.where(hueco, 0, 40 / (40 + ruido)).astype(np.float32), (1.5, 3, 6, 12, 24))
        var = suave(((F - S) ** 2).mean(2, keepdims=True), (c * (w < .3) + 1e-4).astype(np.float32), (4, 8, 16, 24))
        F = S + (F - S) * var / (var + ruido[..., None] + 1e-3)
    guiado = np.zeros_like(hueco)
    for q in op["guia"].split("/") if "guia" in op else ():
        gx, gy, hx, hy, gan = (float(v) for v in q.split(":"))
        yy, xx = np.mgrid[Y0:Y1, X0:X1]
        largo = np.hypot(hx - gx, hy - gy)
        ux, uy = (hx - gx) / largo, (hy - gy) / largo
        t = (xx - gx) * ux + (yy - gy) * uy
        en = (np.abs((xx - gx) * uy - (yy - gy) * ux) <= gan / 2) & (t >= 0) & (t <= largo)
        en &= hueco | (w > .45)
        F = cruzar(F, np.where(en, 0, c), w, D < borde, en, S, guia=np.arctan2(uy, ux))
        guiado |= en
        c = np.where(en, 0, c)
    F = cruzar(F, c, w, D < borde, hueco & ~guiado, S)
    hueco = hueco | guiado
    F = copiar_grano(F, c, hueco, fuente, azar)
    base = desenfocar(F, 5) if "calcar" in op else None
    for x, y, an, al, dx, dy in rectangulos(op, "calcar"):
        d = np.s_[y - Y0:y + al - Y0, x - X0:x + an - X0]
        o = np.s_[y + dy - Y0:y + dy + al - Y0, x + dx - X0:x + dx + an - X0]
        cuanto = desenfocar(np.clip((np.where(hueco, 1, w) - .2) / .3, 0, 1).astype(np.float32), 1)[d][..., None]
        F[d] = np.clip(F[d] * (1 - cuanto) + (base[d] + F[o] - base[o]) * cuanto, 0, 255)
    cambia = hueco | (w > .01)
    ver[cambia] = (F if g["letra"] == "negra" else 255 - F)[cambia]
    dato["trazo"] = int(M.sum())
    marca = np.zeros((ALTO, ANCHO), bool)
    marca[Y0:Y1, X0:X1] = cambia
    letra = np.zeros((ALTO, ANCHO), bool)
    letra[Y0:Y1, X0:X1] = M
    return marca, letra, dato


# ---------------------------------------------------------------- vuelta a la paleta

def a_paleta(I, pal, foto, marca):
    """color más cercano entre los que la foto ya usa, repartiendo el error a los vecinos (como el original)"""
    ui = np.nonzero(np.bincount(I[~marca], minlength=256) >= 8)[0]
    p = pal[ui]
    e = (np.arange(32) * 8 + 4).astype(np.float32)
    G = np.stack(np.meshgrid(e, e, e, indexing="ij"), -1).reshape(-1, 3)
    cerca = ((G @ p.T) * -2 + (p ** 2).sum(1)[None]).argmin(1).tolist()
    pl = [tuple(float(v) for v in q) for q in p]
    R = I.copy()
    FUERZA = .75
    err = {}
    for y in range(ALTO):
        xs = np.nonzero(marca[y])[0].tolist()
        nue = {}
        if xs:
            fila = foto[y].tolist()
            sal = []
            ant = -9
            cero = (0., 0., 0.)
            a = cero
            for x in xs:
                if x != ant + 1:
                    a = cero
                ant = x
                b = err.get(x, cero)
                q = fila[x]
                v = [min(255., max(0., q[i] + a[i] + b[i])) for i in (0, 1, 2)]
                k = cerca[(int(v[0]) >> 3) * 1024 + (int(v[1]) >> 3) * 32 + (int(v[2]) >> 3)]
                sal.append(k)
                q = pl[k]
                d0, d1, d2 = (v[0] - q[0]) * FUERZA, (v[1] - q[1]) * FUERZA, (v[2] - q[2]) * FUERZA
                a = (d0 * .4375, d1 * .4375, d2 * .4375)
                for xx, f in ((x - 1, .1875), (x, .3125), (x + 1, .0625)):
                    z = nue.get(xx, cero)
                    nue[xx] = (z[0] + d0 * f, z[1] + d1 * f, z[2] + d2 * f)
            R[y, xs] = ui[sal]
        err = nue
    return R


def paleta(lamina, col, I):
    """la .COL con los colores del marco iguales a los de las demás láminas: en FIRM/INN el blanco es negro"""
    nueva = bytearray(col)
    for n, rgb in MARCO.items():
        if tuple(nueva[8 + n * 3:11 + n * 3]) != rgb:
            if (I == n).any():
                sys.exit("%s usa el color %d en la foto: no se puede cambiar" % (lamina, n))
            nueva[8 + n * 3:11 + n * 3] = bytes(rgb)
    return bytes(nueva)


# ---------------------------------------------------------------- una lámina

def limpiar(lamina, ruta, grupos):
    icn = original(ruta)
    col = original(ruta[:-3] + "COL")
    if struct.unpack_from("<HH", icn) != (ANCHO, ALTO) or len(icn) != 4 + ANCHO * ALTO:
        sys.exit("%s no es una lámina cruda de %d x %d" % (ruta, ANCHO, ALTO))
    I = np.frombuffer(icn, np.uint8, offset=4).reshape(ALTO, ANCHO).copy()
    pal = np.frombuffer(col, np.uint8, 768, 8).reshape(256, 3).astype(np.float32)
    foto = pal[I]
    ajeno = np.zeros(I.shape, bool)
    for g in grupos.values():
        for x0, y0, x1, y1 in g["rects"]:
            ajeno[max(0, y0 - HALO):y1 + HALO, max(0, x0 - HALO):x1 + HALO] = 1
    azar = np.random.default_rng(1998)
    marca = np.zeros(I.shape, bool)
    letra = np.zeros(I.shape, bool)
    datos = []
    R = I.copy()
    for g in grupos.values():
        if "fondo" in g["op"]:
            for x0, y0, x1, y1 in g["rects"]:
                R[y0:y1, x0:x1] = int(g["op"]["fondo"])
            continue
        m, l, d = limpiar_grupo(foto, g, ajeno, azar)
        marca |= m
        letra |= l
        datos.append(d)
    if marca.any():
        R = np.where(marca, a_paleta(R, pal, foto, marca), R)
    return I, R.astype(np.uint8), pal, marca, letra, datos


def residuo(R, pal, letra):
    """cuánto se parece todavía el resultado a las letras: 0 = nada, comparado con la misma forma corrida de lugar"""
    if not letra.any():
        return 0.
    L = pal[R] @ LUZ
    H = L - desenfocar(L, 3)
    def con(dy, dx):
        m = np.roll(letra, (dy, dx), (0, 1))
        return float(H[m].mean())
    otros = [con(dy, dx) for dy in (-7, 0, 7) for dx in (-40, -33, -26, 26, 33, 40)]
    return (con(0, 0) - float(np.mean(otros))) / (float(np.std(otros)) + .25)


def ampliar(a, z):
    return np.repeat(np.repeat(a, z, 0), z, 1)


def capturas(carpeta, lamina, I, R, pal, grupos, zoom):
    """un PNG por lámina a tamaño real y uno por zona ampliada, el antes arriba y el después abajo"""
    n = lamina.replace("/", "-")
    a, b = pal[I].astype(np.uint8), pal[R].astype(np.uint8)
    raya = np.full((ALTO, 6, 3), (255, 0, 255), np.uint8)
    png(os.path.join(carpeta, n + ".png"), np.concatenate([a, raya, b], 1))
    for k, g in grupos.items():
        x0, y0 = max(0, min(r[0] for r in g["rects"]) - 10), max(0, min(r[1] for r in g["rects"]) - 10)
        x1, y1 = min(ANCHO, max(r[2] for r in g["rects"]) + 10), min(ALTO, max(r[3] for r in g["rects"]) + 10)
        p, q = ampliar(a[y0:y1, x0:x1], zoom), ampliar(b[y0:y1, x0:x1], zoom)
        alta = y1 - y0 > x1 - x0                # las angostas y altas, una al lado de la otra
        raya = np.full((p.shape[0], 6, 3) if alta else (6, p.shape[1], 3), (255, 0, 255), np.uint8)
        png(os.path.join(carpeta, "%s-z%s.png" % (n, k)), np.concatenate([p, raya, q], int(alta)))


def trabajo(a):
    t = time.time()
    lamina, ruta, grupos, op = a
    I, R, pal, marca, letra, datos = limpiar(lamina, ruta, grupos)
    # comprobaciones: nada cambia lejos de las zonas y no aparece ningún color nuevo
    lejos = np.ones(I.shape, bool)
    for g in grupos.values():
        for x0, y0, x1, y1 in g["rects"]:
            lejos[max(0, y0 - 12):y1 + 12, max(0, x0 - 12):x1 + 12] = 0
    if (I != R)[lejos].any():
        sys.exit("%s: cambió algo fuera de las zonas" % lamina)
    if set(np.unique(R)) - set(np.unique(I)):
        sys.exit("%s: aparecieron colores que la lámina no usaba" % lamina)
    igual = True
    for nombre, nuevo in ((ruta, struct.pack("<HH", ANCHO, ALTO) + R.tobytes()),
                          (ruta[:-3] + "COL", paleta(lamina, original(ruta[:-3] + "COL"), I))):
        destino = os.path.join(op.salida or RAIZ, nombre)
        if op.comprobar:
            with open(destino, "rb") as f:
                igual &= f.read() == nuevo
        else:
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino, "wb") as f:
                f.write(nuevo)
    if op.capturas:
        capturas(op.capturas, lamina, I, R, pal, grupos, op.zoom)
    return lamina, igual, residuo(R, pal, letra), residuo(I, pal, letra), datos, time.time() - t


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("laminas", nargs="*")
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida")
    p.add_argument("--capturas")
    p.add_argument("--comprobar", action="store_true")
    p.add_argument("--zoom", type=int, default=2)
    op = p.parse_args()
    if op.capturas:
        os.makedirs(op.capturas, exist_ok=True)
    zonas, rut = leer_zonas(), rutas()
    if set(zonas) != set(rut):
        sys.exit("zonas.csv y las láminas no coinciden: %s" % sorted(set(zonas) ^ set(rut)))
    malas = [l for l in op.laminas if l not in rut]
    if malas:
        sys.exit("No existe: %s" % ", ".join(malas))
    t = time.time()
    tareas = [(l, rut[l], zonas[l], op) for l in (op.laminas or sorted(rut))]
    distintas = 0
    if op.procesos > 1 and len(tareas) > 1:
        import multiprocessing
        pool = multiprocessing.Pool(min(op.procesos, len(tareas)))
        res = pool.imap(trabajo, tareas)
    else:
        res = map(trabajo, tareas)
    for lamina, igual, r, r0, datos, s in res:
        distintas += not igual
        print("%-18s resto %5.1f (antes %6.1f)  %4.1f s  %s%s" % (lamina, r, r0, s, "  ".join(
            ",".join("%s=%s" % kv for kv in d.items()) for d in datos), "" if igual else "   DISTINTA"), flush=True)
    print("%d láminas, %.0f s%s" % (len(tareas), time.time() - t, ", %d distintas" % distintas if op.comprobar else ""))
    return 1 if distintas else 0


if __name__ == "__main__":
    sys.exit(main())
