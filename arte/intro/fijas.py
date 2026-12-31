"""Una foto del juego por escena. SK_FILMA, si está, es el comando que lo corre en otra PC. python3 arte/intro/fijas.py [--chico] [--suelta '{...}' NOMBRE] [ESCENA...]
Las escenas están en guion.py. Deja capturas/f-ESCENA.jpg. GPL-3.0-or-later. Parte de 7k-moderno."""
import os, json, pathlib, shlex, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[2]
def una(n, t, tam):
    t = {'cuadros': 1, 'ojo': [[0, 0, 1]], 'mira': [[0, 0, 0]], 'campo': [40, 40], **t}; c = f'capturas/f-{n}'
    sim = {'partida': f'{R}/{t["partida"]}'} if 'partida' in t else t.get('sim', {'semilla': 42, 'reinos': 7, 'dificultad': 4})
    juego = ['./sk', 'godot', 'partida3d', '--nombre', f'.f-{n}', '--tamano', tam, '--cuadros', '1000000', '--fijo', '30', '--limite', '400', '--', '--sim=' + json.dumps(sim),
        f'--velocidad={t.get("velocidad", 0)}', f'--hasta={t.get("hasta", 0)}', '--calidad=maxima', '--prueba=filmar', '--toma=' + json.dumps(t), f'--carpeta={R}/{c}']
    if 'calco' in t: w, h = map(int, tam.split('x')); juego[juego.index(tam)] = f'{w * 5 // 4}x{h * 5 // 4}'      # con lugar de sobra para enderezarla
    orden = f'rm -rf {c} {c}.jpg; mkdir -p capturas; {shlex.join(juego)}; [ -f {c}/esquinas.txt ] && python3 arte/intro/endereza.py {c} {tam}; mv "$(ls {c}/*.jpg | tail -1)" {c}.jpg; rm -rf {c}'
    (R / f'{c}.jpg').unlink(missing_ok=True)
    p = subprocess.run([*os.environ.get('SK_FILMA', '').split(), 'bash', '-c', orden], cwd=R, capture_output=True, text=True)
    print(n, (R / f'{c}.jpg').exists(), [l[:300] for l in (p.stdout + p.stderr).splitlines() if 'ERROR' in l or 'at:' in l or 'no ' in l][:6], flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]; tam = '3840x2160'
    if '--chico' in a: a.remove('--chico'); tam = '1920x1080'
    if '--suelta' in a: k = a.index('--suelta'); una(a[k + 2], json.loads(a[k + 1]), tam); sys.exit()
    sys.path.insert(0, str(R / 'arte/intro')); from guion import FOTOS
    with ThreadPoolExecutor(4) as e: list(e.map(lambda n: una(n, FOTOS[n], tam), a or FOTOS))
