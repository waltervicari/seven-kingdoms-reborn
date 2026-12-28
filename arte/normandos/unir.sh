#!/bin/bash
# Une la rama de otro artista con ésta: arte/normandos/unir.sh RAMA
# Los guiones se unen con git. Las texturas y los modelos no: son el resultado de los guiones, así que se vuelven a hacer enteros.
# Si chocan guiones, los nombra y para: se resuelven a mano, y se sigue con unir.sh --seguir. No comitea. GPL-3.0-or-later. Parte de 7k-moderno.
set -e
cd "$(dirname "$0")/../.."
[ -n "$1" ] || { sed -n 2,4p "$0"; exit 1; }
if [ "$1" != --seguir ]; then
	[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "Hay cambios sin comitear"; exit 1; }
	git merge --no-commit --no-ff "$1" || true
fi
for f in $(git diff --name-only --diff-filter=U); do
	case $f in frente3d/arte/*.webp | frente3d/arte/*.glb | frente3d/arte/*.import | frente3d/arte/*.tres) git checkout -q --ours -- "$f"; git add "$f" ;; esac
done
q=$(git diff --name-only --diff-filter=U)
[ -z "$q" ] || { echo "Chocan, para resolver a mano (y después: git add, y $0 --seguir):"; echo "$q"; exit 1; }
arte/normandos/construir.sh
git add arte frente3d
echo "Unido y vuelto a hacer. Falta: ./sk probar partida3d, mirarlo en la partida y git commit"
