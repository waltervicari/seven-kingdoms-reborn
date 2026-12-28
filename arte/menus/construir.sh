#!/bin/bash
# Rehace las piezas de los menús, siempre iguales: arte/menus/construir.sh [logo] [fondo] [espadas] [marco]...   (sin nada, sólo el logo)
# OJO: el fondo, las espadas, las placas, las esquinas, la perilla, la barra, las flechas, la pared clara y losa_menu salen de ComfyUI (comfy/LEEME.md, comfy/menus/LEEME.md): «fondo», «espadas» y «marco» los pisan.
# Después de «marco», git checkout de esas piezas (las oscuras también se rehacen con comfy_piezas.py). losa, losa_relieve y globo siguen saliendo de acá.
# Salen a .sk/menus en PNG, y a_webp.py las deja en frente3d/arte/menus. BORRADOR=1 adelante, para probar formas. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
[ $# -eq 0 ] && set -- logo
for q in "$@"; do
	"$B" --background --factory-startup --python-exit-code 1 --python "${q%%:*}.py" -- "${q#*:}" 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
done
