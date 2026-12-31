#!/bin/bash
# Hace entera una etnia, siempre igual: arte/etnias/construir.sh NOMBRE            su atlas, su pueblo y cada edificio que tenga
#   construir.sh NOMBRE texturas | texturas:adobe,junco | pueblo | fabrica         sólo eso. "fabrica" corre arte/etnias/NOMBRE/fabrica.py
#   construir.sh nueva NOMBRE                                                      la empieza: copia esqueleto/ con su nombre y su número
# BORRADOR=1 adelante: oclusión gruesa, para probar formas. No comitear lo que sale así.
# No toca nada de otra etnia ni de lo normando: se pueden hacer nueve a la vez en nueve copias. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"; N="$(cd ../normandos && pwd)"
B="${BLENDER:-blender}"
correr() { "$B" --background --factory-startup -t 4 --python-exit-code 1 --python "$1" -- "${@:2}" 2>&1 | { grep -v -E "^$|INFO|Blender (4|quit)" || true; }; }
if [ "$1" = nueva ]; then
	n=$2; r=$(python3 -c "import re,sys; print(dict(re.findall(r'\"(\w+)\": (\d+)', open('etnia.py').read().split('RAZAS = ')[1].split('}')[0])).get(sys.argv[1], ''))" "$n")
	[ -n "$r" ] && [ "$n" != normanda ] || { echo "El nombre tiene que ser uno de los de RAZAS, en etnia.py"; exit 1; }
	[ ! -e "$n" ] || { echo "arte/etnias/$n ya está"; exit 1; }
	mkdir "$n"; for f in esqueleto/*.py; do sed "s/NOMBRE = \"esqueleto\"/NOMBRE = \"$n\"/; s/RAZA = 0/RAZA = $r/; s/pueblo0/pueblo$r/; s/esqueleto/$n/g" "$f" > "$n/$(basename "$f")"; done
	echo "Lista: arte/etnias/$n. Ahora: arte/etnias/construir.sh $n"; exit
fi
n=$1; shift || { sed -n 2,7p "$0"; exit 1; }
[ -f "$n/datos.py" ] || { echo "No está arte/etnias/$n. Para empezarla: construir.sh nueva $n"; exit 1; }
if [ $# -eq 0 ]; then
	set -- texturas pueblo
	for f in "$n"/*.py; do q=$(basename "$f" .py); case $q in datos | pintores | viviendas | partes | *_obra) ;; *) set -- "$@" "$q" ;; esac; done
fi
for q in "$@"; do
	case $q in
	texturas | texturas:*) f=(); [ "$q" = texturas ] || IFS=, read -ra f <<<"${q#*:}"
		correr pintar.py "$n" "${f[@]}"; python3 "$N/a_webp.py" "${n}_color" "${n}_normal" "${n}_orm" ;;
	pueblo) correr "$n/viviendas.py"; python3 "$N/a_webp.py" "${n}_pueblo_propio" ;;
	*) correr "$n/$q.py"; python3 "$N/a_webp.py" "${n}_${q}_propio" ;;
	esac
done
python3 "$N/importar.py"
