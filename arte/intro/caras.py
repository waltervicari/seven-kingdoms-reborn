"""Los retratos de 1997 y los de ahora, en la misma pared: cada uno cae encima del suyo. Los de 1997 se agrandan un número entero de veces, sin suavizar.
Cada persona, por su retrato en el juego: su número de UNIT_* y su cargo. En 1997 había tres por etnia: el del rey, el del general y otro para todos los demás
(UnitInfo::get_large_icon_ptr elige sólo por el rango). GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, sys
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'herramientas')); sys.dont_write_bytecode = True
import subprocess
NOMBRE = {1: 'NORMAN', 2: 'MAYA', 3: 'GREEK', 4: 'VIKING', 5: 'PERSIA', 6: 'CHINES', 7: 'JAPANE', 38: 'EGYPTI', 39: 'INDIAN', 40: 'ZULU'}
FONDO = (14, 12, 11)
MITICOS = {'dragon': 'L_DRAGON', 'jing_nung': 'L_CHDRAG', 'gran_sanador': 'L_PE_GOD', 'thor': 'L_VI_GOD', 'fenix': 'L_PHEONI', 'kukulcan': 'L_KUKULC', 'dominamentes': 'L_JA_GOD', 'isis': 'L_EG_GOD',
    'genio': 'L_IN_GOD', 'unkulunkulu': 'L_ZU_GOD', 'wyrm': 'M_FIREKI', 'sauroid': 'M_LIZARD', 'rokken': 'M_ROCKMA', 'haubudam': 'M_GIANTE', 'ick': 'M_GOBLIN'}      # como en arte/interfaz/retratos/caras.json
def vieja(raza, cargo=''):
    a, letra = {'rey': ('KI', 'K'), 'general': ('GI', 'G')}.get(cargo, ('LI', 'L')); quien = MITICOS[raza] if raza in MITICOS else f'{letra}_{NOMBRE[raza]}'; d = R / f'.sk/iconos/{a}'
    if not d.exists(): subprocess.run([sys.executable, str(R / 'herramientas/recursos.py'), 'extraer', str(R / f'juego/data/RESOURCE/I_UNIT{a}.RES'), str(d)], check=True, capture_output=True)
    return Image.open(d / f'{quien}.png').convert('RGB').crop((2, 2, 44, 36))      # sin el filete
def nueva(raza, cargo=''):
    quien = raza if raza in MITICOS else f'unidad{raza}{"_" + cargo if cargo else ""}'; im = Image.open(R / f'frente3d/arte/interfaz/retratos/{quien}.webp').convert('RGB'); alto = round(im.width * 34 / 42)
    return im.crop((0, im.height - alto, im.width, im.height)) if alto <= im.height else im
def pared(quienes, columnas, veces, aire, cual):
    filas = -(-len(quienes) // columnas); w, h = 42 * veces, 34 * veces; im = Image.new('RGB', (3840, 2160), FONDO)
    x0, y0 = (3840 - columnas * w - (columnas - 1) * aire) // 2, (2160 - filas * h - (filas - 1) * aire) // 2
    for k, q in enumerate(quienes):
        c = vieja(*q).resize((w, h), Image.NEAREST) if cual == 'vieja' else nueva(*q).resize((w, h), Image.LANCZOS)
        im.paste(c, (x0 + k % columnas * (w + aire), y0 + k // columnas * (h + aire)))
    return im
CARGOS = ['rey', 'general', '', 'aldeano', 'constructor', 'minero', 'obrero', 'cientifico']
DIEZ = [(1, ''), (38, 'rey'), (7, 'general'), (2, 'rey'), (4, 'rey'), (6, 'rey'), (3, ''), (40, 'rey'), (5, 'rey'), (39, 'general'), (3, 'rey'), (40, 'general'), (1, 'rey'), (7, 'rey'), (2, 'general')]
