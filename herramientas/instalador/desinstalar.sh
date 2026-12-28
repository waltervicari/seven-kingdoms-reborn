# Saca 7k-moderno: sólo lo que figura en archivos.txt, que es lo que puso el instalador, y su entrada del menú. Las partidas guardadas
# (~/.local/share/7kfans.com/7kaa) y las opciones (~/.local/share/godot/app_userdata/7k-moderno) quedan. GPL-3.0-or-later.
sacar() {
  DEST=$(cd "$(dirname "$0")" && pwd) || exit 1
  MENU=${XDG_DATA_HOME:-$HOME/.local/share}/applications
  [ -f "$DEST/archivos.txt" ] || exit 1
  case ${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}} in es*) L=es;; de*) L=de;; *) L=en;; esac
  t() { case $L in es) printf '%s' "$1";; de) printf '%s' "$2";; *) printf '%s' "$3";; esac; }
  VENTANA=; [ ! -t 1 ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && for v in zenity kdialog; do command -v $v >/dev/null && VENTANA=$v && break; done
  decir() { case $VENTANA in zenity) zenity --info --no-markup --width=420 --text="$1" 2>/dev/null;; kdialog) kdialog --msgbox "$1" 2>/dev/null;; *) printf '%s\n' "$1";; esac; }
  if [ "$1" != --para-actualizar ]; then
    for e in /proc/[0-9]*/exe; do case $(readlink "$e" 2>/dev/null) in "$DEST"/*) decir "$(t 'El juego está abierto. Cerralo y volvé a probar.' 'Das Spiel läuft noch. Bitte beenden und erneut versuchen.' 'The game is running. Close it and try again.')"; exit 1;; esac; done
    que=$(t '¿Sacar Seven Kingdoms: Ancient Adversaries Reborn? Las partidas guardadas quedan.' 'Seven Kingdoms: Ancient Adversaries Reborn entfernen? Spielstände bleiben erhalten.' 'Remove Seven Kingdoms: Ancient Adversaries Reborn? Saved games are kept.')
    case $VENTANA in zenity) zenity --question --no-markup --width=420 --text="$que" 2>/dev/null || exit 0;; kdialog) kdialog --yesno "$que" 2>/dev/null || exit 0;; esac
    rm -f "$MENU/7k-moderno.desktop"
    command -v update-desktop-database >/dev/null && update-desktop-database "$MENU" 2>/dev/null
  fi
  cd "$DEST" || exit 1
  while IFS= read -r f; do case $f in /*|*..*|'') ;; *) rm -f "./$f";; esac; done < archivos.txt
  rm -f ./archivos.txt
  rm -rf ./.actualizacion      # lo que deja una descarga cortada: actualizador.gd
  cd "$HOME" || cd /
  find "$DEST" -depth -type d -empty -delete 2>/dev/null
  [ "$1" = --para-actualizar ] && exit 0
  if [ -d "$DEST" ]; then quedan=" $(t "En $DEST quedó lo que no era del juego." "In $DEST bleiben fremde Dateien." "Files that were not part of the game remain in $DEST.")"; else quedan=; fi
  decir "$(t 'Listo: el juego ya no está. Las partidas guardadas siguen en' 'Fertig: Das Spiel wurde entfernt. Spielstände liegen weiterhin in' 'Done: the game is gone. Saved games are still in') $HOME/.local/share/7kfans.com/7kaa.$quedan"
  exit 0
}
sacar "$@"
