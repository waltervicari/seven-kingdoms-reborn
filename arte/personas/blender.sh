#!/bin/bash
# Blender con MPFB (MakeHuman), sin tocar el Blender de nadie: arte/personas/blender.sh GUION.py [argumentos...]
# La base humana no va en el repositorio: son 400 MB que se bajan una vez a $BASE_HUMANA (arte/personas/LEEME.md dice de dónde y con qué sha256).
# 7k-moderno. GPL-3.0-or-later.
set -eo pipefail
export BASE_HUMANA="${BASE_HUMANA:-$HOME/.local/share/7k-moderno/base-humana}"
[ -d "$BASE_HUMANA/blender-usuario/extensions/user_default/mpfb" ] || { echo "falta la base humana en $BASE_HUMANA: ver arte/personas/LEEME.md" >&2; exit 3; }
export BLENDER_USER_RESOURCES="$BASE_HUMANA/blender-usuario"
B="${BLENDER:-blender}"
g=$1; shift
exec "$B" --background -t "${HILOS:-4}" --python-exit-code 1 --python "$g" -- "$@"
