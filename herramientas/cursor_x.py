#!/usr/bin/env python3
"""Qué cursor se ve en una pantalla X: cursor_x.py :DISPLAY [salida.png]. Las capturas de Godot no lo traen, porque no lo dibuja el juego. Lo usa ./sk probar
pantalla3d. Necesita libXfixes, que viene con cualquier escritorio. GPL-3.0-or-later. Parte de 7k-moderno."""
import ctypes as C
import json
import sys


class Imagen(C.Structure):
    _fields_ = [("x", C.c_short), ("y", C.c_short), ("ancho", C.c_ushort), ("alto", C.c_ushort), ("px", C.c_ushort), ("py", C.c_ushort),
                ("vez", C.c_ulong), ("pixeles", C.POINTER(C.c_ulong)), ("atomo", C.c_ulong), ("nombre", C.c_char_p)]


def cursor(display):
    """{x, y (dónde apunta), ancho, alto, punta: (x, y) adentro de la imagen, pixeles: [(r, g, b, a)] sin multiplicar}."""
    x11, fix = C.CDLL("libX11.so.6"), C.CDLL("libXfixes.so.3")
    x11.XOpenDisplay.restype, x11.XOpenDisplay.argtypes = C.c_void_p, [C.c_char_p]
    fix.XFixesQueryExtension.argtypes = [C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)]
    fix.XFixesGetCursorImage.restype, fix.XFixesGetCursorImage.argtypes = C.POINTER(Imagen), [C.c_void_p]
    x11.XCloseDisplay.argtypes = x11.XFree.argtypes = [C.c_void_p]
    d = x11.XOpenDisplay(display.encode())
    if not d:
        raise OSError(f"no se pudo abrir la pantalla {display}")
    fix.XFixesQueryExtension(d, C.byref(C.c_int()), C.byref(C.c_int()))
    p = fix.XFixesGetCursorImage(d)
    i = p.contents
    puntos = []
    for k in range(i.ancho * i.alto):
        v = i.pixeles[k]
        a = v >> 24 & 255
        puntos.append((*(min(255, (v >> s & 255) * 255 // a) if a else 0 for s in (16, 8, 0)), a))
    r = {"x": i.x, "y": i.y, "ancho": i.ancho, "alto": i.alto, "punta": (i.px, i.py), "pixeles": puntos}
    x11.XFree(p)
    x11.XCloseDisplay(d)
    return r


if __name__ == "__main__":
    c = cursor(sys.argv[1])
    print(json.dumps({k: v for k, v in c.items() if k != "pixeles"}))
    if len(sys.argv) > 2:
        from PIL import Image
        q = Image.new("RGBA", (c["ancho"], c["alto"]))
        q.putdata(c["pixeles"])
        q.save(sys.argv[2])
