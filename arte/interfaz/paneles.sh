#!/bin/bash
# Rehace los cantos de los paneles, siempre iguales: arte/interfaz/paneles.sh   (segundos; ver paneles.py). Salen a .sk/interfaz en PNG, y
# «python3 arte/interfaz/a_webp.py panel_» los deja en frente3d/arte/interfaz. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
"$B" --background --factory-startup --python-exit-code 1 --python paneles.py 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
