#!/bin/bash
# Los esqueletos de los restos: ver esqueletos.py. Con el python que trae Blender; tarda segundos y no abre Blender. 7k-moderno. GPL-3.0-or-later.
set -eo pipefail
B="${BLENDER:-blender}"
exec "$(dirname "$B")"/4.2/python/bin/python3.11 -B "$(dirname "$0")/esqueletos.py" "$@"
