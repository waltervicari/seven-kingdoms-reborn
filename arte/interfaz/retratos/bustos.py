#!/usr/bin/env python3
"""La foto de cabeza y hombros de cada personaje del mapa, de la que parten los retratos por cargo (caras.py). Sin color de reino y con el fondo rojo de los retratos.

  Va entero en una sola corrida:
  python3 arte/interfaz/retratos/bustos.py [--figura] [ETNIA | ETNIA:CARGO ...]      deja capturas/busto_ETNIA_CARGO.png
  Con --caras, seis individuos distintos de cada uno (capturas/busto_ETNIA_CARGO_N.png, con el tono CARAS[N]), para elegir cuál va en cargos.json.
  Con --figura, el mismo personaje de cuerpo entero, como en el mapa (capturas/figura_ETNIA_CARGO.png), para ponerlo al lado.

Cómo se para cada uno está en «bustos» de cargos.json: «ETNIA:CARGO» pisa a «CARGO», y ése a «todos». GPL-3.0-or-later. Parte de 7k-moderno."""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parents[3]
ETNIAS = "vikinga normanda griega egipcia persa mogola china japonesa maya zulu".split()
CARGOS = "rey general soldado aldeano constructor minero obrero cientifico".split()
B = json.loads(pathlib.Path(__file__).with_name("cargos.json").read_text())["bustos"]


CARAS = (0.05, 0.13, 0.37, 0.5, 0.62, 0.9)


def foto(q):
    e, c, n = q
    como = {**B["todos"], **B.get(c, {}), **B.get(f"{e}:{c}", {})}
    if n is not None:
        como["tono"] = CARAS[n]
    if FIGURA:
        como = {**{k: como[k] for k in ("clip", "t", "tono", "giro")}, "inclina": 14, "alto": 0.6, "ancho": 0.72}
    que, tamano = ("figura", "552x700") if FIGURA else ("busto", "1104x912")
    r = subprocess.run(["./sk", "godot", "revision_gente", "--nombre", f"{que}_{e}_{c}" + ("" if n is None else f"_{n}"), "--tamano", tamano, "--", f"--etnias={e}", f"--aspectos={c}", "--nivel=cerca", f"--reino={2 if FIGURA else 0}", "--msaa=4",
                        *(f"--{k}={v}" for k, v in como.items())], cwd=RAIZ, capture_output=True, text=True)
    mal = [x for x in (r.stdout + r.stderr).splitlines() if "SCRIPT ERROR" in x or "SHADER ERROR" in x]
    print("MAL" if r.returncode or mal else "foto", e, c, *mal[:2], flush=True)


FIGURA = "--figura" in sys.argv
nombres = [a for a in sys.argv[1:] if not a.startswith("--")]
pide = [(*(a.split(":") if ":" in a else (a, c)), n) for a in nombres or ETNIAS for c in (CARGOS if ":" not in a else [0]) for n in (range(len(CARAS)) if "--caras" in sys.argv else [None])]
with ThreadPoolExecutor(3) as h:
    list(h.map(foto, pide))
