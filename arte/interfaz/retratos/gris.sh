#!/bin/bash
# La forma sola del camello, sin pelo, y lo que mide cada corte de la cabeza: gris.sh costado tres_cuartos frente entero. Deja .sk/retratos/gris_VISTA.png
# De a una, para no llenar la memoria. GPL-3.0-or-later. Parte de 7k-moderno.
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
mkdir -p ../../../.sk/retratos
for v in "$@"; do
	BORRADOR=1 GRIS=$v "$B" --background --factory-startup --python-expr "import runpy, sys; sys.path.insert(0, '$PWD'); runpy.run_path('caravana.py', run_name='__main__')" 2>&1 | grep -E "LISTA|Error|File|^  "
done
