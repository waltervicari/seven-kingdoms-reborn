"""Termina las fotos de los botones que sacó guiones/fotos_botones.gd, en la carpeta que se le dice: python3 arte/laminas/botones.py CARPETA

Los edificios: les pone su sombra abajo, los achica y los deja, sin fondo, en frente3d/arte/interfaz/edificios. Las armas y los barcos: quedan en .sk/retratos, para que
arte/interfaz/retratos/marco.py les ponga el fondo y el filete, como a los demás retratos. GPL-3.0-or-later. Parte de 7k-moderno."""
import multiprocessing
import pathlib
import sys

from PIL import Image, ImageChops, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SALE = RAIZ / "frente3d/arte/interfaz/edificios"
ICONOS = RAIZ / ".sk/retratos"
EDIFICIO, ICONO = (384, 336), (736, 608)
IMPORTAR = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://arte/interfaz/edificios/%s"

[params]

compress/mode=2
compress/high_quality=true
mipmaps/generate=true
mipmaps/limit=-1
process/fix_alpha_border=true
detect_3d/compress_to=0
"""


def con_sombra(foto, sombra, cuanta):
    """La figura encima de su sombra, que hacia el borde se va: así no se nota dónde termina la foto."""
    luz = sombra.convert("L").resize(foto.size, Image.LANCZOS)
    blanco = max(1, luz.getextrema()[1])
    oscuro = luz.point(lambda v: round(255 * cuanta * (1 - min(1, v / blanco)))).filter(ImageFilter.GaussianBlur(foto.width / 300))
    a, b = foto.size
    m = round(a * .06)
    aire = Image.new("L", foto.size, 0)
    aire.paste(255, (m, m, a - m, b - m))
    abajo = Image.new("RGBA", foto.size, (16, 12, 10, 0))
    abajo.putalpha(ImageChops.multiply(oscuro, aire.filter(ImageFilter.GaussianBlur(m / 2))))
    abajo.alpha_composite(foto)
    return abajo


def terminar(f):
    """Cuánto pesa la de un edificio; 0 si es un ícono."""
    edificio = f.stem.startswith("edificio")
    clave = f.stem.rsplit("_r", 1)[0] if edificio else f.stem
    foto = Image.open(f).convert("RGBA").resize(EDIFICIO if edificio else ICONO, Image.LANCZOS, reducing_gap=3)
    if (sombra := f.with_name(f"{clave}_sombra.png")).exists():
        foto = con_sombra(foto, Image.open(sombra), .62 if edificio else .5)
    if not edificio:
        foto.save(ICONOS / f"{f.stem}.png")
        return 0
    va = SALE / f"{f.stem}.webp"
    a_medias = va.with_name("." + va.name)      # si se corta, no queda una rota en su lugar
    foto.save(a_medias, format="WEBP", quality=88, method=6)
    a_medias.replace(va)
    if not (cual := va.with_name(va.name + ".import")).exists():
        cual.write_text(IMPORTAR % va.name)
    return va.stat().st_size


if __name__ == "__main__":
    SALE.mkdir(parents=True, exist_ok=True)
    ICONOS.mkdir(parents=True, exist_ok=True)
    fotos = [f for f in sorted(pathlib.Path(sys.argv[1]).glob("*.png")) if not f.stem.endswith("_sombra")]
    with multiprocessing.Pool(4) as varios:
        pesan = varios.map(terminar, fotos, chunksize=1)
    for f, pesa in zip(fotos, pesan):
        if not pesa:
            print(f"icono {f.stem}")
    print(f"{sum(p > 0 for p in pesan)} edificios, {sum(pesan) / 1e6:.1f} MB en {SALE}")
