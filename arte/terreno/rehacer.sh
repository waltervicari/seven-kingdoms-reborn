#!/usr/bin/env bash
# Rehace todo el arte del terreno desde cero (unos 2 minutos) o sólo las partes pedidas:
#   arte/terreno/rehacer.sh [mundo] [suelo:pasto] [nevado:nieve] [arido:arena] [hojas] [hojas:nevado] [corteza] [ruidos] [hielo] [arboles] [arido] [matas] [rocas] [vida]
# Después: ./sk godot propuesta --importar        7k-moderno, GPL-3.0-or-later
set -e
cd "$(dirname "$0")"
B=${BLENDER:-$(dirname "$(readlink -f "$(command -v blender)")")}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=4
py() { "$B"/4.2/python/bin/python3.11 "$@"; }
bl() { "$B"/blender --background -t 4 --python-exit-code 1 --python "$@" | grep -vE '^$|^Fra:|^Blender|^Saved|^Time|quit' || test "${PIPESTATUS[0]}" = 0; }
for p in "${@:-ruidos suelo:pasto suelo:seco suelo:tierra suelo:playa suelo:roca suelo:risco
	nevado:nieve nevado:costra nevado:pisada nevado:orilla nevado:roca nevado:risco arido:estepa arido:cuarteada arido:polvo arido:arena arido:roca arido:risco hojas hojas:nevado hojas:arido hielo corteza arboles arido matas rocas vida mundo}"; do for q in $p; do
	echo "== $q"
	case $q in
		suelo:*) bl suelo.py -- "${q#suelo:}" ;;
		nevado:*|arido:*) bl "suelo_${q%%:*}.py" -- "${q#*:}" ;;
		hojas:*) bl hojas_otras.py -- "${q#hojas:}" ;;
		hojas|rocas) bl "$q.py" ;;
		*) py "$q.py" ;;
	esac
done; done
python3 comprimir.py
python3 importacion.py
