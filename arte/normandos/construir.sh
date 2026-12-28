#!/bin/bash
# Rehace los edificios, siempre iguales. Uso: arte/normandos/construir.sh [texturas] [pueblo] [fuerte] [sede] [mina...]   (sin nada: todo, desde cero)
# Uno de los comunes, por su nombre: construir.sh mina corre arte/edificios/mina.py y deja todo en frente3d/arte/edificios/.
# "fuerte" y "pueblo" sólo tocan sus archivos. "texturas:paja,corte" repinta esas franjas sobre lo último que se pintó: para probar.
# BORRADOR=1 adelante: oclusión gruesa, para probar formas. No comitear lo que sale así. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
T=../../.sk/normandos
correr() { "$B" --background --factory-startup -t 4 --python-exit-code 1 --python "$1" -- "${@:2}" 2>&1 | { grep -v -E "^$|INFO|Blender (4|quit)" || true; }; }
if [ $# -eq 0 ]; then
	rm -rf $T; set -- texturas pueblo fuerte sede
	for c in mina fabrica mercado torre guerra posada puerto banderin; do if [ -f ../edificios/$c.py ]; then set -- "$@" $c; fi; done
	for c in ../edificios/guarida_*.py; do set -- "$@" "$(basename "$c" .py)"; done		# las trece guaridas de monstruos
fi
for q in "$@"; do
	case $q in
	texturas) correr texturas.py; correr suelos.py; python3 a_webp.py normando humo suelo_color suelo_normal revision ;;
	texturas:*) IFS=, read -ra f <<<"${q#*:}"; correr texturas.py "${f[@]}"; python3 a_webp.py normando ;;
	*) f=$q.py; [ -f "$f" ] || f=../edificios/$q.py; correr "$f"; python3 a_webp.py "${q}_propio" ;;
	esac
done
python3 importar.py
