"""Filma en el juego las tomas de la intro. SK_FILMA, si está, es el comando que lo corre en otra PC. python3 arte/intro/filmar.py ANCHO [TOMA...]
Los cuadros quedan allá, en .sk/video/ANCHO/TOMA/, ya enderezados: los junta componer.py. Van con la misma partida y los mismos pasos que lo de 1997 (viejas.py), así que en cada
segundo los dos lados muestran el mismo momento. GPL-3.0-or-later. Parte de 7k-moderno."""
import os, json, pathlib, shlex, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from escenas import TOMAS, CPS
R = pathlib.Path(__file__).resolve().parents[2]
def una(n, ancho):
    t = {'ojo': [[0, 0, 1]], 'mira': [[0, 0, 0]], 'campo': [40, 40], **TOMAS[n]}; alto = ancho * 9 // 16; calco = 'calco' in t; f = 5 if calco else 4      # con lugar de sobra para enderezarla
    c = f'{R}/.sk/video/{ancho}/{n}'; tam = f'{ancho * f // 4}x{alto * f // 4}'
    juego = ['./sk', 'godot', 'partida3d', '--nombre', f'.v-{ancho}-{n}', '--tamano', tam, '--cuadros', '1000000', '--fijo', str(CPS), '--limite', '3000', '--', '--sim=' + json.dumps({'partida': f'{R}/{t["partida"]}'}),
        f'--velocidad={t.get("velocidad", 12)}', '--calidad=maxima', '--prueba=filmar', '--toma=' + json.dumps(t), f'--carpeta={c}']
    orden = f'rm -rf {c}; mkdir -p {c}; {shlex.join(juego)}; ' + (f'python3 arte/intro/endereza.py {c} {ancho}x{alto}; ' if calco else '') + f'echo CUADROS $(ls {c} | grep -c jpg)'
    # el tope de memoria de allá es de todos los trabajos juntos: se espera a que haya lugar, y si igual la cortan (-9) se filma de nuevo
    espera = 'for i in $(seq 90); do m=$(systemctl --user show sk7k.slice -p MemoryCurrent --value); f=$(awk "/^(inactive_file|active_file) / {s+=\\$2} END {printf \\"%d\\", s}" /sys/fs/cgroup/user.slice/user-$UID.slice/user@$UID.service/sk7k.slice/memory.stat); [ $((m - f)) -lt 19000000000 ] && break; sleep 5; done; '
    for vez in range(6):
        p = subprocess.run([*os.environ.get('SK_FILMA', '').split(), 'bash', '-c', espera + orden], cwd=R, capture_output=True, text=True); s = (p.stdout + p.stderr).splitlines(); cuantos = [l for l in s if l.startswith('CUADROS')]
        print(n, p.returncode, cuantos, [l[:300] for l in s if 'ERROR' in l and 'captura válida' not in l or 'Error' in l or 'at:' in l or 'Killed' in l or '-9' in l][:8], flush=True)
        if cuantos == [f'CUADROS {t["cuadros"]}']: return
if __name__ == '__main__':
    a = sys.argv[1:]
    with ThreadPoolExecutor(3 if int(a[0]) < 2000 else 1) as e:      # en 4K, de a una: la memoria de allá es de todos
        list(e.map(lambda n: una(n, int(a[0])), a[1:] or TOMAS))
    print('TERMINADO')
