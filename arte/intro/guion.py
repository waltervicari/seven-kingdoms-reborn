"""Las escenas de la intro, en orden: fijas.py saca lo de ahora (FOTOS), vieja.py lo de 1997 (VIEJAS) y armar.py junta (ESCENAS).
GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, subprocess, sys
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[2]; W, H = 3840, 2160; Image.MAX_IMAGE_PIXELS = None
_FUERTES = [[5, 11, e, -12 + (e - 1) % 5 * 6, -4 if e < 6 else 4, 1] for e in range(1, 11)]      # tipo, modelo, etnia, x, z, reino
FOTOS = {
    'ciudad': {'partida': '.sk/censo/31/10800.SAV', 'calco': [[102, 101.25, 40]], 'echada': 0.75},
    'fuertes': {'partida': '.sk/partidas/B110.SAV', 'armada': True, 'donde': [116, 130.5], 'calco': [[0, -0.5, 30]], 'echada': 0.8, 'edificios': _FUERTES},
    'puerto': {'partida': '.sk/censo/e-PIRATES/00430.SAV', 'calco': [[24.4, 103.4, 24]], 'echada': 0.5},
    'dioses': {'partida': '.sk/partidas/DIEZ_PODERES.SAV', 'calco': [[109, 124.6, 40]], 'echada': 1.0},
    'batalla': {'partida': '.sk/censo/b48/00121.SAV', 'juego': [[79.5, 112.5, 34, 27, 28]], 'cielo': 'tormenta'},
    'paisaje': {'partida': '.sk/censo/ciu/00151.SAV', 'juego': [[71, 98, 62, 36, -15]]},
}
FOTOS.update({f'obra-{p}': {'partida': f'.sk/censo/1234/{p}.SAV', 'calco': [[88.5, 108, 24]], 'echada': 0.75} for p in ('09640', '09740', '09880', '10000')})
VIEJAS = {      # partida y lugar: x, z, ancho, alto, con renglones de sobra para cortar justo
    'ciudad': ('.sk/censo/31/10800.SAV', '82,90,40,23'), 'obra': ('.sk/censo/1234/{}.SAV', '70,98,36,21'), 'puerto': ('.sk/censo/e-PIRATES/00430.SAV', '8,92,34,20'), 'dioses': ('.sk/partidas/DIEZ_PODERES.SAV', '88,112,44,26'),
    'batalla': ('.sk/censo/b48/00121.SAV', '60,96,44,32'), 'prado': ('.sk/partidas/B110.SAV', '96,119,40,23'),
}
def nueva(n): return Image.open(R / f'capturas/f-{n}.jpg').convert('RGB')
def vieja(n, partida, ancho, x, z):      # el mismo rectángulo de suelo que el calco: su medio y su ancho en casilleros
    im = Image.open(R / f'capturas/v-{n}.png').convert('RGB'); x0, z0 = map(int, VIEJAS[partida][1].split(',')[:2]); a = round(ancho * 32); b = round(ancho * 18)
    i, j = round((x - ancho / 2 - x0) * 32), round((z - ancho * 9 / 32 - z0) * 32); assert i >= 0 and j >= 0 and i + a <= im.width and j + b <= im.height, (n, i, j, a, b, im.size)
    im = im.crop((i, j, i + a, j + b)); assert W % a == 0, 'que se agrande un número entero de veces'; return im.resize((W, H), Image.NEAREST)
def _calco(n):
    x, z, a = FOTOS[n]['calco'][-1]; return lambda: (vieja(n, n, a, x, z), nueva(n))
def _menu97():      # como lo pintaba OGAMMAIN.cpp: el fondo M_MAIN y las espadas SWRD-1 en (258, 194), con las letras de entonces; las que se ven hoy en la vista clásica las escribe el juego
    d = R / '.sk/iconos/if97'
    if not d.exists():
        d.parent.mkdir(parents=True, exist_ok=True); f = d.parent / 'I_IF.RES'; f.write_bytes(subprocess.run(['git', 'show', '4010b3c3:juego/data/RESOURCE/I_IF.RES'], cwd=R, check=True, capture_output=True).stdout)
        subprocess.run([sys.executable, str(R / 'herramientas/recursos.py'), 'extraer', str(f), str(d)], check=True, capture_output=True)
    im = Image.open(d / 'M_MAIN.png').convert('RGB'); s = Image.open(d / 'SWRD-1.png').convert('RGBA'); im.paste(s, (258, 194), s); return im
def menu():
    v = _menu97().crop((0, 0, 800, 540)).resize((3200, 2160), Image.NEAREST); im = Image.new('RGB', (W, H)); im.paste(v, (320, 0))
    n = Image.open(R / 'capturas/f-menu.png').convert('RGB'); return im, n.crop(((n.width - W) // 2, 0, (n.width - W) // 2 + W, H))
def fuertes():      # en 1997 el fuerte era un solo dibujo: el mismo diez veces, sobre el suelo del original y en los mismos lugares que los de ahora
    im = Image.open(R / 'capturas/v-prado.png').convert('RGB'); d = R / '.sk/iconos/firme1'
    def dibujo(n):
        q = Image.open(d / f'{n}.png'); i = q.copy(); q = q.convert('RGBA'); q.putalpha(i.point(lambda c: 0 if c in (242, 255) else 255, 'L') if i.mode == 'P' else q.getchannel('A')); return q
    casa, puerta = dibujo('CAMP_A'), dibujo('CAMP_DIR'); mx, mz = FOTOS['fuertes']['donde']
    for _, _, _, x, z, _ in _FUERTES:
        px, pz = round((mx + x - 1.5 - 96) * 32), round((mz + z - 1.5 - 119) * 32); im.paste(puerta, (px + 54, pz + 75), puerta); im.paste(casa, (px - 6, pz + 6), casa)
    x, z, a = FOTOS['fuertes']['calco'][0]; i, j = round((mx + x - a / 2 - 96) * 32), round((mz + z - a * 9 / 32 - 119) * 32)
    return im.crop((i, j, i + a * 32, j + a * 18)).resize((W, H), Image.NEAREST), nueva('fuertes')
OBRA = ['09640', '09740', '09880', '10000']      # el mismo fuerte: los cimientos, los muros, el techo y terminado
def obra():      # en la imagen fija, los cuatro momentos en cuatro franjas; en el video, uno tras otro
    x, z, a = FOTOS['obra-10000']['calco'][0]; lados = [Image.new('RGB', (W, H)) for _ in 'vn']; t = W // 4; i = (W - t) // 2
    for k, p in enumerate(OBRA):
        for l, im in zip(lados, (vieja(f'obra-{p}', 'obra', a, x, z), nueva(f'obra-{p}'))): l.paste(im.crop((i, 0, i + t - (12 if k < 3 else 0), H)), (k * t, 0))
    return lados
def cargos():
    import caras; q = [(1, c) for c in caras.CARGOS]; return caras.pared(q, 4, 20, 60, 'vieja'), caras.pared(q, 4, 20, 60, 'nueva')
def etnias():
    import caras; return caras.pared(caras.DIEZ, 5, 17, 40, 'vieja'), caras.pared(caras.DIEZ, 5, 17, 40, 'nueva')
def miticos():
    import caras; q = [(n,) for n in caras.MITICOS]; return caras.pared(q, 5, 17, 40, 'vieja'), caras.pared(q, 5, 17, 40, 'nueva')
def batalla(): return vieja('batalla', 'batalla', 40, 80, 116.25), nueva('batalla')      # calcada desde arriba, la de ahora perdía: va con la cámara del juego
def paisaje(): return nueva('paisaje')
def titulo(): return nueva('titulo')      # titulo.py --4k --cuadro 190
# Nombre, segundos y qué se ve en la imagen fija: lo de 1997 y lo de ahora, o una sola si no hay con qué compararla
ESCENAS = [('portada', 4, menu), ('ciudad', 8, _calco('ciudad')), ('obra', 7, obra), ('fuertes', 7, fuertes), ('cargos', 6, cargos), ('etnias', 5, etnias), ('puerto', 5, _calco('puerto')),
    ('dioses', 4, _calco('dioses')), ('miticos', 3, miticos), ('batalla', 6, batalla), ('paisaje', 5, paisaje), ('titulo', 5, titulo)]
