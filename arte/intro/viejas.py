"""Lo de 1997 en movimiento: un panorama de la vista clásica por cada paso guardado con batalla.py. python3 arte/intro/viejas.py [--saltear N] [ESCENA...]
Cada uno es un cuadro del original, sin tocar; lo que hay entre dos pasos no existía en 1997. Queda en .sk/viejas/ESCENA/PASO.png. GPL-3.0-or-later. Parte de 7k-moderno."""
import subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[2]
LUGAR = {'ciudad': '82,90,40,23', 'puerto': '12,96,25,15', 'batalla': '68,110,30,18', 'obra': '82,101,13,14'}      # x, z, ancho, alto, en casilleros
def una(x):
    n, sav = x; sale = R / f'.sk/viejas/{n}/{sav.stem}.png'
    if sale.exists(): return True
    sale.parent.mkdir(parents=True, exist_ok=True); dentro = sale.with_name(f'{n}-{sav.stem}.png')      # el nombre es también el de la sesión: uno por partida
    for _ in range(3):
        p = subprocess.run([sys.executable, str(R / 'arte/intro/vieja.py'), str(sav), LUGAR[n], str(dentro)], cwd=R, capture_output=True, text=True)
        dentro.with_suffix('.ventana.png').unlink(missing_ok=True)
        if p.returncode == 0 and dentro.exists(): dentro.rename(sale); return True
    print('FALLA', n, sav.stem, (p.stdout + p.stderr)[-300:], flush=True); return False
if __name__ == '__main__':
    a = sys.argv[1:]; cada = 1
    if '--saltear' in a: k = a.index('--saltear'); cada = int(a[k + 1]); del a[k:k + 2]
    todo = [(n, s) for n in a or LUGAR for s in sorted((R / f'.sk/censo/v-{n}').glob('*.SAV'))[::cada]]
    with ThreadPoolExecutor(4) as e: r = list(e.map(una, todo))
    print('TERMINADO', sum(r), 'de', len(todo))
