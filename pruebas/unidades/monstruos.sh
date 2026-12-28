#!/bin/bash
# Arma cuatro partidas para mirar los monstruos y las deja en .sk/monstruos/: QUIETOS.SAV (cada uno con un soldado al lado), ANDAN.SAV, PELEAN.SAV y CAEN.SAV. Ver monstruos.cpp.
#   pruebas/unidades/monstruos.sh                 los trece, en dos filas
#   pruebas/unidades/monstruos.sh pfith wyrm      hasta cuatro: van más separados, y con su guarida atrás
# Dice el comando para verlas. Necesita el juego compilado y las partidas de «./sk probar unidades», que arma la avanzada. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
[ $# -gt 0 ] || set -- rokken haubudam wyrm sauroid karrotten holgh droog deezboanz rattus broosken pfith doink ick      # los grandes, atrás
export MONSTRUOS=""
for n in "$@"; do
	k=$(sed -n "s/.*[ {\t]\([0-9]*\): \"$n\".*/\1/p" frente3d/guiones/unidades.gd)
	[ -n "$k" ] || { echo "no hay ningún monstruo que se llame $n"; exit 1; }
	MONSTRUOS="$MONSTRUOS $k"
done
D=.sk/monstruos${PARTIDAS:+/$PARTIDAS}      # PARTIDAS=nombre adelante: en su carpeta, para no pisar las de los trece
export D; mkdir -p "$D"
cp .sk/eventos/preparadas/AVANZADA.SAV "$D"/
python3 - <<'P'
import importlib.machinery, importlib.util, os, pathlib, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / os.environ["D"]
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/monstruos.cpp"], d / "7kaa-monstruos")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=60)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "CAEN.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
x, y = (d / "quienes.txt").read_text().split()[1:3]
for s in ("QUIETOS", "ANDAN", "PELEAN", "CAEN"):
    print(f"""./sk godot partida3d --nombre x -- --camara={x},{y},24 --sim='{{"partida": "{d / s}.SAV"}}'""")
P
