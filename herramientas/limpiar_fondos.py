#!/usr/bin/env python3
# limpiar_fondos.py - borra el inglés pintado en las imágenes de la interfaz y reconstruye el fondo.
# Licencia: GPL-2.0-or-later (misma que el juego). Las imágenes que produce derivan de las originales: GPL-2.0.
"""
Lee arte/interfaz/zonas.txt (qué textos hay en cada imagen, dónde y de qué tipo de letra) y escribe
arte/interfaz/limpias/<RECURSO>/<IMAGEN>.png y arte/interfaz/rectangulos.csv. Siempre da lo mismo.

Cómo borra: marca sólo los trazos de la letra (cara, relieve y sombra), no el rectángulo, y los rellena
  1. con el mismo píxel de una imagen hermana que comparte el fondo y ahí no tiene letra (`donante:`);
  2. en los carteles, con las losetas de terreno y las plantas del propio juego (`losetas:`, `plantas:`);
  3. y lo que falte, copiando parches de la misma imagen que calzan con lo que rodea al hueco.
Se trabaja con índices de paleta, nunca con colores mezclados.

Uso:
  limpiar_fondos.py hacer [--todo] [FILTRO ...]   genera las limpias que cambiaron (--todo: todas de nuevo)
  limpiar_fondos.py laminas CARPETA [FILTRO ...]  láminas antes/después a zoom 3 (usa Pillow)
  limpiar_fondos.py rectangulos CARPETA           cada imagen original con los rectángulos útiles dibujados

`hacer` necesita numpy: si este Python no lo tiene, se vuelve a lanzar solo con el de Blender.
"""
import csv
import json
import os
import pathlib
import re
import sys
import zlib

sys.dont_write_bytecode = True
import empaquetar as emp

RAIZ = emp.RAIZ
ZONAS = emp.ARTE / "zonas.txt"
CSV = emp.ARTE / "rectangulos.csv"
BLENDER = "7kaa-2.15.7-linux-x86-64/tools/blender-4.2.3-linux-x64/4.2/python/bin/python3.11"
PROCESOS = 4
MEMORIA = RAIZ / ".sk" / "limpiar_fondos.json"      # lo ya hecho, para no repetirlo; se puede borrar

try:
    import numpy as np
except ImportError:
    np = None


# ---------------------------------------------------------------- archivo de zonas

LETRAS = {      # valores de partida por tipo de letra; cada imagen puede cambiarlos en su línea `letra:`
    # umbral: cuánto de letra tiene que tener un píxel; dilata: borde que se agrega; sombra: corrida abajo-derecha
    "oscura": dict(umbral=50, flojo=120, dilata=2, sombra=0, minimo=3),
    "grabada": dict(umbral=45, flojo=18, dilata=2, sombra=0, minimo=3),      # más oscura que su renglón
    "marron": dict(umbral=195, flojo=235, dilata=1, sombra=0, minimo=1),
    "dorada": dict(umbral=70, flojo=45, dilata=2, sombra=3, minimo=4),
    "cartel": dict(umbral=135, flojo=105, dilata=2, sombra=4, minimo=6),
}


class Zona:
    def __init__(self, x, y, w, h, alin, texto, busca, margen, fuentes, letra):
        self.x, self.y, self.w, self.h, self.alin, self.texto = x, y, w, h, alin, texto
        self.busca = busca or [(x, y, w, h)]    # rectángulos donde están las letras viejas
        self.margen = margen                    # cuánto alrededor se puede copiar [y banda]; None = lo de la imagen
        self.fuentes = list(fuentes)            # otros rectángulos de donde copiar
        self.tipo, self.op = letra[0], dict(LETRAS[letra[0]], **letra[1])


class Ficha:
    """Todo lo que dice zonas.txt de una imagen."""

    def __init__(self, archivo, imagen):
        self.archivo, self.imagen = archivo, imagen
        self.zonas, self.donantes, self.junto = [], [], None
        self.op, self.evita, self.losetas, self.plantas, self.presta, self.fijo, self.sombreadas = {}, [], None, 0, None, [], []
        self.suelta = None                      # (colores de la letra, imágenes con el mismo dibujo)
        self.copias = []                        # (imagen con el mismo dibujo, dx, dy, rectángulo)

    @property
    def clave(self):
        return (self.archivo + " " + self.imagen).strip()


def leer_zonas():
    """{clave: Ficha}. El formato está explicado al principio de zonas.txt."""
    fichas, f, letra = {}, None, ("oscura", {})

    def opciones(t):
        return {k: float(v) for k, v in re.findall(r"(\w+)=(-?[\d.]+)", t)}

    for i, l in enumerate(ZONAS.read_text(encoding="utf-8").splitlines(), 1):
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        try:
            if l.startswith("=="):
                p = l[2:].split()
                f = fichas.setdefault(" ".join(p), Ficha(p[0], p[1] if len(p) > 1 else ""))
                letra = ("oscura", {})
            elif l.startswith("letra:"):
                p = l[6:].split()
                letra = (p[0], opciones(l))         # vale para las zonas que siguen
            elif l.startswith("donante:"):          # archivo [imagen] @ dx dy [lut | color]
                quien, _, resto = l[8:].partition("@")
                p = resto.split()
                f.donantes.append((" ".join(quien.split()), int(p[0]), int(p[1]), p[2] if len(p) > 2 else ""))
            elif l.startswith("copia:"):            # archivo [imagen] @ dx dy x y w h: el rectángulo entero sale de la otra
                quien, _, resto = l[6:].partition("@")
                dx, dy, *caja = map(int, resto.split())
                assert len(caja) == 4
                f.copias.append((" ".join(quien.split()), dx, dy, *caja))
            elif l.startswith("junto:"):            # misma forma que otra imagen: se rellena igual que ella
                f.junto = " ".join(l[6:].split())
            elif l.startswith("igual:"):            # mismas zonas que otra imagen, con otros ajustes de letra
                quien, _, resto = l[6:].partition("@")
                o = fichas[" ".join(quien.split())]
                f.op = dict(o.op)
                for z in o.zonas:
                    f.zonas.append(Zona(z.x, z.y, z.w, z.h, z.alin, z.texto, z.busca, z.margen, z.fuentes,
                                        (z.tipo, dict(z.op, **opciones(resto)))))
            elif l.startswith("suelta:"):           # todo | color ... [@ archivo imagen ...]: letra pintada sobre lo transparente
                c, _, resto = l[7:].partition("@")
                p = resto.split()
                f.suelta = (() if c.strip() == "todo" else tuple(map(int, c.split())), [f"{p[0]} {i}" for i in p[1:]])
            elif l.startswith("losetas:"):          # conjunto de terreno @ dónde empieza una loseta
                c, _, resto = l[8:].partition("@")
                f.losetas = (int(c), *map(int, resto.split()))
            elif l.startswith("presta:"):           # archivo [imagen] @ x y w h: piedra de otra imagen de donde copiar
                quien, _, resto = l[7:].partition("@")
                f.presta = (" ".join(quien.split()), *map(int, resto.split()))
            elif l.startswith("sombreada:"):        # N x y: planta N del conjunto, oscurecida por el borde del mapa
                f.sombreadas.append(tuple(map(int, l[10:].split())))
            elif l.startswith("plantas:"):          # conjunto de terreno
                f.plantas = int(l[8:])
            elif l.startswith("fijo:"):             # rectángulo que no se toca aunque esté pegado a una letra
                f.fijo.append(tuple(map(int, l[5:].split())))
            elif l.startswith("evita:"):            # rectángulo del que no se copia
                f.evita.append(tuple(map(int, l[6:].split())))
            elif l.startswith("relleno:"):
                f.op.update(opciones(l))
            else:                                   # x y w h | alineación | texto [| busca x y w h ...] [| margen mx my] [| fuente x y w h]
                p = [c.strip() for c in l.split("|")]
                x, y, w, h = map(int, p[0].split())
                busca, margen, otras = [], None, []
                for extra in p[3:]:
                    n = tuple(map(int, extra.split()[1:]))
                    if extra.startswith("busca"):
                        assert n and len(n) % 4 == 0
                        busca += [n[k:k + 4] for k in range(0, len(n), 4)]
                    elif extra.startswith("fuente"):
                        assert len(n) == 4
                        otras.append(n)
                    else:
                        assert extra.startswith("margen") and len(n) in (2, 3)
                        margen = n
                assert p[1] in ("centro", "izquierda", "derecha")
                f.zonas.append(Zona(x, y, w, h, p[1], p[2], busca, margen, otras, letra))
        except (AssertionError, IndexError, KeyError, ValueError, AttributeError) as e:
            raise SystemExit(f"zonas.txt:{i}: no entiendo: {l}  ({e!r})")
    return fichas


# ---------------------------------------------------------------- lectura de originales

_archivos, _mascaras = {}, {}


def bloque(clave):
    archivo, _, imagen = clave.partition(" ")
    if archivo not in _archivos:
        d = emp.original(archivo)
        _archivos[archivo] = emp.Indexado(d) if archivo.startswith("RESOURCE/") else d
    r = _archivos[archivo]
    return r.datos[r.nombres.index(imagen)] if imagen else r


def paleta(archivo):
    """La misma que usa recursos.py: .COL de la lámina, NORMAN.COL para el marco de la enciclopedia, o la general."""
    if archivo.startswith("IMAGE/"):
        p = archivo[:-4] + ".COL"
    elif archivo == "RESOURCE/I_ENCYC.RES":
        p = "ENCYC/UNIT/NORMAN.COL"
    else:
        p = "RESOURCE/PAL_STD.RES"
    if p not in _archivos:
        d = emp.original(p)[8:8 + 768]
        _archivos[p] = d + bytes(768 - len(d))
    return _archivos[p]


def pixeles(clave):
    w, h, pix, _ = emp.leer_imagen(bloque(clave))
    return np.frombuffer(pix, np.uint8).reshape(h, w)


# ---------------------------------------------------------------- máscara de letras

def dilatar(m, r, dx=0, dy=0):
    """Agranda la máscara con un disco de radio r centrado en (dx, dy)."""
    sal = np.zeros_like(m)
    h, w = m.shape
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            a, b = j + dy, i + dx
            if i * i + j * j <= r * r + 1 and abs(a) < h and abs(b) < w:
                sal[max(a, 0):h + min(a, 0), max(b, 0):w + min(b, 0)] |= \
                    m[max(-a, 0):h - max(a, 0), max(-b, 0):w - max(b, 0)]
    return sal


def componentes(m):
    """Etiqueta grupos conectados (8 vecinos). Devuelve (etiquetas, tamaños)."""
    et = np.zeros(m.shape, np.int32)
    tam = [0]
    h, w = m.shape
    for y, x in zip(*np.nonzero(m)):
        if et[y, x]:
            continue
        n, pila = len(tam), [(y, x)]
        et[y, x] = n
        c = 0
        while pila:
            a, b = pila.pop()
            c += 1
            for j in range(max(a - 1, 0), min(a + 2, h)):
                for i in range(max(b - 1, 0), min(b + 2, w)):
                    if m[j, i] and not et[j, i]:
                        et[j, i] = n
                        pila.append((j, i))
        tam.append(c)
    return et, np.array(tam)


def mas_oscuro(lum):
    """Cuánto más oscuro es cada píxel que lo común en su renglón (31 píxeles)."""
    v = np.lib.stride_tricks.sliding_window_view(np.pad(lum, ((0, 0), (15, 15)), mode="reflect"), 31, 1)
    return np.partition(v, 21, 2)[..., 21] - lum


def rasgo(rgb, tipo):
    """Cuánto se parece cada píxel a la cara de la letra (más alto = más letra)."""
    lum = rgb @ np.array([.299, .587, .114])
    if tipo in ("oscura", "marron"):
        return 255 - lum
    if tipo == "grabada":                       # hojas de espada: el fondo cambia de un renglón a otro
        return mas_oscuro(lum)
    return (rgb[..., 0] + rgb[..., 1]) / 2 - rgb[..., 2]        # amarillo


def nucleo(rgb, zona):
    """Píxeles de la cara de la letra dentro del rectángulo de búsqueda de la zona (coordenadas de la imagen)."""
    tipo, op = zona.tipo, zona.op
    m = np.zeros(rgb.shape[:2], bool)
    for x, y, w, h in zona.busca:
        m[y:y + h, x:x + w] |= nucleo_en(rgb[y:y + h, x:x + w], tipo, op)
    return m


def nucleo_en(rgb, tipo, op):
    r = rasgo(rgb, tipo)
    f, g = op["umbral"], op["flojo"]
    if tipo in ("oscura", "marron"):
        f, g = 255 - f, 255 - g
    fuerte, flojo = r >= f, r >= g
    et, tam = componentes(flojo)                # se queda con los grupos que tienen bastante cara segura
    seguros = np.bincount(et[fuerte], minlength=len(tam))
    ok = seguros >= op["minimo"]
    ok[0] = False
    cerca = dilatar(ok[et], 5)                  # puntos sueltos: sólo si están pegados a una letra
    ok[np.unique(et[cerca & (r >= (f + g) / 2)])] = True
    ok[0] = False
    return ok[et]


def mascara(idx, ficha):
    """(máscara a rellenar, [núcleo por zona])."""
    rgb = np.frombuffer(paleta(ficha.archivo), np.uint8).reshape(256, 3).astype(np.float32)[idx]
    total, nucleos = np.zeros(idx.shape, bool), []
    for z in ficha.zonas:
        op, n = z.op, nucleo(rgb, z)
        if ficha.suelta:
            n &= idx != emp.TRANSPARENTE
        nucleos.append(n)
        m = dilatar(n, int(op["dilata"]))
        for k in range(1, int(op["sombra"]) + 1):
            m |= dilatar(n, int(op["dilata"]), k, k)
        total |= m
    if not emp.es_opaca(ficha.archivo, *idx.shape[::-1]):
        total &= idx != emp.TRANSPARENTE
    for x, y, w, h in ficha.fijo:
        total[y:y + h, x:x + w] = False
    return total, nucleos


# ---------------------------------------------------------------- relleno

def tabla_color(archivo):
    """256 x (luminancia y dos diferencias de color, con menos peso): el espacio en que se compara."""
    rgb = np.frombuffer(paleta(archivo), np.uint8).reshape(256, 3).astype(np.float32)
    y = rgb @ np.array([.299, .587, .114], np.float32)
    return np.stack([y, .5 * (rgb[:, 0] - y), .5 * (rgb[:, 2] - y)], 1)


def color(idx, archivo):
    return tabla_color(archivo)[idx]


def secuencia(archivo):
    """Imágenes de un .RES sin índice (ResourceDb): {u32 tamaño; imagen} repetido."""
    if archivo not in _archivos:
        d, p, sal = emp.original(archivo), 0, []
        while p < len(d):
            t = int.from_bytes(d[p:p + 4], "little")
            try:
                w, h, pix, _ = emp.leer_imagen(d[p + 4:p + 4 + t])
                sal.append(np.frombuffer(pix, np.uint8).reshape(h, w))
            except emp.ErrorEmpaque:
                pass
            p += 4 + t
        _archivos[archivo] = sal
    return _archivos[archivo]


def de_losetas(idx, falta, ficha):
    """Los carteles son capturas del propio juego: el suelo son losetas de 32x32 de I_TERNn.RES sin cambiar un píxel.
    Reconoce cada loseta por la parte que se ve y repone la parte que tapan las letras, y lo mismo con las plantas."""
    conjunto, ox, oy = ficha.losetas
    H, W = idx.shape
    T = np.stack([t for t in secuencia(f"RESOURCE/I_TERN{conjunto}.RES") if t.shape == (32, 32)])
    suelo, hay = np.zeros((H, W), np.uint8), np.zeros((H, W), bool)
    plantas, encima = np.zeros((H, W), np.uint8), np.zeros((H, W), bool)
    if ficha.plantas:
        de_plantas(idx, falta, plantas, encima, ficha.plantas, ficha.sombreadas)
    tapado = falta | encima                     # para reconocer el suelo no cuenta lo que tapan letras y plantas
    for y in range(oy - 32, H, 32):
        for x in range(ox - 32, W, 32):
            y0, y1, x0, x1 = max(y, 0), min(y + 32, H), max(x, 0), min(x + 32, W)
            f = tapado[y0:y1, x0:x1]
            if not falta[y0:y1, x0:x1].any() or (~f).sum() < 80:
                continue
            t = T[:, y0 - y:y1 - y, x0 - x:x1 - x]
            igual = ((t == idx[y0:y1, x0:x1]) & ~f).sum((1, 2))
            n = int(igual.argmax())
            if igual[n] >= .85 * (~f).sum():    # en nieve lisa calzan muchas: la que menos dibujo inventa bajo las letras
                parejas = np.nonzero(igual >= igual[n] - .01 * (~f).sum())[0]
                n = int(min(parejas, key=lambda k: (len(t[k][f]) - np.bincount(t[k][f]).max(), k)))
            if igual[n] >= .45 * (~f).sum():
                suelo[y0:y1, x0:x1], hay[y0:y1, x0:x1] = t[n], True
    hay &= suelo != emp.TRANSPARENTE
    suelo[encima], hay[encima] = plantas[encima], True
    # sólo donde lo que se ve alrededor es esa loseta; si hay otra cosa encima (gente, casas), queda para los parches
    ver = (~falta & hay).astype(np.float32)
    igual, cuantos = suma_caja(ver * (suelo == idx), 4), suma_caja(ver, 4)
    listo = falta & hay & ((igual >= .7 * cuantos) | encima)
    idx[listo] = suelo[listo]
    falta &= ~listo
    return encima


def de_plantas(idx, falta, suelo, hay, conjunto, sombreadas):
    """Agrega al suelo reconocido las plantas de I_PLANTn.RES que asoman detrás de las letras. Las `sombreadas` tienen
    otros colores y no se reconocen solas: se da el lugar y se aprende a qué color corresponde cada uno."""
    ys, xs = np.nonzero(falta)
    H, W = idx.shape
    puestas = []
    for planta in secuencia(f"RESOURCE/I_PLANT{conjunto}.RES"):
        h, w = planta.shape
        py, px = np.nonzero(planta != emp.TRANSPARENTE)
        v = planta[py, px]
        a0, a1, b0, b1 = max(ys.min() - h, -h // 2), min(ys.max(), H - h // 3), max(xs.min() - w, 0), min(xs.max(), W - w)
        if a1 <= a0 or b1 <= b0 or len(v) < 60:
            continue
        # primero con pocos puntos, después con todos
        A, B = np.meshgrid(np.arange(a0, a1), np.arange(b0, b1), indexing="ij")
        A, B = A.ravel(), B.ravel()
        for paso, minimo in ((max(len(v) // 60, 1), .4), (1, .6)):
            qy, qx = A[:, None] + py[None, ::paso], B[:, None] + px[None, ::paso]
            dentro = (qy >= 0) & (qy < H)
            qy = np.clip(qy, 0, H - 1)
            ve = dentro & ~falta[qy, qx]
            bien = (ve & (idx[qy, qx] == v[None, ::paso])).sum(1)
            ok = (bien >= minimo * np.maximum(ve.sum(1), 1)) & (ve.sum(1) >= (6 if paso > 1 else 40))
            A, B, bien = A[ok], B[ok], bien[ok]
            if not len(A):
                break
        for a, b in zip(A, B):
            puestas.append((a + h, int(a), int(b), planta))
    tapan = np.zeros((H, W), bool)              # se aprende de adelante hacia atrás, sin lo que tapan las ya puestas
    for n, b, a in sorted(sombreadas, key=lambda q: -q[2]):
        planta = secuencia(f"RESOURCE/I_PLANT{conjunto}.RES")[n].copy()
        h, w = planta.shape
        y0, y1 = max(a, 0), min(a + h, H)
        t = planta[y0 - a:y1 - a]
        ve = (t != emp.TRANSPARENTE) & ~falta[y0:y1, b:b + w] & ~tapan[y0:y1, b:b + w]
        tapan[y0:y1, b:b + w] |= t != emp.TRANSPARENTE
        junta = np.bincount(t[ve].astype(np.int32) * 256 + idx[y0:y1, b:b + w][ve], minlength=65536).reshape(256, 256)
        lut = junta.argmax(1)
        sabidos = np.nonzero(junta.sum(1) >= 3)[0]
        paleta_lum = tabla_color("RESOURCE/PAL_STD.RES")
        for c in np.setdiff1d(np.unique(t), [*sabidos, emp.TRANSPARENTE]):      # raro: como el más parecido que se sabe
            lut[c] = lut[sabidos[((paleta_lum[sabidos] - paleta_lum[c]) ** 2).sum(1).argmin()]]
        lut[emp.TRANSPARENTE] = emp.TRANSPARENTE
        puestas.append((a + h, a, b, lut[planta].astype(np.uint8)))
    for _, a, b, planta in sorted(puestas, key=lambda q: q[0]):       # la de más abajo tapa a la de arriba
        h, w = planta.shape
        y0, y1 = max(a, 0), min(a + h, H)
        t = planta[y0 - a:y1 - a]
        op = t != emp.TRANSPARENTE
        suelo[y0:y1, b:b + w][op] = t[op]
        hay[y0:y1, b:b + w] |= op


def de_suelta(idx, ficha):
    """Una letra pintada encima de un ícono y de lo transparente que lo rodea, con dos o tres colores. Las hermanas son
    el mismo dibujo con otra letra: lo que una tapa se ve en otra. Lo que tapan todas es transparente si lo es alrededor."""
    letra, hermanas = ficha.suelta
    H = np.stack([pixeles(c) for c in hermanas] or [idx])
    antes, dudas = idx.copy(), []
    for bx, by, bw, bh in [b for z in ficha.zonas for b in z.busca]:
        for y in range(by, by + bh):
            for x in range(bx, bx + bw):
                if not letra:
                    idx[y, x] = emp.TRANSPARENTE
                elif antes[y, x] in letra and (H[:, y, x] != antes[y, x]).any():
                    v = H[:, y, x][~np.isin(H[:, y, x], letra)]
                    if len(v):
                        idx[y, x] = np.bincount(v).argmax()
                    else:
                        dudas.append((y, x))
    for y, x in dudas:
        cerca = idx[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2]
        if (cerca == emp.TRANSPARENTE).sum() * 2 > cerca.size:
            idx[y, x] = emp.TRANSPARENTE


def suma_caja(a, r):
    """Suma en ventanas de (2r+1)²."""
    p = np.pad(a, [(r + 1, r), (r + 1, r)] + [(0, 0)] * (a.ndim - 2)).cumsum(0).cumsum(1)
    k = 2 * r + 1
    return p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]


def de_donantes(idx, falta, ficha, fichas, azar):
    """Rellena desde imágenes que comparten el fondo, sólo donde alrededor coinciden. Cambia idx y falta."""
    h, w = idx.shape
    mejor, valor = np.full((h, w), np.inf, np.float32), np.zeros((h, w), np.uint8)
    propio = color(idx, ficha.archivo)
    limite = 999 if "seguro" in ficha.op else ficha.op.get("parecido", 14)
    for clave, dx, dy, modo in ficha.donantes:
        d = pixeles(clave)
        if clave not in _mascaras:              # un donante sirve a varias imágenes
            _mascaras[clave] = mascara(d, fichas[clave])[0] if clave in fichas else np.zeros(d.shape, bool)
            for ex, ey, ew, eh in fichas[clave].evita if clave in fichas else ():
                _mascaras[clave][ey:ey + eh, ex:ex + ew] = True
        md = _mascaras[clave]
        # lleva el donante a las coordenadas de esta imagen: idx[y, x] <-> d[y + dy, x + dx]
        e, me = np.zeros((h, w), np.uint8), np.ones((h, w), bool)
        y0, y1 = max(0, -dy), min(h, d.shape[0] - dy)
        x0, x1 = max(0, -dx), min(w, d.shape[1] - dx)
        e[y0:y1, x0:x1] = d[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
        me[y0:y1, x0:x1] = md[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
        ambos = ~me & ~falta
        if modo == "color":                     # otra paleta y pocos píxeles: el color más parecido, con algo de grano
            usados = np.unique(idx[ambos])
            meta = tabla_color(clave.split()[0])[e] + azar.normal(0, 7, (h, w, 1))
            zona = falta & ~me
            dist = ((meta[zona][:, None] - tabla_color(ficha.archivo)[usados][None]) ** 2).sum(2)
            e[zona] = usados[dist.argmin(1)]
        elif modo == "lut":                     # otra paleta: a cada índice, el que más veces le corresponde
            junta = np.bincount(e[ambos].astype(np.int32) * 256 + idx[ambos], minlength=65536).reshape(256, 256)
            me |= (junta.sum(1) < 4)[e]         # color casi sin muestras: no se sabe a cuál corresponde
            e = junta.argmax(1).astype(np.uint8)[e]
        dif = np.abs(color(e, ficha.archivo) - propio).sum(2) * ambos
        cuantos = suma_caja(ambos.astype(np.float32), 4)
        err = np.where(cuantos >= 8, suma_caja(dif, 4) / np.maximum(cuantos, 1), np.inf)
        # una raya del donante (borde de un botón) puede quedar casi toda tapada por las letras: con que asome, no vale
        err[suma_caja((dif > 45).astype(np.int32), 6) > 0] = np.inf
        if "seguro" in ficha.op:                # se sabe que es el mismo fondo: vale aunque alrededor no se pueda ver
            err = np.minimum(err, 900)
        elif all(z.tipo == "oscura" for z in ficha.zonas):
            err[dilatar(color(e, ficha.archivo)[..., 0] < 110, 2)] = np.inf
        usar = falta & ~me & (err < limite) & (err < mejor)
        mejor[usar], valor[usar] = err[usar], e[usar]
    listo = falta & np.isfinite(mejor)
    idx[listo] = valor[listo]
    falta &= ~listo


def de_plano(idx, zonas):
    """Pergaminos de la barra: el centro es de un solo color, así que alcanza con el valor más repetido."""
    for z in zonas:
        c = idx[z.y:z.y + z.h, z.x:z.x + z.w]
        c[:] = np.bincount(c.ravel()).argmax()


def difuso(F, conocido, sx, sy):
    """Promedio gaussiano de los píxeles conocidos: el color general del fondo, sin el grano."""
    def pasa(a, s, eje):
        if s <= 0:
            return a
        r = int(3 * s + 1)
        k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s))
        sal = np.zeros_like(a)
        n = a.shape[eje]
        for i, v in zip(range(-r, r + 1), k):
            if abs(i) >= n:
                continue
            d, o = [slice(None)] * a.ndim, [slice(None)] * a.ndim
            d[eje], o[eje] = slice(max(-i, 0), n - max(i, 0)), slice(max(i, 0), n + min(i, 0))
            sal[tuple(d)] += v * a[tuple(o)]
        return sal
    c = conocido[..., None].astype(np.float32)
    junto, base = np.concatenate([F * c, c], 2), None
    for k in (12, 4, 2, 1):                       # de lo general a lo fino: en huecos grandes manda lo general
        g = pasa(pasa(junto, sx * k, 1), sy * k if sy >= 1 else sy, 0)     # suavey < 1: no mezclar renglones
        peso, media = g[..., -1:], g[..., :-1] / np.maximum(g[..., -1:], 1e-6)
        if base is None:
            base = np.where(peso > 1e-4, media, F[conocido].mean(0) if conocido.any() else 0)
        else:
            a = np.clip(peso / (peso.max() * .12), 0, 1)
            base = a * media + (1 - a) * base
    return base


class Lienzo:
    """Imágenes gemelas apiladas (se rellenan todas copiando de los mismos lugares) y lo que hace falta tapar."""

    def __init__(self, imagenes, tablas, falta, op, evita, plantas=None):
        # lo que falta es suelo: las plantas no se copian ni cuentan como vecinas
        self.ajeno = np.zeros_like(falta) if plantas is None else dilatar(plantas, 1)
        self.imagenes, self.tablas, self.falta, self.op = imagenes, tablas, falta, op
        self.vedado = falta | self.ajeno             # de donde no se copia nunca: letras y rectángulos `evita:`
        for x, y, w, h in evita:
            self.vedado[y:y + h, x:x + w] = True
        self.F = np.concatenate([t[i] for i, t in zip(imagenes, tablas)], 2).astype(np.float32)
        if "mota" in op:                        # manchitas más oscuras que su renglón: repetidas parecen restos de letra
            self.vedado |= mas_oscuro(self.F[..., 0]) > op["mota"]
        ys, xs = np.nonzero(falta)
        m = 110                                 # el tono general sólo hace falta cerca de las letras
        a, b, c, d = max(ys.min() - m, 0), ys.max() + m, max(xs.min() - m, 0), xs.max() + m
        self.base = np.zeros_like(self.F)
        self.base[a:b, c:d] = difuso(self.F[a:b, c:d], ~(falta | self.ajeno)[a:b, c:d], op.get("suavex", 5), op.get("suavey", 5))
        self.suave = "suavex" in op
        if self.suave:
            self.F -= self.base
            self.vedado |= (np.abs(self.F[..., ::3]) > op.get("pico", 1e9)).any(2)      # manchas que no son grano
            self.usados = [np.unique(i[a:b, c:d][~falta[a:b, c:d]]) for i in imagenes]

    def poner(self, v, u, sy, sx):
        """Copia el píxel (sy, sx) en (v, u) en todas las gemelas."""
        self.F[v, u] = self.F[sy, sx]
        for n, (g, t) in enumerate(zip(self.imagenes, self.tablas)):
            if self.suave:
                meta = (self.base[v, u] + self.F[sy, sx])[3 * n:3 * n + 3]
                g[v, u] = self.usados[n][((t[self.usados[n]] - meta) ** 2).sum(1).argmin()]
            else:
                g[v, u] = g[sy, sx]
        self.falta[v, u] = False


def repartir(falta, zonas):
    """A qué zona pertenece cada píxel que falta: la que tenga el rectángulo de búsqueda más cerca."""
    ys, xs = np.nonzero(falta)
    cual, menor = np.zeros(len(ys), np.int32), np.full(len(ys), 1 << 20, np.int32)
    for n, z in enumerate(zonas):
        for x, y, w, h in z.busca:
            d = np.maximum(np.maximum(x - xs, xs - x - w + 1), 0) + np.maximum(np.maximum(y - ys, ys - y - h + 1), 0)
            cual[d < menor], menor = n, np.minimum(d, menor)
    m = np.full(falta.shape, -1, np.int32)
    m[ys, xs] = cual
    return m


def de_parches(L, zona, fuentes, banda, mios, azar):
    """Completa lo que falta dentro de `zona` copiando parches de los rectángulos `fuentes`: (x, y, ancho, alto, y0).
    Cada parche sale de un renglón que está a la misma altura de su y0 que el hueco del suyo (el de la primera
    fuente), con `banda` renglones de tolerancia: así un botón se rellena con otro sin torcer el bisel. Empieza por los huecos
    con más vecinos conocidos. Con suavex/suavey el tono se interpola de lo que rodea al hueco y del parche se copia
    sólo el grano; sirve para degradados (hojas de espada, cielo), donde un parche entero se notaría."""
    r = int(L.op.get("parche", 9)) // 2
    lado, tono = 2 * r + 1, L.op.get("tono", 1)
    H, W, C = L.F.shape
    permitido, renglon = np.zeros((H, W), bool), np.zeros((H, W), np.int32)
    for x, y, w, h, y0 in fuentes[::-1]:
        en = (slice(max(y, 0), max(y + h, 0)), slice(max(x, 0), max(x + w, 0)))
        permitido[en] = True
        renglon[en] = np.arange(H)[en[0]][:, None] - y0
    libres = suma_caja((~permitido | L.vedado).astype(np.int32), r) == 0
    libres[:r] = libres[H - r:] = False
    libres[:, :r] = libres[:, W - r:] = False
    cy, cx = np.nonzero(libres)
    if not len(cy):
        return False
    orden = np.argsort(renglon[cy, cx], kind="stable")
    cy, cx = cy[orden], cx[orden]
    if len(cy) > 9000:
        s = np.sort(azar.permutation(len(cy))[:9000])
        cy, cx = cy[s], cx[s]
    P = np.lib.stride_tricks.sliding_window_view(L.F, (lado, lado), (0, 1))[cy - r, cx - r].reshape(len(cy), -1)
    alturas = renglon[cy, cx]
    P2, B = P * P, L.base[cy, cx]               # B: tono general en cada lugar de donde se puede copiar
    peso = np.exp(-((np.arange(lado) - r) ** 2) / (2 * (r * .8) ** 2))
    peso = np.broadcast_to((peso[:, None] * peso[None])[None], (C, lado, lado)).astype(np.float32)
    x, y, w, h = zona
    # ventana con borde: así los parches no se salen
    F = np.zeros((h + 2 * r, w + 2 * r, C), np.float32)
    conocido = np.zeros(F.shape[:2], bool)
    a0, a1, b0, b1 = max(y - r, 0), min(y + h + r, H), max(x - r, 0), min(x + w + r, W)
    en = (slice(a0 - y + r, a1 - y + r), slice(b0 - x + r, b1 - x + r))
    F[en], conocido[en] = L.F[a0:a1, b0:b1], ~(L.falta | L.ajeno)[a0:a1, b0:b1]
    hueco = L.falta[y:y + h, x:x + w] & mios[y:y + h, x:x + w]
    vecinos = suma_caja(conocido.astype(np.int32), r)[r:-r, r:-r]
    while hueco.any():
        a, b = divmod(int(np.where(hueco, vecinos, -1).argmax()), w)
        k = conocido[a:a + lado, b:b + lado]
        t = F[a:a + lado, b:b + lado].transpose(2, 0, 1).reshape(-1)
        kp = (peso * k).reshape(-1)
        sel = slice(None)
        if banda < 900:
            for m in (banda, banda + 2, banda + 4):     # si en esos renglones casi no hay de dónde copiar, se abre
                lo, hi = np.searchsorted(alturas, [y + a - fuentes[0][4] - m, y + a - fuentes[0][4] + m + 1])
                if hi - lo >= 12:
                    sel = slice(int(lo), int(hi))
                    break
        costo = P2[sel] @ kp - 2 * (P[sel] @ (kp * t)) + float((kp * t * t).sum())
        if tono:                                # que no se vaya aclarando u oscureciendo parche a parche
            costo += tono * lado * ((B[sel] - L.base[y + a, x + b]) ** 2).sum(1)
        n = min(5, len(costo))
        mejores = np.argpartition(costo, n - 1)[:n]
        mejores = mejores[costo[mejores] <= max(costo[mejores].min(), 0) * 1.1 + 1e-3]
        q = int(np.sort(mejores)[azar.integers(len(mejores))]) + (sel.start or 0)
        for j in range(max(-r, -a), min(r + 1, h - a)):
            for i in range(max(-r, -b), min(r + 1, w - b)):
                if hueco[a + j, b + i]:
                    hueco[a + j, b + i] = False
                    L.poner(y + a + j, x + b + i, cy[q] + j, cx[q] + i)
                    conocido[a + j + r, b + i + r] = True
                    F[a + j + r, b + i + r] = L.F[y + a + j, x + b + i]
                    vecinos[max(a + j - r, 0):a + j + r + 1, max(b + i - r, 0):b + i + r + 1] += 1
    return True


# ---------------------------------------------------------------- una imagen (o un grupo de gemelas)

OSCURAS = ("oscura", "marron", "grabada")


def medir(idx, ficha, z, nuc):
    """Alto de la letra original, dónde está, y cuántas veces aparece cada color en su cara, su luz y su sombra."""
    ys, xs = np.nonzero(nuc)
    if not len(ys):
        return dict(alto=0, caja=(0, 0, 0, 0), cara=[], luz=[], sombra=[], borde=0)
    lum = color(idx, ficha.archivo)[..., 0]
    fondo = dilatar(nuc, 6) & ~dilatar(nuc, 4)
    base = lum[fondo].mean() if fondo.any() else lum.mean()
    ruido = lum[fondo].std() if fondo.any() else 0

    def cuenta(m):
        v, n = np.unique(idx[m], return_counts=True)
        return [[int(a), int(b)] for a, b in zip(v, n)]
    # el borde de la letra está suavizado: la tinta es lo más oscuro (o lo más amarillo)
    r = rasgo(np.frombuffer(paleta(ficha.archivo), np.uint8).reshape(256, 3).astype(np.float32)[idx], z.tipo)
    cara = nuc & (r >= np.percentile(r[nuc], {"marron": 85, "dorada": 75, "cartel": 75}.get(z.tipo, 67)))
    borde, lejos = dilatar(nuc, 1, 1, 1) & ~nuc, dilatar(nuc, 1, 2, 2) & ~nuc
    if ficha.suelta:
        borde, lejos = borde & (idx != emp.TRANSPARENTE), borde & (idx != emp.TRANSPARENTE)
    luz = borde & (lum > base + ruido)
    sombra = lejos & (lum < base - ruido) if z.tipo not in OSCURAS else np.zeros_like(nuc)
    renglones = z.texto.count(" / ") + 1
    primera = ys < ys.min() + (ys.max() - ys.min() + 1) / renglones     # la primera letra es siempre mayúscula
    et, tam = componentes(nuc)
    e = et[ys[primera], xs[primera]][np.argsort(xs[primera], kind="stable")]
    e = next((k for k in e if tam[k] >= 8), e[0])
    yy = np.nonzero((et == e).any(1))[0]
    return dict(alto=int(yy.max() - yy.min() + 1), cara=cuenta(cara), luz=cuenta(luz), sombra=cuenta(sombra),
                borde=int(borde.sum()), caja=(int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)))


def cortada(idx, ficha, z, nuc):
    """Por qué lados la letra sigue más allá del rectángulo de búsqueda (para corregir zonas.txt)."""
    r = rasgo(np.frombuffer(paleta(ficha.archivo), np.uint8).reshape(256, 3).astype(np.float32)[idx], z.tipo)
    fuera = np.pad((r >= (z.op["umbral"] if z.tipo in ("dorada", "cartel", "grabada") else 255 - z.op["umbral"])), 1)
    for x, y, w, h in z.busca:
        fuera[y + 1:y + h + 1, x + 1:x + w + 1] = False
    x, y = min(b[0] for b in z.busca), min(b[1] for b in z.busca)
    w, h = max(b[0] + b[2] for b in z.busca) - x, max(b[1] + b[3] for b in z.busca) - y
    n = np.pad(nuc, 1)
    x, y = x + 1, y + 1
    lados = dict(arriba=n[y, x:x + w] & fuera[y - 1, x:x + w], abajo=n[y + h - 1, x:x + w] & fuera[y + h, x:x + w],
                 izquierda=n[y:y + h, x] & fuera[y:y + h, x - 1], derecha=n[y:y + h, x + w - 1] & fuera[y:y + h, x + w])
    return " ".join(k for k, v in lados.items() if v.any())


def hacer_grupo(claves):
    fichas = leer_zonas()
    F = [fichas[c] for c in claves]
    originales = [pixeles(c) for c in claves]
    idx = [o.copy() for o in originales]
    azar = np.random.default_rng(zlib.crc32(claves[0].encode()))
    mas = [mascara(i, f) for i, f in zip(idx, F)]
    falta = np.logical_or.reduce([m for m, _ in mas])
    marca = falta.copy()
    if F[0].op.get("plano") or F[0].suelta:
        for i, f in zip(idx, F):
            de_suelta(i, f) if f.suelta else de_plano(i, f.zonas)
        marca = np.logical_or.reduce([i != o for i, o in zip(idx, originales)])
        falta[:] = False
    if any(f.donantes for f in F):
        quedo = np.zeros_like(falta)
        for i, f in zip(idx, F):
            fa = falta.copy()
            de_donantes(i, fa, f, fichas, azar)
            quedo |= fa
        falta &= quedo
    plantas = None
    if F[0].losetas:
        plantas = de_losetas(idx[0], falta, F[0])
    for i, f in zip(idx, F):
        for clave, dx, dy, x, y, w, h in f.copias:
            i[y:y + h, x:x + w] = pixeles(clave)[y + dy:y + dy + h, x + dx:x + dx + w]
            marca[y:y + h, x:x + w] = True
            falta[y:y + h, x:x + w] = False
    quedan = int(falta.sum())
    avisos = []
    alto, prestado = falta.shape[0], []
    if F[0].presta and falta.any():             # se agrega debajo de la imagen mientras se rellena
        c, x, y, w, h = F[0].presta
        t = pixeles(c)[y:y + h, x:x + w]
        ancho = max(w, falta.shape[1])
        def pegar(a, b, v):
            s = np.full((alto + h, ancho), v, a.dtype)
            s[:alto, :a.shape[1]], s[alto:, :w] = a, b
            return s
        idx = [pegar(i, t, 0) for i in idx]
        falta = pegar(falta, np.zeros_like(t, bool), True)
        prestado = [(0, alto, w, h, 0)]
    if falta[:alto].any():
        L = Lienzo(idx, [tabla_color(f.archivo) for f in F], falta, F[0].op, F[0].evita, plantas)
        de_quien = repartir(falta, F[0].zonas)
        for nz, z in enumerate(F[0].zonas):
            op = F[0].op
            mx, my, banda = (*(z.margen or (op.get("margenx", 60), op.get("margeny", 14))), op.get("banda", 999))[:3]
            mx, my = int(mx), int(my)
            fuentes = [(x - mx, y - my, w + 2 * mx, h + 2 * my, z.y) for x, y, w, h in [(z.x, z.y, z.w, z.h), *z.busca]]
            fuentes += [(*f, f[1]) for f in z.fuentes] + prestado
            # los botones iguales de la misma imagen sirven unos para otros
            fuentes += [(o.x - mx, o.y - my, o.w + 2 * mx, o.h + 2 * my, o.y) for o in F[0].zonas
                        if o is not z and (o.w, o.h) == (z.w, z.h)]
            for bx, by, bw, bh in z.busca:      # la sombra puede salirse del rectángulo
                x0, y0 = max(bx - 6, 0), max(by - 6, 0)
                x1, y1 = min(bx + bw + 8, originales[0].shape[1]), min(by + bh + 8, alto)
                mios = de_quien == nz
                if (falta & mios)[y0:y1, x0:x1].any() and \
                        not de_parches(L, (x0, y0, x1 - x0, y1 - y0), fuentes, int(banda), mios, azar):
                    avisos.append(f"{claves[0]}: no hay de dónde copiar para «{z.texto}»")
    if prestado:
        idx = [i[:alto, :o.shape[1]].copy() for i, o in zip(idx, originales)]
        falta = falta[:alto, :originales[0].shape[1]]
    if falta.any():
        avisos.append(f"{claves[0]}: quedaron {int(falta.sum())} píxeles sin rellenar")
    filas = []
    for c, f, o, i, (_, nucs) in zip(claves, F, originales, idx, mas):
        assert (o[~marca] == i[~marca]).all(), c + ": cambió fuera de las letras"
        h, w = i.shape
        opaca = emp.es_opaca(f.archivo, w, h)
        assert opaca or f.suelta or ((o == emp.TRANSPARENTE) == (i == emp.TRANSPARENTE)).all(), c + ": cambió la transparencia"
        assert set(np.unique(i)) <= set(np.unique(o)) or f.donantes or f.suelta or f.losetas or f.presta or f.copias, c + ": apareció un color nuevo"
        assert not (o < 0xF8).all() or (i < 0xF8).all(), c + ": apareció un código de compresión"
        emp.escribir_png(emp.png_de(f.archivo, f.imagen), w, h, i.tobytes(), paleta(f.archivo),
                         not opaca and bool((i == emp.TRANSPARENTE).any()))
        for z, n in zip(f.zonas, nucs):
            if z.texto == "-":                  # resto de otro texto: se borra pero no va a la tabla
                continue
            m = medir(o, f, z, n)
            if not m["alto"]:
                avisos.append(f"{c}: no encontré letras para «{z.texto}»")
            elif not f.op.get("plano") and not f.suelta and cortada(o, f, z, n):
                avisos.append(f"{c}: «{z.texto}» toca el borde de su rectángulo ({cortada(o, f, z, n)})")
            filas.append((c, z.texto, m))
    return claves, filas, avisos, int(marca.sum()), quedan


def huella(grupo, fichas):
    """Cambia si cambia algo de lo que depende el resultado: así `hacer` rehace sólo lo necesario."""
    def ver(c):
        f = fichas[c]
        return repr((c, [vars(z) for z in f.zonas], f.donantes, f.junto, f.op, f.evita, f.losetas, f.plantas, f.presta, f.fijo, f.sombreadas) + ((f.suelta,) if f.suelta else ()) + tuple(f.copias))
    d = [c for g in grupo for c, *_ in fichas[g].donantes if c in fichas]
    t = "".join(map(ver, [*grupo, *d])) + pathlib.Path(__file__).read_text(encoding="utf-8").split("# ---- fin")[0]
    return "%08x" % zlib.crc32(t.encode())


def grupos(fichas, filtros):
    """Junta las gemelas con su principal; el resto va de a una."""
    g = {}
    for c, f in fichas.items():
        g.setdefault(f.junto or c, [])
    for c, f in fichas.items():
        g[f.junto or c].append(c)
    res = [[k] + [c for c in v if c != k] for k, v in g.items()]
    return [r for r in res if not filtros or any(q in c for q in filtros for c in r)]


# ---- fin de lo que decide el resultado

def orden_hacer(filtros, todo=False):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    fichas = leer_zonas()
    previo = json.loads(MEMORIA.read_text(encoding="utf-8")) if MEMORIA.exists() and not todo else {}
    gs, pedidos, sin_cambios = grupos(fichas, filtros), [], 0
    for g in gs:
        h = huella(g, fichas)
        if previo.get(g[0], {}).get("huella") == h and \
                all(emp.png_de(fichas[c].archivo, fichas[c].imagen).exists() for c in g):
            sin_cambios += 1
        else:
            pedidos.append((g, h))
    with ProcessPoolExecutor(PROCESOS) as ex:
        espera = {ex.submit(hacer_grupo, g): h for g, h in pedidos}
        for fut in as_completed(espera):
            claves, filas, avisos, n, q = fut.result()
            print(f"{claves[0]}{' +%d' % (len(claves) - 1) if len(claves) > 1 else ''}: {n} píxeles de letra, "
                  f"{q} por parches", *("    AVISO " + a for a in avisos), sep="\n", flush=True)
            previo[claves[0]] = dict(huella=espera[fut], filas=filas)
            escribir_memoria(previo)
    completas = grupos(fichas, [])
    if all(g[0] in previo for g in completas):
        medidas = {}
        for g in completas:
            for c, t, m in previo[g[0]]["filas"]:
                medidas.setdefault(c, []).append((t, m))
        escribir_csv(fichas, medidas)
    print(f"{len(pedidos)} grupos rehechos, {sin_cambios} sin cambios; {sum(map(len, gs))} imágenes")


def escribir_memoria(m):
    emp.escribir(MEMORIA, json.dumps(m, ensure_ascii=False).encode())


def estilo(f, z):
    """Qué textos comparten letra y colores: se miden juntos, porque uno solo tiene pocos píxeles."""
    carpeta, nombre = f.archivo.split("/")
    if carpeta == "IMAGE":                      # cada lámina con su paleta
        return f.archivo
    if carpeta != "RESOURCE":
        return "carteles de escenarios"
    if nombre == "I_BUTTON.RES":
        for patron in ("MENU", "SCROLL-B", "SCROLL", "F-", r".*-[UD]$"):
            if re.match(patron, f.imagen):
                return nombre + patron
    if f.imagen.startswith("SWRD"):
        return "espadas apagadas" if f.imagen.endswith("C") else "espadas"
    if re.match("[SM]PG-", f.imagen):
        return "partida nueva"
    if nombre in ("I_IF.RES", "I_MENU.RES"):
        return nombre + f.imagen.split("-")[0]
    return nombre + z.tipo


def colores(fichas, medidas):
    """{estilo: (cara, luz, sombra)}: el índice más repetido, o "" si no se distingue del fondo."""
    junta = {}
    for c, f in fichas.items():
        for z, (_, m) in zip([z for z in f.zonas if z.texto != "-"], medidas[c]):
            e = junta.setdefault(estilo(f, z), dict(cara={}, luz={}, sombra={}, borde=0))
            e["borde"] += m["borde"]
            for k in ("cara", "luz", "sombra"):
                for v, n in m[k]:
                    e[k][v] = e[k].get(v, 0) + n
    res = {}
    for k, e in junta.items():
        def comun(q):
            return max(sorted(e[q]), key=e[q].get) if sum(e[q].values()) >= .15 * e["borde"] and e[q] else ""
        res[k] = max(sorted(e["cara"]), key=e["cara"].get), comun("luz"), comun("sombra")
    return res


def escribir_csv(fichas, medidas):
    tonos = colores(fichas, medidas)
    with open(CSV, "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow("recurso imagen texto x y ancho alto alineacion alto_letra letras_x letras_y letras_ancho "
                   "letras_alto cara luz sombra".split())
        for c, f in fichas.items():
            for z, (t, m) in zip([z for z in f.zonas if z.texto != "-"], medidas[c]):
                w.writerow([f.archivo, f.imagen, z.texto, z.x, z.y, z.w, z.h, z.alin, m["alto"], *m["caja"],
                            *tonos[estilo(f, z)]])


# ---------------------------------------------------------------- láminas (con Pillow)

def abrir_png(ruta):
    from PIL import Image
    return Image.open(ruta).convert("RGB")


def original_pil(clave):
    from PIL import Image
    w, h, pix, _ = emp.leer_imagen(bloque(clave))
    im = Image.frombytes("P", (w, h), pix)
    im.putpalette(paleta(clave.split()[0]))
    return im.convert("RGB")


def orden_laminas(carpeta, filtros, zoom=3, maximo=1500):
    """Recortes de cada zona, el original arriba y la limpia abajo, en láminas de hasta `maximo` px de lado."""
    from PIL import Image, ImageDraw
    carpeta = pathlib.Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("*.png") if not filtros else []:
        viejo.unlink()
    fichas = leer_zonas()
    por_archivo = {}
    for c, f in fichas.items():
        if not filtros or any(q in c for q in filtros):
            por_archivo.setdefault(f.archivo.split("/")[0] if f.archivo[0] in "SI" else
                                   f.archivo.split("/")[1][:-4], []).append(f)
    hechas = 0
    for nombre, fs in por_archivo.items():
        hoja, n, x, y, alto = None, 0, 0, 0, 0
        for f in fs:
            o, l = original_pil(f.clave), abrir_png(emp.png_de(f.archivo, f.imagen))
            if o.width * zoom <= maximo // 2 and o.height * zoom <= maximo // 2 - 20:
                cajas = [(0, 0, o.width, o.height)]
            else:                               # junta las zonas vecinas en recortes que entren
                cajas = []
                for z in sorted(f.zonas, key=lambda z: (z.y // 40, z.x)):
                    c = [max(min(b[0] for b in z.busca) - 10, 0), max(min(b[1] for b in z.busca) - 10, 0),
                         min(max(b[0] + b[2] for b in z.busca) + 10, o.width),
                         min(max(b[1] + b[3] for b in z.busca) + 10, o.height)]
                    for k in cajas:
                        u = [min(k[0], c[0]), min(k[1], c[1]), max(k[2], c[2]), max(k[3], c[3])]
                        if u[2] - u[0] <= maximo // zoom and u[3] - u[1] <= 110:
                            k[:] = u
                            break
                    else:
                        cajas.append(c)
            for c in cajas:
                w, h = (c[2] - c[0]) * zoom, (c[3] - c[1]) * zoom
                th = 2 * h + 18
                if hoja and x + w > maximo:
                    x, y, alto = 0, y + alto, 0
                if not hoja or y + th > maximo:
                    if hoja:
                        hoja.crop((0, 0, maximo, y + alto)).save(carpeta / f"{nombre}-{n:02d}.png")
                        hechas += 1
                    n, hoja, x, y, alto = n + 1, Image.new("RGB", (maximo, maximo), (90, 0, 90)), 0, 0, 0
                    lapiz = ImageDraw.Draw(hoja)
                lapiz.text((x + 2, y), (f.imagen or f.archivo.split("/")[1]) + " %d,%d" % (c[0], c[1]), fill=(255, 255, 0))
                for k, im in enumerate((o, l)):
                    hoja.paste(im.crop(c).resize((w, h), 0), (x, y + 12 + k * (h + 3)))
                x += w + 6
                alto = max(alto, th)
        if hoja:
            hoja.crop((0, 0, maximo, y + alto)).save(carpeta / f"{nombre}-{n:02d}.png")
            hechas += 1
    print(hechas, "láminas en", carpeta)


def orden_rectangulos(carpeta):
    from PIL import ImageDraw
    carpeta = pathlib.Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    fichas = leer_zonas()
    for c, f in fichas.items():
        im = original_pil(c)
        zoom = 3 if im.width < 200 else 2 if im.width <= 400 else 1
        im = im.resize((im.width * zoom, im.height * zoom), 0)
        d = ImageDraw.Draw(im)
        for z in f.zonas:
            d.rectangle((z.x * zoom, z.y * zoom, (z.x + z.w) * zoom - 1, (z.y + z.h) * zoom - 1), outline=(255, 0, 0))
        im.save(carpeta / (re.sub(r"\W+", "_", c.split("/")[1]) + ".png"))
    print(len(fichas), "imágenes en", carpeta)


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("hacer", "laminas", "rectangulos") or (a[0] != "hacer" and len(a) < 2):
        print(__doc__)
        return 1
    if a[0] == "laminas":
        return orden_laminas(a[1], a[2:])
    if a[0] == "rectangulos":
        return orden_rectangulos(a[1])
    if np is None:
        for p in RAIZ.parents:
            if (p / BLENDER).exists():
                os.environ["OPENBLAS_NUM_THREADS"] = "1"
                os.execv(p / BLENDER, [str(p / BLENDER), "-B", __file__, *a])
        raise SystemExit("falta numpy (pip install numpy) y no encontré el Python de Blender")
    return orden_hacer([x for x in a[1:] if x != "--todo"], "--todo" in a)


if __name__ == "__main__":
    sys.exit(main())
