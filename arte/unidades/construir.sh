#!/bin/bash
# Rehace lo que se mueve y no es gente, siempre igual: arte/unidades/construir.sh caravana [catapulta...]   corre arte/unidades/caravana.py
#   construir.sh atlas_armas      pinta el atlas chico de una familia (atlas_armas.py)
#   construir.sh                  todo: primero los atlas
# BORRADOR=1 adelante: oclusión gruesa, para probar formas. No comitear lo que sale así.
# Cada uno toca nada más que sus archivos: se pueden hacer varios a la vez en copias distintas. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
callado() { grep -v -E "^$|INFO|OBJ import|Blender (4|quit)|^[0-9:]+ \||mpfb|Online access|^DEBUG|^TRACE" || true; }
con_gente() { ../personas/blender.sh "$PWD/$1" 2>&1 | callado; }      # el Blender de MakeHuman, para lo que tiene cuerpo de hombre: ver arte/personas/LEEME.md
correr() {
	if [ "$1" = thor.py ] || grep -q -E "^import (cuerpo_sabio|criatura|bichos|brutos)" "$1" || { grep -q "^import escultura" "$1" && grep -q "^import cuerpo" "$1"; }; then con_gente "$1"; return; fi
	"$B" --background --factory-startup -t 4 --python-exit-code 1 --python-expr "import runpy, sys; sys.path.insert(0, '$PWD'); runpy.run_path('$1', run_name='__main__')" 2>&1 | callado; }
if [ $# -eq 0 ]; then
	# el de pelaje ya no lo usa ningún modelo del juego: queda el guion porque lo carga el taller de los retratos
	set -- $(ls atlas_*.py 2>/dev/null | grep -v atlas_pelaje) $(grep -l -E "^(    )?[TeDSCBb]\.sacar\(" *.py | grep -v -E "^(taller_.*|cielo|dios_piezas|encarnado|escultura|bichos|brutos|criatura)\.py")
fi
for q in "$@"; do
	q=${q%.py}
	# Isis trae isis_base.py: ése va primero, y sólo si cambió él, o isis_cara.py, que usa
	n="../../.sk/unidades/${q}_base.npz"
	if [ -f "${q}_base.py" ] && { [ ! "$n" -nt "${q}_base.py" ] || [ ! "$n" -nt "${q}_cara.py" ]; }; then con_gente "${q}_base.py"; fi
	correr "$q.py"
	python3 a_webp.py "${q#atlas_}_"
done
