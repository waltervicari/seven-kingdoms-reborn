#!/bin/bash
# Rehace la gente, siempre igual. Uso: arte/gente/construir.sh [movimientos] [maya griega ...]   (sin nada: todo)
# RAPIDO=1 adelante: la mitad de fino, para probar formas. No comitear lo que sale así. A_LA_VEZ=N etnias juntas (2).
# 7k-moderno. GPL-3.0-or-later.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
correr() { "$B" --background --factory-startup -t 4 --python-exit-code 1 --python "$1" -- "${@:2}" 2>&1 | { grep -E "GENTE|SOLDADO clip x|Error|error|line [0-9]+|hay dos|no entra|no hay" || true; }; }
export -f correr; export B
[ $# -eq 0 ] && set -- movimientos $(cd etnias && ls *.py | grep -v ^_ | sed 's/\.py$//')
etnias=()
for q in "$@"; do if [ "$q" = movimientos ]; then correr movimientos.py; else etnias+=("$q"); fi; done
if [ ${#etnias[@]} -gt 0 ]; then
	printf '%s\n' "${etnias[@]}" | xargs -P "${A_LA_VEZ:-2}" -I{} bash -c "correr coser.py {} ${RAPIDO:+--rapido}"
	python3 a_webp.py "${etnias[@]}"
else
	python3 a_webp.py ninguna
fi
