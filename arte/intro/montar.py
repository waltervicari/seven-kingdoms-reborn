"""El video terminado: une las escenas de componer.py y les pone la música y los ruidos. GPL-3.0-or-later. Parte de 7k-moderno.
python3 arte/intro/montar.py ANCHO CARPETA [--borrador]      en la oficina; de una vez: intro-7k-reborn.mp4, la liviana de 1080p y los .ogv de 30 y de 60 para probar en el juego; con --borrador, sólo borrador.mp4"""
import pathlib, subprocess, sys
from escenas import *
R = pathlib.Path(__file__).resolve().parents[2]; ancho = int(sys.argv[1]); V = R / f'.sk/video/{ancho}'; D = R / sys.argv[2]; D.mkdir(parents=True, exist_ok=True); S = R / '.sk/video'; seg = TOTAL / CPS
def corre(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)
for n, _ in ESCENAS:
    q = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', V / f'{n}.mp4'], capture_output=True, text=True).stdout.strip(' ,\n')
    if q != str(DURA[n]): sys.exit(f'{n}: {q} cuadros en vez de {DURA[n]}')
(V / 'lista.txt').write_text(''.join(f"file '{n}.mp4'\n" for n, _ in ESCENAS))
corre('-i', S / 'musica.wav', '-i', S / 'efectos.wav', '-filter_complex', f'[0:a]volume=3dB[m];[1:a]aecho=0.9:0.6:70|150|270:0.16|0.1|0.06[e];[m][e]amix=inputs=2:normalize=0,atrim=0:{seg},afade=t=in:d=0.05,afade=t=out:st={seg - 2.2}:d=2.2,alimiter=limit=0.8:attack=4:release=120:level=0[a]', '-map', '[a]', '-ar', 48000, S / 'sonido.wav')
T = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-map_metadata', '-1']
ent = ['-f', 'concat', '-safe', 0, '-i', V / 'lista.txt', '-i', S / 'sonido.wav', '-map', '0:v', '-map', '1:a', '-t', seg]
if '--borrador' in sys.argv: corre(*ent, '-c:v', 'libx264', '-preset', 'medium', '-crf', 19, *T, '-c:a', 'aac', '-b:a', '192k', D / 'borrador.mp4'); sys.exit()
corre(*ent, '-c:v', 'libx264', '-preset', 'slow', '-crf', 17, '-maxrate', '90M', '-bufsize', '120M', '-profile:v', 'high', '-g', 120, *T, '-c:a', 'aac', '-b:a', '256k', D / 'intro-7k-reborn.mp4')
# en la liviana, los cuadros enteros sólo al empezar cada escena y en los relámpagos: en medio de una imagen quieta se ve un salto de nitidez
claves = '5.25,12.75,20.25,27.75,32.75,37.75,42.75,44.3833,50,51.8833,55.25,60.25'
chico = ['-force_key_frames', claves, '-vf', 'scale=1920:1080:flags=area']; tasa = ['-c:v', 'libx264', '-preset', 'slow', '-b:v', '2950k', '-maxrate', '8M', '-bufsize', '12M', '-g', 600, '-keyint_min', 30, '-profile:v', 'high']; pasa = ['-passlogfile', V / 'pasa']
corre(*ent[:6], '-t', seg, *chico, *tasa, '-pass', 1, *pasa, '-an', '-f', 'null', '-'); corre(*ent, *chico, *tasa, '-pass', 2, *pasa, *T, '-c:a', 'aac', '-b:a', '160k', D / 'intro-7k-reborn-liviana.mp4')
for f in (30, 60): corre(*ent, '-vf', f'fps={f},scale=1920:1080:flags=area', '-pix_fmt', 'yuv420p', '-c:v', 'libtheora', '-q:v', 5, '-g', 60, '-c:a', 'libvorbis', '-q:a', 5, D / f'intro-{f}.ogv')
for f in sorted(D.glob('intro-*')): print(f'{f.name}: {f.stat().st_size / 1e6:.1f} MB')
