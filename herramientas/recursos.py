#!/usr/bin/env python3
# recursos.py - lee, lista y extrae los archivos de datos de Seven Kingdoms (7kaa).
# Python 3 estándar + Pillow. Sólo lee de juego/: nunca escribe ahí.
# Licencia: GPL-2.0-or-later (misma que el juego).
"""
Uso:
  recursos.py listar  <archivo>                 qué es y qué trae adentro
  recursos.py extraer <archivo> <carpeta>       imágenes->PNG, DBF->CSV, textos->TXT, sonidos->WAV
  recursos.py lamina  <archivo> <salida.png>    hoja de contacto con nombres
  recursos.py textos  [--csv salida.csv]        inventario de textos que viven en datos/imágenes

Opciones de imagen: --paleta ARCHIVO  --nacion 0..8  --zoom N  --filtro TEXTO  --max N  --columnas N
Los PNG salen indexados (modo P) con la paleta del juego: conservan el índice de color original,
así que se pueden volver a convertir sin pérdida (salvo que se use --nacion).
Formatos: ver docs/analisis/06-idiomas-datos-y-formatos.md
"""

import argparse
import csv
import io
import math
import os
import re
import signal
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

if hasattr(Image, "Resampling"):
    VECINO = Image.Resampling.NEAREST
else:
    VECINO = Image.NEAREST
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.environ.get("SKDATA") or os.path.join(RAIZ, "juego", "data")
RECURSOS = os.path.join(DATOS, "RESOURCE")
POT = os.path.join(RAIZ, "juego", "po", "7kaa.pot")

TRANSPARENTE = 255
MUCHOS_TRANSPARENTES = 0xF8


class ErrorRecurso(Exception):
    pass


# ---------------------------------------------------------------- lectura básica

def leer(ruta):
    with open(ruta, "rb") as f:
        return f.read()


def cadena(b, cod="latin-1"):
    return b.split(b"\0")[0].decode(cod, "replace").rstrip()


def u16(d, p):
    return struct.unpack_from("<H", d, p)[0]


def u32(d, p):
    return struct.unpack_from("<I", d, p)[0]


def leer_indexado(d):
    """ResourceIdx (src/ORESX.cpp): u16 n; (n+1) x {char nombre[9]; u32 pos}; datos."""
    if len(d) < 15:
        return None
    n = u16(d, 0)
    cab = 2 + 13 * (n + 1)
    if not n or cab > len(d):
        return None
    ent = [(cadena(d[2 + 13 * i:11 + 13 * i]), u32(d, 11 + 13 * i)) for i in range(n + 1)]
    pos = [e[1] for e in ent]
    if pos[0] != cab or pos[-1] != len(d) or pos != sorted(pos):
        return None
    return [(ent[i][0], d[pos[i]:pos[i + 1]]) for i in range(n)]


def leer_simple(d):
    """Resource (src/ORES.cpp): u16 n; (n+1) x u32 pos; datos. Sin nombres."""
    if len(d) < 10:
        return None
    n = u16(d, 0)
    cab = 2 + 4 * (n + 1)
    if not n or cab > len(d):
        return None
    pos = [u32(d, 2 + 4 * i) for i in range(n + 1)]
    if pos[0] != cab or pos[-1] != len(d) or pos != sorted(pos):
        return None
    return [("%03d" % (i + 1), d[pos[i]:pos[i + 1]]) for i in range(n)]


def leer_secuencia(d):
    """ResourceDb (src/ORESDB.cpp): {u32 tamaño; datos} repetido. El índice está en un DBF aparte."""
    p, sal = 0, []
    while p < len(d):
        if p + 8 > len(d):
            return None
        t = u32(d, p)
        if t < 4 or p + 4 + t > len(d):
            return None
        sal.append((p, d[p + 4:p + 4 + t]))
        p += 4 + t
    return sal or None


class Dbf:
    """dBASE III: cabecera de 32 bytes, campos de 32, fin 0x0D, registros con 1 byte de borrado."""

    def __init__(self, d, cod="cp437"):
        if len(d) < 65 or d[0] not in (3, 0x83):
            raise ErrorRecurso("no es DBF")
        self.n, self.cab, self.tam = u32(d, 4), u16(d, 8), u16(d, 10)
        self.campos, p = [], 32
        while p + 32 <= self.cab and d[p] != 0x0D:
            self.campos.append((cadena(d[p:p + 11]), chr(d[p + 11]), d[p + 16]))
            p += 32
        if not self.campos or self.cab + self.n * self.tam > len(d) + 1:
            raise ErrorRecurso("no es DBF")
        if 1 + sum(c[2] for c in self.campos) != self.tam:
            raise ErrorRecurso("DBF con registros que no cierran")
        self.filas = []
        for i in range(self.n):
            r = d[self.cab + i * self.tam:self.cab + (i + 1) * self.tam]
            q, fila = 1, {}
            for nom, tipo, lar in self.campos:
                v = r[q:q + lar]
                q += lar
                if lar == 4 and nom.endswith("PTR"):      # desplazamiento binario, no texto
                    fila[nom] = u32(v, 0) if len(v) == 4 else 0
                else:
                    fila[nom] = v.split(b"\0")[0].decode(cod).strip()
            self.filas.append(fila)

    def csv(self, f):
        w = csv.writer(f)
        w.writerow(["registro"] + [c[0] for c in self.campos])
        for i, r in enumerate(self.filas):
            w.writerow([i + 1] + [r[c[0]] for c in self.campos])


def leer_dbf(d, nombre=""):
    """Los textos con acentos están en cp437 (RACENAME, ver Misc::dos_encoding_to_win) salvo TOWNNAME, Latin-1."""
    try:
        return Dbf(d, "latin-1" if nombre.upper() == "TOWNNAME" else "cp437")
    except (ErrorRecurso, struct.error, IndexError):
        return None


def leer_fuente(d):
    """Font (src/OFONT.cpp): 5 x u16; por carácter {i8 dy; u8 w; u8 h; u32 pos}; mapas de bits crudos."""
    if len(d) < 17:
        return None
    mw, mh, sh, a, b = struct.unpack_from("<5H", d, 0)
    if not (a < b < 256 and 0 < mw < 200 and 0 < mh < 200 and sh <= mh + 8):
        return None
    base = 10 + 7 * (b - a + 1)
    if base > len(d):
        return None
    letras = []
    for i in range(b - a + 1):
        dy, w, h, pos = struct.unpack_from("<bBBI", d, 10 + 7 * i)
        if base + pos + 4 > len(d):
            return None
        letras.append((a + i, dy, w, h, d[base + pos:base + pos + 4 + w * h]))
    return dict(ancho_max=mw, alto_max=mh, alto=sh, primero=a, ultimo=b, letras=letras)


# ---------------------------------------------------------------- imágenes

class Imagen:
    def __init__(self, nombre, w, h, pix, modo, nota=""):
        self.nombre, self.w, self.h, self.pix, self.modo, self.nota = nombre, w, h, pix, modo, nota


def descomprimir(d, w, h):
    """RLE sólo de transparentes: 0xF8 n = n pixeles; 0xF9..0xFF = 256-b pixeles; el resto literal."""
    sal, p, n = bytearray(), 4, w * h
    while len(sal) < n and p < len(d):
        b = d[p]
        p += 1
        if b < MUCHOS_TRANSPARENTES:
            sal.append(b)
        elif b == MUCHOS_TRANSPARENTES:
            if p >= len(d):
                return None
            sal += b"\xff" * d[p]
            p += 1
        else:
            sal += b"\xff" * (256 - b)
    return bytes(sal) if len(sal) == n and p == len(d) else None


def decodificar(d, nombre="", preferir_rle=False, nota=""):
    if len(d) < 5:
        return None
    w, h = u16(d, 0), u16(d, 2)
    if not (0 < w <= 2000 and 0 < h <= 2000):
        return None
    crudo = len(d) == 4 + w * h
    if crudo and not preferir_rle:
        return Imagen(nombre, w, h, d[4:], "cruda", nota)
    pix = descomprimir(d, w, h)
    if pix is not None:
        return Imagen(nombre, w, h, pix, "rle", nota)
    if crudo:
        return Imagen(nombre, w, h, d[4:], "cruda", nota)
    return None


def leer_paleta(ruta):
    """.COL y PAL_*.RES: 8 bytes de cabecera + 256 x RGB de 8 bits (si está cortado se completa con 0)."""
    d = leer(ruta)[8:8 + 768]
    return d + bytes(768 - len(d))


def paleta_de(ruta, forzada=None):
    if forzada:
        return leer_paleta(forzada), os.path.basename(forzada)
    base = os.path.splitext(ruta)[0]
    if ruta.upper().endswith(".ICN"):
        for ext in (".COL", ".col"):
            if os.path.exists(base + ext):
                return leer_paleta(base + ext), os.path.basename(base + ext)
    if os.path.basename(ruta).upper() == "I_ENCYC.RES":
        # el marco de la enciclopedia se ve con la paleta de la lámina que esté abierta
        p = os.path.join(DATOS, "ENCYC", "UNIT", "NORMAN.COL")
        return leer_paleta(p), "ENCYC/UNIT/NORMAN.COL"
    return leer_paleta(os.path.join(RECURSOS, "PAL_STD.RES")), "PAL_STD.RES"


def tabla_nacion(n):
    """Game::init_remap_table (src/OGAME.cpp): los índices 0xE0-0xE7 se cambian por el color del reino."""
    prim = [0xBC, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0, 0xB4, 0xB8, 0xBC][n]
    t = bytearray(range(256))
    for j in range(4):
        t[0xE0 + j] = prim + j
        t[0xE4 + j] = prim + 0x20 + j
    return bytes(t)


def a_pil(img, pal, nacion=None, opaca=False):
    pix = img.pix.translate(tabla_nacion(nacion)) if nacion is not None else img.pix
    im = Image.frombytes("P", (img.w, img.h), pix)
    im.putpalette(pal)
    if not opaca and TRANSPARENTE in pix:
        im.info["transparency"] = TRANSPARENTE
    return im


def es_opaca(ruta, img):
    """Pantallas completas y fotos se dibujan sin transparencia (put_large_bitmap / put_to_buf)."""
    return ruta.upper().endswith((".ICN", ".SCP")) or (img.w >= 270 and img.h >= 200)


# ---------------------------------------------------------------- nombres para archivos sin índice

def abrir_set():
    return dict(leer_indexado(leer(os.path.join(RECURSOS, "STD.SET"))))


def nombres_secuencia(ruta):
    """Busca en los DBF el nombre de cada mapa de bits: devuelve {desplazamiento: (nombre, nota)}."""
    b = os.path.splitext(os.path.basename(ruta))[0].upper()
    res = {}

    def de(dbf, ptr, nom, nota=lambda r: ""):
        for r in dbf.filas:
            if r.get(nom) and r[ptr] not in res:
                res[r[ptr]] = (re.sub(r"[^\w@&#!%+-]", "_", r[nom]), nota(r))

    def suelto(nombre):
        return leer_dbf(leer(os.path.join(RECURSOS, nombre)))

    try:
        if ruta.upper().endswith(".SPR"):
            for r in leer_dbf(abrir_set()["SFRAME"]).filas:
                if r["SPRITE"] == b and r["BITMAPPTR"] not in res:
                    res[r["BITMAPPTR"]] = (r["FILENAME"], "acc=%s dir=%s cuadro=%s dx=%s dy=%s" % (
                        r["ACTION"], r["DIR"], r["FRAME"], r["OFFSET_X"], r["OFFSET_Y"]))
            return res
        en_set = {"I_FIRM": "FBITMAP", "I_FIRMDI": "FDBITMAP", "I_WALL": "WALL", "I_TOWN": "TOWNBULD",
                  "I_SNOW": "SNOWG"}
        iconos = {"I_UNITLI": "LICON", "I_UNITGI": "GICON", "I_UNITKI": "KICON", "I_UNITSI": "SICON",
                  "I_UNITTI": "TICON", "I_UNITUI": "UICON"}
        por_terreno = {"I_HILL": "HILL", "I_TERN": "TERRAIN", "I_TERA": "TERANM", "I_PLANT": "PLANTBM",
                       "I_ROCK": "ROCKBMP"}
        if b in en_set:
            de(leer_dbf(abrir_set()[en_set[b]]), "BITMAPPTR", "FILENAME",
               lambda r: " ".join(r[k] for k in ("FIRM", "RACE", "MODE", "TYPE") if r.get(k)))
        elif b in iconos:
            de(leer_dbf(abrir_set()["UNIT"]), iconos[b] + "PTR", iconos[b] + "NAME", lambda r: r["NAME"])
        elif b == "I_RACE":
            de(leer_dbf(abrir_set()["RACE"]), "ICONPTR", "ICONNAME", lambda r: r["NAME"])
        elif b == "I_CURSOR":
            de(suelto("CURSOR.RES"), "BITMAPPTR", "FILENAME",
               lambda r: "punta=%s,%s" % (r["HOTSPOT_X"], r["HOTSPOT_Y"]))
        elif b[:-1] in por_terreno and b[-1].isdigit():
            de(suelto(por_terreno[b[:-1]] + b[-1] + ".RES"), "BITMAPPTR", "FILENAME")
    except (OSError, KeyError, AttributeError):
        pass
    return res


# ---------------------------------------------------------------- detección

def cabecera_partida(d):
    """SaveGameHeader (include/OSaveGameInfo.h): u16 tamaño del bloque; i32 class_size; SaveGameInfo."""
    if len(d) < 304 or u16(d, 0) != 302 or u32(d, 2) != 302:
        return None
    raza, color, fecha = struct.unpack_from("<bBi", d, 6 + 261 + 21)
    return dict(archivo_original=cadena(d[6:267]), jugador=cadena(d[267:288]), raza=raza, color=color,
                fecha_juliana=fecha, terreno=struct.unpack_from("<h", d, 6 + 261 + 21 + 6 + 8)[0])


class Recurso:
    """Archivo ya interpretado. tipo: indexado, simple, secuencia, dbf, fuente, paleta, imagen,
    bmp, texto, partida, crudo."""

    def __init__(self, ruta):
        self.ruta = ruta
        self.d = d = leer(ruta)
        self.nom = os.path.basename(ruta).upper()
        self.items, self.dbf, self.fuente = [], None, None
        ext = os.path.splitext(self.nom)[1]
        if self.nom.startswith("PAL_") or ext == ".COL":
            self.tipo = "paleta"
        elif ext in (".SCN", ".TUT", ".SAV"):
            self.tipo = "partida"
        elif ext == ".BMP":
            self.tipo = "bmp"
        elif ext in (".ICN", ".SCP") and decodificar(d):
            self.tipo = "imagen"
            self.items = [(os.path.splitext(self.nom)[0], d, "")]
        elif self.nom.startswith("FNT_") and leer_fuente(d):
            self.tipo, self.fuente = "fuente", leer_fuente(d)
        elif leer_dbf(d):
            self.tipo, self.dbf = "dbf", leer_dbf(d)
        elif leer_indexado(d):
            self.tipo = "indexado"
            self.items = [(n, b, "") for n, b in leer_indexado(d)]
        elif leer_simple(d):
            self.tipo = "simple"
            self.items = [(n, b, "") for n, b in leer_simple(d)]
        elif leer_secuencia(d):
            self.tipo = "secuencia"
            nombres = nombres_secuencia(ruta)
            for i, (p, b) in enumerate(leer_secuencia(d)):
                n, nota = nombres.get(p, ("", ""))
                self.items.append((n or "%04d" % (i + 1), b, nota))
        elif es_texto(d):
            self.tipo = "texto"
        else:
            self.tipo = "crudo"

    def imagenes(self):
        rle = self.tipo == "secuencia"
        sal = []
        for n, b, nota in self.items:
            if b[:4] == b"RIFF" or leer_dbf(b):
                continue
            im = decodificar(b, n, rle, nota)
            if im:
                sal.append(im)
        return sal


def es_texto(d):
    m = d[:4096]
    return bool(m) and sum(c in (9, 10, 11, 13, 26) or 32 <= c < 127 for c in m) > 0.97 * len(m)


def clase_item(b, preferir_rle):
    if b[:4] == b"RIFF":
        return "sonido WAV"
    t = leer_dbf(b)
    if t:
        return "DBF %d registros: %s" % (t.n, ", ".join(c[0] for c in t.campos))
    im = decodificar(b, "", preferir_rle)
    if im:
        return "imagen %dx%d %s" % (im.w, im.h, im.modo)
    return "texto" if es_texto(b) else "datos"


# ---------------------------------------------------------------- textos

def parrafo(t):
    """FileTxt::read_paragraph (src/OFILETXT.cpp): CRLF -> espacio, Ctrl-K -> salto, corta en ~ o 0x1A."""
    t = re.split("[~\x1a]", t)[0]
    t = re.sub("^[ ,:]+", "", t)
    if t.startswith("\r"):
        t = re.sub("^\r\n?[ ,:]*", "", t)
    return re.sub("\x0b\r?\n?", "\n", t).replace("\r\n", " ")


def bloques_ayuda(t):
    """HELP.RES: 'x1, y1, x2, y2' o CÓDIGO / título / texto... / ~ ."""
    for b in re.split(r"~[^\n]*\n", t.split("\x1a")[0]):
        ls = b.split("\r\n")
        while ls and not ls[0].strip():
            ls.pop(0)
        if len(ls) >= 2:
            yield ls[0].strip(), ls[1].strip(), parrafo("\r\n".join(ls[2:]))


def bloques_tutorial(t):
    """TUT_TEXT.RES: 2 líneas de título (no se muestran), después bloques [Button: X] texto ~ ."""
    ls = t.split("\r\n")
    for b in re.split(r"~[^\n]*\n", "\r\n".join(ls[2:]).split("\x1a")[0]):
        m = re.match(r"\s*Button\s*:\s*(\S+)[^\r\n]*\r\n", b)
        boton = m.group(1) if m else ""
        p = parrafo(b[m.end():] if m else b)
        if p.strip():
            yield boton, p


def bloque_escenario(t):
    """.SCT: título / Difficulty:n / Bonus:n / raya / texto hasta 0x1A o fin de archivo."""
    ls = t.split("\r\n")
    dif = re.search(r"\d+", ls[1] if len(ls) > 1 else "")
    bon = re.search(r"\d+", ls[2] if len(ls) > 2 else "")
    return ls[0].strip(), dif and dif.group(), bon and bon.group(), parrafo("\r\n".join(ls[4:]))


def leer_po(ruta):
    """Lector mínimo de .po/.pot: {msgid: msgstr} (los fuzzy cuentan como no traducidos)."""
    res, clave, val, campo, fuzzy = {}, None, None, None, False
    if not os.path.exists(ruta):
        return res
    esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "r": "\r"}

    def des(s):
        return re.sub(r"\\(.)", lambda m: esc.get(m.group(1), m.group(1)), s[s.index('"') + 1:s.rindex('"')])

    def cerrar():
        if clave:
            res[clave] = "" if fuzzy else (val or "")

    with open(ruta, encoding="utf-8", errors="replace") as f:
        for l in list(f) + ["\n"]:
            l = l.strip()
            if l.startswith("#~"):
                continue
            if not l or l.startswith("#"):
                if campo == "msgstr":
                    cerrar()
                    clave, val, campo, fuzzy = None, None, None, False
                if l.startswith("#,") and "fuzzy" in l:
                    fuzzy = True
            elif l.startswith("msgctxt"):
                campo = "ctx"
            elif l.startswith("msgid_plural"):
                campo = "plural"
            elif l.startswith("msgid"):
                if campo == "msgstr":
                    cerrar()
                    fuzzy = False
                clave, val, campo = des(l), None, "msgid"
            elif l.startswith("msgstr"):
                if val is None:
                    val = des(l)
                campo = "msgstr"
            elif l.startswith('"'):
                if campo == "msgid":
                    clave += des(l)
                elif campo == "msgstr":
                    val += des(l)
    return res


def palabras(t):
    return len(re.findall(r"[^\W\d_][\w'’-]*", t))


def cargar_dibujados():
    """TEXTOS_DIBUJADOS (al final del archivo): {archivo: [(imagen, frase)]}."""
    res = {}
    for l in TEXTOS_DIBUJADOS.strip().splitlines():
        arch, imagen, texto = l.split("|", 2)
        res.setdefault(arch, []).extend((imagen, f) for f in texto.split(" / "))
    return res


def inventario(po=None):
    """Lista de dicts: origen, archivo, clave, usado, en_pot, traducido, palabras, texto."""
    pot, tra = leer_po(POT), leer_po(po) if po else {}
    filas = []

    def suma(origen, archivo, clave, texto, usado="si", gettext=True):
        if not texto or not texto.strip():
            return
        en = "si" if gettext and texto in pot else "no"
        filas.append(dict(origen=origen, archivo=archivo, clave=clave, usado=usado, en_pot=en,
                          traducido=("si" if tra.get(texto) else "no") if po else "",
                          palabras=palabras(texto), texto=texto))

    def rec(n):
        return leer(os.path.join(RECURSOS, n))

    for i, (cod, tit, txt) in enumerate(bloques_ayuda(rec("HELP.RES").decode("latin-1"))):
        suma("ayuda", "RESOURCE/HELP.RES", cod + " titulo", tit)
        suma("ayuda", "RESOURCE/HELP.RES", cod + " texto", txt)
    for n, b in leer_indexado(rec("TUT_TEXT.RES")):
        t = b.decode("latin-1")
        suma("tutorial-cabecera", "RESOURCE/TUT_TEXT.RES", n, t.split("\r\n")[0], usado="no")
        for i, (bot, p) in enumerate(bloques_tutorial(t)):
            suma("tutorial", "RESOURCE/TUT_TEXT.RES", "%s %02d%s" % (n, i + 1, bot and " [%s]" % bot), p)
    for n, b in leer_indexado(rec("TUT_INTR.RES")):
        suma("tutorial-intro", "RESOURCE/TUT_INTR.RES", n, parrafo(b.decode("latin-1")))
    for r in leer_dbf(rec("TUT_LIST.RES")).filas:
        suma("tutorial-lista", "RESOURCE/TUT_LIST.RES", r["CODE"], r["DES"])
    for carp in ("SCENARIO", "SCENARI2"):
        for a in sorted(os.listdir(os.path.join(DATOS, carp))):
            if a.upper().endswith(".SCT"):
                tit, _, _, txt = bloque_escenario(leer(os.path.join(DATOS, carp, a)).decode("latin-1"))
                suma("escenario", carp + "/" + a, "titulo", tit)
                suma("escenario", carp + "/" + a, "texto", txt)
    st = {k: leer_dbf(v, k) for k, v in abrir_set().items()}
    # (tabla, campo, se ve en pantalla, pasa por gettext)
    for tabla, campo, usado, gt in (
            ("HEADER", "DES", "no", False), ("RAW", "NAME", "si", True), ("UNIT", "NAME", "si", True),
            ("UNIT2", "NAME", "no", False), ("RACE", "NAME", "si", True), ("RACE", "ADJECTIVE", "no", False),
            ("FIRM", "NAME", "si", True), ("FIRM", "SHORTNAME", "si", True), ("FIRM", "OVERTITLE", "si", True),
            ("FIRM", "WORKTITLE", "si", True), ("MONSTER", "NAME", "si", True),
            ("TOWNNAME", "NAME", "nombre propio", False), ("RACENAME", "NAME", "nombre propio", False)):
        for i, r in enumerate(st[tabla].filas):
            if not r[campo].startswith("@"):
                suma("tabla %s.%s" % (tabla, campo), "RESOURCE/STD.SET", "%s#%d" % (tabla, i + 1), r[campo],
                     usado, gt)
    for arch, lista in cargar_dibujados().items():
        for n, t in lista:
            # "en pot" acá quiere decir: la misma frase ya existe como msgid y se puede reutilizar
            suma("imagen " + arch, arch, n, t)
    return filas


# ---------------------------------------------------------------- órdenes

def orden_listar(a):
    r = Recurso(a.archivo)
    print("%s: %s, %d bytes" % (a.archivo, r.tipo, len(r.d)))
    if r.tipo in ("indexado", "simple", "secuencia", "imagen"):
        print("%d elementos; paleta %s" % (len(r.items), paleta_de(a.archivo, a.paleta)[1]))
        for i, (n, b, nota) in enumerate(r.items):
            if a.filtro and a.filtro.upper() not in n.upper():
                continue
            print("%4d %-9s %7d  %s  %s" % (i + 1, n, len(b), clase_item(b, r.tipo == "secuencia"), nota))
    elif r.tipo == "dbf":
        print("%d registros de %d bytes" % (r.dbf.n, r.dbf.tam))
        for c in r.dbf.campos:
            print("  %-10s %s %d" % c)
    elif r.tipo == "fuente":
        f = r.fuente
        con = [l for l in f["letras"] if l[2]]
        print("alto %(alto)d (máx %(alto_max)d, ancho máx %(ancho_max)d) caracteres %(primero)d-%(ultimo)d" % f)
        print("%d con dibujo; vacíos: %s" % (len(con), rangos([l[0] for l in f["letras"] if not l[2]]) or "ninguno"))
    elif r.tipo == "paleta":
        print("256 colores RGB de 8 bits; cabecera %s%s" % (
            r.d[:8].hex(), "" if len(r.d) == 776 else "; INCOMPLETA (%d de 776 bytes)" % len(r.d)))
    elif r.tipo == "partida":
        c = cabecera_partida(r.d)
        print("cabecera no reconocida" if not c else "\n".join("  %s: %s" % kv for kv in c.items()))
    elif r.tipo == "bmp":
        print(Image.open(a.archivo))
    elif r.tipo == "texto":
        print("%d palabras" % palabras(r.d.decode("latin-1")))


def rangos(v):
    sal, i = [], 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[j] + 1:
            j += 1
        sal.append(str(v[i]) if i == j else "%d-%d" % (v[i], v[j]))
        i = j + 1
    return ",".join(sal)


def seguro(n):
    return re.sub(r"[^\w@&#!%+.-]", "_", n) or "_"


def orden_extraer(a):
    r = Recurso(a.archivo)
    os.makedirs(a.carpeta, exist_ok=True)
    pal, npal = paleta_de(a.archivo, a.paleta)
    base = os.path.splitext(os.path.basename(a.archivo))[0]
    hechos = {}

    def destino(n, ext):
        n = seguro(n)
        k = (n + ext).upper()
        hechos[k] = hechos.get(k, 0) + 1
        return os.path.join(a.carpeta, n + ("" if hechos[k] == 1 else "_%d" % hechos[k]) + ext)

    def volcar_texto(n, b):
        t = b.split(b"\x1a")[0].decode("latin-1").replace("\r\n", "\n")
        with open(destino(n, ".txt"), "w", encoding="utf-8") as f:
            f.write(t)

    if r.tipo in ("indexado", "simple", "secuencia", "imagen"):
        indice = [["n", "nombre", "ancho", "alto", "modo", "bytes", "nota"]]
        for i, (n, b, nota) in enumerate(r.items):
            if a.filtro and a.filtro.upper() not in n.upper():
                continue
            t = None if b[:4] == b"RIFF" else leer_dbf(b, n)
            im = None if t or b[:4] == b"RIFF" else decodificar(b, n, r.tipo == "secuencia", nota)
            if b[:4] == b"RIFF":
                with open(destino(n, ".wav"), "wb") as f:
                    f.write(b)
            elif t:
                with open(destino(n, ".csv"), "w", encoding="utf-8", newline="") as f:
                    t.csv(f)
            elif im:
                a_pil(im, pal, a.nacion, es_opaca(a.archivo, im)).save(destino(n, ".png"))
                indice.append([i + 1, n, im.w, im.h, im.modo, len(b), nota])
            elif es_texto(b):
                volcar_texto(n, b)
            else:
                with open(destino(n, ".bin"), "wb") as f:
                    f.write(b)
        if len(indice) > 2:
            with open(os.path.join(a.carpeta, "_indice.csv"), "w", encoding="utf-8", newline="") as f:
                csv.writer(f).writerows(indice)
    elif r.tipo == "dbf":
        with open(destino(base, ".csv"), "w", encoding="utf-8", newline="") as f:
            r.dbf.csv(f)
    elif r.tipo == "fuente":
        for c, dy, w, h, b in r.fuente["letras"]:
            im = decodificar(b) if w and h else None
            if im:
                a_pil(im, pal).save(destino("%03d" % c, ".png"))
        with open(destino("_fuente", ".csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["codigo", "desplaz_y", "ancho", "alto"])
            w.writerows([l[:4] for l in r.fuente["letras"]])
    elif r.tipo == "paleta":
        lamina_paleta(leer_paleta(a.archivo)).save(destino(base, ".png"))
    elif r.tipo == "bmp":
        Image.open(a.archivo).convert("RGBA").save(destino(base, ".png"))
    elif r.tipo == "texto":
        volcar_texto(base, r.d)
    elif r.tipo == "partida":
        with open(destino(base, ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join("%s: %s" % kv for kv in (cabecera_partida(r.d) or {}).items()) + "\n")
    else:
        raise ErrorRecurso("binario sin convertir (no es imagen, tabla ni texto): " + a.archivo)
    print("%s (%s, paleta %s): %d archivos en %s" % (a.archivo, r.tipo, npal, sum(hechos.values()), a.carpeta))


def letra(t=11):
    try:
        return ImageFont.load_default(size=t)
    except TypeError:
        return ImageFont.load_default()


def lamina_paleta(pal):
    im = Image.new("RGB", (16 * 40, 16 * 26), "white")
    dr = ImageDraw.Draw(im)
    for i in range(256):
        x, y = i % 16 * 40, i // 16 * 26
        c = tuple(pal[i * 3:i * 3 + 3])
        dr.rectangle((x, y, x + 39, y + 25), fill=c)
        dr.text((x + 2, y + 2), "%02X" % i, fill="white" if sum(c) < 380 else "black", font=letra(10))
    return im


def orden_lamina(a):
    r = Recurso(a.archivo)
    pal, npal = paleta_de(a.archivo, a.paleta)
    if r.tipo == "paleta":
        lamina_paleta(leer_paleta(a.archivo)).save(a.salida)
        return print(a.salida)
    if r.tipo == "bmp":
        Image.open(a.archivo).convert("RGB").save(a.salida)
        return print(a.salida)
    if r.tipo == "fuente":
        ims = [decodificar(b, "%d %s" % (c, bytes([c]).decode("latin-1") if 33 <= c < 127 or c > 160 else ""))
               for c, dy, w, h, b in r.fuente["letras"] if w and h]
        ims = [i for i in ims if i]
        a.zoom = a.zoom or 2
    else:
        ims = r.imagenes()
    if a.filtro:
        ims = [i for i in ims if a.filtro.upper() in i.nombre.upper()]
    total = len(ims)
    ims = ims[:a.max] if a.max else ims
    if not ims:
        raise ErrorRecurso("no hay imágenes para mostrar en " + a.archivo)
    z = a.zoom or (2 if max(i.w for i in ims) <= 48 else 1)
    f = letra()
    celda = [(max(i.w * z, int(f.getlength(i.nombre)) + 2) + 6, i.h * z + 20) for i in ims]
    ancho = max(max(c[0] for c in celda) + 8, 1200 if len(ims) > 3 else 0)
    if a.columnas:
        ancho = max(c[0] for c in celda) * a.columnas + 8
    pos, x, y, fila = [], 4, 4, 0
    for (cw, ch) in celda:
        if x + cw > ancho:
            x, y, fila = 4, y + fila + 4, 0
        pos.append((x, y))
        x, fila = x + cw, max(fila, ch)
    hoja = Image.new("RGB", (ancho, y + fila + 22), (90, 110, 130))
    dr = ImageDraw.Draw(hoja)
    for i, (x, y) in zip(ims, pos):
        im = a_pil(i, pal, a.nacion, es_opaca(a.archivo, i)).convert("RGBA")
        if z != 1:
            im = im.resize((i.w * z, i.h * z), VECINO)
        dr.rectangle((x - 1, y + 13, x + i.w * z, y + 14 + i.h * z), outline=(60, 75, 90))
        hoja.paste(im, (x, y + 14), im)
        dr.text((x, y), i.nombre, fill="white", font=f)
    dr.text((4, hoja.height - 16), "%s  %d de %d imagenes  paleta %s  x%d" % (
        os.path.basename(a.archivo), len(ims), total, npal, z), fill="yellow", font=f)
    hoja.save(a.salida)
    print("%s: %dx%d, %d de %d imágenes" % (a.salida, hoja.width, hoja.height, len(ims), total))


def orden_textos(a):
    po = None
    if a.idioma:
        po = os.path.join(os.path.dirname(POT), a.idioma + ".po")
        if not os.path.exists(po):
            raise ErrorRecurso("no existe " + po)
    filas = inventario(po)
    if a.csv:
        with open(a.csv, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)
    res = {}
    for r in filas:
        s = res.setdefault(r["origen"], [r["usado"], 0, 0, 0, 0])
        s[1] += 1
        s[2] += r["palabras"]
        s[3] += r["en_pot"] == "si"
        s[4] += r["traducido"] == "si"
    print("%-30s %-14s %7s %9s %7s %10s" % ("origen", "en pantalla", "textos", "palabras", "en pot", "traducidos"))
    for o, s in res.items():
        print("%-30s %-14s %7d %9d %7d %10s" % (o, s[0], s[1], s[2], s[3], s[4] if po else "-"))
    if a.faltan:
        for r in filas:
            if r["usado"] == "si" and r["en_pot"] == "no" and not r["origen"].startswith("imagen"):
                print("FALTA EN POT  %s %s: %r" % (r["archivo"], r["clave"], r["texto"][:90]))
    if a.csv:
        print("%d filas en %s" % (len(filas), a.csv))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="orden", required=True)

    def comun(q):
        q.add_argument("--paleta", help="archivo .COL o PAL_*.RES a usar en vez de la automática")
        q.add_argument("--filtro", help="sólo elementos cuyo nombre contenga este texto")

    q = s.add_parser("listar")
    q.add_argument("archivo")
    comun(q)
    q.set_defaults(f=orden_listar)
    q = s.add_parser("extraer")
    q.add_argument("archivo")
    q.add_argument("carpeta")
    comun(q)
    q.add_argument("--nacion", type=int, choices=range(9), help="0=independiente, 1..7=color de reino (8 da lo mismo que 0)")
    q.set_defaults(f=orden_extraer)
    q = s.add_parser("lamina")
    q.add_argument("archivo")
    q.add_argument("salida")
    comun(q)
    q.add_argument("--nacion", type=int, choices=range(9), help="0=independiente, 1..7=color de reino (8 da lo mismo que 0)")
    q.add_argument("--zoom", type=int, default=0)
    q.add_argument("--max", type=int, default=400)
    q.add_argument("--columnas", type=int, default=0)
    q.set_defaults(f=orden_lamina)
    q = s.add_parser("textos")
    q.add_argument("--csv", help="guardar el inventario completo")
    q.add_argument("--idioma", help="comparar contra po/IDIOMA.po (ej. es)")
    q.add_argument("--faltan", action="store_true", help="mostrar los textos visibles que no están en el .pot")
    q.set_defaults(f=orden_textos)
    a = p.parse_args()
    if hasattr(signal, "SIGPIPE"):                        # que "| head" no dé error
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    try:
        a.f(a)
    except (ErrorRecurso, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


# Texto dibujado dentro de las imágenes, transcripto a ojo desde las láminas (no hay OCR):
#   archivo|imagen(es)|frase / frase / ...
# Se conservan las erratas del original (Cannor, compliment, occasionaly, beserk, Beserker).
# En la enciclopedia cada frase es un párrafo pintado. Tiene segunda lectura, contra las 65 láminas: el texto
# corregido, que es el que se traduce, está en juego/src/OENCYTXT.cpp.
# De los créditos sólo figuran los títulos; los nombres de personas no se traducen.
TEXTOS_DIBUJADOS = """
RESOURCE/I_MENU.RES|MPG-PG1|IPX Network / Join a local area network game / TCP/IP Network / Join a local area network or Internet game / Modem / Join with another player by modem / Direct Link / Join with another player linked by cable to your computer / Your Name: / Saved Game File Name:
RESOURCE/I_MENU.RES|MPG-PG2|Available Games / Game 1 / Game 2 / Game 3 / Game 4 / Game 5 / Game 6
RESOURCE/I_MENU.RES|MPG-BSC|Messages: / Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Your Nationality / Chinese / Greek / Japanese / Maya / Persian / Norman / Viking / Your Color / Computer Controlled Kingdoms / Difficulty / Level I / Level II / Level III / Level IV / Level V / Custom / Terrain / Standard / Badlands / Land Mass / Small / Medium / Large
RESOURCE/I_MENU.RES|SPG-BSC|Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Your Nationality / Chinese / Greek / Japanese / Maya / Persian / Norman / Viking / Your Color / Computer Controlled Kingdoms / Difficulty / Level I / Level II / Level III / Level IV / Level V / Custom / Terrain / Standard / Badlands / Land Mass / Small / Medium / Large / Your Name
RESOURCE/I_MENU.RES|MPG-O1|Messages: / Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / World Map / Explored / Unexplored / Map I.D. / Fog of War / On / Off / Human's Treasure / Small / Medium / Large / Very Large / Computer's Treasure / Small / Medium / Large / Very Large / Computer's Aggressiveness / Low / Medium / High / Very High / Fryhtans / None / Defensive / Offensive / Random Kingdoms / Yes / No
RESOURCE/I_MENU.RES|SPG-O1|Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / World Map / Explored / Unexplored / Map I.D. / Fog of War / On / Off / Human's Treasure / Small / Medium / Large / Very Large / Computer's Treasure / Small / Medium / Large / Very Large / Computer's Aggressiveness / Low / Medium / High / Very High / Fryhtans / None / Defensive / Offensive / Random Kingdoms / Yes / No
RESOURCE/I_MENU.RES|MPG-O2|Messages: / Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Natural Resources at Start / Natural Resources Nearby? / Yes / No / Independent Villages / Few / More / Many / Independent Village Resistance / Low / Medium / High / New Villages Emerge? / Yes / No / New Kingdoms Emerge? / Yes / No / Random Events / Never / Seldom / Occasional / Frequent
RESOURCE/I_MENU.RES|SPG-O2|Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Natural Resources at Start / Natural Resources Nearby? / Yes / No / Independent Villages / Few / More / Many / Independent Village Resistance / Low / Medium / High / New Villages Emerge? / Yes / No / New Kingdoms Emerge? / Yes / No / Random Events / Never / Seldom / Occasional / Frequent
RESOURCE/I_MENU.RES|MPG-GOAL|Messages: / Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / A Kingdom will achieve Victory when: / It Defeats all other Kingdoms / All Fryhtans have been Destroyed and it achieves the highest Fryhtan Battling Score / It achieves a Population of / It reaches an Economic Score of / It reaches a Total Score of / The Goal must be achieved within / Years
RESOURCE/I_MENU.RES|SPG-GOAL|Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / A Kingdom will achieve Victory when: / It Defeats all other Kingdoms / All Fryhtans have been Destroyed and it achieves the highest Fryhtan Battling Score / It achieves a Population of / It reaches an Economic Score of / It reaches a Total Score of / The Goal must be achieved within / Years
RESOURCE/I_MENU.RES|TOP-LMPG|LOAD MULTI-PLAYER GAME
RESOURCE/I_MENU.RES|TOP-NMPG|NEW MULTI-PLAYER GAME
RESOURCE/I_MENU.RES|TOP-NSPG|NEW SINGLE PLAYER GAME
RESOURCE/I_MENU.RES|NEWWORLD|A New World is being Created ...
RESOURCE/I_MENU2.RES|MPG-PG1|Your Name: / Saved Game File Name:
RESOURCE/I_MENU2.RES|MPG-PG2|Available Games
RESOURCE/I_MENU2.RES|MPG-BSC|Messages: / Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Your Nationality / Chinese / Egyptian / Greek / Japanese / Maya / Mughul / Norman / Persian / Viking / Zulu / Your Color / Computer Controlled Kingdoms / Difficulty / Level I / Level II / Level III / Level IV / Level V / Custom / Terrain / Standard / Snow / Badlands / Land Mass / Small / Medium / Large
RESOURCE/I_MENU2.RES|SPG-BSC|Basic Options / Advanced Options I / Advanced Options II / Goals / Difficulty / Your Nationality / Chinese / Egyptian / Greek / Japanese / Maya / Mughul / Norman / Persian / Viking / Zulu / Your Color / Computer Controlled Kingdoms / Difficulty / Level I / Level II / Level III / Level IV / Level V / Custom / Terrain / Standard / Snow / Badlands / Land Mass / Small / Medium / Large / Your Name
RESOURCE/I_IF.RES|MAINSCR|Kingdoms / Villages / Economy / Trade / Military / Technology / Espionage / Ranking
RESOURCE/I_IF.RES|M_MAIN|SEVEN KINGDOMS / ANCIENT ADVERSARIES / Copyright 1997/98 Trevor Chan & Enlight Software
RESOURCE/I_IF.RES|GAMEMENU|SEVEN KINGDOMS / ANCIENT ADVERSARIES / Options (O) / Save Game (S) / Load Game (L) / Training / Retire / Quit to Main Menu / Quit to Windows / Continue Game
RESOURCE/I_IF.RES|LOADGAME|Load / Cancel
RESOURCE/I_IF.RES|SAVEGAME|Save / Save New / Delete / Cancel
RESOURCE/I_IF.RES|SWRD-1, SWRD-1B, SWRD-1C|SINGLE PLAYER / MULTI-PLAYER / ENCYCLOPEDIA / HALL OF FAME / CREDITS / QUIT
RESOURCE/I_IF.RES|SWRD-2, SWRD-2B, SWRD-2C|TRAINING / NEW GAME / LOAD GAME / SCENARIO / CANCEL
RESOURCE/I_IF.RES|SWRD-4, SWRD-4B|TRAINING / SCENARIO / LOAD GAME / QUIT
RESOURCE/I_IF.RES|OPTIONS|Sound Effects Volume / Silent / Low / High / Music Volume / Silent / Low / High / Play Music / Chinese / Greek / Japanese / Maya / Persian / Norman / Viking / Help / None / Brief / Detailed / Reports Background / Opaque / Transparent / Display News / All / Major / Show Unit Identities / Always / Under Cursor / Game Speed / Paused / Low / High / Scrolling Speed / Low / High / Show Unit Paths / No / World Map / Main Map / Both
RESOURCE/I_IF.RES|SCENARIO|Your Name:
RESOURCE/I_BUTTON.RES|MENU-U, MENU-D|MENU
RESOURCE/I_BUTTON.RES|START-U, START-D|START
RESOURCE/I_BUTTON.RES|CANCEL-U, CANCEL-D|CANCEL
RESOURCE/I_BUTTON.RES|CREATE-U, CREATE-D|CREATE
RESOURCE/I_BUTTON.RES|JOIN-U, JOIN-D|JOIN
RESOURCE/I_BUTTON.RES|READY-U, READY-D|READY
RESOURCE/I_BUTTON.RES|RETURN-U, RETURN-D|RETURN
RESOURCE/I_BUTTON.RES|CANCEL1|Cancel
RESOURCE/I_BUTTON.RES|SAVE|Save
RESOURCE/I_BUTTON.RES|SAVE-NEW|Save New
RESOURCE/I_BUTTON.RES|DELETE|Delete
RESOURCE/I_BUTTON.RES|LOAD|Load
RESOURCE/I_BUTTON.RES|F-2|Factory
RESOURCE/I_BUTTON.RES|F-3|Inn
RESOURCE/I_BUTTON.RES|F-4|Market
RESOURCE/I_BUTTON.RES|F-5|Fort
RESOURCE/I_BUTTON.RES|F-6|Mine
RESOURCE/I_BUTTON.RES|F-7|Tower of Science
RESOURCE/I_BUTTON.RES|F-8|War Factory
RESOURCE/I_BUTTON.RES|F-9|Harbor
RESOURCE/I_BUTTON.RES|F-1-1 a F-1-10|Seat of Power
RESOURCE/I_BUTTON.RES|SCROLL-1|Kingdoms
RESOURCE/I_BUTTON.RES|SCROLL-2|Villages
RESOURCE/I_BUTTON.RES|SCROLL-3|Economy
RESOURCE/I_BUTTON.RES|SCROLL-4|Trade
RESOURCE/I_BUTTON.RES|SCROLL-5|Military
RESOURCE/I_BUTTON.RES|SCROLL-6|Technology
RESOURCE/I_BUTTON.RES|SCROLL-7|Espionage
RESOURCE/I_BUTTON.RES|SCROLL-8|Ranking
RESOURCE/I_BUTTON.RES|SCROLL-B|Kingdoms / Villages / Economy / Trade / Military / Technology / Espionage / Ranking
RESOURCE/I_ENCYC.RES|ENCYC|Peoples / Weapons / Ships / Structures / Seats of Power / Greater Beings / Fryhtans / RETURN
RESOURCE/I_ENCYC.RES|B_PEOP|Chinese / Egyptians / Greeks / Japanese / Maya / Mughuls / Normans / Persians / Vikings / Zulus
RESOURCE/I_ENCYC.RES|B_WEAP|Catapults / Ballistae / Cannon / Porcupines / Spitfires / Unicorns
RESOURCE/I_ENCYC.RES|B_SHIP|Traders / Transports / Caravels / Galleons
RESOURCE/I_ENCYC.RES|B_STRUCT|Fort / Factory / War Factory / Market / Mine / Inn / Tower of Science / Harbor
RESOURCE/I_ENCYC.RES|B_GBEING|Jing Nung / Phoenix / Lord of Healing / Dragon / Mind Turner / Kukulcan / Thor / Isis / uNkulunkulu / Djinni
RESOURCE/I_ENCYC.RES|B_FRYH|Broosken / Deezboanz / Doink / Droog / Haubudam / Holgh / Ick / Fryhtans II / Lairs
RESOURCE/I_ENCYC.RES|B_FRYH2|Karrotten / Pfith / Rattus / Rokken / Sauroid / Wyrm / Lairs / Fryhtans I
RESOURCE/I_ENCYC.RES|B_FRYH3|Lairs I / Lairs II / Lairs III / Lairs IV / Fryhtans I / Fryhtans II
RESOURCE/I_SPICT.RES|SCROLL-C, SCROLL-P, SCROLL-J, SCROLL-N, SCROLL-V, SCROLL-M, SCROLL-G, SCROLL-Z, SCROLL-E, SCROLL-I|C / P / J / N / V / My / G / Z / E / Mg
RESOURCE/I_ICON.RES|AUTOPICK, NOPICK|A / N
RESOURCE/TUT_PICT.RES|10CAPTUR|Capturing Villages
RESOURCE/TUT_PICT.RES|1BAS_MIL|Military
RESOURCE/TUT_PICT.RES|2BAS_ECO|Basic Economics
RESOURCE/TUT_PICT.RES|2B_TRADE|Trade
RESOURCE/TUT_PICT.RES|3RESEARC|Research
RESOURCE/TUT_PICT.RES|4WEAPONS|Weapons
RESOURCE/TUT_PICT.RES|5BAS_NAV|Ships
RESOURCE/TUT_PICT.RES|6SEATRAD|Seaborne Trade
RESOURCE/TUT_PICT.RES|7MERCENA|Mercenaries
RESOURCE/TUT_PICT.RES|8FRYHTAN|Fryhtans
RESOURCE/TUT_PICT.RES|9SEATPOW|Seats of Power & Greater Beings
RESOURCE/TUT_PICT.RES|LOYALTY|Loyalty & Reputation
RESOURCE/TUT_PICT.RES|SPYING|Espionage
SCENARIO/*.SCP|7FOR7|Seven Forts for Seven Generals
SCENARIO/*.SCP|C&D|Cloak & Dagger
SCENARIO/*.SCP|DESBOW|Desperate Bowmen
SCENARIO/*.SCP|DESPERDO|Desperados
SCENARIO/*.SCP|ERADICAT|Eradication
SCENARIO/*.SCP|FTFRAUTN|Fight for Autonomy
SCENARIO/*.SCP|H&M|Winning Hearts & Minds
SCENARIO/*.SCP|INSULPOS|An Insular Possession
SCENARIO/*.SCP|IRONFIST|Iron Fist & Velvet Glove
SCENARIO/*.SCP|KUKULCNS|Kukulcan's People
SCENARIO/*.SCP|MAKEBREK|Make or Break
SCENARIO/*.SCP|MELTPOT|Melting Pot
SCENARIO/*.SCP|MONORWAR|Make Money or War?
SCENARIO/*.SCP|NEWWORLD|The New World
SCENARIO/*.SCP|NORMAN|United Normandy
SCENARIO/*.SCP|NOTLOST|Not all those who Wander are Lost
SCENARIO/*.SCP|PIRATES|Pirates
SCENARIO/*.SCP|PRNCTKAO|Prince Takao
SCENARIO/*.SCP|QUESUCCN|A Question of Succession
SCENARIO/*.SCP|RESDEP|Resource Depletion
SCENARIO/*.SCP|TREADCAR|Tread Carefully
SCENARIO/*.SCP|VIKBLITZ|Viking Blitz
SCENARIO/*.SCP|WEAKENED|A Weakened State
SCENARI2/*.SCP|SCN_01|The Quick & The Dead
SCENARI2/*.SCP|SCN_02|Go Forth & Multiply
SCENARI2/*.SCP|SCN_03|The Riches of Kemet
SCENARI2/*.SCP|SCN_04|Shaken to the Core
SCENARI2/*.SCP|SCN_05|The Great Mughul
SCENARI2/*.SCP|SCN_06|Plague
SCENARI2/*.SCP|SCN_07|All That is Gold
SCENARI2/*.SCP|SCN_08|First Born
SCENARI2/*.SCP|SCN_09|Fryhtanfest
SCENARI2/*.SCP|SCN_10|Impassable Isthmus
SCENARI2/*.SCP|SCN_11|The Great Lakes
SCENARI2/*.SCP|SCN_12|Eye of the Storm
SCENARI2/*.SCP|SCN_13|A Warlike People
SCENARI2/*.SCP|SCN_14|Nine Lord's Quest
SCENARI2/*.SCP|SCN_15|Lowlands
IMAGE/*.ICN|HALLFAME|HALL OF FAME
IMAGE/*.ICN|CREDITS1|PROJECT MANAGEMENT / DESIGN / LEAD PROGRAMMING / PROGRAMMING / GRAPHICS & ANIMATION / MANUAL TUTORIAL & HISTORICAL RESEARCH / MUSIC / SOUND EFFECTS / BETA TESTING MANAGEMENT & PUBLIC RELATIONS
IMAGE/*.ICN|CREDITS2|EXECUTIVE PRODUCERS / PROJECT MANAGER / QUALITY MANAGER / QUALITY COORDINATOR / MANUAL EDITING & LAYOUT / DIRECTOR OF MARKETING / PRODUCT MARKETING MANAGER / MARKETING MANAGER / MARKETING & TECHNICAL SPECIALIST / PUBLIC RELATIONS / INSTALL PROGRAMMER
IMAGE/*.ICN|CREDITS3|SPECIAL THANKS / INTERNAL PLAYTESTERS
IMAGE/*.ICN|CREDITS4|EXTERNAL PLAYTESTERS
IMAGE/*.ICN|CREDITS6|Seven Kingdoms Fans
ENCYC/UNIT|BALLISTA|Your Ballistae may fire at targets on the land, on the sea and in the air. / Ballistae may be researched from the levels of Mark I up to Mark III, with the Mark III being the most powerful.
ENCYC/UNIT|CANNON|Your Cannon may fire at targets on the land, on the sea and in the air. / Cannon may be researched from the levels of Mark I up to Mark III, with the Mark III being the most powerful. / Cannon may not be researched until you have finished your research on the Ballista Mark II.
ENCYC/UNIT|CARAVEL|Caravels, like the Traders, have a goods-carrying capacity of 250 units. They are more advanced in that they have the protection of a Cannon built in. They may also carry up to nine people or nine weapons or a combination thereof. / You may not conduct research on Caravels until you have completed your research on the Cannon Mark I.
ENCYC/UNIT|CATAPULT|Catapults are your most basic weapon of defense. / They may be researched from the levels of Mark I to Mark III. Higher Marks will be the more powerful. / Marks II and III will fire flaming naphtha projectiles instead of stones.
ENCYC/UNIT|CHINESE|Long known for their skills in the martial arts, your Chinese Warriors will give you a well balanced and devastating attack. Striking like serpents with their long axes, they are also easily trained archers who will kill from afar. / Basic Weapon: Chinese Long Axe / Damage: 6 - 16 / Delay between strokes: 2 / Range Weapon: Bow and Arrow / Damage: 5 - 8 / Combat Level required: 30 / Shot Delay: 7
ENCYC/UNIT|EXPCART|Porcupines are strange and frightening weapons - actually mobile carts full of explosives. To trigger the explosive you must target it with an explosive missile of your own, from either a Catapult, Cannor or Spitfire. / When one Porcupine explodes next to another it will set off a chain reaction of explosions. / Porcupines may not be researched until you have finished your research on the Spitfire Mark II.
ENCYC/UNIT|FLAMETHR|Spitfires are well served by their name. Long tongues of flame reach out from these mobile furnaces to destroy all but the most hardy enemy soldiers. / Spitfires may be researched from Mark I to Mark III versions, though research may not begin until you have already researched the Mark II Catapult.
ENCYC/UNIT|GALLEON|Galleons are truly the rulers of the seas. They may carry up to nine people or weapons as well as a cargo of 500 units of finished or unfinished goods. Every Galleon will be built with a Cannon for protection. / Galleons may not be researched until you have completed your research on the Caravel.
ENCYC/UNIT|GREEK|The Greek Warrior excels in quick, sharp sword thrusts from behind the safety of his shield. From childhood he is well schooled in the art of war. Training will introduce no new skills, but will greatly reinforce old ones. / Basic Weapon: Short Sword / Damage: 5 - 8 / Delay between strokes: 1 / Basic Defense: Shield / The shield will completely block arrows from one direction only.
ENCYC/UNIT|JAPANESE|The Japanese Warrior is a fast attacking and skilled swordsman. When the blood lust is upon him, a well trained warrior may dispatch an enemy with a single stroke. / Basic Weapon: Katana / Damage: 5 - 8 / Delay between strokes: 2 / Berserker Attack: Katana / Damage: 32 / Combat level required: 55 / Stroke Delay: 90
ENCYC/UNIT|MAYA|Wielding his Jaguar Fang club with incredible skill and power, the Maya Warrior is devastating in close combat. / Basic Weapon: Jaguar Fang Club / Damage: 8 - 14 / Delay between strokes: 3
ENCYC/UNIT|NORMAN|The Norman Warrior's value is in his versatility. Apart from his trusty Broadsword, a well trained Norman will protect himself with his shield and rain devastation from a distance with bolts from his crossbow. / Basic Weapon: Broadsword / Damage: 5 - 10 / Delay between strokes: 3 / Range Weapon: Crossbow / Damage: 7 - 10 / Combat Level required: 50 / Delay between shots: 8 / Defense: Shield / Will block all arrows from one direction. / Combat Level required: 30
ENCYC/UNIT|PERSIAN|Persians are born archers. Unlike the soldiers of other nations who must be trained in the use of the bow, your Persian Warriors will enter your service already skilled in this weapon. / For close-in work, they will fight with their spears, although not with great skill. / Basic Weapon: Spear / Damage: 3 - 6 / Delay between strokes: 3 / Basic Range Weapon: Bow and Arrow / Damage: 6 - 12 / Shot Delay: 6
ENCYC/UNIT|TRANSPOR|Transports are your most basic ship used for the movement of workers, soldiers and peasants across the seas. / As all nations begin with the knowledge of their construction, there will be no need to research them. / Although a Transport may carry up to nine people or weapons or a combination of the two, it will remain totally defenseless. / Transports may not carry either raw materials or finished goods.
ENCYC/UNIT|VESSEL|Traders are your most primitive vessels of trade. As all nations begin with the knowledge of their construction, there will be no need to research them. / A Trader may carry up to 250 units of raw materials or finished goods. It may not carry soldiers, workers or peasants.
ENCYC/UNIT|VIKING|Your Vikings are hard swinging, hard fighting soldiers, ideal for close-in and dirty butchery. / When well trained they will occasionaly go beserk and wreak havoc in enemy ranks. / Basic Weapon: Heavy Axe / Damage: 6 - 12 / Stroke Delay: 4 / Berserker Attack: Heavy Axe / Lightning Axe will inflict greater damage on enemy units. / Damage: 35 / Combat level required: 50 / Stroke Delay: 120
ENCYC2/UNIT|EGYPTIAN|With his fighting traditions dating back over 3,000 years, your Egyptian warrior is a master of many skills. / Basic Weapon: Khopesh / Damage: 5-9 / Delay between slashes: 3 / Range Attack: Bow & Arrow / Damage: 6-9 / Combat Level required: 40 / Shot Delay: 7 / Power Attack: Ra Arrows / Damage: 25 / Combat Level required: 70 / Shot Delay: 120
ENCYC2/UNIT|F_BALLIS|Aptly named for their single protruding "horn", these Unicorns can be tamed by no one; not even the purest of maidens. For rapid-fire destruction, Unicorns can not be equaled. / Unicorns may be researched from the levels of Mark I up to Mark III, with the Mark III being the most powerful. / Unicorns may not be researched until you have finished your research on the Porcupine.
ENCYC2/UNIT|INDIAN|With their scimitars flashing in the blazing sun, your Mughul warriors will cleave through enemy ranks like a desert wind. / Basic Weapon: Scimitar / Damage: 5-11 / Delay between strokes: 3 / Beserker Attack: Scimitar / Damage: 30 / Combat level required: 60 / Stroke Delay: 100
ENCYC2/UNIT|ZULU|Rising up from the tall grasses, your Zulu warriors will rain down a devastating shower of spears upon any who dare to invade their lands. / Basic Weapon: Assegai / Damage: 4-7 / Delay between thrusts: 3 / Range Weapon: Throwing Spear / Damage: 10-18 / Delay between throws: 15 / Combat level required: 30 / Defense: Shielding against range attack when not throwing spear / Combat level required: 50
ENCYC/FIRM|FACTORY|Your Factory is where you convert your raw materials into finished goods. With a full compliment of well-trained Factory workers, you will churn out a never-ending supply of goods and will dominate the markets of your world.
ENCYC/FIRM|FORT|Forts are the focus of your Empire's power. It is from here that you issue commands to your villages and it is here that you train your troops.
ENCYC/FIRM|HARBOR|This busy Harbor is your link to faraway Kingdoms and to your overseas possessions. It is from here that you launch your fully justified preemptive strikes against your foes and it is from here that you send out ships to defend your shores from unprovoked enemy attacks.
ENCYC/FIRM|INN|INN / Inns are gathering places used by travelers from around the region. Perhaps exiled from their homelands, perhaps in search of adventure or of gold, these travelers are a mixed bag of skilled mercenaries, accomplished artisans and spies.
ENCYC/FIRM|MARKET|The Market is the focal point of your Empire's economy. It is here that you buy and sell goods and thus generate the monies needed to fund the construction of a great Empire.
ENCYC/FIRM|MINE|It is from these Mines that your trained miners extract the raw material to be used by your Factories. As valuable raw materials are not overly abundant, you must be prepared to protect them once they are acquired.
ENCYC/FIRM|SCIENCE|It is in your Towers of Science that you do the research in ship and weapons design that will keep your Empire ahead in the inevitable arms race.
ENCYC/FIRM|WARFACT|It is in these War Factories that you produce those weapons that are so necessary to the preservation of world peace - or at least that piece of the world that you have chosen to rule as your own.
ENCYC/MONSTER|FIREKIN|Wyrm / Although the preferred food of the Wyrm is mud, slime and sewage they will gladly feast on the innards of soldiers foolish enough to disturb them.
ENCYC/MONSTER|GIANTET|Haubudam / Two clubs, two heads and two breaths that could stun an ox, the Haubudam are best struck about the body because if you cut off one head, they will still have half a mind to thrash you.
ENCYC/MONSTER|GITH|Pfith / Being half tortoise, half lizard and half locust makes the Pfith long-lived, merciless and innumerable. When lightly killed and properly prepared however, the Pfith do make a tasty stew.
ENCYC/MONSTER|GNOLL|Droog / When these giant dog-faced terrors grind your bones it is not to make bread. It is because they so thoroughly enjoy it.
ENCYC/MONSTER|GOBLIN|Ick / Sometimes known as the Yuck, the Ick's small size gives them easy access to your below-the-belt regions, at which they will expertly hack with their rusty swords.
ENCYC/MONSTER|GREMJERM|Doink / Named after the sound made when they are struck on the head, Doinks are most easily dispatched by a sword thrust into their squishy midsections.
ENCYC/MONSTER|HEADLESS|Holgh / Heartless, headless and hollow, the Holgh are constantly on the lookout for fresh meat with which they can temporarily fill their emptiness.
ENCYC/MONSTER|HOBGLOB|Broosken / The spiny growths on their body are as dangerous as any weapon. When slain, their pelts make superb welcome mats and chastity belts.
ENCYC/MONSTER|LIZARD|Sauroid / Living fossils who have walked this world for untold ages, the Sauroid still look upon humans as they looked upon our ancestors - as furry little beings that make a light, tasty snack.
ENCYC/MONSTER|LYW|Rattus / Thousands of years and thousands of tons of rat poison have bred this creature, resistant to everything but a severed head.
ENCYC/MONSTER|MAN|Karrotten / A wizard's experiment gone awry. Was the quest for larger carrots really worth the result? When sliced and diced, Karrotten do make a fine addition to Pfith stew.
ENCYC/MONSTER|ROCKMAN|Rokken / Born of earthquakes, avalanches and mud slides, these horrors are best not taken on unless your forces are well trained and numerous. Although as dumb as dirt, a blow from one of their rocky fists will be enough to cripple even a seasoned warrior.
ENCYC/MONSTER|SKELETON|Deezboanz / Rising again and again from the graves of fallen warriors, Deezboanz retain none of the flesh or feelings of their former selves. They have, however, kept and sometimes improved upon their former fighting skills.
ENCYC/MONSTER|STRUCT_1|Doink / Wyrm / Rattus / Sauroid
ENCYC/MONSTER|STRUCT_2|Deezboanz / Pfith / Haubudam
ENCYC/MONSTER|STRUCT_3|Broosken / Rokken / Karrotten
ENCYC/MONSTER|STRUCT_4|Holgh / Ick / Droog
ENCYC/GOD|CHINESE|On your Invocation, the Great Jing Nung will appear in the skies over your Seat of Power. / When ordered to attack, the Jing Nung's fire balls will spread flaming death into the ranks of your foes.
ENCYC/GOD|GREEK|When Invoked, the Phoenix will rise from its ashes and appear in the skies over your Greek Seat of Power. / The Phoenix will enable you to see twice as far as other units and not only see surface images, but see into the minds of all people; revealing their true identities. You will also be able to see into all structures and to divine the activities taking place there.
ENCYC/GOD|JAPANESE|The Mind Turner will fly over the territory of your foes and work his magic on their feeble minds. Enemy soldiers, workers and peasants will find themselves less inclined to support their King, sometimes to the point of open revolt.
ENCYC/GOD|MAYA|The Invoking of the mysterious Kukulcan will give you the magic to increase the fighting skill of your Mayan soldiers to devastating levels.
ENCYC/GOD|NORMAN|When Invoked, a great Dragon will materialize in the skies over your Norman Seat of Power. Following your commands, it will fly to the skies over the cities of your foes and strike down with balls of fire. Fear and famine may follow.
ENCYC/GOD|PERSIAN|Upon your request, The Lord of Healing will fly over any area of the world and restore the strength of your people and weapons in that area.
ENCYC/GOD|VIKING|With Thor in the skies your Kingdom will have the power to bring down devastating Thunderstorms or Tornadoes onto the heads of your foes.
ENCYC2/GOD|EGYPTIAN|The invocation of the Egyptian fertility Goddess Isis will enable you to increase the population in selected villages.
ENCYC2/GOD|INDIAN|The Mughul's Djinni is the spirit of the desert winds who strikes fear into the hearts of those who would dare to oppose you. This fear will cause enemy people to harbor resentment against their King, even to the point of betrayal.
ENCYC2/GOD|ZULU|uNkulunkulu, the "Old, Old One," of the Zulus can be called upon to greatly increase the leadership skills of Zulu Generals.
ENCYC/SEAT|CHINESE|When you have acquired the Chinese Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon the Jing Nung.
ENCYC/SEAT|GREEK|When you have acquired the Greek Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon the Phoenix.
ENCYC/SEAT|JAPANESE|When you have acquired the Japanese Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon the Mind Turner
ENCYC/SEAT|MAYA|When you have acquired the Mayan Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon Kukulcan.
ENCYC/SEAT|NORMAN|When you have acquired the Norman Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon a Dragon.
ENCYC/SEAT|PERSIAN|When you have acquired the Persian Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon the Lord of Healing.
ENCYC/SEAT|VIKING|When you have acquired the Viking Scroll of Power you will be able to construct this Seat of Power. With it you will have the power to summon Thor.
ENCYC2/SEAT|EGYPTIAN|When you have acquired the Egyptian Scroll of Power you will be able to construct this Seat of Power. It is here that you can summon Isis, the Fertility Goddess.
ENCYC2/SEAT|INDIAN|When you have acquired the Mughul Scroll of Power you will be able to construct this Seat of Power. It is here that you can summon a Djinni.
ENCYC2/SEAT|ZULU|When you have acquired the Zulu Scroll of Power you will be able to construct this Seat of Power. It is here that you can summon uNkulunkulu.
"""


if __name__ == "__main__":
    sys.exit(main())
