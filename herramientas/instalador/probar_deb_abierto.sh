#!/bin/bash
# Qué le pasa a una partida abierta si apt cambia los archivos del juego: con el lanzador de deb.py no tiene que dar ningún error. Cambia la versión vieja por la
# nueva como lo hace dpkg, con enlaces a las publicadas, en una carpeta aparte. GPL-3.0-or-later.
#     bash herramientas/instalador/probar_deb_abierto.sh 1.1 1.2 CARPETA_DE_SALIDA
set -e
ACA=$(cd "$(dirname "$0")" && pwd); C=${SK_PUBLICADAS:-$HOME/.local/share/7k-moderno/publicadas}; S=$3; P=seven-kingdoms-reborn
mkdir -p "$S"; S=$(cd "$S" && pwd); rm -rf "$S/opt" "$S/casa"; mkdir -p "$S/opt" "$S/casa"; cp -al "$C/$1/linux" "$S/opt/$P"
mv "$S/opt/$P/7k-moderno.pck" "$S/opt/$P/recursos.pck"; ln -s /proc/self/fd/9 "$S/opt/$P/7k-moderno.pck"
python3 -B -c "import sys; sys.path.insert(0, '$ACA'); import deb; print(deb.LANZADOR, end='')" > "$S/lanzador"
exec 8< <(exec Xvfb -displayfd 1 -screen 0 1600x900x24 -nolisten tcp 2>/dev/null); X=$!; read -r -u 8 n; export DISPLAY=:$n; trap 'kill $X' EXIT
timeout -k 3 60 bwrap --dev-bind / / --tmpfs /home --bind "$S" /home/p --ro-bind "$S/opt" /opt --unshare-net --die-with-parent --clearenv --setenv HOME /home/p/casa --setenv PATH /usr/bin:/bin \
  --setenv DISPLAY $DISPLAY --setenv MESA_VK_WSI_DEBUG sw --setenv XDG_RUNTIME_DIR /tmp --setenv LANG es_AR.UTF-8 \
  sh /home/p/lanzador --audio-driver Dummy -- '--sim={"semilla":124,"reinos":7,"dificultad":4}' --hasta=20000 --calidad=media > "$S/juego.log" 2>&1 & J=$!
sleep 22; import -window root "$S/antes.png"
(cd "$C/$2/linux" && find . -type f) | while read -r f; do a=${f/7k-moderno.pck/recursos.pck}; mkdir -p "$S/opt/$P/$(dirname "$f")"; cp -l "$C/$2/linux/$f" "$S/opt/$P/$a.dpkg-new"; mv -f "$S/opt/$P/$a.dpkg-new" "$S/opt/$P/$a"; done
sleep 20; import -window root "$S/despues.png"
kill -0 $J || { echo "FALLA: se cerró"; tail -5 "$S/juego.log"; exit 1; }
kill $J; n=$(grep -c ERROR "$S/juego.log" || true); rm -rf "$S/opt"
[ "$n" = 0 ] && echo "ok: la partida sigue sin errores con el juego ya cambiado" || { echo "FALLA: $n errores"; grep ERROR "$S/juego.log" | sort | uniq -c | sort -rn | head -5; exit 1; }
