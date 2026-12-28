#!/usr/bin/env python3
"""frente3d/arte/unidades/ruido_fuego.png: 256 x 256 números al azar, uno por punto. Es el ruido de los efectos (sombreadores/ruido_fuego.gdshaderinc) ya sorteado: leerlo cuesta
una lectura y no cuatro cuentas por píxel. Sin compresión ni tamaños chicos, que lo cambiarían. Con el python3 del sistema.  7k-moderno. GPL-3.0-or-later."""
import pathlib
import random
from PIL import Image

im = Image.new("L", (256, 256))
im.putdata(list(random.Random(1997).randbytes(256 * 256)))
im.save(pathlib.Path(__file__).resolve().parents[2] / "frente3d/arte/unidades/ruido_fuego.png", optimize=True)
