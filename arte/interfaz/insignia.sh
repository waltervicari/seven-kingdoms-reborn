#!/bin/bash
# Rehace la chapa de las insignias del mapa: arte/interfaz/insignia.sh   (segundos; ver insignia.py). Sale a .sk/interfaz en PNG, y
# «python3 arte/interfaz/a_webp.py insignia_» la deja en frente3d/arte/interfaz. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
"$B" --background --factory-startup --python-exit-code 1 --python insignia.py 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
