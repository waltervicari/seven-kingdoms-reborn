#!/bin/bash
# Rehace los retratos del panel, siempre iguales a la vista: arte/interfaz/retratos/construir.sh [caravana]...   (sin nada, todos)
# Cada NOMBRE.py deja .sk/retratos/NOMBRE.png, sin fondo, y marco.py le pone el fondo rojo y el filete y lo deja en frente3d/arte/interfaz/retratos/NOMBRE.webp.
# BORRADOR=1 adelante, para probar formas. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
mkdir -p ../../../.sk/retratos
[ $# -eq 0 ] && set -- $(ls *.py | grep -v -E "^(taller|marco)\.py" | sed 's/\.py$//')
for q in "$@"; do
	rm -f "../../../.sk/retratos/$q.png"
	"$B" --background --factory-startup --python-exit-code 1 --python-expr "import runpy, sys; sys.path.insert(0, '$PWD'); runpy.run_path('$q.py', run_name='__main__')" 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
	python3 marco.py "$q"
done
