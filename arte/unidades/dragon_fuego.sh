#!/bin/bash
# Rehace las láminas de fuego del dragón: arte/unidades/dragon_fuego.sh [estallido llama cola chorro]. Ver dragon_fuego.py. GPL-3.0-or-later. Parte de 7k-moderno.
set -eo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-blender}"
CUALES="${*:-estallido llama cola chorro}" OMP_NUM_THREADS=1 "$B" --background --factory-startup -t 1 --python-exit-code 1 --python dragon_fuego.py 2>&1 | grep -v -E "^$|Blender"
python3 - <<'P'
import a_webp as A, pathlib
from PIL import Image
for f in sorted((A.RAIZ / ".sk/dragon_fuego").glob("*.png")):
    s = A.DEST / f"{f.stem}.webp"
    Image.open(f).save(s, quality=92, method=5, exact=True)
    A.anotar(s, "texture", "CompressedTexture2D", A.TEXTURA)
P
