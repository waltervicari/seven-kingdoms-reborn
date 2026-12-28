#!/usr/bin/env python3
"""El ícono del programa: el globo del menú con la espada de sus botones cruzada. Deja frente3d/arte/interfaz/icono.png (256 x 256, con transparencia).
Lo usan la ventana, el menú de aplicaciones y el instalador. GPL-3.0-or-later."""
import pathlib
from PIL import Image, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / "frente3d" / "arte"
GRANDE = 1024

hoja = Image.new("RGBA", (GRANDE, GRANDE))
globo = Image.open(ARTE / "menus/globo.webp").convert("RGBA").resize((960, 960), Image.LANCZOS)
hoja.alpha_composite(globo, (32, 32))
espada = Image.open(ARTE / "menus/espada1.webp").convert("RGBA")
espada = espada.crop(espada.getbbox())
espada = espada.resize((1240, round(espada.height * 1240 / espada.width)), Image.LANCZOS).rotate(45, Image.BICUBIC, expand=True)
sitio = ((GRANDE - espada.width) // 2, (GRANDE - espada.height) // 2)
sombra = Image.new("RGBA", hoja.size)
sombra.paste((0, 0, 0, 170), (sitio[0] + 14, sitio[1] + 20), espada.getchannel("A").point(lambda v: v * 2 // 3))
hoja.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(12)))
encima = Image.new("RGBA", hoja.size)
encima.paste(espada, sitio)
hoja.alpha_composite(encima)
hoja.resize((256, 256), Image.LANCZOS).save(ARTE / "interfaz/icono.png", optimize=True)
