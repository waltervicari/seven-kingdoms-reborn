#!/bin/bash
# Arma cuatro partidas con los diez dioses juntos y las deja en .sk/dioses/: DIEZ.SAV (quietos), DIEZ_VUELAN.SAV, DIEZ_PODERES.SAV (cada uno con el suyo) y DIEZ_SE_VAN.SAV. Ver dioses.cpp.
# De cada uno por separado, con más detalle: dioses_cielo.sh, sabios.sh, dioses_sol.sh y dioses_humo.sh.
# Dice el comando para verlas. Necesita el juego compilado y las partidas de «./sk probar unidades», que arma la avanzada. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
mkdir -p .sk/dioses
cp .sk/eventos/preparadas/AVANZADA.SAV .sk/dioses/
python3 - <<'P'
import importlib.machinery, importlib.util, os, pathlib, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / ".sk/dioses"
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/dioses.cpp"], d / "7kaa-diez")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=60)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "DIEZ_SE_VAN.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
r = [l.split() for l in (d / "quienes.txt").read_text().splitlines()]
for s in ("DIEZ", "DIEZ_VUELAN", "DIEZ_PODERES", "DIEZ_SE_VAN"):
    print(f"""./sk godot partida3d --nombre x -- --camara={r[0][1]},{r[0][2]},40 --sim='{{"partida": "{d / s}.SAV"}}'""")
P
