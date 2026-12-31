"""Cuántos barcos hay en cada escenario del juego, para la escena del mar. python3 arte/intro/censo_escenarios.py. GPL-3.0-or-later. Parte de 7k-moderno."""
import importlib.util, pathlib, json, sys
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[2]; import importlib.machinery
c = importlib.machinery.SourceFileLoader('sk', str(R / 'sk')); sk = importlib.util.module_from_spec(importlib.util.spec_from_loader('sk', c)); c.exec_module(sk)
def una(a):
    d = R / f'.sk/censo/e-{a.stem}'.replace('&', 'y')
    rc, t = sk.godot_sin_ventana('--script', 'res://guiones/censo.gd', '--', f'--sim={json.dumps({"escenario": f'{a.parent.name}/{a.name}', "config": str(d / "config")})}', f'--carpeta={d}', '--cada=400', '--desde=30', '--hasta=2400', limite=300)
    r = []
    if (d / 'censo.jsonl').exists():
        for l in (d / 'censo.jsonl').read_text().splitlines():
            q = json.loads(l); b = [u for u in q['unidades'] if u[0] in (14, 15, 16, 17) and u[4] >= 0]; p = [h[4:6] for h in q['edificios'] if h[0] == 9 and not h[8]]
            r.append((q['paso'], len(b), [(u[0], u[2], u[4], u[5]) for u in b][:14], p[:6]))
    print(a.name, rc, [l for l in t.splitlines() if 'ERROR' in l or 'no ' in l][:2], r[0] if r else '', max(r, key=lambda x: x[1]) if r else '', flush=True)
with ThreadPoolExecutor(8) as e: list(e.map(una, sorted((R / 'juego/data').glob('SCENARI*/*.SCN'))))
