#!/usr/bin/env python3
"""De los videos de vivos.py, los del juego: frente3d/arte/interfaz/retratos_vivos/NOMBRE.ogv, unos 15 segundos sin sonido que se repiten solos, a 172x142: el doble de los 86x71 puntos del
panel, justo lo que pide 4K, y a 1080 cada punto de la pantalla sale de cuatro enteros. GPL-3.0-or-later. Parte de 7k-moderno.

  arte/interfaz/retratos/vivos_video.py [--de .sk/retratos-vivos] [--a CARPETA] NOMBRE...

El modelo corre apenas el color y devuelve la cara un poco más blanda. Por eso no se usa su cuadro, sino lo que cambió: retrato + (cuadro - primero) - lo que no cerró al final, repartido, si es de los que vuelven solos.
Así el primer cuadro ES el retrato quieto y todo cierra. Van 32 por segundo, y los que faltan se calculan siguiendo el movimiento.
El modelo cierra los ojos despacio, como con sueño. En «parpadeos» de vivos.json está de qué cuadro a qué cuadro, y ese pedazo pasa en medio segundo (o en los cuadros que diga un tercer número); lo demás, apenas más lento.
Cada retrato tiene dos partes. La primera, con «vuelve», empieza y termina en él: casi quieto, pestañea. En la segunda respira hondo o gira la cabeza; va y después vuelve, pasada al revés y
frenando donde se da vuelta. Se corta donde la cabeza ya se corrió lo mismo que en todos (LLEGA; «llega» o «hasta», para uno solo), y así ninguna gira de más. La vuelta entera, unos 15 segundos:
quieto, el movimiento, lo quieto al revés y el movimiento a la mitad: no se nota que se repite. «ritmo» es la velocidad: 0.6, más lento.
Un solo cuadro entero, el primero (-g 1024): con uno por segundo, la imagen latía a cada uno.
De cada uno dice cuánto se mueve y cuánto se corrió el color."""
import argparse
import json
import math
import pathlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
import medir_vivos  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
QUIETOS = RAIZ / "frente3d/arte/interfaz/retratos"
W, H = 172, 142
ESPERA = 12        # cuadros de los 32 por segundo que se queda mirando antes de volver
VECES = 4
# los que no vuelven solos: cuántos puntos del panel se corre la cara antes de volver, y en cuántos segundos
LLEGA = {"respira": (3.0, 1.5), "respira_hueso": (3.0, 1.5), "gira": (6.5, 2.0), "gira_perfil": (6.0, 2.0)}
PARPADEO = 8       # cuadros de los 16 por segundo: medio segundo
TOPE = 440 * 1024  # por video: los 54, menos de 25 MB
LENTO = 1.25       # lo más que se estira lo demás para volver a los cinco segundos
RECETAS = json.loads((AQUI / "vivos.json").read_text())["cada_uno"]


def leer(ruta, W, H, hasta=None):
    """Los cuadros, en RGB. Con «hasta», los de un video hasta ése, y entre cada dos, tres más calculados siguiendo el movimiento: así despacio también va suave."""
    antes = f"trim=end_frame={hasta + 1},tpad=stop_mode=clone:stop=3,scale={2 * W}:{2 * H}:flags=area,minterpolate=fps={16 * VECES}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:me=epzs:vsbmc=1:scd=none," if hasta else ""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-vf", f"{antes}scale={W}:{H}:flags=area+accurate_rnd+full_chroma_int,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return [r[k:k + W * H * 3] for k in range(0, len(r), W * H * 3)]


def cuadros_de(ruta):
    return int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(ruta)], capture_output=True, check=True, text=True).stdout.strip(",\n"))


def media(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def de_mas(pares):
    """Cuánto se corrió cada uno de los 256 valores: la mediana de cada franja de claridad, y de una a la otra, derecho."""
    hitos = []
    for desde, hasta in ((0, 16), (16, 40), (40, 70), (70, 100), (100, 140), (140, 190), (190, 256)):
        s = sorted((x - p, x) for p, x in pares if desde <= p < hasta)
        if len(s) > 200:
            hitos.append((sum(x for _, x in s) / len(s), s[len(s) // 2][0] * 0.5 + 0.5 * sum(d for d, _ in s[len(s) // 4:-(len(s) // 4)]) / len(s[len(s) // 4:-(len(s) // 4)])))
    if not hitos:
        return [0.0] * 256
    r = []
    for v in range(256):
        antes = max((h for h in hitos if h[0] <= v), default=hitos[0])
        despues = min((h for h in hitos if h[0] >= v), default=hitos[-1])
        r.append(antes[1] if antes[0] == despues[0] else antes[1] + (despues[1] - antes[1]) * (v - antes[0]) / (despues[0] - antes[0]))
    return r


def tiempos(n, parpadeos, frena, ritmo):
    """En qué momento del video de n cuadros cae cada cuadro de los que salen."""
    paso = 1 / 16
    apuro = [ritmo] * (n * 16)
    for desde, hasta, *dura in parpadeos:
        cuanto = max(1.0, (hasta - desde) / (dura[0] if dura else PARPADEO))
        for k in range(len(apuro)):
            t = (k + 0.5) * paso
            cerca = max(0.0, min(1.0, (min(t - desde, hasta - t) + 1.5) / 3))      # entra y sale en tres cuadros
            apuro[k] = max(apuro[k], ritmo + (cuanto - ritmo) * cerca * cerca * (3 - 2 * cerca))
    if frena:              # donde se da vuelta, que se detenga de a poco
        for k in range(len(apuro)):
            t = (k + 0.5) * paso
            for falta, cuanto in ((n - t, min(14, 0.7 * n)), (t, min(6, 0.3 * n))):
                if falta < cuanto:
                    apuro[k] *= 0.25 + 0.75 * math.sin(math.pi / 2 * falta / cuanto)
    lleva = [0.0]
    for v in apuro:
        lleva.append(lleva[-1] + paso / v)
    salen = round(max(lleva[-1], min(n, lleva[-1] * LENTO)) * 2)
    r, k = [], 0
    for q in range(salen):
        x = q * lleva[-1] / salen
        while lleva[k + 1] <= x:
            k += 1
        r.append((k + (x - lleva[k]) / (lleva[k + 1] - lleva[k])) * paso)
    return r


def parte(ruta, quieto, r, W, H, menos=1.0):
    """Los cuadros que salen de un video, y lo que se midió."""
    n = round(r["hasta"] * (1 + menos) / 2) if "hasta" in r else cuadros_de(ruta) - 1
    ritmo = r.get("ritmo", 1.0)
    if r["cabeza"] in LLEGA and "hasta" not in r and not r.get("vuelve"):      # hasta donde la cabeza se corrió lo mismo que en todos
        va = medir_vivos.curva(ruta)
        n = next((t for t, x in enumerate(va) if t >= 2 and x >= r.get("llega", LLEGA[r["cabeza"]][0])), va.index(max(va)))
        n = n if menos == 1.0 else next(t for t, x in enumerate(va) if t >= 2 and (x >= va[n] * menos or t == n))
        ritmo = r.get("ritmo", max(0.2, min(1.0, n / 16 / LLEGA[r["cabeza"]][1])))
    f = leer(ruta, W, H, n)
    primero, ultimo = f[0], n * VECES
    vuelve = r.get("vuelve", False)
    # El modelo aclara la imagen después del primer cuadro, más lo claro que lo oscuro. Se mide en lo que casi no se mueve, por color y por claridad, y se le saca a todo el cuadro
    fijos = [k for k in range(0, len(primero), 3) if all(abs(f[t][k + c] - primero[k + c]) < 18 for t in range(ultimo, 0, -max(1, min(8 * VECES, ultimo // 4))) for c in range(3))]
    corrido = 0.0

    def sin_correr(t):
        nonlocal corrido
        if t == 0:
            return primero
        tabla = [de_mas([(primero[k + c], f[t][k + c]) for k in fijos]) for c in range(3)]
        if not vuelve or len(fijos) < 0.2 * W * H:      # se movió: lo quieto es casi todo fondo, y de un fondo rojo no se sabe cuánto azul se corrió la cara
            tabla = [[min(x, key=abs) for x in zip(*tabla)]] * 3
        tabla = [[max(-14.0, min(14.0, x)) for x in y] for y in tabla]
        corrido = max(corrido, *(abs(x) for c in tabla for x in c))
        return [x - tabla[k % 3][x] for k, x in enumerate(f[t])]

    no_cierra = [u - p for u, p in zip(sin_correr(ultimo), primero)] if vuelve else [0.0] * len(primero)
    cuando = [min(t * VECES, ultimo) for t in tiempos(n, r.get("parpadeos", []), not vuelve, ritmo)]
    # lo que el modelo le cambió al retrato (q - p) se devuelve donde nada se movió; donde la cabeza ya está en otro lado, dejaría su sombra
    cuadros = {}
    for t in {*map(int, cuando), *(min(int(t) + 1, ultimo) for t in cuando), ultimo}:
        d = [x - p - z * t / ultimo for x, p, z in zip(sin_correr(t), primero, no_cierra)]
        cuadros[t] = bytes(max(0, min(255, round(p + e + (q - p) * max(0.0, 1.0 - abs(e) / 24)))) for q, p, e in zip(quieto, primero, d))
    if not vuelve:
        cuando = cuando + [ultimo] * (1 + ESPERA) + cuando[:0:-1]
    lejos = {t: media(c, quieto) for t, c in cuadros.items()}
    mas = max(lejos, key=lejos.get)
    salen = []
    for t in cuando:
        c, d, w = cuadros[int(t)], cuadros[min(int(t) + 1, ultimo)], round((t - int(t)) * 256)
        salen.append(c if w == 0 else bytes((x * (256 - w) + y * w + 128) >> 8 for x, y in zip(c, d)))
    return salen, (f"{ruta.stem}: hasta el cuadro {n}, ritmo {ritmo:.2f}; lejos del retrato, máx {lejos[mas]:.1f} en el {mas / VECES:.0f}, media {sum(lejos.values()) / len(lejos):.1f}; "
                                          f"el modelo devolvió el retrato a {media(primero, quieto):.2f}, color corrido {corrido:.0f}, quieto el {300 * len(fijos) / len(primero):.0f} %")


def hacer(de, a, nombre, calidad, W=W, H=H):
    quieto = leer(QUIETOS / f"{nombre}.webp", W, H)[0]
    calma, mueve = RECETAS[nombre]["partes"]
    quieta, dice = parte(de / f"{nombre}-1.mkv", quieto, calma, W, H)
    una, dice2 = parte(de / f"{nombre}-2.mkv", quieto, mueve, W, H)
    dicho = [dice, dice2]
    todo = quieta + una + quieta[:1] + quieta[:0:-1]
    if not mueve.get("vuelve"):
        otra, dice = parte(de / f"{nombre}-2.mkv", quieto, mueve, W, H, 0.5)
        todo += otra
        dicho.append(dice)
    a.mkdir(parents=True, exist_ok=True)
    sale = a / f"{nombre}.ogv"
    while True:            # el que se mueve mucho pesa mucho: se le baja la calidad hasta que entre
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "32", "-i", "-", "-vf", "scale=out_color_matrix=bt601:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                        "-c:v", "libtheora", "-q:v", str(calidad), "-g", "1024", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", str(sale)], input=b"".join(todo), check=True)
        if sale.stat().st_size <= TOPE * W * H / (172 * 142) or calidad <= 5:
            break
        calidad -= 1
    return "\n    ".join([f"{nombre:18} {len(todo) / 32:.1f} s, {sale.stat().st_size // 1024:4} KB con calidad {calidad}", *dicho])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--de", type=pathlib.Path, default=RAIZ / ".sk/retratos-vivos")
    p.add_argument("--a", type=pathlib.Path, default=RAIZ / "frente3d/arte/interfaz/retratos_vivos")
    p.add_argument("--calidad", type=int, default=10)
    p.add_argument("--medida", type=lambda x: tuple(map(int, x.split("x"))), default=(W, H), help="para mirarlos en grande: 368x304")
    p.add_argument("nombres", nargs="*")
    p = p.parse_args()
    with ProcessPoolExecutor(4) as e:
        for r in [e.submit(hacer, p.de, p.a, n, p.calidad, *p.medida) for n in p.nombres or list(RECETAS)]:
            print(r.result(), flush=True)
