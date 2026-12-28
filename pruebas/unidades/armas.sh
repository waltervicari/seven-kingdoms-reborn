#!/bin/bash
# Arma tres partidas para mirar las seis armas de guerra, y las deja en .sk/armas/: ARMAS.SAV (quietas y andando), PELEA.SAV (tirando y muriendo) y RAMPA.SAV (subiendo a una meseta). Ver armas.cpp.
# Dice el comando para verlas. Necesita el juego compilado y las partidas de «./sk probar unidades», que arma la avanzada. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
mkdir -p .sk/armas
cp .sk/eventos/preparadas/AVANZADA.SAV .sk/armas/
python3 - <<'P'
import importlib.machinery, importlib.util, os, pathlib, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / ".sk/armas"
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/armas.cpp"], d / "7kaa-armas")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=60)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "PELEA.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
r = [l.split() for l in (d / "quienes.txt").read_text().splitlines()]
for s, (x, y) in {"ARMAS": r[0][1:3], "PELEA": r[0][1:3], **({"RAMPA": r[1][1:3]} if len(r) > 1 else {})}.items():
    print(f"""./sk godot partida3d --nombre x -- --camara={x},{y},24 --sim='{{"partida": "{d / s}.SAV"}}'""")
P
