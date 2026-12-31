"""Lleva las cuatro esquinas que anotó frente3d/guiones/filmar.gd (calco) a las de la imagen. python3 arte/intro/endereza.py CARPETA ANCHOxALTO
GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, sys
from multiprocessing import Pool
from PIL import Image
def cuenta(de, a):      # los ocho números de Image.PERSPECTIVE: de cada punto de la salida, su lugar en la foto
    m = []
    for (x, y), (u, v) in zip(de, a): m += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    for i in range(8):
        k = max(range(i, 8), key=lambda r: abs(m[r][i])); m[i], m[k] = m[k], m[i]; m[i] = [q / m[i][i] for q in m[i]]
        for r in range(8):
            if r != i: f = m[r][i]; m[r] = [q - f * p for q, p in zip(m[r], m[i])]
    return [r[8] for r in m]
def una(x):
    f, renglon = x; n = list(map(float, renglon.split())); W, H = map(int, sys.argv[2].split('x'))
    im = Image.open(f).convert('RGB'); im.transform((W, H), Image.PERSPECTIVE, cuenta([(0, 0), (W, 0), (W, H), (0, H)], [(u * im.width, v * im.height) for u, v in zip(n[::2], n[1::2])]), Image.BICUBIC).save(f, quality=97, subsampling=0)
if __name__ == '__main__':
    d = pathlib.Path(sys.argv[1]); fotos = sorted(d.glob('*.jpg')); r = (d / 'esquinas.txt').read_text().splitlines(); assert len(r) == len(fotos), (len(r), len(fotos))
    with Pool(8) as p: p.map(una, list(zip(fotos, r)))
