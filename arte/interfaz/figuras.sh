#!/bin/bash
# Rehace las figuras talladas de los botones: arte/interfaz/figuras.sh [cuáles...]   (segundos; ver figuras.py). Salen a .sk/interfaz en PNG, y
# «python3 arte/interfaz/a_webp.py figura_» los deja en frente3d/arte/interfaz.
# OJO: las que usa el juego son las pintadas con ComfyUI (comfy/LEEME.md), sobre la silueta de éstas: pasar a webp las pisa, y hay que volver a pintarlas. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
"$B" --background --factory-startup --python-exit-code 1 --python figuras.py -- "$@" 2>&1 | grep -E "LISTA|Error|error|File|^  " || true
