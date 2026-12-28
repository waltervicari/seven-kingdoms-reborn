#!/bin/bash
# Los trece monstruos peleando contra gente, filmados en cuatro tomas de 7,5 s: capturas/monstruos-pelean.mp4 (30 s). GPL-3.0-or-later. Parte de 7k-moderno.
#   pruebas/unidades/batalla_monstruos.sh partida     arma .sk/pelea-monstruo/BATALLA.SAV, en el juego; antes, pelea_monstruo.sh partidas compilar
#   pruebas/unidades/batalla_monstruos.sh             filma. pruebas/unidades/batalla_monstruos.sh. SEG=7.5 TAMANO=1600x900
set -eo pipefail
cd "$(dirname "$0")/../.."
D=.sk/pelea-monstruo
if [ "$1" = partida ]; then
	D=$D python3 - <<'P'
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
c = importlib.machinery.SourceFileLoader("sk", "sk")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", c))
c.exec_module(m)
e, d = m.RAIZ / "pruebas/eventos", m.RAIZ / os.environ["D"]
bin_, error = m.enlazar_sonda([e / "sonda.cpp", e / "ordenes.cpp", m.RAIZ / "pruebas/unidades/batalla_monstruos.cpp"], d / "7kaa-batalla")
assert bin_, error
env = dict(os.environ, SKDATA=str(m.DATOS), SKCONFIG=str(d), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(d / "v.txt"), ORDENES=str(d / "o.txt"), QUIENES=str(d / "batalla.txt"), PARTIDA="",
           SIN_MUERTES="1", GUION="preparar", VUELTAS="300", **m.MEMORIA_EN_CERO)
r = m.correr([str(bin_), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=m.DATOS, env=env, timeout=90)
assert r.returncode == 0 and "preparar:" not in r.stderr and (d / "BATALLA.SAV").exists(), f"salió con {r.returncode}: {r.stderr[-1500:]}"
P
	exit 0
fi
t=${TAMANO:-1600x900}; n=$(python3 -c "print(round(${SEG:-7.5} * 30))"); T=capturas/datos/batalla; rm -rf $T; mkdir -p $T
# grupo, corrido x y del medio, casilleros de ancho, inclinación, giro
while read -r g dx dy ancho grados giro; do
	read -r _ x y < <(sed -n "$((g + 1))p" $D/batalla.txt)
	cam=$(python3 -c "print(f'{$x + $dx},{$y + $dy},$ancho,$grados,$giro')")
	./sk godot partida3d --nombre .batalla-$g --tamano $t --fijo 30 --cuadros 1000000 -- "--sim={\"partida\":\"$PWD/$D/BATALLA.SAV\"}" --camara=$cam --velocidad=12 --calidad=alta --sin=interfaz \
		--secuencia=$PWD/$T/$g,$n,1,0,0,${t/x/,} < /dev/null | grep -E "SCRIPT ERROR|SHADER ERROR" || true
	ls $T/$g | sort -n | sed "s|.*|file '$PWD/$T/$g/&'\nduration 0.0333333|" >> $T/lista.txt
done <<< "${TOMAS:-$(printf '0 .1 .5 8.0 38 0\n1 .4 .5 7.8 38 0\n2 .4 .6 7.2 38 0\n3 .5 .9 7.0 38 0\n')}"
ffmpeg -loglevel error -y -f concat -safe 0 -i $T/lista.txt -r 30 -c:v libx264 -preset slow -crf ${CRF:-29} -pix_fmt yuv420p -movflags +faststart capturas/monstruos-pelean.mp4
ffmpeg -loglevel error -y -i capturas/monstruos-pelean.mp4 -vf "fps=1.0667,scale=400:-1,tile=4x8" -frames:v 1 capturas/monstruos-pelean-hoja.jpg
ls -la capturas/monstruos-pelean.mp4
