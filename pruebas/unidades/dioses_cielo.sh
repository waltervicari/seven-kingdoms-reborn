#!/bin/bash
# Arma seis partidas para mirar al dragón, a Thor y al Fénix, y las deja en .sk/cielo/: CIELO, FUEGO, TORMENTA, TORNADO, RAYOS y SE_FUERON. Ver dioses_cielo.cpp.
# Dice el comando para verlas. Necesita el juego compilado y las partidas de «./sk probar unidades», que arma la avanzada. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
mkdir -p .sk/cielo
cp .sk/eventos/preparadas/AVANZADA.SAV .sk/cielo/
python3 - <<'P'
import importlib.machinery, importlib.util, os, pathlib, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / ".sk/cielo"
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/dioses_cielo.cpp"], d / "7kaa-cielo")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=60)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "SE_FUERON.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
r = [l.split() for l in (d / "quienes.txt").read_text().splitlines()]
for s, (x, y) in {"CIELO": r[0][1:3], "FUEGO": r[1][1:3], "TORMENTA": r[0][1:3], "TORNADO": r[0][1:3], "RAYOS": r[0][1:3], "SE_FUERON": r[0][1:3]}.items():
    print(f"""./sk godot partida3d --nombre x -- --camara={x},{y},24 --sim='{{"partida": "{d / s}.SAV"}}'""")
P
