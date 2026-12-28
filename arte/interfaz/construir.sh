#!/bin/bash
# Rehace las piezas de la barra y el minimapa, siempre iguales: arte/interfaz/construir.sh [piedra] [marco] [rollo] [globos] [pan]...   (sin nada, todas)
# Salen a .sk/interfaz en PNG, y a_webp.py las deja en frente3d/arte/interfaz. BORRADOR=1 adelante, para probar formas. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
[ $# -eq 0 ] && set -- barra
"$B" --background --factory-startup --python-exit-code 1 --python barra.py -- "$@" 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
