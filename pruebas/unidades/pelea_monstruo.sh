#!/bin/bash
# Ver pelear a un monstruo, en tiras de cuadros seguidos, con el dibujo de 1997 que tocaba en cada momento pegado en la esquina:
#   pruebas/unidades/pelea_monstruo.sh wyrm                          de cerca, sus dos ataques contra un soldado: capturas/pelea-wyrm.jpg
#   pruebas/unidades/pelea_monstruo.sh wyrm lejos                    como se ve jugando: capturas/pelea-wyrm-lejos.jpg
#   ESCENAS=cae,mata PASOS=30 pruebas/unidades/pelea_monstruo.sh wyrm      otras: perfil, diagonal, cae, mata, rodeado, flechas, guarida (qué es cada una, arriba en pelea_monstruo.cpp)
#   pruebas/unidades/pelea_monstruo.sh partidas                      vuelve a armar las trece partidas: .sk/pelea-monstruo/NUMERO.SAV. Si no están, se arman solas
# DESDE=N saltea pasos. VE=9, cuántos casilleros de ancho (para flechas y guarida). ANCHO=N achica la hoja. CUADROS=3, por paso. Las partidas necesitan el juego
# compilado y la avanzada de «./sk probar unidades»; se arman en el juego, y la partida es la misma cada vez. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")/../.."
D=.sk/pelea-monstruo
if [ "$1" = partidas ] || [ ! -f $D/quienes.txt ]; then
	[ -f .sk/eventos/preparadas/AVANZADA.SAV ] || { echo "falta la partida avanzada: corré ./sk probar unidades"; exit 1; }
	mkdir -p $D; cp .sk/eventos/preparadas/AVANZADA.SAV $D/
	MONSTRUOS="25 26 27 28 29 30 31 32 33 34 35 36 37" D=$D python3 - <<'P'
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / os.environ["D"]
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/pelea_monstruo.cpp"], d / "7kaa-pelea")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "quienes.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=90)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "37.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
P
	[ "$1" != partidas ] || exit 0
fi
n=$1; k=$(sed -n "s/.*[ {\t]\([0-9]*\): \"$n\".*/\1/p" frente3d/guiones/unidades.gd)
[ -f "$D/$k.SAV" ] || { echo "no hay ningún monstruo que se llame «$n»"; exit 1; }
donde=""
for e in $(echo "${ESCENAS:-perfil,diagonal}" | tr , ' '); do donde+="$(LC_ALL=C awk -v e="$e" '$1 == e {print $1 ":" $2+(e ~ /perfil|diagonal|cae|mata/ ? .5 : 0) ":" $3+(e == "diagonal" ? .5 : e == "guarida" ? 2.2 : 0)}' $D/quienes.txt),"; done
s=pelea-$n${2:+-$2}${NOMBRE:+-$NOMBRE}; T=.sk/godot/$s
if [ "$2" = lejos ]; then mira="--ancho=${VE:-5.3} --grados=50"; t=320x240; else mira="--ancho=${VE:-4.6} --grados=30"; t=400x300; fi
./sk godot partida3d --nombre .$s --tamano $t --cuadros 1000000 -- "--sim={\"partida\":\"$PWD/$D/$k.SAV\"}" --prueba=ver_pelea "--donde=$donde" --salida="$PWD/$T" --pasos=${PASOS:-24} --desde=${DESDE:-0} --cada=${CUADROS:-2} $mira --calidad=alta --sin=interfaz |
	grep -E "SCRIPT ERROR|SHADER ERROR|falla|PRUEBA" || true
python3 pruebas/unidades/pelea_monstruo.py $n $T capturas/$s.jpg ${ANCHO:+--ancho=$ANCHO}
