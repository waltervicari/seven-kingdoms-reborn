"""Qué hay y dónde en muchas partidas, para elegir los encuadres de la intro. python3 arte/intro/censo.py [SEMILLA...]
Una semilla puede llevar desde qué paso, hasta cuál y cada cuánto: 1234:9300:10200:30. Deja .sk/censo/SEMILLA/PASO.SAV (con su .TRASPASO) y capturas/censo/SEMILLA.jsonl.gz. GPL-3.0-or-later. Parte de 7k-moderno."""
import gzip, importlib.machinery, importlib.util, json, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[2]
c = importlib.machinery.SourceFileLoader('sk', str(R / 'sk')); sk = importlib.util.module_from_spec(importlib.util.spec_from_loader('sk', c)); c.exec_module(sk)
TIERRA = [int(a[9:]) for a in sys.argv if a.startswith('--tierra=')]      # 1: mapas con mucho mar, donde hay barcos
def una(s):
    s, desde, hasta, cada = (s.split(':') + ['3000', '15000', '600'])[:4] if ':' not in s else s.split(':')
    n = f't{TIERRA[0]}-{s}' if TIERRA else s; d = R / f'.sk/censo/{n}'; opciones = {**({'tierra': TIERRA[0]} if TIERRA else {}), 'semilla': int(s), 'reinos': 7, 'dificultad': 4, 'config': str(d / 'config')}
    rc, t = sk.godot_sin_ventana('--script', 'res://guiones/censo.gd', '--', f'--sim={json.dumps(opciones)}', f'--carpeta={d}', f'--cada={cada}', f'--desde={desde}', f'--hasta={hasta}', limite=900)
    j = d / 'censo.jsonl'; sale = R / f'capturas/censo/{n}.jsonl.gz'; sale.parent.mkdir(parents=True, exist_ok=True)
    if j.exists(): sale.write_bytes(gzip.compress(j.read_bytes()))
    print(n, rc, [l for l in t.splitlines() if 'CENSO' in l or 'ERROR' in l][:4], flush=True)
with ThreadPoolExecutor(8) as e: list(e.map(una, [a for a in sys.argv[1:] if a[0] != '-'] or ['42', '124', '7', '777', '1234', '2024', '11', '31', '58', '99', '305', '512']))
