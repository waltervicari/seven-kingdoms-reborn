#!/bin/bash
# Arma partidas para mirar cómo pelea la gente: pruebas/unidades/pelea.sh 1-10 7-5 deja .sk/pelea/1-10.SAV (normandos contra zulúes) y 7-5.SAV (japoneses contra persas). Ver pelea.cpp.
# FILAS=24 adelante: tantos por bando. Dice el comando para verlas. Necesita el juego compilado y la partida avanzada de «./sk probar unidades». GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
[ $# -gt 0 ] || set -- 1-10 7-5
export PAREJAS="$*" D=".sk/pelea${FILAS:+-$FILAS}"
mkdir -p "$D"
cp .sk/eventos/preparadas/AVANZADA.SAV "$D"/
python3 - <<'P'
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / os.environ["D"]
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/pelea.cpp"], d / "7kaa-pelea")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=60)
x, y = (d / "quienes.txt").read_text().split()[1:3]
for p in os.environ["PAREJAS"].split():
    assert r.returncode == 0 and "preparar:" not in r.stderr and (d / f"{p}.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
    print(f"""./sk godot partida3d --nombre x -- --camara={x},{y},9 --sim='{{"partida": "{d / p}.SAV"}}'""")
P
