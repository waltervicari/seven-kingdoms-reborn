#!/usr/bin/env python3
"""Costo de 300 soldados animados, como diferencia contra 1 en el mismo modo y en corridas seguidas.

GPU: con pantalla virtual y la placa real, a 1080p. CPU: sin pantalla (--headless), porque presentar en la
pantalla virtual cuesta más que todo lo demás y tapa la diferencia.
Uso: medir.py [vueltas]. 7k-moderno. GPL-3.0-or-later.
"""
import os
import re
import statistics
import sys

from correr_godot import cargar_sk

sk = cargar_sk()
CASOS = [("tropa", "lejos"), ("tropa", "cerca"), ("esqueletos", "lejos"), ("esqueletos", "cerca")]


def correr(modo, nivel, n, sin_pantalla):
    a = ["--disable-vsync", "res://escenas/revision_soldado.tscn"]
    propios = ["--", "--vista=carga", f"--modo={modo}", f"--nivel={nivel}", f"--cuantos={n}", "--medir=110"]
    if sin_pantalla:
        rc, t = sk.godot(["--headless", "--quit-after", "125", *a, *propios], 640, 480)
        return float(re.search(r"mediana ([\d.]+), p95", t).group(1))
    png = sk.CAPTURAS / f"carga_{modo}_{nivel}_{n}.png"
    rc, t = sk.godot(["--resolution", "1920x1080", *a, *propios, f"--captura={png}", "--cuadros=130"], 1920, 1080)
    return float(re.search(r'"gpu_ms_mediana":([\d.]+)', t).group(1))


def main():
    r = {}
    for v in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
        for modo, nivel in CASOS:
            for que, sp in (("GPU", False), ("CPU", True)):
                uno, muchos = correr(modo, nivel, 1, sp), correr(modo, nivel, 300, sp)
                r.setdefault((modo, nivel, que), []).append((muchos - uno, uno, muchos))
                print(f"{modo} {nivel} {que}: 1 -> {uno:.2f} ms, 300 -> {muchos:.2f} ms, diferencia {muchos - uno:.2f} (carga {os.getloadavg()[0]:.0f})", flush=True)
    print("\nmediana de las diferencias (ms por cuadro, 300 menos 1)")
    for (m, n, q), d in r.items():
        print(f"  {m:<11}{n:<6}{q}  {statistics.median(x[0] for x in d):.2f}   de {min(x[0] for x in d):.2f} a {max(x[0] for x in d):.2f}")


if __name__ == "__main__":
    main()
