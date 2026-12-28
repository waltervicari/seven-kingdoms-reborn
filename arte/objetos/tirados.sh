#!/bin/bash
# Rehace el pergamino y las monedas del mapa: arte/objetos/tirados.sh   (un minuto; FOTO=1 saca además .sk/objetos/foto.png). GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
"$B" --background --factory-startup --python-exit-code 1 --python tirados.py 2>&1 | grep -E "LISTO|quedaron|triángulos|Error|error|File|^  "
python3 a_webp.py
