"""Los ruidos de la intro, hechos con cuentas: la luz que barre, la ola, los martillos, las fichas, los truenos y la chapa. Nada sale de los archivos del juego.
python3 arte/intro/efectos.py SALIDA.wav. Con numpy: en la oficina. GPL-3.0-or-later. Parte de 7k-moderno."""
import sys, wave
import numpy as np
from escenas import *
F = 48000; az = np.random.default_rng(3); todo = np.zeros((TOTAL * F // CPS + F, 2))
def pone(cuadro, s, vol, lado=0.):      # lado: -1 izquierda, 1 derecha; puede cambiar a lo largo
    i = round(cuadro * F / CPS); s = s[:len(todo) - i]; l = np.broadcast_to(lado, s.shape) if np.ndim(lado) == 0 else np.interp(np.linspace(0, 1, len(s)), np.linspace(0, 1, len(lado)), lado)
    todo[i:i + len(s), 0] += s * vol * np.sqrt((1 - l) / 2); todo[i:i + len(s), 1] += s * vol * np.sqrt((1 + l) / 2)
def ruido(seg, bajo, alto):      # ruido entre dos tonos que pueden ir cambiando
    n = int(seg * F); t = 2048; q = np.zeros(n + 2 * t); r = az.normal(size=n + 2 * t); v = np.hanning(t); f = np.fft.rfftfreq(t, 1 / F)
    for i in range(0, n + t, t // 4):
        x = min(1, i / n); a, b = (np.interp(x, np.linspace(0, 1, len(c)), c) for c in (bajo, alto)); q[i:i + t] += np.fft.irfft(np.fft.rfft(r[i:i + t] * v) * np.exp(-np.maximum(np.log2(np.maximum(f, 1) / b), 0) ** 2 * 3 - np.maximum(np.log2(a / np.maximum(f, 1)), 0) ** 2 * 3)) * v
    q = q[t:t + n]; return q / np.abs(q).max()
def forma(n, *puntos): x, y = zip(*puntos); return np.interp(np.linspace(0, 1, n), x, y)
def pasa(a, b, vol, lado=(-.8, .8), de=(300, 900, 500), hasta=(1500, 6500, 2500)):
    s = ruido((b - a) / CPS + .9, de, hasta); pone(a - 12, s * forma(len(s), (0, 0), (.45, 1), (.62, .7), (1, 0)) ** 1.6, vol, np.array(lado))
def trueno(vol, seg=3.6):
    n = int(seg * F); t = np.arange(n) / F; s = ruido(seg, (45, 35), (2600, 260, 130, 90)) * np.exp(-t * 1.15) * (1 + .7 * np.interp(t, np.linspace(0, seg, 40), az.random(40))); s += .9 * ruido(seg, (900, 500), (9000, 3000)) * np.exp(-t * 16); return s / np.abs(s).max() * vol
def madera(tono, seg=.16): t = np.arange(int(seg * F)) / F; return (np.sin(2 * np.pi * tono * t) + .6 * np.sin(2 * np.pi * tono * 2.71 * t) + .5 * ruido(seg, (800,), (5000,))) * np.exp(-t * 42) / 2
def golpe(seg=2.2): t = np.arange(int(seg * F)) / F; return np.sin(2 * np.pi * (38 * t + 22 * (1 - np.exp(-t * 9)) / 9 * 2)) * np.exp(-t * 2.4) + .5 * ruido(seg, (60,), (900, 200)) * np.exp(-t * 9)
e = EMPIEZA
pone(0, ruido(6, (150, 200), (500, 700, 450)) * forma(6 * F, (0, 0), (.3, 1), (1, 0)), .10)
pasa(e['portada'] + 112, e['portada'] + 200, .34); pasa(e['ciudad'] + 140, e['ciudad'] + 236, .36)
for k in range(26): q = 14 + k * 12 + az.integers(0, 5); pone(e['obra'] + q, madera(az.uniform(420, 900)), az.uniform(.10, .2), az.uniform(-.6, .6))
pasa(e['obra'] + 336, e['obra'] + 398, .26, (.3, -.8)); pone(e['obra'] + 330, golpe(1.4), .24)
for i in range(10): x = -.7 + (i % 5) * .35; q = e['fuertes'] + 150 + i * 18.75; pasa(q, q + 8, .16, (x, x), (500, 900), (3000, 7000)); pone(q, golpe(.9), .22, x)
for i in range(8): pone(e['cargos'] + 131 + i * 9.4, madera(1500 + 60 * i, .07), .12, -.6 + i % 4 * .4)
pasa(e['cargos'] + 56, e['cargos'] + 96, .2, (0, 0))
for i in range(15): pone(e['etnias'] + 75 + (i % 5 + i // 5) * 12.5 + i * .7, madera(1300 + 45 * i, .07), .07, -.6 + i % 5 * .3)
pasa(e['puerto'] + 88, e['puerto'] + 172, .5, (.8, -.8), (90, 160, 110), (900, 3800, 1200)); pone(e['puerto'] + 150, ruido(3.2, (150, 200), (1100, 700, 1000)) * forma(int(3.2 * F), (0, 0), (.3, .8), (.6, .45), (.8, .7), (1, 0)), .13)
pone(e['miticos'] + 113, trueno(1), .62); pone(e['batalla'] + 113, trueno(1), .7); pone(e['batalla'] + 175, trueno(1, 3), .2, .6)
s = ruido(3.4, (180, 220), (900, 1400, 800)) * forma(int(3.4 * F), (0, 0), (.3, 1), (.8, .8), (1, 0)); pone(e['batalla'] + 113, s, .12)
for k in range(34): t = np.arange(int(.35 * F)) / F; h = az.uniform(1700, 3300); pone(e['batalla'] + az.uniform(118, 285), sum(np.sin(2 * np.pi * h * m * t) / (j + 1) for j, m in enumerate((1, 1.47, 2.09, 2.56))) * np.exp(-t * az.uniform(14, 26)), az.uniform(.012, .035), az.uniform(-.8, .8))      # los aceros, lejos
pone(e['paisaje'], ruido(5.4, (150, 250), (600, 1000, 500)) * forma(int(5.4 * F), (0, 0), (.3, 1), (1, 0)), .10)
pasa(e['titulo'] + 118, e['titulo'] + 150, .3, (0, 0)); pone(e['titulo'] + 150, golpe(), .7); pone(e['titulo'] + 150, madera(210, .3), .4)
todo = todo[:TOTAL * F // CPS]; print('más alto', np.abs(todo).max()); w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(F); w.writeframes((np.clip(todo * .8, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
