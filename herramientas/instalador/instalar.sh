# Instala 7k-moderno en la carpeta de quien lo abre, sin sudo. Lo corre arranque.c: $1 es el instalador, $2 dónde empieza el paquete y $3 cuánto mide.
# Con doble clic pregunta y avisa con ventanas (zenity o kdialog); en una terminal, ahí. Las partidas guardadas y las opciones no están en la carpeta del
# programa, y acá no se tocan. Lo que va entre arrobas lo completa ./sk instalador. GPL-3.0-or-later.
YO=$1 DESDE=$2 MIDE=$3; shift 3
SUMA=@SUMA@ OCUPA_MB=@OCUPA_MB@ GLIBC=@GLIBC@ VERSION='@VERSION@'
DEST=$HOME/.local/opt/7k-moderno
NUEVA=$HOME/.local/opt/.7k-moderno-nueva
MENU=${XDG_DATA_HOME:-$HOME/.local/share}/applications
umask 022
case ${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}} in es*) L=es;; de*) L=de;; *) L=en;; esac
t() { case $L in es) printf '%s' "$1";; de) printf '%s' "$2";; *) printf '%s' "$3";; esac; }
TITULO='Seven Kingdoms: Ancient Adversaries Reborn'

ABRIR=si SOLO=
for a in "$@"; do case $a in
  --sin-abrir) ABRIR=no;;
  --desinstalar) SOLO=desinstalar;;
  *) t "Uso: $YO [--sin-abrir | --desinstalar]" "Aufruf: $YO [--sin-abrir | --desinstalar]   (nicht starten | deinstallieren)" "Usage: $YO [--sin-abrir | --desinstalar]   (do not launch | uninstall)"; echo
     case $a in -h|--help|--ayuda) exit 0;; *) exit 2;; esac;;
esac; done

if [ -t 1 ] || [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then CON=terminal
elif command -v zenity >/dev/null; then CON=zenity
elif command -v kdialog >/dev/null; then CON=kdialog
else CON=terminal; fi
decir() { case $CON in zenity) zenity --info --no-markup --width=420 --title="$TITULO" --text="$1" 2>/dev/null;; kdialog) kdialog --title "$TITULO" --msgbox "$1" 2>/dev/null;; *) printf '%s\n' "$1";; esac; }
fallar() { case $CON in zenity) zenity --error --no-markup --width=420 --title="$TITULO" --text="$1" 2>/dev/null;; kdialog) kdialog --title "$TITULO" --error "$1" 2>/dev/null;; *) printf '%s\n' "$1" >&2;; esac; exit 1; }
preguntar() { case $CON in zenity) zenity --question --no-markup --width=420 --title="$TITULO" --text="$1" 2>/dev/null;; kdialog) kdialog --title "$TITULO" --yesno "$1" 2>/dev/null;; *) return 0;; esac; }

if [ "$SOLO" ]; then
  [ -f "$DEST/desinstalar.sh" ] || fallar "$(t 'No está instalado.' 'Nicht installiert.' 'It is not installed.')"
  exec sh "$DEST/desinstalar.sh"
fi

# ---------- lo que hace falta, antes de tocar nada
[ "$(uname -m)" = x86_64 ] || fallar "$(t 'Este juego es para PC de 64 bits (x86_64).' 'Dieses Spiel ist für 64-Bit-PCs (x86_64).' 'This game needs a 64-bit PC (x86_64).')"
hay=$(getconf GNU_LIBC_VERSION 2>/dev/null | cut -d' ' -f2)
if [ -z "$hay" ] || [ "$(printf '%s\n%s\n' "$GLIBC" "$hay" | sort -V | head -n1)" != "$GLIBC" ]; then
  fallar "$(t "Este Linux es demasiado viejo para el juego: hace falta glibc $GLIBC o más nueva (Ubuntu 24.04, Linux Mint 22, Debian 13, Fedora 39) y acá hay ${hay:-otra}." \
    "Dieses Linux ist zu alt für das Spiel: benötigt wird glibc $GLIBC oder neuer (Ubuntu 24.04, Linux Mint 22, Debian 13, Fedora 39), vorhanden ist ${hay:-eine andere}." \
    "This Linux is too old for the game: it needs glibc $GLIBC or newer (Ubuntu 24.04, Linux Mint 22, Debian 13, Fedora 39) and this one has ${hay:-another}.")"
fi
for p in xz tar sha256sum; do command -v $p >/dev/null || fallar "$(t "Falta el programa «$p» en este Linux." "Das Programm „$p“ fehlt." "The program “$p” is missing.")"; done
# si la 1.0 murió mientras se actualizaba, la lista quedó en la carpeta de la actualización
if [ -e "$DEST" ] && [ ! -f "$DEST/archivos.txt" ] && [ ! -f "$DEST/.actualizacion/viejo/archivos.txt" ]; then fallar "$(t "Ya hay una carpeta $DEST que no es de este instalador: no la toco." "$DEST gehört nicht zu diesem Installationsprogramm und bleibt unberührt." "$DEST was not made by this installer: leaving it alone.")"; fi
abierto() { for e in /proc/[0-9]*/exe; do case $(readlink "$e" 2>/dev/null) in "$DEST"/*) return 0;; esac; done; return 1; }
if abierto; then fallar "$(t 'El juego está abierto. Cerralo y volvé a probar.' 'Das Spiel läuft noch. Bitte beenden und erneut versuchen.' 'The game is running. Close it and try again.')"; fi
mkdir -p "$HOME/.local/opt" "$MENU" || fallar "$(t 'No pude crear la carpeta del programa.' 'Der Programmordner konnte nicht angelegt werden.' 'Could not create the program folder.')"
libre=$(df -Pm "$HOME/.local/opt" | awk 'NR==2 {print $4}')
if [ "${libre:-0}" -lt $((OCUPA_MB + 200)) ]; then fallar "$(t "No hay lugar en el disco: hacen falta $((OCUPA_MB + 200)) MB y quedan ${libre:-0}." "Zu wenig Speicherplatz: $((OCUPA_MB + 200)) MB nötig, ${libre:-0} MB frei." "Not enough disk space: $((OCUPA_MB + 200)) MB needed, ${libre:-0} MB free.")"; fi
preguntar "$(t "Se va a instalar en tu carpeta personal, sin contraseña. Ocupa $OCUPA_MB MB. ¿Seguimos?" "Installation in Ihrem persönlichen Ordner, ohne Passwort. Benötigt $OCUPA_MB MB. Fortfahren?" "This installs into your home folder, no password needed. It takes $OCUPA_MB MB. Continue?")" || exit 0

# ---------- instalar: primero entero al lado, y recién entonces ocupa el lugar del anterior
paquete() { tail -c "+$((DESDE + 1))" "$YO" | head -c "$MIDE"; }
paso="$HOME/.local/opt/.7k-moderno-paso"
hacer() {
  rm -rf "$NUEVA"; echo suma > "$paso"
  [ "$(paquete | sha256sum | cut -d' ' -f1)" = "$SUMA" ] || return 1
  echo copia > "$paso"
  mkdir "$NUEVA" && paquete | xz -dc | tar -xf - -C "$NUEVA" --no-same-owner && [ -f "$NUEVA/archivos.txt" ] || return 1
  if [ -d "$DEST" ]; then
    for d in viejo nuevo; do if [ -f "$DEST/.actualizacion/$d/archivos.txt" ]; then cat "$DEST/.actualizacion/$d/archivos.txt" >> "$DEST/archivos.txt" || return 1; fi; done      # lo de las dos versiones
    [ -f "$DEST/desinstalar.sh" ] || cp "$NUEVA/desinstalar.sh" "$DEST/" || return 1
    sh "$DEST/desinstalar.sh" --para-actualizar || return 1
    if [ -d "$DEST" ]; then { cp -Rn "$DEST/." "$NUEVA/" && rm -rf "$DEST"; } || mv "$DEST" "$DEST-anterior-$$" || return 1; fi      # lo que alguien agregó, como musica/, sigue
  fi
  mv "$NUEVA" "$DEST" || return 1
  ruta=$(printf '%s' "$DEST" | sed 's/[\\"`$]/\\\\&/g; s/%/%%/g')
  cat > "$MENU/7k-moderno.desktop" <<FIN || return 1
[Desktop Entry]
Type=Application
Version=1.1
Name=$TITULO
Comment=Real-time strategy: Seven Kingdoms, Ancient Adversaries, in 3D
Comment[es]=Estrategia en tiempo real: Seven Kingdoms, Ancient Adversaries, en 3D
Comment[de]=Echtzeitstrategie: Seven Kingdoms, Ancient Adversaries, in 3D
Exec="$ruta/7k-moderno"
Icon=$DEST/icono.png
Categories=Game;StrategyGame;
Keywords=seven;kingdoms;7kaa;estrategia;strategy;
StartupWMClass=7K Reborn
Terminal=false
Actions=quitar;

[Desktop Action quitar]
Name=Uninstall
Name[es]=Desinstalar
Name[de]=Deinstallieren
Exec=sh "$ruta/desinstalar.sh"
FIN
  command -v update-desktop-database >/dev/null && update-desktop-database "$MENU" 2>/dev/null
  echo listo > "$paso"
}
espera=$(t 'Instalando. Tarda alrededor de un minuto…' 'Wird installiert. Dauert etwa eine Minute…' 'Installing. This takes about a minute…')
if [ $CON = zenity ]; then hacer | zenity --progress --pulsate --auto-close --no-cancel --width=420 --title="$TITULO" --text="$espera" 2>/dev/null
else [ $CON = terminal ] && echo "$espera"; hacer; fi
quedo=$(cat "$paso" 2>/dev/null); rm -f "$paso"
if [ "$quedo" != listo ]; then
  rm -rf "$NUEVA"
  [ "$quedo" = suma ] && fallar "$(t 'El archivo no llegó entero: hay que bajarlo o copiarlo de nuevo.' 'Die Datei ist unvollständig: bitte erneut herunterladen oder kopieren.' 'The file is incomplete: download or copy it again.')"
  fallar "$(t 'No se pudo instalar.' 'Die Installation ist fehlgeschlagen.' 'The installation failed.')"
fi
listo=$(t "Listo, versión $VERSION. Está en el menú de aplicaciones, en Juegos, como «$TITULO». Para sacarlo: botón derecho sobre su ícono, Desinstalar, o este mismo archivo con --desinstalar." \
  "Fertig, Version $VERSION. Im Anwendungsmenü unter Spiele: „$TITULO“. Zum Entfernen: Rechtsklick auf das Symbol, Deinstallieren, oder diese Datei mit --desinstalar." \
  "Done, version $VERSION. Find it in the applications menu, under Games: “$TITULO”. To remove it: right-click its icon, Uninstall, or this same file with --desinstalar.")
if [ $CON = terminal ]; then
  echo "$listo"; echo "$DEST/7k-moderno"
  # sin terminal y sin ventanas para avisar, que al menos se abra
  if [ ! -t 1 ] && [ $ABRIR = si ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then exec "$DEST/7k-moderno"; fi
elif [ $ABRIR = no ]; then decir "$listo"
elif preguntar "$listo

$(t '¿Abrir el juego ahora?' 'Spiel jetzt starten?' 'Open the game now?')"; then cd "$HOME" && exec "$DEST/7k-moderno"; fi
exit 0
