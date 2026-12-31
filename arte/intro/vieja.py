"""El mapa del juego de 1997, más grande que su ventana: abre una partida guardada en la vista clásica, en pausa y en una pantalla virtual, recorre el lugar con el
minimapa y pega los pedazos. No se dibuja ni se agranda nada: son los píxeles del original, 32 por casillero.
python3 arte/intro/vieja.py PARTIDA.SAV X,Z,ANCHO,ALTO SALIDA.png      en casilleros; X,Z es la esquina de arriba a la izquierda. GPL-3.0-or-later. Parte de 7k-moderno."""
import importlib.machinery, importlib.util, io, pathlib, shutil, subprocess, sys, time
from PIL import Image, ImageChops
R = pathlib.Path(__file__).resolve().parents[2]
C, DX, DY, VX, VY = 32, 0, 56, 18, 16            # píxeles por casillero, dónde empieza el mapa en la ventana, y cuántos casilleros se usan: el renglón 17 lleva el botón de las noticias
def modulo():
    c = importlib.machinery.SourceFileLoader('sk', str(R / 'sk')); m = importlib.util.module_from_spec(importlib.util.spec_from_loader('sk', c)); c.exec_module(m); return m
def abre(sk, partida, nombre, segundos=60):
    d = R / f'.sk/traspaso/{nombre}'; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    shutil.copy(partida, d / 'IDA.SAV'); t = pathlib.Path(partida).with_suffix('.TRASPASO')
    if t.exists(): shutil.copy(t, d / 'IDA.TRASPASO')
    (d / 'IDA.TXT').write_text('idioma en\nvelocidad 0 12\n')
    s = sk.abrir(nombre, ['-handover', str(d)], 'en')
    for _ in range(segundos * 5):
        if (d / 'ABIERTA.TXT').exists(): break
        if not sk.vivo(s['pid'], '7kaa'): sys.exit('se cerró: ' + sk.cola_log(s))
        time.sleep(.2)
    else: sys.exit('no abrió')
    time.sleep(1.5); return s
def pantalla(sk, s):
    p = subprocess.run(['import', '-window', 'root', 'png:-'], env={**__import__('os').environ, 'DISPLAY': s['display']}, capture_output=True); return Image.open(io.BytesIO(p.stdout)).convert('RGB')
def panorama(sk, s, x0, z0, ancho, alto):
    sale = Image.new('RGB', (ancho * C, alto * C)); sk.accion(s, 'key', 'x'); time.sleep(.3)
    pasos = lambda desde, cuanto, entra: sorted({min(desde + k, max(desde + cuanto - entra, 0)) for k in range(0, cuanto, entra)})
    for z in pasos(z0, alto, VY):
        for x in pasos(x0, ancho, VX):
            sk.accion(s, 'mousemove', 588 + x + VX // 2, 56 + z + 8, 'mousedown', 1); time.sleep(.15); sk.accion(s, 'mouseup', 1); time.sleep(.5)
            sale.paste(pantalla(sk, s).crop((DX, DY, DX + VX * C, DY + VY * C)), ((x - x0) * C, (z - z0) * C))
    return sale
if __name__ == '__main__':
    sk = modulo(); partida, lugar, salida = sys.argv[1:4]; s = abre(sk, partida, 'intro-' + pathlib.Path(salida).stem)
    try:
        pantalla(sk, s).save(pathlib.Path(salida).with_suffix('.ventana.png')); panorama(sk, s, *map(int, lugar.split(','))).save(salida)
    finally: sk.cerrar(s)
