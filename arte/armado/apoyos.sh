#!/bin/bash
# apoyos.sh [--corregir] CARPETA/NOMBRE...: qué queda en el aire al final de cada derrumbe, y con --corregir, bajarlo. Ver apoyos.py. De a seis a la vez. GPL-3.0-or-later. Parte de 7k-moderno.
cd "$(dirname "$0")/../.."
c=(); [ "$1" = --corregir ] && { c=(--corregir); shift; }
printf '%s\n' "$@" | xargs -P 6 -n 6 "${BLENDER:-blender}" --background --factory-startup -t 1 --python-exit-code 1 --python arte/armado/apoyos.py -- "${c[@]}" 2>&1 | grep -A9 "APOYOS\|CORREGIDO\|Error\|Traceback" | grep -v "^--$\|^Blender\|^$"
