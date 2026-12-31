"""Sigue una partida guardada y la guarda cada tantos pasos, para elegir el momento de la batalla. python3 arte/intro/batalla.py PARTIDA NOMBRE DESDE HASTA CADA
Deja .sk/censo/NOMBRE/PASO.SAV y capturas/censo/NOMBRE.jsonl.gz. GPL-3.0-or-later. Parte de 7k-moderno."""
import gzip, importlib.machinery, importlib.util, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]
c = importlib.machinery.SourceFileLoader('sk', str(R / 'sk')); sk = importlib.util.module_from_spec(importlib.util.spec_from_loader('sk', c)); c.exec_module(sk)
partida, nombre, desde, hasta, cada = sys.argv[1:6]; d = R / f'.sk/censo/{nombre}'
rc, t = sk.godot_sin_ventana('--script', 'res://guiones/censo.gd', '--', f'--sim={json.dumps({"partida": str(R / partida), "config": str(d / "config")})}', f'--carpeta={d}', f'--cada={cada}', f'--desde={desde}', f'--hasta={hasta}', limite=600)
j = d / 'censo.jsonl'; sale = R / f'capturas/censo/{nombre}.jsonl.gz'; sale.parent.mkdir(parents=True, exist_ok=True)
if j.exists(): sale.write_bytes(gzip.compress(j.read_bytes())); r = [json.loads(l) for l in j.read_text().splitlines()]; print([(q['paso'], len(q['unidades'])) for q in r])
print(rc, [l for l in t.splitlines() if 'CENSO' in l or 'ERROR' in l][:4])
