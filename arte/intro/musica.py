"""La música de la intro, propia: re menor, 96 por minuto, un compás = 2,5 s; 27 compases, 67,5 s. La toca FluidSynth con la fuente de sonidos TimGM6mb (GPL-2).
python3 arte/intro/musica.py SALIDA.wav. Los golpes caen en los cambios de escenas.py. GPL-3.0-or-later. Parte de 7k-moderno."""
import ctypes as C, wave, random, sys
random.seed(11); L = C.CDLL('libfluidsynth.so.3'); V = C.c_void_p
for q in ('new_fluid_settings', 'new_fluid_synth'): getattr(L, q).restype = V
s = V(L.new_fluid_settings()); L.fluid_settings_setnum(s, b'synth.sample-rate', C.c_double(48000)); L.fluid_settings_setnum(s, b'synth.gain', C.c_double(.2)); L.fluid_settings_setint(s, b'synth.polyphony', 512)
L.fluid_settings_setnum(s, b'synth.reverb.room-size', C.c_double(.85)); L.fluid_settings_setnum(s, b'synth.reverb.level', C.c_double(.7))
y = V(L.new_fluid_synth(s)); assert L.fluid_synth_sfload(y, b'/usr/share/sounds/sf2/TimGM6mb.sf2', 1) >= 0
CUERDAS, CELLO, CORNO, TROMBON, TIMBAL, TAIKO, CORO, ARPA, TREMOLO, BAJO, OBOE, CAMPANA = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12
for c, p, v, pan in ((0, 48, 96, 50), (1, 42, 108, 80), (2, 60, 114, 44), (3, 57, 102, 86), (4, 47, 122, 64), (5, 116, 127, 64), (6, 52, 100, 64), (7, 46, 92, 34), (8, 44, 86, 70), (10, 43, 110, 84), (11, 68, 96, 56), (12, 14, 80, 60)):
    L.fluid_synth_program_change(y, c, p); L.fluid_synth_cc(y, c, 7, v); L.fluid_synth_cc(y, c, 10, pan); L.fluid_synth_cc(y, c, 91, 100)
L.fluid_synth_cc(y, 9, 91, 90)
E = []; B = 2.5; Q = B / 4
def n(c, k, t, d, v): E.append((max(0, t + random.uniform(0, .012)), 1, c, k, max(1, min(127, int(v))))); E.append((t + d, 0, c, k, 0))
A = {'Dm': (38, (62, 65, 69)), 'Bb': (34, (62, 65, 70)), 'F': (41, (60, 65, 69)), 'C': (36, (60, 64, 67)), 'Gm': (43, (62, 67, 70)), 'A': (33, (61, 64, 69)), 'D': (38, (62, 66, 69))}
# compás: 0-1 portada, 2-4 ciudad, 5-7 obra, 8-10 fuertes, 11-12 cargos, 13-14 caras, 15-16 puerto, 17-19 dioses, 20-21 batalla, 22-23 paisaje, 24 la chapa por caer, 25 cae, 26 el final
#    modo:  a arpa y oboe; m marcha; c caras, liviano; g grande; p pelea
P = [('Dm', 'a'), ('Bb', 'a'), ('Dm', 'a'), ('F', 'g'), ('C', 'g'), ('Dm', 'm'), ('Bb', 'm'), ('F', 'm'), ('Gm', 'm'), ('Dm', 'm'), ('A', 'm'), ('Dm', 'c'), ('Bb', 'c'), ('F', 'c'), ('C', 'c'), ('Bb', 'g'), ('F', 'g'),
     ('Gm', 'c'), ('Dm', 'p'), ('A', 'p'), ('Dm', 'p'), ('Bb', 'p'), ('F', 'g'), ('C', 'g')]
M = {0: [(62, 2), (69, 2)], 1: [(70, 1.5), (69, .5), (65, 2)], 2: [(69, 1), (74, 1), (72, 1), (69, 1)], 3: [(77, 1.5), (76, .5), (74, 1), (72, 1)], 4: [(76, 1.5), (74, .5), (72, 2)],
     5: [(74, 1), (69, .5), (74, .5), (76, 1), (77, 1)], 6: [(77, 1), (74, .5), (77, .5), (79, 1), (77, 1)], 7: [(81, 1.5), (79, .5), (77, 1), (72, 1)], 8: [(79, 1.5), (77, .5), (74, 1), (70, 1)], 9: [(77, 1), (76, .5), (74, .5), (69, 2)], 10: [(73, 1), (76, 1), (79, 1), (81, 1)],
     11: [(74, 1.5), (76, .5), (77, 2)], 12: [(77, 1.5), (76, .5), (74, 2)], 13: [(81, 1.5), (79, .5), (77, 2)], 14: [(79, 1.5), (77, .5), (76, 2)], 15: [(77, 1.5), (79, .5), (82, 2)], 16: [(81, 2), (77, 1), (72, 1)],
     17: [(70, 2), (74, 2)], 18: [(81, 1), (77, .5), (81, .5), (82, 1), (81, 1)], 19: [(76, 1), (77, 1), (79, 1), (81, 1)], 20: [(74, 1), (69, .5), (74, .5), (76, 1), (77, 1)], 21: [(82, 1.5), (81, .5), (79, 1), (77, 1)], 22: [(81, 1.5), (79, .5), (77, 1), (81, 1)], 23: [(84, 2), (82, 1), (79, 1)]}
FUERZA = [40, 48, 58, 86, 88, 72, 78, 84, 88, 92, 96, 62, 64, 70, 74, 90, 94, 60, 104, 106, 108, 108, 104, 106]
def tim(b): return b + 12 if b < 36 else b
for b, (ac, modo) in enumerate(P):
    t = b * B; bajo, tr = A[ac]; v = FUERZA[b]; largo = B * .99
    for k in tr:
        n(CUERDAS, k, t, largo, v * .8); n(CORO, k, t, largo, v * (.62 if modo in 'ac' else .82))
        if modo in 'gp': n(CUERDAS, k + 12, t, largo, v * .62); n(CORO, k + 12, t, largo, v * .6)
    n(BAJO, bajo, t, largo, v)
    if modo in 'acg':
        for i in range(8): n(ARPA, (tr + tuple(x + 12 for x in tr))[(0, 1, 2, 3, 4, 3, 2, 1)[i]], t + i * Q / 2, Q, 46 + v * .35)
    if modo in 'ac': n(CELLO, bajo + 12, t, largo, v * .7)
    if modo == 'c' and b != 17:
        for i in range(4): n(TAIKO, 50, t + i * Q, .4, 52 if i else 70)
    if modo in 'mg':
        for i in range(8): n(CELLO, bajo + 12 + (0, 0, 7, 0, 12, 0, 7, 0)[i], t + i * Q / 2, Q * .4, v * (1 if i % 2 == 0 else .7))
        for g, f in ((0, 112), (1, 82), (2, 102), (2.5, 72), (3, 88)): n(TAIKO, 41 if f > 100 else 46, t + g * Q, .8, f)
        n(TIMBAL, tim(bajo), t, 1.4, 88)
    if modo == 'p':
        for i in range(16): n(CELLO, bajo + 12 + (0, 0, 12, 0, 7, 0, 12, 0, 0, 0, 12, 0, 7, 0, 12, 0)[i], t + i * Q / 4, Q * .2, v if i % 4 == 0 else v * .72)
        for g, f in ((0, 125), (.75, 90), (1.5, 105), (2, 120), (2.75, 90), (3, 108), (3.25, 85), (3.5, 105)): n(TAIKO, 38 if f > 115 else 45, t + g * Q, .7, f)
        n(TIMBAL, tim(bajo), t, 1.2, 112); n(TIMBAL, tim(bajo), t + 2 * Q, 1.2, 98); n(9, 36, t, 1, 116); n(TROMBON, bajo + 12, t, B * .95, 90)
        for k in tr: n(TREMOLO, k + 12, t, B * .98, 66)
    g = t
    for k, d in M[b]:
        if modo in 'ac': n(OBOE, k, g, d * Q * .98, 60 + v * .28)
        else: n(CORNO, k - 12, g, d * Q * .95, 100); n(TROMBON, k - 24, g, d * Q * .92, 72)
        if modo in 'gp': n(CUERDAS, k + 12, g, d * Q * .98, 92)
        if modo == 'p': n(CORO, k, g, d * Q * .98, 98)
        g += d * Q
def redoble(desde, hasta, a=34, b=100):
    m = round((hasta - desde) * 16)
    for i in range(m): f = a + (b - a) * i / m; n(TIMBAL, 45, (desde + i / 16) * B, .2, f); n(9, 38, (desde + i / 16) * B, .1, f * .6)
def golpe(b, f=120): t = b * B; n(TAIKO, 36, t, 2, f); n(TAIKO, 41, t, 1.5, f * .9); n(TIMBAL, 38, t, 2, f); n(9, 49, t, 3, f * .9)
# el paso de lo viejo a lo nuevo: el arpa y las campanas suben con la luz, y al llegar cae el acorde
for desde, hasta in ((.75, 1.33), (2.93, 3.6), (15.58, 16.15)):
    notas = (62, 65, 69, 74, 77, 81, 86, 89, 93)
    for i, k in enumerate(notas): q = (desde + (hasta - desde) * i / len(notas)) * B; n(ARPA, k, q, 1.2, 84); n(CAMPANA, k, q, .8, 46)
golpe(3.6 - .6, 96); golpe(7.83, 92); golpe(5, 88)
for i in range(10): n(TAIKO, 43 + i % 3, (9 + i / 8) * B, .5, 96); n(CAMPANA, (74, 77, 81, 77, 81, 86, 81, 86, 89, 93)[i], (9 + i / 8) * B, .6, 66)      # un fuerte cada medio tiempo
for i in range(8): n(CAMPANA, (74, 77, 81, 86, 77, 81, 86, 89)[i], (11 + (138 + i * 9.4) / 150) * B, .6, 62)      # cada cargo que se da vuelta
redoble(10.5, 11, 40, 84); redoble(17.25, 17.75, 40, 112); golpe(17.753, 125); redoble(19.5, 20); golpe(20, 112); golpe(20.753, 127); golpe(22, 104); redoble(23.5, 24)
t = 24 * B                                                          # se apaga todo: queda la pared, y el redoble que trae la chapa
for c, k in ((TAIKO, 36), (TIMBAL, 38), (9, 49), (BAJO, 38), (TROMBON, 38), (CORNO, 50)): n(c, k, t, .6, 112)
for k in (50, 57, 62, 65): n(CUERDAS, k, t, B * .98, 62); n(CORO, k + 12, t, B * .98, 58); n(TREMOLO, k + 12, t, B * .98, 56)
for k, a, d in ((69, 24.25, .25), (74, 24.5, .25), (77, 24.75, .23)): n(CORNO, k - 12, a * B, d * B, 84)
redoble(24.4, 25, 30, 118)
golpe(25, 127); n(9, 36, 25 * B, 1, 124)
for b, ac, d in ((25, 'Bb', .5), (25.5, 'C', .5), (26, 'D', .62)):
    t = b * B; bajo, tr = A[ac]
    for k in tr: n(CUERDAS, k, t, d * B, 95); n(CUERDAS, k + 12, t, d * B, 75); n(CORO, k, t, d * B, 104); n(CORO, k + 12, t, d * B, 84); n(CORNO, k - 12, t, d * B, 98); n(TROMBON, k - 12, t, d * B, 78)
    n(BAJO, bajo, t, d * B, 108); n(TIMBAL, tim(bajo), t, 2, 116); n(TAIKO, 36, t, 2, 116)
for k, b, d in ((77, 25, .25), (74, 25.25, .25), (76, 25.5, .25), (79, 25.75, .25), (78, 26, .62)): n(CORNO, k, b * B, d * B * .98, 112); n(TROMBON, k - 12, b * B, d * B * .98, 92); n(CUERDAS, k + 12, b * B, d * B * .98, 100)
golpe(26, 116)
FIN = 67.5; E.sort(); pos = 0; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
def hasta(t):
    global pos
    k = int(t * 48000) - pos
    if k > 0: b = (C.c_short * (2 * k))(); L.fluid_synth_write_s16(y, k, b, 0, 2, b, 1, 2); w.writeframes(bytes(b)); pos += k
for t, on, c, k, v in E:
    if t >= FIN: break
    hasta(t); L.fluid_synth_noteon(y, c, k, v) if on else L.fluid_synth_noteoff(y, c, k)
hasta(FIN); w.close()
