#!/bin/bash
# Todo menos filmar: bash arte/intro/todo.sh ANCHO CARPETA [--borrador] [ESCENA...]. Con escenas, sólo se rehacen ésas. GPL-3.0-or-later. Parte de 7k-moderno.
set -e; a=$1; c=$2; shift 2; b=; [ "$1" = --borrador ] && { b=$1; shift; }
q=; [ $a -gt 1920 ] && q=--4k; if [ $# = 0 ] || [[ " $* " = *" titulo "* ]]; then rm -rf .sk/video/$a/titulo; python3 arte/intro/titulo.py .sk/video/$a/titulo $q; fi
[ -f .sk/video/musica.wav ] || { echo "falta musica.wav" >&2; exit 1; }
python3 arte/intro/efectos.py .sk/video/efectos.wav; python3 arte/intro/componer.py $a "$@"; python3 arte/intro/montar.py $a $c $b
