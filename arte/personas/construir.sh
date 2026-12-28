#!/bin/bash
# Rehace las personas, siempre igual: arte/personas/construir.sh ETNIA. Cuerpo, cara, pelo, ropa y armas de todos sus aspectos, en tres niveles, listo para el juego.
#   construir.sh china                       unos 5 minutos con dos aspectos. Lee rasgos/china.py y ropa/china.py
#   construir.sh china soldado --rapido      sólo ése y con texturas a medio cocinar, para probar formas. No comitear lo que sale así
#   construir.sh china --revisar             y al final mide qué atraviesa a qué en todos los movimientos (revisar.py)
#   construir.sh movimientos                 los movimientos de todos, unos 5 minutos: sólo si cambió esqueleto.py, pose.py, movimientos.py o pelea.py
#   otras: --como=NOMBRE escribe con otro nombre; --ropa=NOMBRE viste con la ropa de otro archivo. Después, borrar lo que dejan
# 7k-moderno. GPL-3.0-or-later.
set -eo pipefail
cd "$(dirname "$0")"
filtro() { grep --line-buffered -E "PERSONAS|REVISAR|Error|error:|line [0-9]+|File \"|no está|no hay|hay dos|no entra" | grep --line-buffered -vE "mpfb\.|Online access" || true; }
[ -n "$1" ] || { sed -n '2,8s/^# \?//p' "$(basename "$0")"; exit 2; }
if [ "$1" = movimientos ]; then OPENBLAS_NUM_THREADS=1 ./blender.sh movimientos.py 2>&1 | filtro; python3 a_webp.py ninguna; exit; fi
sale=$1 ropa=$1 revisa= pasan=()
for a in "$@"; do case $a in --como=*) sale=${a#--como=} ;; --ropa=*) ropa=${a#--ropa=} ;; esac; [ "$a" = --revisar ] && revisa=si || pasan+=("$a"); done
IFS=: read -ra lugares <<<"${PERSONAS_DE:-}"
for f in "rasgos/$1.py" "ropa/$ropa.py"; do
	hay=; for l in "${lugares[@]}" .; do [ -f "$l/$f" ] && hay=si; done
	[ -n "$hay" ] || { echo "falta arte/personas/$f (el modelo a copiar: arte/personas/${f%/*}/normanda.py; la guía: arte/personas/${f%/*}/LEEME.md)" >&2; exit 3; }
done
./blender.sh armar.py "${pasan[@]}" 2>&1 | filtro; python3 a_webp.py "$sale"
[ -z "$revisa" ] || ./blender.sh revisar.py "$sale" 2>&1 | filtro
