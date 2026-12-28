"""Convierte los PNG de trabajo del atlas a WebP (los que van al repo). Necesita Pillow, que ya usa ./sk.

exact=True conserva el color debajo del alfa 0, que acá es la máscara de reino. Con argumentos, sólo los que empiezan así. El mapa propio de un edificio
va al lado de su material: el de los comunes, a frente3d/arte/edificios. Lo que empieza con el nombre de una etnia (vikinga_...), a su carpeta.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).parents[2]
CALIDAD = {"_color": 88, "_normal": 92, "_orm": 82, "_propio": 88}
for f in sorted((RAIZ / ".sk/normandos").glob("*.png")):
    if not f.stem.startswith(tuple(sys.argv[1:]) or ""):
        continue
    q = next(v for k, v in CALIDAD.items() if k in f.stem)
    comun = (RAIZ / "frente3d/arte/edificios" / f"{f.stem.removesuffix('_propio')}.tres").exists()
    etnia = RAIZ / "frente3d/arte/etnias" / f.stem.split("_")[0]
    s = (etnia if etnia.is_dir() else RAIZ / "frente3d/arte" / ("edificios" if comun else "normandos")) / f"{f.stem}.webp"
    Image.open(f).save(s, quality=q, method=5, exact=True)
    print(f"{s.name}: {s.stat().st_size / 1e6:.2f} MB")
