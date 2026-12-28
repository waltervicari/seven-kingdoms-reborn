#!/usr/bin/env python3
# empaquetar.py - rearma los archivos de imágenes del juego con los fondos limpios que estén activos.
# Python 3 estándar, sin bibliotecas. Licencia: GPL-2.0-or-later (misma que el juego).
"""
Cada archivo se arma siempre desde cero: el ORIGINAL (se lee de git, etiqueta original-2.15.7) más las
imágenes limpias de arte/interfaz/limpias/ que figuren en alguna lista de arte/interfaz/activas/*.lista.
Una lista por tarea; una línea por imagen:

    RESOURCE/I_IF.RES SWRD-1        imagen de un .RES con índice    -> limpias/I_IF/SWRD-1.png
    SCENARIO/C&D.SCP                archivo de una sola imagen      -> limpias/SCENARIO/C&D.png
    # comentario

Si dos ramas tocan el mismo .RES, el conflicto se resuelve quedándose con cualquiera de los dos
y corriendo de nuevo `empaquetar.py rearmar`: el resultado sólo depende de las listas y los PNG.

Uso:
  empaquetar.py listar                         qué imágenes limpias hay y cuáles están activas
  empaquetar.py rearmar [--destino CARPETA]    escribe en juego/data (o en otra copia de los datos)
                [--todo]                       activa todas las limpias, sin mirar las listas (para pruebas)
                [--tarea I-06 ...]             usa sólo esas listas
  empaquetar.py comprobar                      sin nada activo da el original byte por byte; con todo activo
                                               sólo cambian esas imágenes; juego/data coincide con las listas
"""
import argparse
import os
import pathlib
import struct
import subprocess
import sys
import zlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = "original-2.15.7"
DATOS = RAIZ / "juego" / "data"
ARTE = RAIZ / "arte" / "interfaz"
LIMPIAS = ARTE / "limpias"
ACTIVAS = ARTE / "activas"
TRANSPARENTE = 255
SOBRE_TRANSPARENTE = {"RESOURCE/I_SPICT.RES", "RESOURCE/I_ICON.RES"}    # la letra se sale del dibujo: ahí queda transparente
SUELTAS = {"SCENARIO": ".SCP", "SCENARI2": ".SCP", "IMAGE": ".ICN"}   # carpeta -> extensión


class ErrorEmpaque(Exception):
    pass


# ---------------------------------------------------------------- formatos del juego

def original(archivo):
    """Bytes del archivo en la versión original, leídos de git. `archivo`: relativo a juego/data."""
    r = subprocess.run(["git", "show", f"{BASE}:juego/data/{archivo}"], cwd=RAIZ, capture_output=True)
    if r.returncode:
        raise ErrorEmpaque(f"{archivo} no está en {BASE}: {r.stderr.decode().strip()}")
    return r.stdout


class Indexado:
    """.RES con índice (ResourceIdx, src/ORESX.cpp): u16 n; (n+1) x {char nombre[9]; u32 posición}; datos.
    Los 9 bytes del nombre se guardan tal cual: después del cero final puede haber restos que hay que conservar."""

    def __init__(self, d):
        n = struct.unpack_from("<H", d, 0)[0]
        cab = 2 + 13 * (n + 1)
        if not n or cab > len(d):
            raise ErrorEmpaque("no es un .RES con índice")
        self.crudos = [d[2 + 13 * i:11 + 13 * i] for i in range(n + 1)]
        pos = [struct.unpack_from("<I", d, 11 + 13 * i)[0] for i in range(n + 1)]
        if pos[0] != cab or pos[-1] != len(d) or pos != sorted(pos):
            raise ErrorEmpaque("no es un .RES con índice")
        self.nombres = [c.split(b"\0")[0].decode("latin-1").rstrip() for c in self.crudos[:n]]
        self.datos = [d[pos[i]:pos[i + 1]] for i in range(n)]

    def armar(self):
        p = 2 + 13 * len(self.crudos)
        sal = [struct.pack("<H", len(self.datos))]
        for nombre, bloque in zip(self.crudos, self.datos + [b""]):
            sal.append(nombre + struct.pack("<I", p))
            p += len(bloque)
        return b"".join(sal + self.datos)


def comprimir(pix):
    """RLE de transparentes (include/COLCODE.h), como lo hace tools/icnpack.c: hasta 7 seguidos, un byte
    256-n; de 8 a 255, 0xF8 y n. Las corridas siguen de un renglón al otro."""
    sal, i, n = bytearray(), 0, len(pix)
    while i < n:
        b = pix[i]
        if b < 0xF8:
            sal.append(b)
            i += 1
            continue
        if b != TRANSPARENTE:
            raise ErrorEmpaque(f"el índice {b} no se puede guardar comprimido")
        j = i
        while j < n and pix[j] == TRANSPARENTE and j - i < 255:
            j += 1
        k = j - i
        sal += bytes((256 - k,)) if k <= 7 else bytes((0xF8, k))
        i = j
    return bytes(sal)


def descomprimir(d, total):
    sal, p = bytearray(), 0
    while len(sal) < total and p < len(d):
        b = d[p]
        p += 1
        if b < 0xF8:
            sal.append(b)
        elif b == 0xF8:
            sal += b"\xff" * d[p]
            p += 1
        else:
            sal += b"\xff" * (256 - b)
    return bytes(sal) if len(sal) == total and p == len(d) else None


def leer_imagen(b):
    """Bloque del juego -> (ancho, alto, píxeles, es_cruda). Quien dibuja sabe de antemano si está cruda."""
    if len(b) < 5:
        raise ErrorEmpaque("no es una imagen")
    w, h = struct.unpack_from("<2H", b, 0)
    if len(b) == 4 + w * h:
        return w, h, b[4:], True
    pix = descomprimir(b[4:], w * h) if 0 < w <= 2000 and 0 < h <= 2000 else None
    if pix is None:
        raise ErrorEmpaque("no es una imagen")
    return w, h, pix, False


def es_opaca(archivo, w, h):
    """Pantallas completas y fotos se dibujan sin transparencia: ahí el 255 es un color más."""
    return archivo.endswith((".ICN", ".SCP", "I_ENCYC.RES")) or (w >= 270 and h >= 200)


def poner_imagen(b, w, h, pix):
    """Reemplaza los píxeles del bloque `b` conservando tamaño y si estaba cruda o comprimida."""
    w0, h0, _, cruda = leer_imagen(b)
    if (w, h) != (w0, h0):
        raise ErrorEmpaque(f"mide {w}x{h} y el original {w0}x{h0}")
    return b[:4] + (bytes(pix) if cruda else comprimir(pix))


# ---------------------------------------------------------------- PNG indexado de 8 bits

def leer_png(ruta):
    """(ancho, alto, píxeles, paleta) de un PNG indexado de 8 bits."""
    d = pathlib.Path(ruta).read_bytes()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        raise ErrorEmpaque(f"{ruta}: no es PNG")
    p, datos, pal, cab = 8, [], b"", None
    while p < len(d):
        lar, tipo = struct.unpack_from(">I4s", d, p)
        cuerpo = d[p + 8:p + 8 + lar]
        p += 12 + lar
        if tipo == b"IHDR":
            cab = struct.unpack(">2I5B", cuerpo)
        elif tipo == b"PLTE":
            pal = cuerpo
        elif tipo == b"IDAT":
            datos.append(cuerpo)
    w, h, prof, color, _, _, entrelazado = cab
    if (prof, color, entrelazado) != (8, 3, 0):
        raise ErrorEmpaque(f"{ruta}: tiene que ser PNG indexado de 8 bits (sacado con recursos.py extraer)")
    crudo, sal, previo = zlib.decompress(b"".join(datos)), bytearray(), bytes(w)
    for y in range(h):
        f, r = crudo[y * (w + 1)], bytearray(crudo[y * (w + 1) + 1:(y + 1) * (w + 1)])
        if f:
            for x in range(w):
                a, b, c = r[x - 1] if x else 0, previo[x], previo[x - 1] if x else 0
                if f == 1:
                    q = a
                elif f == 2:
                    q = b
                elif f == 3:
                    q = (a + b) // 2
                else:
                    t = a + b - c
                    da, db, dc = abs(t - a), abs(t - b), abs(t - c)
                    q = a if da <= db and da <= dc else b if db <= dc else c
                r[x] = (r[x] + q) & 255
        sal += r
        previo = r
    return w, h, bytes(sal), pal


def escribir_png(ruta, w, h, pix, pal, transparente=False):
    """PNG indexado, siempre los mismos bytes para la misma imagen."""
    def trozo(t, c):
        return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c))
    crudo = b"".join(b"\0" + bytes(pix[y * w:(y + 1) * w]) for y in range(h))
    d = b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">2I5B", w, h, 8, 3, 0, 0, 0)) + trozo(b"PLTE", bytes(pal))
    if transparente:
        d += trozo(b"tRNS", b"\xff" * TRANSPARENTE + b"\0")
    escribir(ruta, d + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))


def escribir(ruta, d):
    """Escribe sólo si cambió, y por reemplazo: si la ruta era un enlace, no pisa el archivo enlazado."""
    ruta = pathlib.Path(ruta)
    if ruta.exists() and not ruta.is_symlink() and ruta.read_bytes() == d:
        return False
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp%d" % os.getpid())
    tmp.write_bytes(d)
    os.replace(tmp, ruta)
    return True


# ---------------------------------------------------------------- listas y armado

def png_de(archivo, imagen):
    carpeta, nombre = archivo.split("/")
    if imagen:
        return LIMPIAS / nombre.rsplit(".", 1)[0] / f"{imagen}.png"
    return LIMPIAS / carpeta / f"{nombre.rsplit('.', 1)[0]}.png"


def disponibles():
    """{archivo: [imagen, ...]} de todo lo que tiene versión limpia. Imagen "" = archivo de una sola imagen."""
    res = {}
    for carpeta in sorted(p for p in LIMPIAS.iterdir() if p.is_dir()):
        for png in sorted(carpeta.glob("*.png")):
            if carpeta.name in SUELTAS:
                res[f"{carpeta.name}/{png.stem}{SUELTAS[carpeta.name]}"] = [""]
            else:
                res.setdefault(f"RESOURCE/{carpeta.name}.RES", []).append(png.stem)
    return res


def leer_listas(tareas=None):
    """{archivo: {imagen: [listas que la activan]}}."""
    rutas = [ACTIVAS / f"{t}.lista" for t in tareas] if tareas else sorted(ACTIVAS.glob("*.lista"))
    res = {}
    for ruta in rutas:
        for i, l in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            l = l.split("#")[0].split()
            if not l:
                continue
            archivo, imagen = l[0], l[1] if len(l) > 1 else ""
            if len(l) > 2 or archivo.count("/") != 1:
                raise ErrorEmpaque(f"{ruta.name}:{i}: se espera ARCHIVO [IMAGEN]")
            if not png_de(archivo, imagen).exists():
                raise ErrorEmpaque(f"{ruta.name}:{i}: falta {png_de(archivo, imagen).relative_to(RAIZ)}")
            res.setdefault(archivo, {}).setdefault(imagen, []).append(ruta.stem)
    return res


def armar(archivo, imagenes):
    """Original de `archivo` con esas imágenes cambiadas por su versión limpia."""
    d = original(archivo)
    if not archivo.startswith("RESOURCE/"):
        if not imagenes:
            return d
        try:
            return poner_imagen(d, *leer_png(png_de(archivo, ""))[:3])
        except ErrorEmpaque as e:
            raise ErrorEmpaque(f"{archivo}: {e}")
    r = Indexado(d)
    for im in imagenes:
        if r.nombres.count(im) != 1:
            raise ErrorEmpaque(f"{archivo}: no hay una única imagen {im}")
        i = r.nombres.index(im)
        try:
            r.datos[i] = poner_imagen(r.datos[i], *leer_png(png_de(archivo, im))[:3])
        except ErrorEmpaque as e:
            raise ErrorEmpaque(f"{archivo} {im}: {e}")
    return r.armar()


# ---------------------------------------------------------------- órdenes

def orden_listar(a):
    act = leer_listas()
    for archivo, ims in disponibles().items():
        for im in ims:
            t = act.get(archivo, {}).get(im)
            print(f"{'activa ' + ','.join(t) if t else '-':14} {archivo} {im}")


def orden_rearmar(a):
    disp = disponibles()
    act = disp if a.todo else leer_listas(a.tarea)
    destino = pathlib.Path(a.destino) if a.destino else DATOS
    if not (destino / "RESOURCE").is_dir():
        raise ErrorEmpaque(f"{destino} no es una carpeta de datos del juego")
    cambiados = 0
    for archivo in sorted(set(disp) | set(act)):       # los que no tienen nada activo vuelven al original
        ims = act.get(archivo, {})
        if escribir(destino / archivo, armar(archivo, ims)):
            cambiados += 1
            print(f"{archivo}: {len(ims)} imágenes limpias")
    print(f"{cambiados} archivos escritos en {destino}, {sum(map(len, act.values()))} imágenes activas")


def orden_comprobar(a):
    disp, fallas, n = disponibles(), [], 0
    for archivo, ims in disp.items():
        d = original(archivo)
        if armar(archivo, []) != d:
            fallas.append(f"{archivo}: sin nada activo no da el original")
        nuevo = armar(archivo, ims)
        if archivo.startswith("RESOURCE/"):
            r0, r1 = Indexado(d), Indexado(nuevo)
            if r0.crudos != r1.crudos:
                fallas.append(f"{archivo}: cambió el índice")
            pares = list(zip(r0.nombres, r0.datos, r1.datos))
        else:
            pares = [("", d, nuevo)]
        for nombre, b0, b1 in pares:
            if nombre not in ims:
                if b0 != b1:
                    fallas.append(f"{archivo} {nombre}: cambió sin estar activa")
                try:                                    # el compresor tiene que dar los mismos bytes que el original
                    w, h, pix, cruda = leer_imagen(b0)
                    if not cruda and b0[4:] != comprimir(pix):
                        fallas.append(f"{archivo} {nombre}: el compresor no reproduce el original")
                except ErrorEmpaque:
                    pass
                continue
            n += 1
            (w0, h0, p0, c0), (w1, h1, p1, c1) = leer_imagen(b0), leer_imagen(b1)
            if (w0, h0, c0) != (w1, h1, c1):
                fallas.append(f"{archivo} {nombre}: cambió de tamaño o de compresión")
            distinta = any((x == TRANSPARENTE) != (y == TRANSPARENTE) for x, y in zip(p0, p1))
            if archivo in SOBRE_TRANSPARENTE:           # sólo puede crecer
                distinta = any(x == TRANSPARENTE != y for x, y in zip(p0, p1))
            if not es_opaca(archivo, w0, h0) and distinta:
                fallas.append(f"{archivo} {nombre}: cambió la transparencia")
            if p0 == p1:
                fallas.append(f"{archivo} {nombre}: la limpia es igual a la original")
    act = leer_listas()
    for archivo in disp:
        if (DATOS / archivo).read_bytes() != armar(archivo, act.get(archivo, {})):
            fallas.append(f"juego/data/{archivo} no coincide con las listas: corré `empaquetar.py rearmar`")
    print("\n".join(fallas) or f"OK: {len(disp)} archivos, {n} imágenes limpias, "
          f"{sum(map(len, act.values()))} activas")
    return bool(fallas)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="orden", required=True)
    s.add_parser("listar").set_defaults(f=orden_listar)
    r = s.add_parser("rearmar")
    r.add_argument("--destino", metavar="CARPETA")
    r.add_argument("--todo", action="store_true")
    r.add_argument("--tarea", nargs="+", metavar="I-NN")
    r.set_defaults(f=orden_rearmar)
    s.add_parser("comprobar").set_defaults(f=orden_comprobar)
    a = p.parse_args()
    try:
        return a.f(a)
    except ErrorEmpaque as e:
        print("ERROR:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
